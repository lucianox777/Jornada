using Jornada.Operational.Sql;
using Jornada.Contracts;
using Jornada.Processor.Worker;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

[TestFixture]
[Category("Integration")]
public sealed class ProcessorRepositoryTests
{
    [Test]
    public async Task Reservation_and_recovery_use_atomic_processor_state_transitions()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);

        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var command = connection.CreateCommand();
            command.CommandText = """
                DECLARE @lote UNIQUEIDENTIFIER=(SELECT TOP(1) lote_id FROM ingestao.lote ORDER BY criado_em,lote_id);
                UPDATE ingestao.lote SET status='PENDENTE',erro_codigo=NULL,atualizado_em=SYSDATETIMEOFFSET() WHERE lote_id=@lote;
                UPDATE e SET status='RECEBIDA',ultima_atualizacao=SYSDATETIMEOFFSET()
                FROM ingestao.entrega e JOIN ingestao.lote l ON l.entrega_id=e.entrega_id WHERE l.lote_id=@lote;
                """;
            await command.ExecuteNonQueryAsync();
        }

        var repository = CreateRepository(connectionString);
        var reserved = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(reserved, Is.Not.Null);

        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var command = connection.CreateCommand();
            command.CommandText = "SELECT status FROM ingestao.lote WHERE lote_id=@id;";
            command.Parameters.AddWithValue("@id", reserved!.LoteId);
            Assert.That(Convert.ToString(await command.ExecuteScalarAsync(), System.Globalization.CultureInfo.InvariantCulture), Is.EqualTo("VALIDANDO"));

            command.Parameters.Clear();
            command.CommandText = "UPDATE ingestao.lote_heartbeat SET lease_expira_em=DATEADD(MINUTE,-1,SYSUTCDATETIME()) WHERE lote_id=@id;";
            command.Parameters.AddWithValue("@id", reserved.LoteId);
            await command.ExecuteNonQueryAsync();
        }

        var recovered = await repository.RecoverExpiredLeasesAsync(5, CancellationToken.None);
        Assert.That(recovered, Is.EqualTo(1));

        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var command = connection.CreateCommand();
            command.CommandText = "SELECT status,recuperacao_count,lease_id FROM ingestao.lote WHERE lote_id=@id;";
            command.Parameters.AddWithValue("@id", reserved!.LoteId);
            using var reader = await command.ExecuteReaderAsync();
            Assert.That(await reader.ReadAsync(), Is.True);
            Assert.Multiple((Action)(() =>
            {
                Assert.That(reader.GetString(0), Is.EqualTo("PENDENTE"));
                Assert.That(reader.GetInt32(1), Is.EqualTo(1));
                Assert.That(reader.IsDBNull(2), Is.True);
            }));
        }
    }

    [Test]
    public async Task Targeted_reservation_does_not_consume_other_pending_delivery()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);

        var candidates = new List<(Guid LoteId, Guid EntregaId)>();
        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var select = connection.CreateCommand();
            select.CommandText = """
                SELECT TOP(2) l.lote_id,l.entrega_id
                FROM ingestao.lote l
                ORDER BY l.criado_em,l.lote_id;
                """;
            using (var reader = await select.ExecuteReaderAsync())
                while (await reader.ReadAsync())
                    candidates.Add((reader.GetGuid(0), reader.GetGuid(1)));

            Assert.That(candidates, Has.Count.EqualTo(2));

            using var prepare = connection.CreateCommand();
            prepare.CommandText = """
                UPDATE ingestao.lote
                   SET status='PENDENTE',erro_codigo=NULL,proxima_tentativa_em=NULL,
                       lease_id=NULL,lease_owner=NULL,lease_adquirido_em=NULL,lease_expira_em=NULL,heartbeat_em=NULL,
                       atualizado_em=SYSDATETIMEOFFSET()
                 WHERE lote_id IN(@lote1,@lote2);
                DELETE FROM ingestao.lote_heartbeat WHERE lote_id IN(@lote1,@lote2);
                UPDATE ingestao.entrega
                   SET status='RECEBIDA',ultima_atualizacao=SYSDATETIMEOFFSET()
                 WHERE entrega_id IN(@entrega1,@entrega2);
                """;
            prepare.Parameters.AddWithValue("@lote1", candidates[0].LoteId);
            prepare.Parameters.AddWithValue("@lote2", candidates[1].LoteId);
            prepare.Parameters.AddWithValue("@entrega1", candidates[0].EntregaId);
            prepare.Parameters.AddWithValue("@entrega2", candidates[1].EntregaId);
            await prepare.ExecuteNonQueryAsync();
        }

        var repository = CreateRepository(connectionString);
        var target = candidates[1];
        var reserved = await repository.ReserveNextAsync(
            "worker-targeted", TimeSpan.FromMinutes(2), target.EntregaId, CancellationToken.None);

        Assert.That(reserved, Is.Not.Null);
        Assert.That(reserved!.EntregaId, Is.EqualTo(target.EntregaId));
        Assert.That(reserved.LoteId, Is.EqualTo(target.LoteId));

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT
              (SELECT status FROM ingestao.lote WHERE lote_id=@other),
              (SELECT status FROM ingestao.lote WHERE lote_id=@target);
            """;
        query.Parameters.AddWithValue("@other", candidates[0].LoteId);
        query.Parameters.AddWithValue("@target", target.LoteId);
        using var state = await query.ExecuteReaderAsync();
        Assert.That(await state.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(state.GetString(0), Is.EqualTo("PENDENTE"), "Carga alheia ao fluxo atual deve permanecer intacta.");
            Assert.That(state.GetString(1), Is.EqualTo("VALIDANDO"));
        }));
    }

    [Test]
    public async Task Rejected_batch_marks_lote_and_entrega_without_publishing_completeness()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        var repository = CreateRepository(connectionString);

        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var command = connection.CreateCommand();
            command.CommandText = """
                DECLARE @lote UNIQUEIDENTIFIER=(SELECT TOP(1) lote_id FROM ingestao.lote ORDER BY criado_em,lote_id);
                UPDATE ingestao.lote SET status='PENDENTE',erro_codigo=NULL,atualizado_em=SYSDATETIMEOFFSET() WHERE lote_id=@lote;
                UPDATE e SET status='RECEBIDA',ultima_atualizacao=SYSDATETIMEOFFSET()
                FROM ingestao.entrega e JOIN ingestao.lote l ON l.entrega_id=e.entrega_id WHERE l.lote_id=@lote;
                """;
            await command.ExecuteNonQueryAsync();
        }

        var reserved = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(reserved, Is.Not.Null);
        await repository.MarkRejectedAsync(reserved!, "TESTE_REJEICAO", CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT l.status,l.erro_codigo,e.status,COALESCE(c.entrega_completa,0)
            FROM ingestao.lote l JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
            LEFT JOIN ingestao.v_entrega_completude c ON c.entrega_id=e.entrega_id
            WHERE l.lote_id=@id;
            """;
        query.Parameters.AddWithValue("@id", reserved!.LoteId);
        using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetString(0), Is.EqualTo("REJEITADO"));
            Assert.That(reader.GetString(1), Is.EqualTo("TESTE_REJEICAO"));
            Assert.That(reader.GetString(2), Is.EqualTo("REJEITADA"));
            Assert.That(reader.GetInt32(3), Is.Zero);
        }));
    }

    [Test]
    public async Task Successful_batch_publishes_person_fact_qc_and_completeness_atomically()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        var repository = CreateRepository(connectionString);

        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var command = connection.CreateCommand();
            command.CommandText = """
                DECLARE @lote UNIQUEIDENTIFIER=(SELECT TOP(1) l.lote_id
                  FROM ingestao.lote l JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
                 WHERE e.natureza='BENEFICIO'
                 ORDER BY l.criado_em,l.lote_id);
                UPDATE ingestao.lote SET status='PENDENTE',erro_codigo=NULL,atualizado_em=SYSDATETIMEOFFSET() WHERE lote_id=@lote;
                UPDATE e SET status='RECEBIDA',ultima_atualizacao=SYSDATETIMEOFFSET()
                FROM ingestao.entrega e JOIN ingestao.lote l ON l.entrega_id=e.entrega_id WHERE l.lote_id=@lote;
                """;
            await command.ExecuteNonQueryAsync();
        }

        var batch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(batch, Is.Not.Null);
        var reservedBatch = batch!;

        var person = new ParsedPerson(batch!.DataReferencia,
            "PROC-V325", "PROC-V325", new string('a',64), "TX-PROC-V325", "98765432100", null, "Pessoa Teste Processor", new DateOnly(1990,1,1), "Mae Teste", [], []);
        var fact = reservedBatch.Natureza == IntegrationNature.BENEFICIO
            ? new ParsedFact("PROC-V325", "REG-PROC-V325", RegistroOperacao.INCLUSAO, new string('b',64), DateOnly.FromDateTime(DateTime.UtcNow.Date), null, null, null, null, null, "VIGENTE", null, null, 25m, null, null)
            : new ParsedFact("PROC-V325", "REG-PROC-V325", RegistroOperacao.INCLUSAO, new string('b',64), null, null, null, DateTimeOffset.UtcNow, "UNIDADE TESTE", "REALIZADO", null, null, null, null, null, null);
        var manifest = new IngestionPackageManifest(2, reservedBatch.PessoaSchemaVersao,
            reservedBatch.CodigoSistemaOrigem, reservedBatch.Natureza, reservedBatch.CodigoTipo, reservedBatch.TipoVersao, reservedBatch.DataReferencia);

        await repository.PersistValidatedAsync(reservedBatch, new ParsedPackage(manifest, [person], [fact]), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT l.status,e.status,COALESCE(c.entrega_completa,0),
                   (SELECT COUNT(*) FROM silver.pessoa_observacao
                     WHERE lote_id=l.lote_id AND codigo_pessoa_origem='PROC-V325'),
                   (SELECT COUNT(*) FROM silver.registro_observacao
                     WHERE lote_id=l.lote_id AND codigo_registro_origem='REG-PROC-V325'),
                   (SELECT COUNT(*) FROM serving.registro_integrado
                     WHERE entrega_id=e.entrega_id AND codigo_registro_origem='REG-PROC-V325' AND entrega_completa=1),
                   (SELECT COUNT(*) FROM ingestao.item_processado
                     WHERE lote_id=l.lote_id AND codigo_origem IN('PROC-V325','REG-PROC-V325'))
            FROM ingestao.lote l JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
            LEFT JOIN ingestao.v_entrega_completude c ON c.entrega_id=e.entrega_id
            WHERE l.lote_id=@id;
            """;
        query.Parameters.AddWithValue("@id", reservedBatch.LoteId);
        using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetString(0), Is.EqualTo("PROCESSADO"));
            Assert.That(reader.GetString(1), Is.EqualTo("PROCESSADA"));
            Assert.That(reader.GetInt32(2), Is.EqualTo(1));
            Assert.That(reader.GetInt32(3), Is.EqualTo(1));
            Assert.That(reader.GetInt32(4), Is.EqualTo(1));
            Assert.That(reader.GetInt32(5), Is.GreaterThanOrEqualTo(1));
            Assert.That(reader.GetInt32(6), Is.EqualTo(2), "Pessoa e Registro devem produzir resultado individual de processamento.");
        }));
    }

    [Test]
    public async Task Shared_cpf_conflict_marks_identifier_without_breaking_canonical_assignment()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        var repository = CreateRepository(connectionString);

        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var command = connection.CreateCommand();
            command.CommandText = """
                DECLARE @lote UNIQUEIDENTIFIER=(SELECT TOP(1) l.lote_id
                  FROM ingestao.lote l JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
                 WHERE e.natureza='BENEFICIO'
                 ORDER BY l.criado_em,l.lote_id);
                UPDATE ingestao.lote SET status='PENDENTE',erro_codigo=NULL,atualizado_em=SYSDATETIMEOFFSET() WHERE lote_id=@lote;
                UPDATE e SET status='RECEBIDA',ultima_atualizacao=SYSDATETIMEOFFSET()
                FROM ingestao.entrega e JOIN ingestao.lote l ON l.entrega_id=e.entrega_id WHERE l.lote_id=@lote;
                """;
            await command.ExecuteNonQueryAsync();
        }

        var batch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(batch, Is.Not.Null);

        // O seed associa 52998224725 a João de Souza, nascido em 1977-09-22.
        // A nova observação é incompatível, mas não há base para escolhê-la como a observação errada.
        var person = new ParsedPerson(batch!.DataReferencia,
            "CPF-COMPARTILHADO-FILHO", "CPF-COMPARTILHADO-FILHO", new string('e',64), "TX-CPF-COMPARTILHADO", "52998224725", null,
            "Pedro Henrique Santos", new DateOnly(2017,8,21), "Joana Santos", [], []);
        var fact = new ParsedFact(
            "CPF-COMPARTILHADO-FILHO", "REG-CPF-COMPARTILHADO", RegistroOperacao.INCLUSAO, new string('f',64),
            DateOnly.FromDateTime(DateTime.UtcNow.Date), null, null, null, null, null, "VIGENTE", null, null, 25m, null, null);
        var manifest = new IngestionPackageManifest(2, batch!.PessoaSchemaVersao,
            batch.CodigoSistemaOrigem, batch.Natureza, batch.CodigoTipo, batch.TipoVersao, batch.DataReferencia);

        await repository.PersistValidatedAsync(batch, new ParsedPackage(manifest, [person], [fact]), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT
              vf.status,vf.motivo,vf.pessoa_uuid,
              (SELECT COUNT(*) FROM silver.registro_observacao ro WHERE ro.codigo_registro_origem='REG-CPF-COMPARTILHADO'),
              (SELECT COUNT(*) FROM gold.beneficio_concedido b WHERE b.codigo_registro_origem='REG-CPF-COMPARTILHADO'),
              (SELECT TOP(1) estado_atribuicao_identidade FROM gold.beneficio_concedido b WHERE b.codigo_registro_origem='REG-CPF-COMPARTILHADO'),
              (SELECT TOP(1) cpf_declarado FROM gold.beneficio_concedido b WHERE b.codigo_registro_origem='REG-CPF-COMPARTILHADO'),
              (SELECT TOP(1) pessoa_uuid FROM gold.beneficio_concedido b WHERE b.codigo_registro_origem='REG-CPF-COMPARTILHADO'),
              (SELECT COUNT(*) FROM serving.v_bi_pendencias_identidade p WHERE p.pessoa_observacao_id=po.pessoa_observacao_id),
              (SELECT TOP(1) estado FROM identidade.identity_map WHERE tipo='CPF' AND identificador='52998224725' AND vigencia_fim IS NULL),
              (SELECT TOP(1) estado_motivo FROM identidade.identity_map WHERE tipo='CPF' AND identificador='52998224725' AND vigencia_fim IS NULL),
              (SELECT pessoa_uuid FROM identidade.cpf_ancora WHERE cpf='52998224725'),
              (SELECT TOP(1) cpf_classificacao FROM serving.v_bi_qualidade_identidade_origem q WHERE q.pessoa_observacao_id=po.pessoa_observacao_id),
              (SELECT TOP(1) cpf_problema FROM serving.v_bi_qualidade_identidade_origem q WHERE q.pessoa_observacao_id=po.pessoa_observacao_id)
            FROM silver.pessoa_observacao po
            JOIN identidade.v_vinculo_corrente vf ON vf.pessoa_observacao_id=po.pessoa_observacao_id
            WHERE po.codigo_pessoa_origem='CPF-COMPARTILHADO-FILHO'
            ORDER BY po.pessoa_observacao_id DESC;
            """;
        using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetString(0), Is.EqualTo("RESOLVIDO"));
            Assert.That(reader.IsDBNull(1), Is.True, "O motivo pertence ao CPF, não à observação que revelou a divergência.");
            Assert.That(reader.IsDBNull(2), Is.False, "CPF válido continua atribuindo a observação ao UUID ancorado.");
            Assert.That(reader.GetInt32(3), Is.EqualTo(1));
            Assert.That(reader.GetInt32(4), Is.EqualTo(1));
            Assert.That(reader.GetString(5), Is.EqualTo("ATRIBUIDA"));
            Assert.That(reader.GetString(6), Is.EqualTo("52998224725"));
            Assert.That(reader.IsDBNull(7), Is.False, "O fato continua atribuído pelo CPF determinístico.");
            Assert.That(reader.GetInt32(8), Is.Zero, "A observação não vira pendência individual por revelar um conflito global do CPF.");
            Assert.That(reader.GetString(9), Is.EqualTo("EM_CONFLITO"));
            Assert.That(reader.GetString(10), Is.EqualTo("CPF_COMPARTILHADO_SUSPEITO"));
            Assert.That(reader.GetGuid(2), Is.EqualTo(reader.GetGuid(7)));
            Assert.That(reader.GetGuid(2), Is.EqualTo(reader.GetGuid(11)), "Observação, fato e âncora devem preservar o mesmo UUID.");
            Assert.That(reader.GetString(12), Is.EqualTo("CPF_CONFLITO_DETERMINISTICO"),
                "QC/BI deve tornar o conflito global do CPF explicitamente visível.");
            Assert.That(reader.GetInt32(13), Is.EqualTo(1));
        }));
    }

    [Test]
    public async Task Pending_identity_does_not_block_valid_fact_materialization_or_infer_cpf_from_origin_code()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        var repository = CreateRepository(connectionString);
        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var command = connection.CreateCommand();
            command.CommandText = """
                DECLARE @lote UNIQUEIDENTIFIER=(SELECT TOP(1) l.lote_id FROM ingestao.lote l JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id WHERE e.natureza='BENEFICIO' ORDER BY l.criado_em,l.lote_id);
                UPDATE ingestao.lote SET status='PENDENTE',erro_codigo=NULL,atualizado_em=SYSDATETIMEOFFSET() WHERE lote_id=@lote;
                UPDATE e SET status='RECEBIDA',ultima_atualizacao=SYSDATETIMEOFFSET() FROM ingestao.entrega e JOIN ingestao.lote l ON l.entrega_id=e.entrega_id WHERE l.lote_id=@lote;
                """;
            await command.ExecuteNonQueryAsync();
        }
        var batch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(batch, Is.Not.Null);
        var person = new ParsedPerson(batch!.DataReferencia,
            "16899535009", "16899535009", new string('a',64), "TX-OPAQUE-CODE", null, "SEM_CPF",
            "Pessoa Sem CPF", new DateOnly(1991,4,13), "Mae Sem CPF", [], []);
        var fact = new ParsedFact(
            "16899535009", "REG-OPAQUE-CODE", RegistroOperacao.INCLUSAO, new string('b',64),
            DateOnly.FromDateTime(DateTime.UtcNow.Date), null, null, null, null, null, "VIGENTE", null, null, 10m, null, null);
        var manifest = new IngestionPackageManifest(2, batch!.PessoaSchemaVersao,
            batch.CodigoSistemaOrigem, batch.Natureza, batch.CodigoTipo, batch.TipoVersao, batch.DataReferencia);
        await repository.PersistValidatedAsync(batch, new ParsedPackage(manifest, [person], [fact]), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT b.codigo_pessoa_origem,b.cpf_declarado,b.pessoa_uuid,b.estado_atribuicao_identidade
            FROM gold.beneficio_concedido b WHERE b.codigo_registro_origem='REG-OPAQUE-CODE';
            """;
        using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetString(0), Is.EqualTo("16899535009"));
            Assert.That(reader.IsDBNull(1), Is.True, "codigo_pessoa_origem não adquire semântica de CPF pelo formato.");
            Assert.That(reader.IsDBNull(2), Is.True, "Identidade pendente não exige UUID para a existência do fato.");
            Assert.That(reader.GetString(3), Is.EqualTo("PENDENTE_IDENTIDADE"),
                "O fato válido deve ser materializado e carregar explicitamente a atribuição pendente.");
            Assert.That(reader.IsDBNull(1), Is.True,
                "A Jornada nunca deve copiar codigo_pessoa_origem para cpf_declarado pelo formato.");
        }));
    }

    [Test]
    public async Task Existing_cpf_map_without_comparable_core_marks_identifier_but_keeps_uuid()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        var repository = CreateRepository(connectionString);

        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var command = connection.CreateCommand();
            command.CommandText = """
                DECLARE @u UNIQUEIDENTIFIER=NEWID();
                INSERT identidade.pessoa(pessoa_uuid,status) VALUES(@u,'ATIVO');
                INSERT identidade.identity_map(
                    pessoa_uuid,tipo,identificador,vigencia_inicio,metodo_resolucao)
                VALUES(@u,'CPF','16899535009',SYSDATETIMEOFFSET(),'CPF_DETERMINISTICO');

                DECLARE @lote UNIQUEIDENTIFIER=(SELECT TOP(1) l.lote_id
                  FROM ingestao.lote l JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
                 WHERE e.natureza='BENEFICIO'
                 ORDER BY l.criado_em,l.lote_id);
                UPDATE ingestao.lote SET status='PENDENTE',erro_codigo=NULL,atualizado_em=SYSDATETIMEOFFSET() WHERE lote_id=@lote;
                UPDATE e SET status='RECEBIDA',ultima_atualizacao=SYSDATETIMEOFFSET()
                FROM ingestao.entrega e JOIN ingestao.lote l ON l.entrega_id=e.entrega_id WHERE l.lote_id=@lote;
                """;
            await command.ExecuteNonQueryAsync();
        }

        var batch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(batch, Is.Not.Null);

        var person = new ParsedPerson(batch!.DataReferencia,
            "CPF-SEM-NUCLEO", "CPF-SEM-NUCLEO", new string('a',64), "TX-CPF-SEM-NUCLEO", "16899535009", null,
            "Pessoa de Teste", new DateOnly(1991,5,17), "Mae de Teste", [], []);
        var manifest = new IngestionPackageManifest(2, batch!.PessoaSchemaVersao,
            batch.CodigoSistemaOrigem, batch.Natureza, batch.CodigoTipo, batch.TipoVersao, batch.DataReferencia);

        await repository.PersistValidatedAsync(batch, new ParsedPackage(manifest, [person], []), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT vf.status,vf.motivo,vf.pessoa_uuid,
                   im.estado,im.estado_motivo,a.pessoa_uuid
            FROM silver.pessoa_observacao po
            JOIN identidade.v_vinculo_corrente vf ON vf.pessoa_observacao_id=po.pessoa_observacao_id
            JOIN identidade.identity_map im ON im.tipo='CPF' AND im.identificador='16899535009' AND im.vigencia_fim IS NULL
            JOIN identidade.cpf_ancora a ON a.cpf='16899535009'
            WHERE po.codigo_pessoa_origem='CPF-SEM-NUCLEO'
            ORDER BY po.pessoa_observacao_id DESC;
            """;
        using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetString(0), Is.EqualTo("RESOLVIDO"));
            Assert.That(reader.IsDBNull(1), Is.True);
            Assert.That(reader.IsDBNull(2), Is.False);
            Assert.That(reader.GetString(3), Is.EqualTo("EM_CONFLITO"));
            Assert.That(reader.GetString(4), Is.EqualTo("CPF_NUCLEO_EXISTENTE_INDISPONIVEL"));
            Assert.That(reader.GetGuid(2), Is.EqualTo(reader.GetGuid(5)));
        }));
    }

    [Test]
    public async Task Concurrent_workers_reserve_distinct_lotes()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);

        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var command = connection.CreateCommand();
            command.CommandText = """
                DECLARE @selecionados TABLE(lote_id UNIQUEIDENTIFIER PRIMARY KEY,entrega_id UNIQUEIDENTIFIER);
                INSERT @selecionados(lote_id,entrega_id)
                SELECT TOP(2) lote_id,entrega_id FROM ingestao.lote ORDER BY criado_em,lote_id;
                IF (SELECT COUNT(*) FROM @selecionados) < 2 THROW 51000,'Seed precisa conter ao menos dois lotes.',1;
                UPDATE l SET status='PENDENTE',erro_codigo=NULL,atualizado_em=SYSDATETIMEOFFSET()
                  FROM ingestao.lote l JOIN @selecionados s ON s.lote_id=l.lote_id;
                UPDATE e SET status='RECEBIDA',ultima_atualizacao=SYSDATETIMEOFFSET()
                  FROM ingestao.entrega e WHERE EXISTS(SELECT 1 FROM @selecionados s WHERE s.entrega_id=e.entrega_id);
                """;
            await command.ExecuteNonQueryAsync();
        }

        var firstRepository = CreateRepository(connectionString);
        var secondRepository = CreateRepository(connectionString);
        var reservations = await Task.WhenAll(
            firstRepository.ReserveNextAsync(CancellationToken.None),
            secondRepository.ReserveNextAsync(CancellationToken.None));

        var first = reservations[0];
        var second = reservations[1];
        Assert.That(first is not null || second is not null, Is.True,
            "Ao menos um worker deve reservar trabalho durante a disputa concorrente.");

        if (first is null)
            first = await firstRepository.ReserveNextAsync(CancellationToken.None);
        if (second is null)
            second = await secondRepository.ReserveNextAsync(CancellationToken.None);

        Assert.Multiple((Action)(() =>
        {
            Assert.That(first, Is.Not.Null, "Worker que perdeu a primeira disputa deve progredir no poll seguinte.");
            Assert.That(second, Is.Not.Null, "Worker que perdeu a primeira disputa deve progredir no poll seguinte.");
            Assert.That(first!.LoteId, Is.Not.EqualTo(second!.LoteId),
                "UPDLOCK/READPAST deve impedir dois workers de reservar o mesmo lote.");
        }));
    }

    [Test]
    public async Task Transaction_failure_after_partial_persistence_rolls_back_silver_identity_and_gold()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        var repository = CreateRepository(connectionString);

        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var command = connection.CreateCommand();
            command.CommandText = """
                DECLARE @lote UNIQUEIDENTIFIER=(SELECT TOP(1) l.lote_id
                  FROM ingestao.lote l JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
                 WHERE e.natureza IS NULL AND e.tipo_registro_id IS NULL ORDER BY l.criado_em,l.lote_id);
                IF @lote IS NULL THROW 51000,'Seed precisa conter Entrega cadastral.',1;
                UPDATE ingestao.lote SET status='PENDENTE',erro_codigo=NULL,atualizado_em=SYSDATETIMEOFFSET() WHERE lote_id=@lote;
                UPDATE e SET status='RECEBIDA',ultima_atualizacao=SYSDATETIMEOFFSET()
                FROM ingestao.entrega e JOIN ingestao.lote l ON l.entrega_id=e.entrega_id WHERE l.lote_id=@lote;
                """;
            await command.ExecuteNonQueryAsync();
        }

        var batch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(batch, Is.Not.Null);
        var reservedBatch = batch!;

        var valid = new ParsedPerson(batch!.DataReferencia,
            "PROC-V325-ROLLBACK-A", "PROC-V325-ROLLBACK-A", new string('c',64), "TX-ROLLBACK-A", "31415926590", null, "Pessoa Rollback A", new DateOnly(1991, 2, 3), "Mae Rollback A", [], []);
        var failsAfterSilver = new ParsedPerson(batch!.DataReferencia,
            "PROC-V325-ROLLBACK-B", "PROC-V325-ROLLBACK-B", new string('d',64), "TX-ROLLBACK-B", "27182818205", null, "Pessoa Rollback B", new DateOnly(1992, 3, 4), "Mae Rollback B",
            [new ParsedTransversalAttribute("PROC-V320-EVID", "ENDERECO_RESIDENCIAL", "CEP=01001000|NUMERO=1",
                "COMPROVADO", "DOCUMENTO", null, null, DateTimeOffset.UtcNow, null, GeographicResolutionStatus.NAO_RESOLVIDA_ORIGEM, null)], []);
        var manifest = new IngestionPackageManifest(2, reservedBatch.PessoaSchemaVersao,
            reservedBatch.CodigoSistemaOrigem, null, null, null, reservedBatch.DataReferencia);

        Assert.ThrowsAsync<InvalidDataException>((Func<Task>)(async () => await repository.PersistValidatedAsync(reservedBatch, new ParsedPackage(manifest, [valid, failsAfterSilver], []), CancellationToken.None)));

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT
              (SELECT COUNT(*) FROM silver.pessoa_observacao
                WHERE lote_id=@lote AND codigo_pessoa_origem IN('PROC-V325-ROLLBACK-A','PROC-V325-ROLLBACK-B')),
              (SELECT COUNT(*) FROM silver.pessoa_atributo_observacao pa
                JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=pa.pessoa_observacao_id
                WHERE po.lote_id=@lote AND po.codigo_pessoa_origem IN('PROC-V325-ROLLBACK-A','PROC-V325-ROLLBACK-B')),
              (SELECT COUNT(*) FROM identidade.identity_map WHERE identificador IN('31415926590','27182818205')),
              (SELECT COUNT(*) FROM gold.pessoa WHERE cpf IN('31415926590','27182818205')),
              (SELECT COUNT(*) FROM ingestao.item_processado
                WHERE lote_id=@lote AND codigo_origem IN('PROC-V325-ROLLBACK-A','PROC-V325-ROLLBACK-B')),
              (SELECT status FROM ingestao.lote WHERE lote_id=@lote);
            """;
        query.Parameters.AddWithValue("@lote", reservedBatch.LoteId);
        using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetInt32(0), Is.Zero);
            Assert.That(reader.GetInt32(1), Is.Zero);
            Assert.That(reader.GetInt32(2), Is.Zero);
            Assert.That(reader.GetInt32(3), Is.Zero);
            Assert.That(reader.GetInt32(4), Is.Zero);
            Assert.That(reader.GetString(5), Is.EqualTo("PROCESSANDO"), "A transição curta já foi confirmada; o rollback da carga preserva o lease para retry/recovery sem publicar Silver/Gold.");
        }));
    }

    [Test]
    public async Task Heartbeat_renews_only_the_current_lease()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        await SetOnePendingAsync(connectionString);
        var repository = CreateRepository(connectionString);
        var batch = await repository.ReserveNextAsync("worker-heartbeat", TimeSpan.FromSeconds(30), CancellationToken.None);
        Assert.That(batch, Is.Not.Null);

        DateTimeOffset before;
        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var query = connection.CreateCommand();
            query.CommandText = "SELECT lease_expira_em FROM ingestao.lote_heartbeat WHERE lote_id=@id;";
            query.Parameters.AddWithValue("@id", batch!.LoteId);
            before = (DateTimeOffset)(await query.ExecuteScalarAsync())!;
        }

        await Task.Delay(25);
        Assert.That(await repository.HeartbeatAsync(batch!, TimeSpan.FromMinutes(2), CancellationToken.None), Is.True);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        using var command = verify.CreateCommand();
        command.CommandText = "SELECT lease_expira_em,heartbeat_em FROM ingestao.lote_heartbeat WHERE lote_id=@id;";
        command.Parameters.AddWithValue("@id", batch!.LoteId);
        using var reader = await command.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.That(reader.GetDateTimeOffset(0), Is.GreaterThan(before));
        Assert.That(reader.IsDBNull(1), Is.False);
    }

    [Test]
    public async Task Heartbeat_renews_during_serializable_transaction_with_real_lote_foreign_key()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        await SetOnePendingAsync(connectionString);
        var repository = CreateRepository(connectionString);
        var batch = await repository.ReserveNextAsync("worker-long-fk", TimeSpan.FromSeconds(60), CancellationToken.None);
        Assert.That(batch, Is.Not.Null);

        await using var writer = new SqlConnection(connectionString);
        await writer.OpenAsync();
        // Simula a transição curta já confirmada antes da gravação Silver.
        await using (var processing = writer.CreateCommand())
        {
            processing.CommandText = """
                UPDATE ingestao.lote SET status='PROCESSANDO',atualizado_em=SYSUTCDATETIME()
                 WHERE lote_id=@id AND lease_id=@lease_id;
                """;
            processing.Parameters.AddWithValue("@id", batch!.LoteId);
            processing.Parameters.AddWithValue("@lease_id", batch.LeaseId);
            Assert.That(await processing.ExecuteNonQueryAsync(), Is.EqualTo(1));
        }

        await using var tx = (SqlTransaction)await writer.BeginTransactionAsync(System.Data.IsolationLevel.Serializable);
        await using (var child = writer.CreateCommand())
        {
            child.Transaction = tx;
            child.CommandText = """
                INSERT ingestao.item_processado(
                    lote_id,classe_item,codigo_origem,resultado,versao_interna,conteudo_hash,data_referencia)
                VALUES(@id,'PESSOA','TEST-HEARTBEAT-FK','INCLUIDO',1,@hash,@ref);
                """;
            child.Parameters.AddWithValue("@id", batch!.LoteId);
            child.Parameters.AddWithValue("@hash", new string('a', 64));
            child.Parameters.AddWithValue("@ref", batch.DataReferencia);
            Assert.That(await child.ExecuteNonQueryAsync(), Is.EqualTo(1));
        }

        // O INSERT mantém uma FK real ao Lote durante a transação aberta.
        // O heartbeat usa OUTRA conexão e somente a tabela independente.
        using var cts = new CancellationTokenSource(TimeSpan.FromSeconds(12));
        var sw = System.Diagnostics.Stopwatch.StartNew();
        var renewed = await repository.HeartbeatAsync(batch!, TimeSpan.FromMinutes(3), cts.Token);
        sw.Stop();
        Assert.Multiple((Action)(() =>
        {
            Assert.That(renewed, Is.True);
            Assert.That(sw.Elapsed, Is.LessThan(TimeSpan.FromSeconds(8)),
                "Heartbeat não deve aguardar locks da transação Serializable sobre o Lote.");
        }));

        await tx.RollbackAsync();
        Assert.That(await repository.RecoverExpiredLeasesAsync(5, CancellationToken.None), Is.Zero);
    }

    [Test]
    public async Task Recovery_uses_live_renewal_even_after_initial_lote_expiration()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        await SetOnePendingAsync(connectionString);
        var repository = CreateRepository(connectionString);
        var batch = await repository.ReserveNextAsync("worker-renewed", TimeSpan.FromSeconds(30), CancellationToken.None);
        Assert.That(batch, Is.Not.Null);
        Assert.That(await repository.HeartbeatAsync(batch!, TimeSpan.FromMinutes(3), CancellationToken.None), Is.True);

        await using var connection = new SqlConnection(connectionString);
        await connection.OpenAsync();
        await using var command = connection.CreateCommand();
        command.CommandText = """
            UPDATE ingestao.lote SET lease_expira_em=DATEADD(SECOND,-1,SYSUTCDATETIME())
            WHERE lote_id=@id;
            """;
        command.Parameters.AddWithValue("@id", batch!.LoteId);
        Assert.That(await command.ExecuteNonQueryAsync(), Is.EqualTo(1));
        Assert.That(await repository.RecoverExpiredLeasesAsync(5, CancellationToken.None), Is.Zero,
            "Recuperação deve consultar a linha de heartbeat independente, não o snapshot inicial do Lote.");
    }

    [Test]
    public async Task Rejected_batch_rolls_back_lote_when_delivery_recalculation_fails()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        await SetOnePendingAsync(connectionString);
        var repository = CreateRepository(connectionString);

        var reserved = await repository.ReserveNextAsync("worker-atomic-reject", TimeSpan.FromMinutes(2), CancellationToken.None);
        Assert.That(reserved, Is.Not.Null);

        const string trigger = "ingestao.tr_test_atomic_processor_failure";
        await using var connection = new SqlConnection(connectionString);
        await connection.OpenAsync();
        try
        {
            await using (var create = connection.CreateCommand())
            {
                create.CommandText = $"""
                    CREATE OR ALTER TRIGGER {trigger} ON ingestao.entrega AFTER UPDATE AS
                    BEGIN
                      SET NOCOUNT ON;
                      IF EXISTS(SELECT 1 FROM inserted WHERE entrega_id=CONVERT(uniqueidentifier,'{reserved!.EntregaId:D}'))
                        THROW 51985,'Falha injetada para provar atomicidade lote+Entrega.',1;
                    END;
                    """;
                await create.ExecuteNonQueryAsync();
            }

            var ex = Assert.ThrowsAsync<SqlException>((Func<Task>)(async () => await repository.MarkRejectedAsync(reserved!, "TESTE_ATOMICIDADE", CancellationToken.None)));
            Assert.That(ex!.Number, Is.EqualTo(51985));

            await using var verify = connection.CreateCommand();
            verify.CommandText = "SELECT status,erro_codigo,lease_id FROM ingestao.lote WHERE lote_id=@id;";
            verify.Parameters.AddWithValue("@id", reserved!.LoteId);
            await using var reader = await verify.ExecuteReaderAsync();
            Assert.That(await reader.ReadAsync(), Is.True);
            Assert.Multiple((Action)(() =>
            {
                Assert.That(reader.GetString(0), Is.EqualTo("VALIDANDO"));
                Assert.That(reader.IsDBNull(1), Is.True, "Erro do lote deve voltar ao valor anterior.");
                Assert.That(reader.GetGuid(2), Is.EqualTo(reserved.LeaseId), "Lease deve sobreviver ao rollback.");
            }));
        }
        finally
        {
            await using var drop = connection.CreateCommand();
            drop.CommandText = $"IF OBJECT_ID(N'{trigger}',N'TR') IS NOT NULL DROP TRIGGER {trigger};";
            await drop.ExecuteNonQueryAsync();
        }
    }

    [Test]
    public async Task Retry_is_scheduled_then_lote_becomes_poison_at_max_attempts()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        await SetOnePendingAsync(connectionString);
        var repository = CreateRepository(connectionString);

        var first = await repository.ReserveNextAsync("worker-retry-1", TimeSpan.FromMinutes(2), CancellationToken.None);
        Assert.That(first, Is.Not.Null);
        var firstOutcome = await repository.ScheduleRetryOrPoisonAsync(first!, "TESTE_TRANSIENTE", 2, TimeSpan.FromMilliseconds(1), TimeSpan.FromMilliseconds(1), CancellationToken.None);
        Assert.That(firstOutcome, Is.EqualTo(ProcessingFailureOutcome.RetryScheduled));

        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var makeDue = connection.CreateCommand();
            makeDue.CommandText = "UPDATE ingestao.lote SET proxima_tentativa_em=DATEADD(SECOND,-1,SYSUTCDATETIME()) WHERE lote_id=@id;";
            makeDue.Parameters.AddWithValue("@id", first!.LoteId);
            await makeDue.ExecuteNonQueryAsync();
        }

        var second = await repository.ReserveNextAsync("worker-retry-2", TimeSpan.FromMinutes(2), CancellationToken.None);
        Assert.That(second, Is.Not.Null);
        Assert.That(second!.LoteId, Is.EqualTo(first!.LoteId));
        Assert.That(second.AttemptNumber, Is.EqualTo(2));
        var secondOutcome = await repository.ScheduleRetryOrPoisonAsync(second, "TESTE_TRANSIENTE", 2, TimeSpan.FromSeconds(1), TimeSpan.FromSeconds(1), CancellationToken.None);
        Assert.That(secondOutcome, Is.EqualTo(ProcessingFailureOutcome.Poison));

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        using var query = verify.CreateCommand();
        query.CommandText = "SELECT status,tentativa_count,poison_em,lease_id FROM ingestao.lote WHERE lote_id=@id;";
        query.Parameters.AddWithValue("@id", second.LoteId);
        using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetString(0), Is.EqualTo("POISON"));
            Assert.That(reader.GetInt32(1), Is.EqualTo(2));
            Assert.That(reader.IsDBNull(2), Is.False);
            Assert.That(reader.IsDBNull(3), Is.True);
        }));
    }

    [Test]
    public async Task V7_person_with_persistent_origin_without_external_identifiers_is_left_for_linkage()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        await SetOneCadastralBatchPendingAsync(connectionString);
        var repository = CreateRepository(connectionString);
        var batch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(batch, Is.Not.Null);

        var person = new ParsedPerson(batch!.DataReferencia,
            "DELIVERY-V4-NO-ID", "FONTE-SQL-SEM-DOCUMENTO", new string('7', 64), "TX-V4-NO-ID", null, "NAO_INFORMADO_ORIGEM",
            "Pessoa V4 Sem Identificador", new DateOnly(1993, 5, 17), "Mae V4 Sem Identificador",
            [], [], [SyntheticOriginIdentifier("FONTE-SQL-SEM-DOCUMENTO")]);
        var manifest = new IngestionPackageManifest(
            2, PersonContractRules.CurrentSchemaVersion, batch!.CodigoSistemaOrigem, null, null, null, batch.DataReferencia);

        await repository.PersistValidatedAsync(
            batch, new ParsedPackage(manifest, [person], []), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        await using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT po.pessoa_origem_id,po.codigo_pessoa_origem,
                   (SELECT COUNT(*) FROM silver.pessoa_identificador_observacao i
                     WHERE i.pessoa_observacao_id=po.pessoa_observacao_id AND i.tipo_identificador_codigo<>'CODIGO_BASE_ORIGEM'),
                   vc.status,vc.metodo_resolucao,
                   (SELECT COUNT(*) FROM ingestao.item_processado ip
                     WHERE ip.lote_id=po.lote_id AND ip.classe_item='PESSOA'
                       AND ip.codigo_origem='DELIVERY-V4-NO-ID'),
                   (SELECT TOP(1) cpf_classificacao FROM serving.v_bi_qualidade_identidade_origem q
                     WHERE q.pessoa_observacao_id=po.pessoa_observacao_id),
                   (SELECT TOP(1) cpf_problema FROM serving.v_bi_qualidade_identidade_origem q
                     WHERE q.pessoa_observacao_id=po.pessoa_observacao_id)
            FROM silver.pessoa_observacao po
            JOIN identidade.v_vinculo_corrente vc ON vc.pessoa_observacao_id=po.pessoa_observacao_id
            WHERE po.lote_id=@lote AND po.id_pessoa_entrega='DELIVERY-V4-NO-ID';
            """;
        query.Parameters.AddWithValue("@lote", batch.LoteId);
        await using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.IsDBNull(0), Is.False);
            Assert.That(reader.GetString(1), Is.EqualTo("FONTE-SQL-SEM-DOCUMENTO"));
            Assert.That(reader.GetInt32(2), Is.Zero);
            Assert.That(reader.GetString(3), Is.EqualTo("NAO_RESOLVIDO"));
            Assert.That(reader.GetString(4), Is.EqualTo("PENDENTE_PROBABILISTICO"));
            Assert.That(reader.GetInt32(5), Is.EqualTo(1));
            Assert.That(reader.GetString(6), Is.EqualTo("CPF_AUSENTE"),
                "Pessoa com origem persistente e sem CPF deve aparecer no QC/BI.");
            Assert.That(reader.GetInt32(7), Is.EqualTo(1));
        }));
    }

    [Test]
    public async Task V7_two_source_people_in_same_delivery_keep_distinct_delivery_links()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        await SetOneCadastralBatchPendingAsync(connectionString);
        var repository = CreateRepository(connectionString);
        var batch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(batch, Is.Not.Null);

        var first = new ParsedPerson(batch!.DataReferencia,
            "DELIVERY-ORIGINLESS-A", "FONTE-SQL-DISTINTA-ALFA", new string('1',64), "TX-ORIGINLESS-A", null, "NAO_INFORMADO_ORIGEM",
            "Pessoa Sem Origem A", new DateOnly(1990,1,2), "Mae A",
            [], [], [SyntheticOriginIdentifier("FONTE-SQL-DISTINTA-ALFA")]);
        var second = new ParsedPerson(batch!.DataReferencia,
            "DELIVERY-ORIGINLESS-B", "FONTE-SQL-DISTINTA-BETA", new string('2',64), "TX-ORIGINLESS-B", null, "NAO_INFORMADO_ORIGEM",
            "Pessoa Sem Origem B", new DateOnly(1991,2,3), "Mae B",
            [], [], [SyntheticOriginIdentifier("FONTE-SQL-DISTINTA-BETA")]);
        var manifest = new IngestionPackageManifest(
            2, PersonContractRules.CurrentSchemaVersion, batch!.CodigoSistemaOrigem, null, null, null, batch.DataReferencia);

        await repository.PersistValidatedAsync(
            batch, new ParsedPackage(manifest, [first, second], []), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        await using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT COUNT(*),COUNT(DISTINCT id_pessoa_entrega),
                   SUM(CASE WHEN pessoa_origem_id IS NOT NULL AND codigo_pessoa_origem IN('FONTE-SQL-DISTINTA-ALFA','FONTE-SQL-DISTINTA-BETA') THEN 1 ELSE 0 END),
                   (SELECT COUNT(*) FROM ingestao.item_processado ip
                     WHERE ip.lote_id=@lote AND ip.classe_item='PESSOA'
                       AND ip.codigo_origem IN('DELIVERY-ORIGINLESS-A','DELIVERY-ORIGINLESS-B'))
            FROM silver.pessoa_observacao
            WHERE lote_id=@lote
              AND id_pessoa_entrega IN('DELIVERY-ORIGINLESS-A','DELIVERY-ORIGINLESS-B');
            """;
        query.Parameters.AddWithValue("@lote", batch.LoteId);
        await using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetInt32(0), Is.EqualTo(2));
            Assert.That(reader.GetInt32(1), Is.EqualTo(2));
            Assert.That(reader.GetInt32(2), Is.EqualTo(2));
            Assert.That(reader.GetInt32(3), Is.EqualTo(2));
        }));
    }

    [Test]
    public async Task V7_fact_links_to_source_person_by_delivery_id()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        await using (var setup = new SqlConnection(connectionString))
        {
            await setup.OpenAsync();
            await using var command = setup.CreateCommand();
            command.CommandText = """
                DECLARE @lote UNIQUEIDENTIFIER=(
                    SELECT TOP(1) l.lote_id
                    FROM ingestao.lote l
                    JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
                    WHERE e.natureza='BENEFICIO'
                    ORDER BY l.criado_em,l.lote_id);
                UPDATE ingestao.lote SET status='PENDENTE',erro_codigo=NULL,lease_id=NULL,lease_owner=NULL,
                    lease_adquirido_em=NULL,heartbeat_em=NULL,lease_expira_em=NULL,proxima_tentativa_em=NULL,
                    poison_em=NULL,atualizado_em=SYSUTCDATETIME()
                WHERE lote_id=@lote;
                UPDATE e SET status='RECEBIDA',ultima_atualizacao=SYSDATETIMEOFFSET()
                FROM ingestao.entrega e JOIN ingestao.lote l ON l.entrega_id=e.entrega_id
                WHERE l.lote_id=@lote;
                """;
            await command.ExecuteNonQueryAsync();
        }

        var repository = CreateRepository(connectionString);
        var batch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(batch, Is.Not.Null);
        Assert.That(batch!.Natureza, Is.EqualTo(IntegrationNature.BENEFICIO));

        const string deliveryPersonId = "DELIVERY-V4-FACT-NO-SOURCE";
        var person = new ParsedPerson(batch!.DataReferencia,
            deliveryPersonId, "FONTE-SQL-FATO-PENDENTE", new string('6',64), "TX-V4-FACT-NO-SOURCE", null, "NAO_INFORMADO_ORIGEM",
            "Pessoa V4 Fato Sem Codigo Local", new DateOnly(1994,6,18), "Mae V4 Fato Sem Codigo Local",
            [], [], [SyntheticOriginIdentifier("FONTE-SQL-FATO-PENDENTE")]);
        var fact = new ParsedFact(
            deliveryPersonId, "REG-V4-FACT-NO-SOURCE", RegistroOperacao.INCLUSAO, new string('5',64),
            DateOnly.FromDateTime(DateTime.UtcNow.Date), null, null, null, null, null,
            "VIGENTE", null, null, 15m, null, null);
        var manifest = new IngestionPackageManifest(
            2, PersonContractRules.CurrentSchemaVersion, batch.CodigoSistemaOrigem, batch.Natureza, batch.CodigoTipo, batch.TipoVersao, batch.DataReferencia);

        await repository.PersistValidatedAsync(
            batch, new ParsedPackage(manifest, [person], [fact]), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        await using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT po.pessoa_origem_id,po.codigo_pessoa_origem,
                   ro.pessoa_observacao_id,
                   b.pessoa_origem_id,b.codigo_pessoa_origem,b.estado_atribuicao_identidade,
                   ri.pessoa_origem_id,ri.codigo_pessoa_origem,ri.estado_atribuicao_identidade
            FROM silver.pessoa_observacao po
            JOIN silver.registro_observacao ro ON ro.pessoa_observacao_id=po.pessoa_observacao_id
            JOIN gold.beneficio_concedido b ON b.registro_observacao_id=ro.registro_observacao_id
            JOIN serving.registro_integrado ri ON ri.registro_observacao_id=ro.registro_observacao_id
            WHERE po.lote_id=@lote AND ro.codigo_registro_origem='REG-V4-FACT-NO-SOURCE';
            """;
        query.Parameters.AddWithValue("@lote", batch.LoteId);
        await using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.IsDBNull(0), Is.False, "A chave explícita deve persistir a mesma origem nas três camadas.");
            Assert.That(reader.GetString(1), Is.EqualTo("FONTE-SQL-FATO-PENDENTE"));
            Assert.That(reader.GetInt64(2), Is.GreaterThan(0), "O vínculo obrigatório do fato é pessoa_observacao_id.");
            Assert.That(reader.GetInt64(3), Is.EqualTo(reader.GetInt64(0)));
            Assert.That(reader.GetString(4), Is.EqualTo("FONTE-SQL-FATO-PENDENTE"));
            Assert.That(reader.GetString(5), Is.EqualTo("PENDENTE_IDENTIDADE"));
            Assert.That(reader.GetInt64(6), Is.EqualTo(reader.GetInt64(0)));
            Assert.That(reader.GetString(7), Is.EqualTo("FONTE-SQL-FATO-PENDENTE"));
            Assert.That(reader.GetString(8), Is.EqualTo("PENDENTE_IDENTIDADE"));
        }));
    }

    [Test]
    public async Task V4_runtime_resolves_authorized_shared_base_and_persists_multiple_identifiers()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        await SetOneCadastralBatchPendingAsync(connectionString);
        var repository = CreateRepository(connectionString);
        var batch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(batch, Is.Not.Null);

        var suffix = Guid.NewGuid().ToString("N")[..10].ToUpperInvariant();
        var baseCode = $"TEST_SHARED_{suffix}";
        var sourceCode = $"P-{suffix}";
        await using (var setup = new SqlConnection(connectionString))
        {
            await setup.OpenAsync();
            await using var command = setup.CreateCommand();
            command.CommandText = """
                INSERT ref.base_pessoa_origem(codigo,nome,gestor_custodiante_id,escopo,confianca_identidade)
                VALUES(@base,@base,@gestor,'COMPARTILHADA','HOMOLOGADA_DETERMINISTICA');
                DECLARE @base_id BIGINT=SCOPE_IDENTITY();
                INSERT ref.sistema_origem_base_pessoa(sistema_origem_id,base_pessoa_origem_id,padrao,ativo)
                VALUES(@sistema,@base_id,0,1);
                """;
            command.Parameters.AddWithValue("@base", baseCode);
            command.Parameters.AddWithValue("@gestor", batch!.GestorId);
            command.Parameters.AddWithValue("@sistema", batch.SistemaOrigemId);
            await command.ExecuteNonQueryAsync();
        }

        var identifiers = new ParsedPersonIdentifier[]
        {
            new("CODIGO_BASE_ORIGEM", baseCode, sourceCode, sourceCode, null, null, "DECLARADO", null, null, false),
            new("CNS", "BR", "898001160018261", "898001160018261", null, null, "DECLARADO", null, null, false),
            new("RG", "SSP_SP", "12.345.678-9", "123456789", "SSP", "SP", "DECLARADO", null, null, false)
        };
        var person = new ParsedPerson(batch!.DataReferencia,
            sourceCode, sourceCode, new string('8', 64), $"TX-{suffix}", null, "SEM_CPF",
            "Pessoa V4 Base Compartilhada", new DateOnly(1987, 8, 9), "Mae V4 Base Compartilhada",
            [], [], identifiers);
        var manifest = new IngestionPackageManifest(
            2, 4, batch.CodigoSistemaOrigem, null, null, null, batch.DataReferencia, baseCode);

        await repository.PersistValidatedAsync(
            batch, new ParsedPackage(manifest, [person], []), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        await using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT b.codigo,COUNT(i.pessoa_identificador_observacao_id),
                   MAX(CASE WHEN i.tipo_identificador_codigo='CODIGO_BASE_ORIGEM' THEN i.status_validacao END),
                   MAX(CASE WHEN i.tipo_identificador_codigo='CNS' THEN i.status_validacao END)
            FROM silver.pessoa_observacao po
            JOIN silver.pessoa_origem porg ON porg.pessoa_origem_id=po.pessoa_origem_id
            JOIN ref.base_pessoa_origem b ON b.base_pessoa_origem_id=porg.base_pessoa_origem_id
            LEFT JOIN silver.pessoa_identificador_observacao i ON i.pessoa_observacao_id=po.pessoa_observacao_id
            WHERE po.lote_id=@lote AND po.codigo_pessoa_origem=@codigo
            GROUP BY b.codigo;
            """;
        query.Parameters.AddWithValue("@lote", batch.LoteId);
        query.Parameters.AddWithValue("@codigo", sourceCode);
        await using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetString(0), Is.EqualTo(baseCode));
            Assert.That(reader.GetInt32(1), Is.EqualTo(3));
            Assert.That(reader.GetString(2), Is.EqualTo("VALIDO"));
            Assert.That(reader.GetString(3), Is.EqualTo("NAO_VALIDADO"));
        }));
    }

    [Test]
    public async Task V7_jornada_uuid_feedback_with_source_reuses_canonical_person_without_external_map()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        await SetOneCadastralBatchPendingAsync(connectionString);
        var repository = CreateRepository(connectionString);
        var batch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(batch, Is.Not.Null);

        var uuid = Guid.NewGuid();
        await using (var setup = new SqlConnection(connectionString))
        {
            await setup.OpenAsync();
            await using var command = setup.CreateCommand();
            command.CommandText = "INSERT identidade.pessoa(pessoa_uuid,status) VALUES(@uuid,'ATIVO');";
            command.Parameters.AddWithValue("@uuid", uuid);
            await command.ExecuteNonQueryAsync();
        }

        var identifier = new ParsedPersonIdentifier(
            "UUID_JORNADA", "JORNADA", uuid.ToString("D"), uuid.ToString("D"),
            null, null, "DECLARADO", null, null, false);
        var person = new ParsedPerson(batch!.DataReferencia,
            "DELIVERY-V4-UUID", "FONTE-SQL-RETROALIMENTACAO", new string('9', 64), "TX-V4-UUID", null, "NAO_INFORMADO_ORIGEM",
            "Pessoa V4 UUID Jornada", new DateOnly(1995, 2, 11), "Mae V4 UUID Jornada",
            [], [], [identifier, SyntheticOriginIdentifier("FONTE-SQL-RETROALIMENTACAO")]);
        var manifest = new IngestionPackageManifest(
            2, PersonContractRules.CurrentSchemaVersion, batch!.CodigoSistemaOrigem, null, null, null, batch.DataReferencia);

        await repository.PersistValidatedAsync(
            batch, new ParsedPackage(manifest, [person], []), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        await using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT vc.status,vc.metodo_resolucao,vc.pessoa_uuid,i.status_validacao,
                   (SELECT COUNT(*) FROM identidade.identity_map m WHERE m.pessoa_uuid=@uuid)
            FROM silver.pessoa_observacao po
            JOIN identidade.v_vinculo_corrente vc ON vc.pessoa_observacao_id=po.pessoa_observacao_id
            JOIN silver.pessoa_identificador_observacao i
              ON i.pessoa_observacao_id=po.pessoa_observacao_id
             AND i.tipo_identificador_codigo='UUID_JORNADA'
            WHERE po.lote_id=@lote AND po.id_pessoa_entrega='DELIVERY-V4-UUID';
            """;
        query.Parameters.AddWithValue("@uuid", uuid);
        query.Parameters.AddWithValue("@lote", batch.LoteId);
        await using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetString(0), Is.EqualTo("RESOLVIDO"));
            Assert.That(reader.GetString(1), Is.EqualTo("UUID_JORNADA_RETROALIMENTACAO"));
            Assert.That(reader.GetGuid(2), Is.EqualTo(uuid));
            Assert.That(reader.GetString(3), Is.EqualTo("VALIDO"));
            Assert.That(reader.GetInt32(4), Is.Zero);
        }));
    }

    [Test]
    public async Task Expired_lease_is_fenced_after_recovery_and_new_reservation()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        await SetOnePendingAsync(connectionString);
        var repository = CreateRepository(connectionString);
        var oldBatch = await repository.ReserveNextAsync("worker-old", TimeSpan.FromSeconds(30), CancellationToken.None);
        Assert.That(oldBatch, Is.Not.Null);

        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            using var expire = connection.CreateCommand();
            expire.CommandText = "UPDATE ingestao.lote_heartbeat SET lease_expira_em=DATEADD(SECOND,-1,SYSUTCDATETIME()) WHERE lote_id=@id;";
            expire.Parameters.AddWithValue("@id", oldBatch!.LoteId);
            await expire.ExecuteNonQueryAsync();
        }
        Assert.That(await repository.RecoverExpiredLeasesAsync(5, CancellationToken.None), Is.EqualTo(1));
        var newBatch = await repository.ReserveNextAsync("worker-new", TimeSpan.FromMinutes(2), CancellationToken.None);
        Assert.That(newBatch, Is.Not.Null);
        Assert.That(newBatch!.LeaseId, Is.Not.EqualTo(oldBatch!.LeaseId));

        Assert.ThrowsAsync<SqlException>((Func<Task>)(async () => await repository.MarkRejectedAsync(oldBatch!, "STALE_WORKER", CancellationToken.None)));
    }

    [Test]
    public async Task RnCt12_conflicting_retification_preserves_silver_and_keeps_previous_gold_current()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        var repository = CreateRepository(connectionString);

        await CreatePendingFactualBatchCloneAsync(connectionString, "RNCT12-FIRST");
        var firstBatch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(firstBatch, Is.Not.Null);
        Assert.That(firstBatch!.Natureza, Is.EqualTo(IntegrationNature.BENEFICIO));

        const string recordCode = "RNCT12-RET-001";
        var firstPerson = new ParsedPerson(firstBatch!.DataReferencia,
            "RNCT12-PERSON-A", "RNCT12-PERSON-A", new string('1', 64), "RNCT12-TX-A",
            "52998224725", null, "Joao de Souza", new DateOnly(1977, 9, 22), "Maria de Souza",
            [], []);
        var firstFact = new ParsedFact(
            "RNCT12-PERSON-A", recordCode, RegistroOperacao.INCLUSAO, new string('2', 64),
            new DateOnly(2026, 1, 1), null, null, null, null, null,
            "VIGENTE", null, null, 100m, null, null);
        var firstManifest = new IngestionPackageManifest(
            2, firstBatch.PessoaSchemaVersao, firstBatch.CodigoSistemaOrigem,
            firstBatch.Natureza, firstBatch.CodigoTipo, firstBatch.TipoVersao, firstBatch.DataReferencia);
        await repository.PersistValidatedAsync(
            firstBatch, new ParsedPackage(firstManifest, [firstPerson], [firstFact]), CancellationToken.None);

        await CreatePendingFactualBatchCloneAsync(connectionString, "RNCT12-SECOND");
        var secondBatch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(secondBatch, Is.Not.Null);

        var secondPerson = new ParsedPerson(secondBatch!.DataReferencia,
            "RNCT12-PERSON-B", "RNCT12-PERSON-B", new string('3', 64), "RNCT12-TX-B",
            "16899535009", null, "Pessoa Diferente", new DateOnly(1989, 4, 13), "Mae Diferente",
            [], []);
        var secondFact = new ParsedFact(
            "RNCT12-PERSON-B", recordCode, RegistroOperacao.RETIFICACAO, new string('4', 64),
            new DateOnly(2026, 1, 1), null, null, null, null, null,
            "VIGENTE", null, null, 120m, null, null);
        var secondManifest = new IngestionPackageManifest(
            2, secondBatch!.PessoaSchemaVersao, secondBatch.CodigoSistemaOrigem,
            secondBatch.Natureza, secondBatch.CodigoTipo, secondBatch.TipoVersao, secondBatch.DataReferencia);
        await repository.PersistValidatedAsync(
            secondBatch, new ParsedPackage(secondManifest, [secondPerson], [secondFact]), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        await using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT
              (SELECT COUNT(*) FROM silver.registro_observacao WHERE codigo_registro_origem=@codigo),
              (SELECT COUNT(*) FROM gold.beneficio_concedido WHERE codigo_registro_origem=@codigo),
              (SELECT COUNT(*) FROM gold.beneficio_concedido WHERE codigo_registro_origem=@codigo AND status_analitico='VIGENTE' AND vigencia_versao_fim IS NULL),
              (SELECT COUNT(*) FROM serving.registro_integrado WHERE codigo_registro_origem=@codigo AND status_analitico='VIGENTE' AND vigencia_versao_fim IS NULL),
              (SELECT COUNT(*) FROM qualidade.divergencia_gestor d
                 JOIN silver.registro_observacao ro ON ro.registro_observacao_id=d.registro_observacao_id
                WHERE ro.codigo_registro_origem=@codigo AND ro.versao_interna=2
                  AND d.tipo='CONFLITO_RETIFICACAO' AND d.status='ABERTA'
                  AND d.motivo LIKE 'RN_CT_12:%PESSOA%'),
              (SELECT COUNT(*) FROM gold.beneficio_concedido b
                 JOIN silver.registro_observacao ro ON ro.registro_observacao_id=b.registro_observacao_id
                WHERE ro.codigo_registro_origem=@codigo AND ro.versao_interna=2);
            """;
        query.Parameters.AddWithValue("@codigo", recordCode);
        await using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetInt32(0), Is.EqualTo(2), "As duas declarações devem permanecer em Silver.");
            Assert.That(reader.GetInt32(1), Is.EqualTo(1), "A retificação conflitante não cria segunda versão Gold.");
            Assert.That(reader.GetInt32(2), Is.EqualTo(1), "A versão anterior continua VIGENTE.");
            Assert.That(reader.GetInt32(3), Is.EqualTo(1), "Serving mantém somente o fato corrente anterior.");
            Assert.That(reader.GetInt32(4), Is.EqualTo(1), "O Gestor recebe divergência governada ligada à nova observação.");
            Assert.That(reader.GetInt32(5), Is.Zero, "A observação conflitante não pode ser publicada como corrente.");
        }));
    }

    [Test]
    public async Task RnCt12_distinct_codes_with_same_exact_fact_raise_non_destructive_duplicate_alert()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        var repository = CreateRepository(connectionString);

        await CreatePendingFactualBatchCloneAsync(connectionString, "RNCT12-DUP-A");
        var firstBatch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(firstBatch, Is.Not.Null);

        var personA = new ParsedPerson(firstBatch!.DataReferencia,
            "RNCT12-DUP-P-A", "RNCT12-DUP-P", new string('5', 64), "RNCT12-DUP-TX-A",
            "16899535009", null, "Pessoa Duplicada", new DateOnly(1991, 4, 13), "Mae Duplicada",
            [], []);
        var factA = new ParsedFact(
            "RNCT12-DUP-P-A", "RNCT12-DUP-001", RegistroOperacao.INCLUSAO, new string('6', 64),
            new DateOnly(2026, 3, 1), null, null, null, null, null,
            "VIGENTE", null, null, 250m, 1m, "UN");
        var manifestA = new IngestionPackageManifest(
            2, firstBatch!.PessoaSchemaVersao, firstBatch.CodigoSistemaOrigem,
            firstBatch.Natureza, firstBatch.CodigoTipo, firstBatch.TipoVersao, firstBatch.DataReferencia);
        await repository.PersistValidatedAsync(firstBatch, new ParsedPackage(manifestA, [personA], [factA]), CancellationToken.None);

        await CreatePendingFactualBatchCloneAsync(connectionString, "RNCT12-DUP-B");
        var secondBatch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(secondBatch, Is.Not.Null);

        var personB = personA with { IdPessoaEntrega = "RNCT12-DUP-P-B", SourceTransactionId = "RNCT12-DUP-TX-B" };
        var factB = factA with
        {
            IdPessoaEntrega = "RNCT12-DUP-P-B",
            CodigoRegistroOrigem = "RNCT12-DUP-002",
            ConteudoHash = new string('7', 64)
        };
        var manifestB = new IngestionPackageManifest(
            2, secondBatch!.PessoaSchemaVersao, secondBatch.CodigoSistemaOrigem,
            secondBatch.Natureza, secondBatch.CodigoTipo, secondBatch.TipoVersao, secondBatch.DataReferencia);
        await repository.PersistValidatedAsync(secondBatch, new ParsedPackage(manifestB, [personB], [factB]), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        await using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT
              (SELECT COUNT(*) FROM gold.beneficio_concedido WHERE codigo_registro_origem IN('RNCT12-DUP-001','RNCT12-DUP-002') AND status_analitico='VIGENTE'),
              (SELECT COUNT(*) FROM qualidade.divergencia_gestor d
                 JOIN silver.registro_observacao ro ON ro.registro_observacao_id=d.registro_observacao_id
                WHERE ro.codigo_registro_origem='RNCT12-DUP-002'
                  AND d.tipo='POSSIVEL_DUPLICACAO_FATO'
                  AND d.motivo='RN_CT_12_DUPLICIDADE_EXATA'
                  AND d.status='ABERTA');
            """;
        await using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetInt32(0), Is.EqualTo(2), "Alerta de duplicação nunca remove ou bloqueia automaticamente fatos distintos.");
            Assert.That(reader.GetInt32(1), Is.EqualTo(1), "O segundo código deve abrir alerta exato para o Gestor.");
        }));
    }

    [Test]
    public async Task Declared_nis_without_cpf_is_secondary_and_does_not_resolve_identity()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        var repository = CreateRepository(connectionString);
        const string nis = "12000000004";

        await CreatePendingFactualBatchCloneAsync(connectionString, "NIS-DECLARED-ONLY");
        var batch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(batch, Is.Not.Null);

        var identifier = new ParsedPersonIdentifier(
            "NIS", "NIS", nis, nis,
            null, null, "DECLARADO", null, null, false);
        var person = new ParsedPerson(batch!.DataReferencia,
            "NIS-DECLARED-P", "NIS-DECLARED-P", new string('5', 64), "TX-NIS-DECLARED",
            null, "SEM_CPF", "Pessoa NIS Declarada", new DateOnly(1992, 3, 4), "Mae NIS Declarada",
            [], [], [identifier]);
        var manifest = new IngestionPackageManifest(
            2, batch!.PessoaSchemaVersao, batch.CodigoSistemaOrigem,
            batch.Natureza, batch.CodigoTipo, batch.TipoVersao, batch.DataReferencia);

        await repository.PersistValidatedAsync(
            batch, new ParsedPackage(manifest, [person], []), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        await using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT
              vf.status,vf.metodo_resolucao,vf.pessoa_uuid,
              i.status_validacao,i.status_evidencia,
              (SELECT COUNT(*) FROM identidade.identity_map
                WHERE tipo='NIS' AND identificador=@nis AND vigencia_fim IS NULL),
              q.nis_classificacao,q.nis_problema
            FROM silver.pessoa_observacao po
            JOIN identidade.v_vinculo_corrente vf ON vf.pessoa_observacao_id=po.pessoa_observacao_id
            JOIN silver.pessoa_identificador_observacao i
              ON i.pessoa_observacao_id=po.pessoa_observacao_id
             AND i.tipo_identificador_codigo='NIS'
            JOIN serving.v_bi_qualidade_identidade_origem q
              ON q.pessoa_observacao_id=po.pessoa_observacao_id
            WHERE po.id_pessoa_entrega='NIS-DECLARED-P';
            """;
        query.Parameters.AddWithValue("@nis", nis);
        await using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetString(0), Is.EqualTo("NAO_RESOLVIDO"));
            Assert.That(reader.GetString(1), Is.EqualTo("PENDENTE_PROBABILISTICO"));
            Assert.That(reader.IsDBNull(2), Is.True);
            Assert.That(reader.GetString(3), Is.EqualTo("VALIDO"),
                "Validade estrutural do NIS é metadado de qualidade, não decisão de identidade.");
            Assert.That(reader.GetString(4), Is.EqualTo("DECLARADO"));
            Assert.That(reader.GetInt32(5), Is.Zero, "NIS secundário não cria identity_map.");
            Assert.That(reader.GetString(6), Is.EqualTo("NIS_VALIDO_DECLARADO"));
            Assert.That(reader.GetInt32(7), Is.Zero);
        }));
    }

    [Test]
    public async Task Proven_nis_without_cpf_remains_secondary_and_pending()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        var repository = CreateRepository(connectionString);
        const string nis = "27182818286";

        await CreatePendingFactualBatchCloneAsync(connectionString, "NIS-PROVEN-ONLY");
        var batch = await repository.ReserveNextAsync(CancellationToken.None);
        Assert.That(batch, Is.Not.Null);

        var identifier = new ParsedPersonIdentifier(
            "NIS", "PIS", nis, nis,
            null, null, "COMPROVADO", "CNIS",
            new DateTimeOffset(2026, 9, 21, 8, 0, 0, TimeSpan.FromHours(-3)), false);
        var person = new ParsedPerson(batch!.DataReferencia,
            "NIS-PROVEN-P", "NIS-PROVEN-P", new string('8', 64), "TX-NIS-PROVEN",
            null, "SEM_CPF", "Pessoa NIS Comprovada", new DateOnly(1990, 2, 3), "Mae NIS Comprovada",
            [], [], [identifier]);
        var manifest = new IngestionPackageManifest(
            2, batch!.PessoaSchemaVersao, batch.CodigoSistemaOrigem,
            batch.Natureza, batch.CodigoTipo, batch.TipoVersao, batch.DataReferencia);

        await repository.PersistValidatedAsync(
            batch, new ParsedPackage(manifest, [person], []), CancellationToken.None);

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        await using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT
              vf.status,vf.metodo_resolucao,vf.pessoa_uuid,
              i.status_validacao,i.status_evidencia,
              (SELECT COUNT(*) FROM identidade.identity_map
                WHERE tipo='NIS' AND identificador=@nis AND vigencia_fim IS NULL),
              q.nis_classificacao,q.nis_problema
            FROM silver.pessoa_observacao po
            JOIN identidade.v_vinculo_corrente vf ON vf.pessoa_observacao_id=po.pessoa_observacao_id
            JOIN silver.pessoa_identificador_observacao i
              ON i.pessoa_observacao_id=po.pessoa_observacao_id
             AND i.tipo_identificador_codigo='NIS'
            JOIN serving.v_bi_qualidade_identidade_origem q
              ON q.pessoa_observacao_id=po.pessoa_observacao_id
            WHERE po.id_pessoa_entrega='NIS-PROVEN-P';
            """;
        query.Parameters.AddWithValue("@nis", nis);
        await using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetString(0), Is.EqualTo("NAO_RESOLVIDO"));
            Assert.That(reader.GetString(1), Is.EqualTo("PENDENTE_PROBABILISTICO"));
            Assert.That(reader.IsDBNull(2), Is.True,
                "Nem NIS comprovado pode constituir Pessoa por si só.");
            Assert.That(reader.GetString(3), Is.EqualTo("VALIDO"));
            Assert.That(reader.GetString(4), Is.EqualTo("COMPROVADO"));
            Assert.That(reader.GetInt32(5), Is.Zero);
            Assert.That(reader.GetString(6), Is.EqualTo("NIS_COMPROVADO"));
            Assert.That(reader.GetInt32(7), Is.Zero);
        }));
    }

    [Test]
    public async Task Same_nis_on_two_cpf_people_is_quality_signal_not_merge_rule()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        var repository = CreateRepository(connectionString);
        const string nis = "12000000004";
        var verifiedAt = new DateTimeOffset(2026, 9, 21, 8, 0, 0, TimeSpan.FromHours(-3));

        async Task PersistAsync(
            string suffix,
            string cpf,
            string nome,
            DateOnly nascimento,
            string mae,
            string ns,
            char hashChar)
        {
            await CreatePendingFactualBatchCloneAsync(connectionString, $"NIS-QC-{suffix}");
            var batch = await repository.ReserveNextAsync(CancellationToken.None);
            Assert.That(batch, Is.Not.Null);

            var identifier = new ParsedPersonIdentifier(
                "NIS", ns, nis, nis,
                null, null, "COMPROVADO", "CNIS", verifiedAt, false);
            var person = new ParsedPerson(batch!.DataReferencia,
                $"NIS-QC-{suffix}", $"NIS-QC-{suffix}", new string(hashChar, 64), $"TX-NIS-QC-{suffix}",
                cpf, null, nome, nascimento, mae, [], [], [identifier]);
            var manifest = new IngestionPackageManifest(
                2, batch!.PessoaSchemaVersao, batch.CodigoSistemaOrigem,
                batch.Natureza, batch.CodigoTipo, batch.TipoVersao, batch.DataReferencia);

            await repository.PersistValidatedAsync(
                batch, new ParsedPackage(manifest, [person], []), CancellationToken.None);
        }

        await PersistAsync(
            "A", "11144477735", "Maria da Silva", new DateOnly(1982, 4, 10), "Ana de Souza", "NIS", '6');
        await PersistAsync(
            "B", "52998224725", "Joao de Souza", new DateOnly(1977, 9, 22), "Maria de Souza", "PIS", '7');

        await using var verify = new SqlConnection(connectionString);
        await verify.OpenAsync();
        await using var query = verify.CreateCommand();
        query.CommandText = """
            SELECT
              (SELECT COUNT(*)
                 FROM silver.pessoa_observacao po
                 JOIN identidade.v_vinculo_corrente vf ON vf.pessoa_observacao_id=po.pessoa_observacao_id
                WHERE po.id_pessoa_entrega IN('NIS-QC-A','NIS-QC-B')
                  AND vf.status='RESOLVIDO'
                  AND vf.metodo_resolucao='CPF_DETERMINISTICO'),
              (SELECT COUNT(DISTINCT vf.pessoa_uuid)
                 FROM silver.pessoa_observacao po
                 JOIN identidade.v_vinculo_corrente vf ON vf.pessoa_observacao_id=po.pessoa_observacao_id
                WHERE po.id_pessoa_entrega IN('NIS-QC-A','NIS-QC-B')),
              (SELECT COUNT(*) FROM identidade.identity_map
                WHERE tipo='NIS' AND identificador=@nis AND vigencia_fim IS NULL),
              (SELECT COUNT(*)
                 FROM serving.v_bi_qualidade_identidade_origem q
                 JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=q.pessoa_observacao_id
                WHERE po.id_pessoa_entrega IN('NIS-QC-A','NIS-QC-B')
                  AND q.nis_multiplas_pessoas=1
                  AND q.nis_classificacao='NIS_ASSOCIADO_MULTIPLAS_PESSOAS'
                  AND q.nis_problema=1);
            """;
        query.Parameters.AddWithValue("@nis", nis);
        await using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.Multiple((Action)(() =>
        {
            Assert.That(reader.GetInt32(0), Is.EqualTo(2), "CPF continua resolvendo as duas observações.");
            Assert.That(reader.GetInt32(1), Is.EqualTo(2), "NIS compartilhado não funde Pessoas com CPFs distintos.");
            Assert.That(reader.GetInt32(2), Is.Zero, "NIS secundário não possui mapa determinístico próprio.");
            Assert.That(reader.GetInt32(3), Is.EqualTo(2), "QC/BI sinaliza o mesmo NIS sob Pessoas distintas sem expor o número.");
        }));
    }

    [Test]
    public async Task Pessoa_receipts_bind_each_package_date_to_its_content_even_without_a_new_observation()
    {
        var connectionString = RequireIntegrationConnection();
        await PrepareDatabaseAsync(connectionString);
        var repository = CreateRepository(connectionString);
        var key = "VIG-" + Guid.NewGuid().ToString("N");
        var january = new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero);
        var person = new ParsedPerson(january,
            key, key, new string('a', 64), null, "11144477735", null,
            "Pessoa Sintetica", new DateOnly(1980, 1, 1), "Mae Sintetica", [], []);
        var updated = person with { NomeMae = "Outra Filiacao", ConteudoHash = new string('b', 64) };
        var deliveries = new[]
        {
            (Person: person, Date: january, Version: 1, Result: "INCLUIDO", Silver: 1),
            (Person: person, Date: january.AddDays(20), Version: 1, Result: "RETRANSMITIDO", Silver: 0),
            (Person: updated, Date: january.AddDays(10), Version: 2, Result: "VERSIONADO", Silver: 1),
            (Person: person with { SourceTransactionId = "OUTRA-ENTREGA" }, Date: january.AddDays(20), Version: 1, Result: "RETRANSMITIDO", Silver: 0),
            (Person: updated, Date: january.AddDays(20), Version: 2, Result: "RETRANSMITIDO", Silver: 0),
            (Person: person, Date: january.AddDays(21), Version: 1, Result: "RETRANSMITIDO", Silver: 0)
        };

        await using var connection = new SqlConnection(connectionString);
        await connection.OpenAsync();
        Guid? established = null;
        long? historicalCut = null;
        foreach (var delivery in deliveries)
        {
            await CreatePendingFactualBatchCloneAsync(connectionString, key, delivery.Date);
            var batch = await repository.ReserveNextAsync(CancellationToken.None)
                ?? throw new InvalidOperationException("Lote de teste indisponível.");
            Assert.That(batch.DataReferencia, Is.EqualTo(delivery.Date));
            var manifest = new IngestionPackageManifest(
                2, batch.PessoaSchemaVersao, batch.CodigoSistemaOrigem, batch.Natureza,
                batch.CodigoTipo, batch.TipoVersao, batch.DataReferencia);
            await repository.PersistValidatedAsync(batch, new ParsedPackage(manifest, [delivery.Person with { DataReferenciaCadastral = delivery.Date }], []), CancellationToken.None);

            using var query = connection.CreateCommand();
            query.CommandText = """
                SELECT ip.resultado,ip.versao_interna,ip.conteudo_hash,ip.data_referencia,
                       (SELECT COUNT(*) FROM silver.pessoa_observacao s WHERE s.lote_id=ip.lote_id)
                FROM ingestao.item_processado ip
                JOIN silver.pessoa_origem o ON o.pessoa_origem_id=ip.pessoa_origem_id
                JOIN silver.pessoa_observacao v ON v.pessoa_origem_id=o.pessoa_origem_id
                    AND v.versao_interna=ip.versao_interna AND v.conteudo_hash=ip.conteudo_hash
                WHERE ip.lote_id=@lote AND ip.classe_item=N'PESSOA'
                    AND ip.codigo_origem=@key AND o.codigo_pessoa_origem=@key;
                """;
            query.Parameters.AddWithValue("@lote", batch.LoteId);
            query.Parameters.AddWithValue("@key", key);
            await using var reader = await query.ExecuteReaderAsync();
            Assert.That(await reader.ReadAsync(), Is.True);
            Assert.That(reader.GetString(0), Is.EqualTo(delivery.Result));
            Assert.That(reader.GetInt32(1), Is.EqualTo(delivery.Version));
            Assert.That(reader.GetString(2), Is.EqualTo(delivery.Person.ConteudoHash));
            Assert.That(reader.GetDateTimeOffset(3), Is.EqualTo(delivery.Date));
            Assert.That(reader.GetInt32(4), Is.EqualTo(delivery.Silver));
            Assert.That(await reader.ReadAsync(), Is.False);
            await reader.DisposeAsync();
            using var state = connection.CreateCommand();
            state.CommandText = """
                SELECT v.estado,p.versao_interna,o.ultima_referencia_recebida,i.canonical_uuid,
                    (SELECT MAX(confirmacao_id) FROM silver.pessoa_confirmacao_cadastral c WHERE c.pessoa_origem_id=o.pessoa_origem_id),
                    original.estado,hp.versao_interna
                FROM silver.pessoa_origem o CROSS APPLY silver.fn_vigencia_pessoa_cadastral(o.pessoa_origem_id,NULL) v
                LEFT JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=v.pessoa_observacao_id
                CROSS APPLY silver.fn_vigencia_pessoa_cadastral(o.pessoa_origem_id,@corte) original
                LEFT JOIN silver.pessoa_observacao hp ON hp.pessoa_observacao_id=original.pessoa_observacao_id
                JOIN identidade.pessoa_origem_progressiva i ON i.pessoa_origem_id=o.pessoa_origem_id
                WHERE o.codigo_pessoa_origem=@key;
                """;
            state.Parameters.AddWithValue("@key", key);
            state.Parameters.Add("@corte", System.Data.SqlDbType.BigInt).Value = (object?)historicalCut ?? DBNull.Value;
            await using var current = await state.ExecuteReaderAsync();
            Assert.That(await current.ReadAsync(), Is.True);
            Assert.That(current.GetString(0), Is.EqualTo("VIGENTE"));
            Assert.That(current.IsDBNull(1) ? null : (int?)current.GetInt32(1),
                Is.EqualTo(delivery.Result == "RETRANSMITIDO" ? delivery.Version : 1));
            established ??= current.GetGuid(3);
            Assert.That(current.GetGuid(3), Is.EqualTo(established));
            historicalCut ??= current.GetInt64(4);
            Assert.That((current.GetString(5),current.GetInt32(6)),Is.EqualTo(("VIGENTE",1)));

        }
    }

    [TestCase("012")]
    [TestCase("021")]
    [TestCase("102")]
    [TestCase("120")]
    [TestCase("201")]
    [TestCase("210")]
    public async Task A7_confirms_historical_content_in_every_admission_order(string order)
    {
        var cs = RequireIntegrationConnection();
        await PrepareDatabaseAsync(cs);
        var repository = CreateRepository(cs);
        var key = "A7-ORD-" + Guid.NewGuid().ToString("N");
        var october = new DateTimeOffset(2026,10,1,10,0,0,TimeSpan.FromHours(-3));
        var confirmations = new[] { (october, 'a'), (october.AddMonths(2), 'a'), (october.AddMonths(1), 'b') };
        var packageDate = october.AddMonths(3);
        foreach (var position in order)
        {
            var (stamp, hash) = confirmations[position - '0'];
            var delivery = await CreatePendingFactualBatchCloneAsync(cs, key + position, packageDate);
            var batch = await repository.ReserveNextAsync(key, TimeSpan.FromMinutes(2), delivery, default)
                ?? throw new InvalidOperationException("A7 fixture sem lote.");
            var person = new ParsedPerson(stamp,key,key,new string(hash,64),null,"11144477735",null,
                "Pessoa Sintetica",new DateOnly(1980,1,1),hash == 'a' ? "Ana" : "Maria",[],[]);
            var manifest = new IngestionPackageManifest(2,batch.PessoaSchemaVersao,batch.CodigoSistemaOrigem,
                batch.Natureza,batch.CodigoTipo,batch.TipoVersao,packageDate);
            await repository.PersistValidatedAsync(batch,new ParsedPackage(manifest,[person],[]),default);
        }
        await using var db = new SqlConnection(cs);
        await db.OpenAsync();
        using var query = db.CreateCommand();
        query.CommandText = """
            SELECT v.estado,v.data_referencia,p.conteudo_hash,p.source_as_of,
                (SELECT COUNT(*) FROM silver.pessoa_observacao x WHERE x.pessoa_origem_id=o.pessoa_origem_id),
                (SELECT COUNT(*) FROM silver.pessoa_confirmacao_cadastral c WHERE c.pessoa_origem_id=o.pessoa_origem_id)
            FROM silver.pessoa_origem o CROSS APPLY silver.fn_vigencia_pessoa_cadastral(o.pessoa_origem_id,NULL) v
            JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=v.pessoa_observacao_id
            WHERE o.codigo_pessoa_origem=@key;
            """;
        query.Parameters.AddWithValue("@key",key);
        await using var reader = await query.ExecuteReaderAsync();
        Assert.That(await reader.ReadAsync(), Is.True);
        Assert.That(reader.GetString(0), Is.EqualTo("VIGENTE"));
        Assert.That(reader.GetDateTimeOffset(1), Is.EqualTo(october.AddMonths(2)));
        Assert.That(reader.GetString(2), Is.EqualTo(new string('a',64)));
        Assert.That(reader.GetDateTimeOffset(3), Is.EqualTo(order.IndexOf('0') < order.IndexOf('1') ? october : october.AddMonths(2)));
        Assert.That((reader.GetInt32(4),reader.GetInt32(5)), Is.EqualTo((2,3)));
    }

    [TestCase("QUARENTENA")]
    [TestCase("REJEITADA")]
    public async Task A7_late_recovery_or_corrected_resubmission_preserves_newer_reference(string terminal)
    {
        var cs = RequireIntegrationConnection();
        await PrepareDatabaseAsync(cs);
        var repository = CreateRepository(cs);
        var key = "A7-" + Guid.NewGuid().ToString("N");
        var older = new DateTimeOffset(2026,9,1,9,0,0,TimeSpan.FromHours(-3));
        var newer = older.AddDays(1);
        var earlyId = await CreatePendingFactualBatchCloneAsync(cs, key, older, isolatedSystem:true);
        var lateId = await CreatePendingFactualBatchCloneAsync(cs, key, newer, templateDelivery:earlyId);
        async Task<ReservedBatch> Reserve(Guid id) =>
            await repository.ReserveNextAsync(key,TimeSpan.FromMinutes(2),id,default)
            ?? throw new InvalidOperationException("A7_LOTE_INDISPONIVEL");
        var early = await Reserve(earlyId);
        if (terminal == "REJEITADA")
            await repository.MarkRejectedAsync(early,"PACOTE_OU_CONTRATO_INVALIDO",default);
        else
            await repository.ScheduleRetryOrPoisonAsync(early,"FALHA_PROCESSAMENTO",1,TimeSpan.Zero,TimeSpan.Zero,default);
        var current = await Reserve(lateId);
        async Task Persist(ReservedBatch batch, string mother, char hash)
        {
            var p = new ParsedPerson(batch.DataReferencia, key,key,new string(hash,64),null,"11144477735",null,
                "Maria da Silva",new DateOnly(1982,4,10),mother,[],[]);
            var manifest = new IngestionPackageManifest(2,batch.PessoaSchemaVersao,batch.CodigoSistemaOrigem,
                batch.Natureza,batch.CodigoTipo,batch.TipoVersao,batch.DataReferencia);
            await repository.PersistValidatedAsync(batch,new ParsedPackage(manifest,[p],[]),default);
        }
        await Persist(current,"Ana de Souza",'a');
        await using var db = new SqlConnection(cs);
        await db.OpenAsync();
        using var state = db.CreateCommand();
        state.CommandText = """
            SELECT i.canonical_uuid FROM silver.pessoa_origem o
            CROSS APPLY silver.fn_vigencia_pessoa_cadastral(o.pessoa_origem_id,NULL) c
            JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=c.pessoa_observacao_id
            JOIN identidade.pessoa_origem_progressiva i ON i.pessoa_origem_id=o.pessoa_origem_id
            WHERE o.codigo_pessoa_origem=@key AND c.estado='VIGENTE' AND c.data_referencia=@newer
              AND p.conteudo_hash=REPLICATE('a',64) AND i.estado='REFERENCIA';
            """;
        state.Parameters.AddWithValue("@key",key);
        state.Parameters.AddWithValue("@newer",newer);
        var reference = await state.ExecuteScalarAsync();
        Assert.That(reference,Is.TypeOf<Guid>());
        if (terminal=="QUARENTENA")
        {
            using var authorize = db.CreateCommand();
            authorize.CommandText = """
                IF NOT EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0 AND name='Jornada.EnvironmentProfile')
                    EXEC sys.sp_addextendedproperty N'Jornada.EnvironmentProfile',N'Development';
                DECLARE @sha char(64)=(SELECT payload_sha256 FROM ingestao.entrega WHERE entrega_id=@id);
                EXEC ingestao.sp_autorizar_recuperacao_poison_dev @id,@lot,1,@sha,N'fixture A7 corrigida';
                """;
            authorize.Parameters.AddWithValue("@id",earlyId);
            authorize.Parameters.AddWithValue("@lot",early.LoteId);
            await authorize.ExecuteNonQueryAsync();
        }
        else
            earlyId=await CreatePendingFactualBatchCloneAsync(cs,key+"-corrigido",older,templateDelivery:earlyId);
        await Persist(await Reserve(earlyId),"Filiacao anterior",'b');
        Assert.That(await state.ExecuteScalarAsync(),Is.EqualTo(reference));
    }

    [Test]
    public async Task Fact_date_orders_current_benefit_and_preserves_late_movements()
    {
        var cs = RequireIntegrationConnection();
        await PrepareDatabaseAsync(cs);
        var repository = CreateRepository(cs);
        var code = "D6-" + Guid.NewGuid().ToString("N");
        var start = new DateOnly(2026, 1, 1);
        var stamp = new DateTimeOffset(2026, 3, 1, 10, 0, 0, TimeSpan.Zero);
        Guid? template = null;
        await using var db = new SqlConnection(cs);
        await db.OpenAsync();
        var arrivals = new (int Day, RegistroOperacao Operation, int? ExpectedCurrent)[]
        {
            (10, RegistroOperacao.INCLUSAO, 1), (20, RegistroOperacao.ALTERACAO, 2),
            (15, RegistroOperacao.ALTERACAO, 2), (20, RegistroOperacao.RETIFICACAO, 4),
            (12, RegistroOperacao.EXCLUSAO, 4), (25, RegistroOperacao.EXCLUSAO, null),
            (18, RegistroOperacao.ALTERACAO, null), (26, RegistroOperacao.INCLUSAO, 8)
        };
        for (var i = 0; i < arrivals.Length; i++)
        {
            var (day, operation, expectedCurrent) = arrivals[i];
            var at = stamp.AddDays(i);
            var id = await CreatePendingFactualBatchCloneAsync(cs,code,at,isolatedSystem:template is null,templateDelivery:template);
            template ??= id;
            var batch = await repository.ReserveNextAsync(code,TimeSpan.FromMinutes(2),id,default)
                ?? throw new InvalidOperationException("D6_LOTE_INDISPONIVEL");
            var person = new ParsedPerson(at,code,code,new string("abcdef12"[i],64),null,null,"SEM_CPF",
                "Pessoa Sintetica",new DateOnly(1982,4,10),"Filiacao " + i,[],[]);
            var fact = new ParsedFact(code,code,operation,new string((char)('0'+i),64),start,null,start.AddDays(day-1),
                null,null,null,"VIGENTE",null,null,10+i,null,null);
            var manifest = new IngestionPackageManifest(2,batch.PessoaSchemaVersao,batch.CodigoSistemaOrigem,
                batch.Natureza,batch.CodigoTipo,batch.TipoVersao,at);
            await repository.PersistValidatedAsync(batch,new ParsedPackage(manifest,[person],[fact]),default);
            using var query = db.CreateCommand();
            query.CommandText = """
                SELECT
                    (SELECT MAX(versao_interna) FROM gold.beneficio_concedido WHERE codigo_registro_origem=@code AND status_analitico='VIGENTE'),
                    (SELECT MAX(versao_interna) FROM serving.registro_integrado WHERE codigo_registro_origem=@code AND status_analitico='VIGENTE'),
                    (SELECT COUNT(*) FROM silver.registro_observacao ro JOIN silver.pessoa_observacao p
                        ON p.pessoa_observacao_id=ro.pessoa_observacao_id AND p.lote_id=ro.lote_id
                     WHERE ro.codigo_registro_origem=@code AND ro.data_evento_concessao=@date AND ro.lote_id=@lot),
                    (SELECT g.status_analitico FROM gold.beneficio_concedido g JOIN serving.registro_integrado s
                        ON s.registro_observacao_id=g.registro_observacao_id AND s.status_analitico=g.status_analitico
                     WHERE g.codigo_registro_origem=@code AND g.versao_interna=@version);
                """;
            query.Parameters.AddWithValue("@code",code);
            query.Parameters.AddWithValue("@version",i+1);
            query.Parameters.AddWithValue("@lot",batch.LoteId);
            query.Parameters.AddWithValue("@date",start.AddDays(day-1).ToDateTime(TimeOnly.MinValue));
            await using var rows = await query.ExecuteReaderAsync();
            Assert.That(await rows.ReadAsync(),Is.True);
            Assert.That(rows.IsDBNull(0) ? (int?)null : rows.GetInt32(0),Is.EqualTo(expectedCurrent),$"Gold, arrival {i+1}");
            Assert.That(rows.IsDBNull(1) ? (int?)null : rows.GetInt32(1),Is.EqualTo(expectedCurrent),$"Serving, arrival {i+1}");
            Assert.That(rows.GetInt32(2),Is.EqualTo(1),"Factual date and original observation");
            if (operation != RegistroOperacao.EXCLUSAO)
                Assert.That(rows.GetString(3),Is.EqualTo(expectedCurrent==i+1 ? "VIGENTE" : "HISTORICO"));
        }
    }

    [Test]
    public async Task Late_CPF_assigns_prior_movements_without_scoring_historical_observations()
    {
        var cs = RequireIntegrationConnection();
        await PrepareDatabaseAsync(cs);
        var repo = CreateRepository(cs);
        var key = "A7-CPF-" + Guid.NewGuid().ToString("N");
        var start = new DateTimeOffset(2026,1,1,10,0,0,TimeSpan.Zero);
        Guid? template = null;
        await using var db = new SqlConnection(cs);
        await db.OpenAsync();
        for (int wave = 1; wave <= 3; wave++)
        {
            var stamp = start.AddDays(wave);
            var id = await CreatePendingFactualBatchCloneAsync(cs,key,stamp,isolatedSystem:template is null,templateDelivery:template);
            template ??= id;
            var batch = await repo.ReserveNextAsync(key,TimeSpan.FromMinutes(2),id,default)
                ?? throw new InvalidOperationException("A7_LOTE_INDISPONIVEL");
            // The middle wave establishes the reference by CPF. The two movements belong to different observations.
            var cpf = wave == 2 ? "11144477735" : null;
            var name = wave == 1 ? "Maria da Silva Pereira" : "Maria da Silva";
            var person = new ParsedPerson(stamp,key,key,new string((char)('a'+wave),64),null,cpf,
                cpf is null ? "SEM_CPF" : null,name,new DateOnly(1982,4,10),"Ana de Souza",[],[]);
            var fact = new ParsedFact(key, key+wave, RegistroOperacao.INCLUSAO,new string((char)('0'+wave),64),
                DateOnly.FromDateTime(stamp.UtcDateTime),null,null,null,null,null,"VIGENTE",null,null,15m,null,null);
            var manifest = new IngestionPackageManifest(2,batch.PessoaSchemaVersao,batch.CodigoSistemaOrigem,
                batch.Natureza,batch.CodigoTipo,batch.TipoVersao,stamp);
            await repo.PersistValidatedAsync(batch,new ParsedPackage(manifest,[person],wave == 2 ? [] : [fact]),default);

            using var check = db.CreateCommand();
            check.CommandText = """
                SELECT po.versao_interna,po.cpf,po.source_as_of,vc.status,vc.metodo_resolucao,vc.score,
                    b.pessoa_uuid,ri.pessoa_uuid,po.pessoa_observacao_id,ro.pessoa_observacao_id,p.canonical_uuid,
                    (SELECT COUNT(*) FROM identidade.linkage_resultado lr WHERE lr.pessoa_observacao_id=po.pessoa_observacao_id),
                    (SELECT COUNT(*) FROM identidade.blocking_chave bc
                     WHERE bc.pessoa_uuid=p.canonical_uuid AND bc.atributo='name_full'
                       AND bc.valor_normalizado='MARIA DA SILVA PEREIRA')
                FROM silver.pessoa_observacao po JOIN silver.pessoa_origem o ON o.pessoa_origem_id=po.pessoa_origem_id
                JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=o.pessoa_origem_id
                JOIN identidade.v_vinculo_corrente vc ON vc.pessoa_observacao_id=po.pessoa_observacao_id
                JOIN silver.registro_observacao ro ON ro.pessoa_observacao_id=po.pessoa_observacao_id
                JOIN gold.beneficio_concedido b ON b.registro_observacao_id=ro.registro_observacao_id
                JOIN serving.registro_integrado ri ON ri.registro_observacao_id=ro.registro_observacao_id
                WHERE o.codigo_pessoa_origem=@key ORDER BY po.versao_interna;
                """;
            check.Parameters.AddWithValue("@key",key);
            await using var rows = await check.ExecuteReaderAsync();
            foreach (var version in wave == 3 ? new[] {1,3} : new[] {1})
            {
                Assert.That(await rows.ReadAsync(),Is.True);
                Assert.That(rows.GetInt32(0),Is.EqualTo(version));
                Assert.That(rows.IsDBNull(1),Is.True);
                Assert.That(rows.GetDateTimeOffset(2),Is.EqualTo(start.AddDays(version)));
                Assert.That(rows.GetString(3),Is.EqualTo(wave == 1 ? "NAO_RESOLVIDO" : "RESOLVIDO"));
                Assert.That(rows.GetString(4),Is.EqualTo(wave == 1 ? "PENDENTE_PROBABILISTICO" : "PROPAGACAO_NA_ORIGEM"));
                Assert.That(rows.IsDBNull(5),Is.True);
                Assert.That(rows.GetValue(6),Is.EqualTo(rows.GetValue(10)));
                Assert.That(rows.GetValue(7),Is.EqualTo(rows.GetValue(10)));
                Assert.That(rows.GetInt64(8),Is.EqualTo(rows.GetInt64(9)));
                Assert.That(rows.GetInt32(11),Is.Zero);
                Assert.That(rows.GetInt32(12),Is.EqualTo(wave == 1 ? 0 : 1),
                    "The published reference must retain the first observation's distinct historical alias.");
            }
            Assert.That(await rows.ReadAsync(),Is.False);
        }
    }

    [Test]
    public async Task Current_source_cpf_moves_prior_versions_and_facts_and_rejects_an_older_correction()
    {
        var cs = RequireIntegrationConnection();
        await PrepareDatabaseAsync(cs);
        var repo = CreateRepository(cs);
        var key = "CPF-D-" + Guid.NewGuid().ToString("N");
        var start = new DateTimeOffset(2026, 1, 1, 10, 0, 0, TimeSpan.Zero);
        const string firstCpf = "11144477735";
        const string secondCpf = "52998224725";
        Guid? template = null;
        await using var db = new SqlConnection(cs);
        await db.OpenAsync();

        // Reconfirm A with a newer stamp, retransmit it in another delivery, then admit B at the same stamp.
        // The durable admission breaks that last tie; the number of Silver versions is unchanged.
        var waves = new[] {
            (Day: 1, Content: 'a', Cpf: firstCpf, Expected: firstCpf),
            (Day: 3, Content: 'b', Cpf: secondCpf, Expected: secondCpf),
            (Day: 2, Content: 'c', Cpf: firstCpf, Expected: secondCpf),
            (Day: 4, Content: 'a', Cpf: firstCpf, Expected: firstCpf),
            (Day: 4, Content: 'a', Cpf: firstCpf, Expected: firstCpf),
            (Day: 4, Content: 'b', Cpf: secondCpf, Expected: secondCpf)
        };
        for (var i = 0; i < waves.Length; i++)
        {
            var (day, content, cpf, expected) = waves[i];
            var admitted = start.AddDays(10 + i);
            var id = await CreatePendingFactualBatchCloneAsync(cs, key, admitted,
                isolatedSystem: template is null, templateDelivery: template);
            template ??= id;
            var batch = await repo.ReserveNextAsync(key, TimeSpan.FromMinutes(2), id, default)
                ?? throw new InvalidOperationException("CPF_ORIGEM_LOTE_INDISPONIVEL");
            var person = new ParsedPerson(start.AddDays(day), key, key, new string(content, 64), null, cpf,
                null, "Pessoa " + content, new DateOnly(1980, 1, 1), "Mae Sintetica " + content, [], []);
            var fact = new ParsedFact(key, key + i, RegistroOperacao.INCLUSAO, new string((char)('0' + i), 64),
                DateOnly.FromDateTime(admitted.UtcDateTime), null, null, null, null, null, "VIGENTE", null, null, 15m, null, null);
            var manifest = new IngestionPackageManifest(2, batch.PessoaSchemaVersao, batch.CodigoSistemaOrigem,
                batch.Natureza, batch.CodigoTipo, batch.TipoVersao, admitted);
            await repo.PersistValidatedAsync(batch, new ParsedPackage(manifest, [person], [fact]), default);

            using var query = db.CreateCommand();
            query.CommandText = """
                DECLARE @destino uniqueidentifier = (SELECT pessoa_uuid FROM identidade.cpf_ancora WHERE cpf=@cpf);
                DECLARE @origem bigint = (SELECT pessoa_origem_id FROM silver.pessoa_observacao WHERE lote_id=@lot
                    UNION SELECT pessoa_origem_id FROM silver.pessoa_confirmacao_cadastral WHERE lote_id=@lot);
                SELECT (SELECT COUNT(*) FROM silver.pessoa_observacao WHERE pessoa_origem_id=@origem),
                       (SELECT COUNT(*) FROM silver.pessoa_observacao po JOIN identidade.v_vinculo_corrente v
                          ON v.pessoa_observacao_id=po.pessoa_observacao_id WHERE po.pessoa_origem_id=@origem AND v.pessoa_uuid=@destino),
                       (SELECT COUNT(*) FROM silver.registro_observacao ro JOIN silver.pessoa_observacao po
                          ON po.pessoa_observacao_id=ro.pessoa_observacao_id
                          JOIN gold.beneficio_concedido b ON b.registro_observacao_id=ro.registro_observacao_id
                          JOIN serving.registro_integrado s ON s.registro_observacao_id=ro.registro_observacao_id
                         WHERE po.pessoa_origem_id=@origem AND b.pessoa_uuid=@destino AND s.pessoa_uuid=@destino),
                       (SELECT COUNT(DISTINCT pessoa_uuid) FROM identidade.cpf_ancora WHERE cpf IN (@a,@b)),
                       (SELECT COUNT(*) FROM identidade.reancoragem_cpf_origem c
                          JOIN identidade.pessoa_origem_progressiva_evento e ON e.evento_id=c.evento_id
                         WHERE e.pessoa_origem_id=@origem AND c.uuid_anterior<>c.uuid_destino),
                       (SELECT COUNT(*) FROM identidade.fn_observacoes_resolvidas_por_uuid(@destino) v
                          JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=v.pessoa_observacao_id
                         WHERE po.pessoa_origem_id=@origem),
                       (SELECT COUNT(*) FROM identidade.fn_observacoes_resolvidas_por_uuid(
                           (SELECT pessoa_uuid FROM identidade.cpf_ancora WHERE cpf=IIF(@cpf=@a,@b,@a))) v
                           JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=v.pessoa_observacao_id
                          WHERE po.pessoa_origem_id=@origem);
                """;
            query.Parameters.AddWithValue("@cpf", expected);
            query.Parameters.AddWithValue("@lot", batch.LoteId);
            query.Parameters.AddWithValue("@a", firstCpf);
            query.Parameters.AddWithValue("@b", secondCpf);
            await using var reader = await query.ExecuteReaderAsync();
            Assert.That(await reader.ReadAsync(), Is.True);
            var versions = Math.Min(i + 1, 3);
            Assert.That(reader.GetInt32(0), Is.EqualTo(versions));
            Assert.That(reader.GetInt32(1), Is.EqualTo(versions), $"Source membership after delivery {i + 1}");
            Assert.That(reader.GetInt32(2), Is.EqualTo(i + 1), "Each movement follows the current source");
            Assert.That(reader.GetInt32(4), Is.EqualTo(new[] {0, 1, 1, 2, 2, 3}[i]), "Audit records each move once");
            Assert.That(reader.GetInt32(5), Is.EqualTo(versions), "All versions contribute to the new Gold");
            Assert.That(reader.GetInt32(6), Is.Zero, "Withdrawn evidence must leave the old Gold");
            if (i >= 1) Assert.That(reader.GetInt32(3), Is.EqualTo(2), "CPF anchors retain distinct UUIDs");
        }
        // Fail after the attempted move and before the lot can commit.
        var after = start.AddDays(20);
        var brokenId = await CreatePendingFactualBatchCloneAsync(cs, key, after, templateDelivery: template);
        var broken = await repo.ReserveNextAsync(key, TimeSpan.FromMinutes(2), brokenId, default)
            ?? throw new InvalidOperationException("CPF_ORIGEM_LOTE_INDISPONIVEL");
        var correction = new ParsedPerson(after, key, key, new string('d', 64), null, firstCpf, null,
            "Correcao", new DateOnly(1981, 1, 1), "Mae", [], []);
        var invalidFact = new ParsedFact(key + "-AUSENTE", key + "-F", RegistroOperacao.INCLUSAO, new string('9', 64),
            DateOnly.FromDateTime(after.UtcDateTime), null, null, null, null, null, "VIGENTE", null, null, 15m, null, null);
        var brokenManifest = new IngestionPackageManifest(2, broken.PessoaSchemaVersao, broken.CodigoSistemaOrigem,
            broken.Natureza, broken.CodigoTipo, broken.TipoVersao, after);
        var failure = Assert.ThrowsAsync<InvalidDataException>((Func<Task>)(() =>
            repo.PersistValidatedAsync(broken, new ParsedPackage(brokenManifest, [correction], [invalidFact]), default)));
        Assert.That(failure!.Message, Does.Contain("Pessoa da entrega não encontrada"));
        using (var rollback = db.CreateCommand())
        {
            rollback.CommandText = """
                SELECT (SELECT COUNT(*) FROM identidade.reancoragem_cpf_origem WHERE lote_id=@lote),
                       (SELECT COUNT(*) FROM silver.pessoa_confirmacao_cadastral WHERE lote_id=@lote),
                       (SELECT COUNT(*) FROM serving.registro_integrado f JOIN silver.registro_observacao r
                           ON r.registro_observacao_id=f.registro_observacao_id JOIN silver.pessoa_observacao p
                           ON p.pessoa_observacao_id=r.pessoa_observacao_id JOIN identidade.cpf_ancora a
                           ON a.pessoa_uuid=f.pessoa_uuid WHERE p.id_pessoa_entrega=@code AND a.cpf=@cpf);
                """;
            rollback.Parameters.AddWithValue("@lote", broken.LoteId);
            rollback.Parameters.AddWithValue("@code", key);
            rollback.Parameters.AddWithValue("@cpf", secondCpf);
            await using var rolled = await rollback.ExecuteReaderAsync();
            Assert.That(await rolled.ReadAsync(), Is.True);
            Assert.That(rolled.GetInt32(0), Is.Zero);
            Assert.That(rolled.GetInt32(1), Is.Zero);
            Assert.That(rolled.GetInt32(2), Is.EqualTo(waves.Length));
        }
        var migrations = Path.Combine(AppContext.BaseDirectory, "database", "migrations");
        foreach (var file in new[] { "20261206_Vinculo_Vigente_Por_Observacao.sql",
            "20261206_Vinculo_Vigente_Recalculo_Dirigido.sql", "20261206_Cpf_Vigente_Na_Origem.sql" })
            await SqlBatchRunner.ExecuteFileAsync(db, Path.Combine(migrations, file));
        using var verifyUpgrade = db.CreateCommand();
        verifyUpgrade.CommandText = "EXEC identidade.sp_conferir_vinculo_vigente;";
        await verifyUpgrade.ExecuteNonQueryAsync();
    }

    [Test]
    public async Task Cpf_already_anchored_in_another_manager_moves_only_the_corrected_origin()
    {
        var connection = new SqlConnectionStringBuilder(RequireIntegrationConnection()) { InitialCatalog = "master", Pooling = false };
        await using var master = new SqlConnection(connection.ConnectionString);
        await master.OpenAsync();
        var database = "JornadaIntegration_Test_" + Guid.NewGuid().ToString("N");
        using var admin = master.CreateCommand();
        admin.CommandText = $"CREATE DATABASE [{database}]";
        await admin.ExecuteNonQueryAsync();
        try
        {
            connection.InitialCatalog = database;
            await VerifyConcurrentCpfPublicationAsync(connection.ConnectionString);
        }
        finally
        {
            admin.CommandText = $"DROP DATABASE [{database}]";
            await admin.ExecuteNonQueryAsync();
        }
    }

    private static async Task VerifyConcurrentCpfPublicationAsync(string cs)
    {
        await PrepareDatabaseAsync(cs);
        var repo = CreateRepository(cs);
        var key = "CPF-BASE-" + Guid.NewGuid().ToString("N");
        var start = new DateTimeOffset(2026, 2, 1, 0, 0, 0, TimeSpan.Zero);
        const string existingCpf = "11144477735";
        const string replacedCpf = "52998224725";
        const string outsideCpf = "12345678909";
        var managers = new HashSet<long>();

        async Task<Guid> Admit(string nature, string code, string cpf, int day, Guid? previous = null)
        {
            var date = start.AddDays(day);
            var id = await CreatePendingFactualBatchCloneAsync(cs, key, date,
                isolatedSystem: previous is null, templateDelivery: previous, nature: nature);
            var batch = await repo.ReserveNextAsync(key, TimeSpan.FromMinutes(2), id, default)
                ?? throw new InvalidOperationException("CPF_ORIGEM_LOTE_INDISPONIVEL");
            managers.Add(batch.GestorId);
            var person = new ParsedPerson(date, code, code, new string((char)('a' + day), 64),
                null, cpf, null, "Pessoa " + day, new DateOnly(1970 + day, 5, 3), "Mae " + day, [], []);
            var manifest = new IngestionPackageManifest(2, batch.PessoaSchemaVersao, batch.CodigoSistemaOrigem,
                batch.Natureza, batch.CodigoTipo, batch.TipoVersao, date);
            await repo.PersistValidatedAsync(batch, new ParsedPackage(manifest, [person], []), default);
            return id;
        }

        await using var db = new SqlConnection(cs);
        await db.OpenAsync();

        // Set up already-published references under the three people before any CPF correction.
        // The individual FS decisions and margins are exercised separately with the frozen model.
        async Task<long> EstablishPreviousReference(string cpf)
        {
            var source = await LinkageProgressivePublicationSqlServerTests.ProcessProvisionalSourceAsync(db, cs);
            await using var tx = (SqlTransaction)await db.BeginTransactionAsync(System.Data.IsolationLevel.Serializable);
            using var previous = db.CreateCommand();
            previous.Transaction = tx;
            previous.CommandText = """
                DECLARE @uuid uniqueidentifier=(SELECT pessoa_uuid FROM identidade.cpf_ancora WHERE cpf=@cpf);
                DECLARE @version bigint;
                EXEC identidade.sp_publicar_referencia_progressiva_deterministica
                    @origin,@uuid,N'ESTADO_INICIAL_TESTE',N'FIXTURE_ANTES_DA_REANCORAGEM',@version OUTPUT;
                """;
            previous.Parameters.AddWithValue("@cpf", cpf);
            previous.Parameters.AddWithValue("@origin", source.SourceId);
            await previous.ExecuteNonQueryAsync();
            await tx.CommitAsync();
            return source.SourceId;
        }

        await Admit("SERVICO", key, existingCpf, 0);
        var local = await Admit("BENEFICIO", key, replacedCpf, 1);
        await Admit("BENEFICIO", key + "-FORA", outsideCpf, 2, local);
        var loser = await EstablishPreviousReference(replacedCpf);
        var recipient = await EstablishPreviousReference(existingCpf);
        var outside = await EstablishPreviousReference(outsideCpf);
        var correction = await Admit("BENEFICIO", key, existingCpf, 3, local);
        Assert.That(managers, Has.Count.EqualTo(2));

        using var captured = db.CreateCommand();
        captured.CommandText = """
            SELECT pessoa_origem_id FROM identidade.reavaliacao_origem_apos_cpf
            WHERE entrega_id=@delivery AND pessoa_origem_id IN(@loser,@recipient,@outside);
            """;
        captured.Parameters.AddWithValue("@delivery", correction);
        captured.Parameters.AddWithValue("@loser", loser);
        captured.Parameters.AddWithValue("@recipient", recipient);
        captured.Parameters.AddWithValue("@outside", outside);
        var eligible = new List<long>();
        await using (var affected = await captured.ExecuteReaderAsync())
            while (await affected.ReadAsync()) eligible.Add(affected.GetInt64(0));
        Assert.That(eligible, Is.EquivalentTo(new[] { loser, recipient }));

        // Exercise the SQL publisher with two frozen decisions. This fixture checks
        // the persistence contract independently of the model and its scientific regressions.
        var run = Guid.NewGuid();
        await using (var tx = (SqlTransaction)await db.BeginTransactionAsync(System.Data.IsolationLevel.Serializable))
        using (var publication = db.CreateCommand())
        {
            publication.Transaction = tx;
            publication.CommandText = """
                DECLARE @n bigint,@model uniqueidentifier;
                SELECT @model=modelo_id FROM identidade.modelo_linkage WHERE versao=9;
                IF @model IS NULL BEGIN
                    SET @model=NEWID();
                    INSERT identidade.modelo_linkage(modelo_id,versao,status,algoritmo_versao,normalizacao_versao,
                        deduplicacao_metodo,base_referencia,gerado_em)
                    VALUES(@model,9,'RASCUNHO','TESTE_PUBLICACAO','FIXTURE','FIXTURE','FIXTURE',SYSDATETIMEOFFSET());
                END;
                INSERT identidade.linkage_run(linkage_run_id,modelo_id,modelo_versao,tipo_run,status,iniciado_em,correlation_id,solicitado_por)
                    VALUES(@run,@model,9,'INCREMENTAL','PREPARANDO',SYSDATETIMEOFFSET(),@delivery,'V9_DEV_QUEUE');
                EXEC identidade.sp_capturar_reavaliacao_cpf @run,@delivery,@n OUTPUT;
                EXEC identidade.sp_capturar_vigencia_cadastral_linkage @run;
                UPDATE identidade.linkage_run SET status='EXECUTANDO' WHERE linkage_run_id=@run;
                """;
            publication.Parameters.AddWithValue("@run", run);
            publication.Parameters.AddWithValue("@delivery", correction);
            await publication.ExecuteNonQueryAsync();
            await tx.CommitAsync();
        }

        const string publishSql = """
            DECLARE @model uniqueidentifier=(SELECT modelo_id FROM identidade.linkage_run WHERE linkage_run_id=@run);
            EXEC identidade.sp_publicar_reavaliacao_cpf @run,@model,0.95,0.5;
            """;
        async Task PublishAsync(SqlConnection connection, SqlTransaction tx)
        {
            using var cmd = new SqlCommand(publishSql, connection, tx);
            cmd.Parameters.AddWithValue("@run", run);
            await cmd.ExecuteNonQueryAsync();
        }

        await using (var tx = (SqlTransaction)await db.BeginTransactionAsync())
        {
            var missing = Assert.ThrowsAsync<SqlException>((Func<Task>)(() => PublishAsync(db, tx)));
            Assert.That(missing!.Number, Is.EqualTo(52994), "Missing raw decisions stop publication");
            await tx.RollbackAsync();
        }

        using (var publication = db.CreateCommand())
        {
            publication.CommandText = """
                DECLARE @model uniqueidentifier=(SELECT modelo_id FROM identidade.linkage_run WHERE linkage_run_id=@run);
                DECLARE @target uniqueidentifier=(SELECT pessoa_uuid FROM identidade.cpf_ancora WHERE cpf=@targetCpf);
                DECLARE @old uniqueidentifier=(SELECT pessoa_uuid FROM identidade.cpf_ancora WHERE cpf=@oldCpf);
                INSERT identidade.linkage_resultado(linkage_run_id,modelo_id,modelo_versao,pessoa_observacao_id,
                    pessoa_uuid_resolvido,melhor_candidato_uuid,score_melhor,segundo_candidato_uuid,score_segundo,margem,
                    status,motivo,calculado_em)
                SELECT @run,@model,9,t.observacao_vigente,IIF(t.pessoa_origem_id=@loser,@target,NULL),
                    IIF(t.pessoa_origem_id=@loser,@target,@old),0.98,IIF(t.pessoa_origem_id=@loser,@old,@target),
                    IIF(t.pessoa_origem_id=@loser,0.12,0.92),IIF(t.pessoa_origem_id=@loser,0.86,0.06),
                    IIF(t.pessoa_origem_id=@loser,'RESOLVIDO','CONFLITO'),
                    IIF(t.pessoa_origem_id=@loser,'TESTE_ASSOCIACAO','MARGEM_INSUFICIENTE'),SYSDATETIMEOFFSET()
                FROM identidade.reavaliacao_cpf_run t WHERE t.linkage_run_id=@run;
                UPDATE identidade.linkage_run SET registros_elegiveis=(
                    SELECT COUNT(*) FROM identidade.linkage_run_item WHERE linkage_run_id=@run),
                    avaliados=@@ROWCOUNT,resolvidos=1,conflitos=1,pessoa_observacao_id_high_watermark=(
                    SELECT MAX(pessoa_observacao_id) FROM identidade.linkage_run_item WHERE linkage_run_id=@run)
                WHERE linkage_run_id=@run;
                """;
            publication.Parameters.AddWithValue("@run", run);
            publication.Parameters.AddWithValue("@loser", loser);
            publication.Parameters.AddWithValue("@targetCpf", outsideCpf);
            publication.Parameters.AddWithValue("@oldCpf", replacedCpf);
            await publication.ExecuteNonQueryAsync();
        }

        await using var peer = new SqlConnection(cs);
        await peer.OpenAsync();
        await using (var first = (SqlTransaction)await db.BeginTransactionAsync(System.Data.IsolationLevel.Serializable))
        await using (var second = (SqlTransaction)await peer.BeginTransactionAsync(System.Data.IsolationLevel.Serializable))
        {
            await PublishAsync(db, first);
            var retry = PublishAsync(peer, second);
            await first.RollbackAsync();
            await retry;
            using var count = new SqlCommand("""
                SELECT COUNT(*) FROM identidade.pessoa_origem_progressiva_evento
                WHERE linkage_run_id=@run AND politica_versao='REAVALIACAO_APOS_CPF_D';
                """, peer, second);
            count.Parameters.AddWithValue("@run", run);
            Assert.That(await count.ExecuteScalarAsync(), Is.EqualTo(1));
            await second.RollbackAsync();
        }
        using (var checkRollback = db.CreateCommand())
        {
            checkRollback.CommandText = """
                SELECT COUNT(*) FROM identidade.pessoa_origem_progressiva p
                JOIN identidade.cpf_ancora a ON a.pessoa_uuid=p.canonical_uuid
                WHERE p.pessoa_origem_id=@loser AND a.cpf=@oldCpf AND NOT EXISTS (
                    SELECT 1 FROM identidade.pessoa_origem_progressiva_evento WHERE linkage_run_id=@run);
                """;
            checkRollback.Parameters.AddWithValue("@run", run);
            checkRollback.Parameters.AddWithValue("@loser", loser);
            checkRollback.Parameters.AddWithValue("@oldCpf", replacedCpf);
            Assert.That(await checkRollback.ExecuteScalarAsync(), Is.EqualTo(1));
        }
        await using (var tx = (SqlTransaction)await db.BeginTransactionAsync(System.Data.IsolationLevel.Serializable))
        using (var publication = db.CreateCommand())
        {
            await PublishAsync(db, tx);
            await PublishAsync(db, tx);
            using (var project = db.CreateCommand())
            {
                project.Transaction = tx;
                project.CommandText = Jornada.Linkage.Runner.ProbabilisticLinkageBatchRunner.ProgressivePublicationSql()
                    + "\n" + Jornada.Linkage.Runner.ProbabilisticLinkageBatchRunner.ProbabilisticConflictReviewQueueSql()
                    + "\nUPDATE identidade.linkage_run SET status='PUBLICADO',publicado_em=@fim,finalizado_em=@fim WHERE linkage_run_id=@run_id;";
                project.Parameters.AddWithValue("@run_id", run);
                project.Parameters.AddWithValue("@fim", DateTimeOffset.UtcNow);
                project.CommandText = "DECLARE @run_high_watermark bigint=(SELECT pessoa_observacao_id_high_watermark FROM identidade.linkage_run WHERE linkage_run_id=@run_id);\n" + project.CommandText;
                project.Parameters.AddWithValue("@run_elegiveis", 2L);
                await project.ExecuteNonQueryAsync();
            }
            publication.Transaction = tx;
            publication.CommandText = """
                DECLARE @target uniqueidentifier=(SELECT pessoa_uuid FROM identidade.cpf_ancora WHERE cpf=@targetCpf);
                DECLARE @recipientUuid uniqueidentifier=(SELECT pessoa_uuid FROM identidade.cpf_ancora WHERE cpf=@recipientCpf);
                SELECT (SELECT COUNT(*) FROM identidade.reavaliacao_cpf_run WHERE linkage_run_id=@run),
                    (SELECT COUNT(*) FROM identidade.pessoa_origem_progressiva_evento
                     WHERE linkage_run_id=@run AND politica_versao='REAVALIACAO_APOS_CPF_D' AND pessoa_origem_id=@loser),
                    (SELECT COUNT(*) FROM identidade.pessoa_origem_progressiva WHERE pessoa_origem_id IN(@loser,@recipient)
                     AND canonical_uuid=CASE WHEN pessoa_origem_id=@loser THEN @target ELSE @recipientUuid END),
                    (SELECT COUNT(*) FROM identidade.pessoa_origem_progressiva p JOIN identidade.cpf_ancora a
                     ON a.pessoa_uuid=p.canonical_uuid WHERE p.pessoa_origem_id=@outside AND a.cpf=@outsideCpf),
                    (SELECT COUNT(*) FROM identidade.v_desfecho_reavaliacao_cpf WHERE linkage_run_id=@run
                     AND ((pessoa_origem_id=@loser AND desfecho='TRANSFERENCIA' AND terceiro_vencedor=1)
                       OR (pessoa_origem_id=@recipient AND desfecho='ABSTENCAO' AND status_decisao='CONFLITO'
                           AND motivo='MARGEM_INSUFICIENTE' AND terceiro_vencedor=0))),
                    (SELECT COUNT(*) FROM qualidade.divergencia_gestor d JOIN identidade.linkage_resultado r
                       ON r.linkage_resultado_id=d.linkage_resultado_id WHERE r.linkage_run_id=@run);
                """;
            publication.Parameters.AddWithValue("@run", run);
            publication.Parameters.AddWithValue("@loser", loser);
            publication.Parameters.AddWithValue("@recipient", recipient);
            publication.Parameters.AddWithValue("@outside", outside);
            publication.Parameters.AddWithValue("@targetCpf", outsideCpf);
            publication.Parameters.AddWithValue("@recipientCpf", existingCpf);
            publication.Parameters.AddWithValue("@outsideCpf", outsideCpf);
            await using (var checks = await publication.ExecuteReaderAsync())
            {
                Assert.That(await checks.ReadAsync(), Is.True);
                Assert.That(checks.GetInt32(0), Is.EqualTo(2), "Only affected representatives enter the run");
                Assert.That(checks.GetInt32(1), Is.EqualTo(1), "Publish the strong decision exactly once");
                Assert.That(checks.GetInt32(2), Is.EqualTo(2), "The other reference survives insufficient margin");
                Assert.That(checks.GetInt32(3), Is.EqualTo(1), "The outside person keeps its source");
                Assert.That(checks.GetInt32(4), Is.EqualTo(2), "The raw abstention and its reason survive publication");
                Assert.That(checks.GetInt32(5), Is.Zero, "Reassessment creates no human review");

            }
            await tx.CommitAsync();
        }

        using var query = db.CreateCommand();
        query.CommandText = """
            SELECT po.id_pessoa_entrega,v.pessoa_uuid,a.pessoa_uuid
            FROM silver.pessoa_observacao po
            JOIN identidade.v_vinculo_corrente v ON v.pessoa_observacao_id=po.pessoa_observacao_id
            JOIN identidade.cpf_ancora a ON a.cpf=CASE WHEN po.id_pessoa_entrega=@code THEN @cpf ELSE @outside END
            WHERE po.id_pessoa_entrega IN(@code,@outsideCode) ORDER BY po.pessoa_observacao_id;
            """;
        query.Parameters.AddWithValue("@code", key);
        query.Parameters.AddWithValue("@outsideCode", key + "-FORA");
        query.Parameters.AddWithValue("@cpf", existingCpf);
        query.Parameters.AddWithValue("@outside", outsideCpf);
        await using var rows = await query.ExecuteReaderAsync();
        int observed = 0;
        while (await rows.ReadAsync())
        {
            Assert.That(rows.GetGuid(1), Is.EqualTo(rows.GetGuid(2)), rows.GetString(0));
            observed++;
        }
        Assert.That(observed, Is.EqualTo(4));
    }

    [Test]
    public async Task Snapshot_uses_A7_outside_the_run_and_rejects_inconsistent_receipts()
    {
        var cs = RequireIntegrationConnection();
        await PrepareDatabaseAsync(cs);
        var repository = CreateRepository(cs);
        var key = "A7-CORTE-" + Guid.NewGuid().ToString("N");
        var january = new DateTimeOffset(2026, 1, 1, 10, 0, 0, TimeSpan.FromHours(-3));
        var packageTime = january.AddMonths(2);
        Guid? first = null;
        foreach (var (hash, stamp) in new[] { ('a', january), ('b', january.AddDays(1)), ('a', january.AddDays(1)) })
        {
            var delivery = await CreatePendingFactualBatchCloneAsync(cs, key, packageTime,
                isolatedSystem: first is null, templateDelivery: first);
            first ??= delivery;
            var batch = await repository.ReserveNextAsync(key,TimeSpan.FromMinutes(2),delivery,default)
                ?? throw new InvalidOperationException("A7_LOTE_INDISPONIVEL");
            var person = new ParsedPerson(stamp,key,key,new string(hash,64),null,null,"SEM_CPF",
                "Pessoa Teste",new DateOnly(1980,1,1),hash == 'a' ? "Mae A" : "Mae B",[],[]);
            var manifest = new IngestionPackageManifest(2,batch.PessoaSchemaVersao,batch.CodigoSistemaOrigem,
                batch.Natureza,batch.CodigoTipo,batch.TipoVersao,packageTime);
            await repository.PersistValidatedAsync(batch,new ParsedPackage(manifest,[person],[]),default);
        }

        await using var db = new SqlConnection(cs);
        await db.OpenAsync();
        const string snapshot = """
            DECLARE @run uniqueidentifier=NEWID();
            INSERT identidade.linkage_run(linkage_run_id,modelo_id,modelo_versao,tipo_run,status,iniciado_em)
                SELECT TOP(1) @run,modelo_id,versao,'INCREMENTAL','PREPARANDO',SYSDATETIMEOFFSET()
                FROM identidade.modelo_linkage ORDER BY versao;
            INSERT identidade.linkage_run_item(linkage_run_id,pessoa_observacao_id)
                SELECT @run,pessoa_observacao_id FROM silver.pessoa_observacao WHERE codigo_pessoa_origem=@key AND versao_interna=2;
            EXEC identidade.sp_capturar_vigencia_cadastral_linkage @run;
            SELECT o.estado,f.estado,m.conteudo_hash,o.quantidade_confirmacoes
            FROM identidade.linkage_run_vigencia_origem o
            JOIN identidade.fn_vigencia_publicacao_linkage(@run) f ON f.pessoa_origem_id=o.pessoa_origem_id
            LEFT JOIN identidade.linkage_run_vigencia_versao m ON m.linkage_run_id=@run AND m.pessoa_origem_id=o.pessoa_origem_id
            WHERE o.linkage_run_id=@run;
            """;
        foreach (var mutation in new[] { "", "carimbo", "hash", "confirmacao", "retencao" })
        {
            await using var tx = (SqlTransaction)await db.BeginTransactionAsync(System.Data.IsolationLevel.Serializable);
            using var cmd = db.CreateCommand();
            cmd.Transaction = tx;
            // Mutate only this synthetic origin. The original Silver observations remain intact.
            var change = mutation switch
            {
                "carimbo" => "UPDATE i SET data_referencia_cadastral=DATEADD(second,-1,i.data_referencia_cadastral) ",
                "hash" => "UPDATE i SET conteudo_hash=REPLICATE('e',64) ",
                "retencao" => "DELETE i ",
                _ => ""
            };
            if (change != "")
                change += "FROM ingestao.item_processado i JOIN silver.pessoa_origem o ON o.pessoa_origem_id=i.pessoa_origem_id "
                    + "WHERE o.codigo_pessoa_origem=@key AND i.classe_item='PESSOA' AND i.resultado='RETRANSMITIDO';";
            if (mutation == "confirmacao")
                change = "INSERT ingestao.item_processado(lote_id,classe_item,pessoa_origem_id,codigo_origem,resultado,"
                    + "versao_interna,conteudo_hash,data_referencia,data_referencia_cadastral) SELECT i.lote_id,'PESSOA',"
                    + "i.pessoa_origem_id,'SEM-CONFIRMACAO','RETRANSMITIDO',i.versao_interna,i.conteudo_hash,"
                    + "i.data_referencia,i.data_referencia_cadastral FROM ingestao.item_processado i JOIN silver.pessoa_origem o "
                    + "ON o.pessoa_origem_id=i.pessoa_origem_id WHERE o.codigo_pessoa_origem=@key AND i.resultado='RETRANSMITIDO';";
            cmd.CommandText = change + snapshot;
            cmd.Parameters.AddWithValue("@key",key);
            var valid = mutation is "" or "retencao";
            await using (var row = await cmd.ExecuteReaderAsync())
            {
                Assert.That(await row.ReadAsync(),Is.True);
                Assert.That(row.GetString(0),Is.EqualTo(valid ? "CONFIRMADA_A7" : "EVIDENCIA_INCOMPLETA"),mutation);
                Assert.That(row.GetString(1),Is.EqualTo(valid ? "SEM_PROPOSTA_VIGENTE" : "EVIDENCIA_INCOMPLETA"),mutation);
                Assert.That(row.IsDBNull(2) ? null : row.GetString(2),Is.EqualTo(valid ? new string('a',64) : null),mutation);
                Assert.That(row.GetInt64(3),Is.EqualTo(3));
                Assert.That(await row.ReadAsync(),Is.False);
            }
            await tx.RollbackAsync();
        }
    }

    [Test]
    public async Task Vigencia_batch_and_scalar_publish_only_the_confirmed_version_in_a_mixed_run()
    {
        var cs = RequireIntegrationConnection();
        await PrepareDatabaseAsync(cs);
        var repository = CreateRepository(cs);
        var prefix = "PUB-" + Guid.NewGuid().ToString("N");
        var first = new ParsedPerson(new DateTimeOffset(2026,1,1,0,0,0,TimeSpan.Zero), prefix + "A", prefix + "A", new string('a', 64), null,
            null, "SEM_CPF", "Pessoa A", new DateOnly(1980, 1, 1), "Mae A", [], []);
        var second = first with { IdPessoaEntrega = prefix + "B", CodigoPessoaOrigem = prefix + "B", NomeCompleto = "Pessoa B" };
        Guid? templateDelivery = null;
        foreach (var version in new[] { 1, 2 })
        {
            var delivery = await CreatePendingFactualBatchCloneAsync(cs, prefix,
                new DateTimeOffset(2026, 1, version, 0, 0, 0, TimeSpan.Zero),
                isolatedSystem: templateDelivery is null, templateDelivery: templateDelivery);
            templateDelivery ??= delivery;
            var batch = await repository.ReserveNextAsync(prefix, TimeSpan.FromMinutes(2), delivery, CancellationToken.None)
                ?? throw new InvalidOperationException("Lote de teste indisponível.");
            var manifest = new IngestionPackageManifest(2, batch.PessoaSchemaVersao, batch.CodigoSistemaOrigem,
                batch.Natureza, batch.CodigoTipo, batch.TipoVersao, batch.DataReferencia);
            var people = new[] { first, second }.Select(p => version == 1 ? p :
                p with { NomeMae = "Filiacao Atualizada", ConteudoHash = new string('b', 64) }).ToArray();
            await repository.PersistValidatedAsync(batch, new ParsedPackage(manifest, people.Select(p => p with { DataReferenciaCadastral = batch.DataReferencia }).ToArray(), []), CancellationToken.None);
        }

        // This movement arrives late with an older cadastral stamp. Its source
        // observation is deliberately outside the subsequent scored universe.
        var historicalId = await CreatePendingFactualBatchCloneAsync(cs,prefix,first.DataReferenciaCadastral.AddDays(2),
            templateDelivery:templateDelivery);
        var history = await repository.ReserveNextAsync(prefix,TimeSpan.FromMinutes(2),historicalId,default)
            ?? throw new InvalidOperationException("A7_LOTE_INDISPONIVEL");
        var historicalPerson = first with { DataReferenciaCadastral=first.DataReferenciaCadastral.AddDays(-1),
            ConteudoHash=new string('d',64), NomeMae="Filiacao historica" };
        var historicalFact = new ParsedFact(first.IdPessoaEntrega,prefix+"-F",RegistroOperacao.INCLUSAO,new string('d',64),
            new DateOnly(2025,12,31),null,null,null,null,null,"VIGENTE",null,null,15m,null,null);
        var historicalManifest = new IngestionPackageManifest(2,history.PessoaSchemaVersao,history.CodigoSistemaOrigem,
            history.Natureza,history.CodigoTipo,history.TipoVersao,history.DataReferencia);
        await repository.PersistValidatedAsync(history,new ParsedPackage(historicalManifest,[historicalPerson],[historicalFact]),default);

        await using var conn = new SqlConnection(cs);
        await conn.OpenAsync();
        var db = Path.Combine(AppContext.BaseDirectory, "database");
        await SqlBatchRunner.ExecuteFileAsync(conn, Path.Combine(db, "migrations", "20261026_DT10_V9_Lower_Governed_Off.sql"));
        await using var cmd = conn.CreateCommand();
        cmd.Parameters.AddWithValue("@fixtureRun", Guid.NewGuid());
        cmd.Parameters.Add("@assignSql",System.Data.SqlDbType.NVarChar,-1).Value =
            Jornada.Linkage.Runner.LinkagePublicationBatchSql.RefreshServingAssignmentsSql;
        var forjada = cmd.Parameters.Add("@forjada", System.Data.SqlDbType.Bit);
        forjada.Value = false;
        cmd.Parameters.AddWithValue("@a", first.CodigoPessoaOrigem!);
        cmd.Parameters.AddWithValue("@b", second.CodigoPessoaOrigem!);
        const string prepareRun = """
            SET XACT_ABORT ON;
            SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
            BEGIN TRANSACTION;
            DECLARE @run uniqueidentifier=@fixtureRun,@target uniqueidentifier=(SELECT TOP(1) pessoa_uuid FROM identidade.pessoa ORDER BY pessoa_uuid);
            INSERT identidade.linkage_run(linkage_run_id,modelo_id,modelo_versao,tipo_run,status,iniciado_em)
                SELECT TOP(1) @run,modelo_id,versao,'FULL','PREPARANDO',SYSDATETIMEOFFSET() FROM identidade.modelo_linkage ORDER BY versao;
            INSERT identidade.linkage_run_item(linkage_run_id,pessoa_observacao_id)
                SELECT @run,pessoa_observacao_id FROM silver.pessoa_observacao
                WHERE (codigo_pessoa_origem=@a AND versao_interna IN (1,2)) OR (codigo_pessoa_origem=@b AND versao_interna=1);
            EXEC identidade.sp_capturar_vigencia_cadastral_linkage @run=@run;
            UPDATE identidade.linkage_run SET registros_elegiveis=3,avaliados=3,nao_resolvidos=3,sem_candidato_no_bloco=2,status='EXECUTANDO' WHERE linkage_run_id=@run;
            INSERT identidade.linkage_resultado(
                linkage_run_id,modelo_id,modelo_versao,pessoa_observacao_id,melhor_candidato_uuid,score_melhor,
                status,motivo,calculado_em,resultado_publicacao,pessoa_uuid_publicado,status_publicacao,motivo_publicacao,
                pessoa_origem_id_publicado,politica_publicacao_versao,universo_referencia,publicado_em)
            SELECT @run,r.modelo_id,r.modelo_versao,o.pessoa_observacao_id,
                IIF(x.rejeitada=1 OR (@forjada=1 AND o.codigo_pessoa_origem=@b),@target,NULL),0,N'NAO_RESOLVIDO',IIF(x.rejeitada=1,N'ABAIXO_DO_LIMIAR',N'SEM_CANDIDATO_NO_BLOCO'),
                SYSDATETIMEOFFSET(),IIF(x.rejeitada=1,N'INDEFINIDA',N'NOVA_IDENTIDADE'),
                IIF(x.rejeitada=1,NULL,p.initial_uuid),IIF(x.rejeitada=1,N'NAO_RESOLVIDO',N'RESOLVIDO'),
                IIF(x.rejeitada=1,N'ABAIXO_DO_LIMIAR',N'NOVA_IDENTIDADE_APOS_BUSCA_COMPLETA'),
                o.pessoa_origem_id,N'LINKAGE_PROGRESSIVE_PUBLICATION_V1',N'TESTE',SYSDATETIMEOFFSET()
            FROM identidade.linkage_run r JOIN identidade.linkage_run_item i ON i.linkage_run_id=r.linkage_run_id
            JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=i.pessoa_observacao_id
            JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=o.pessoa_origem_id
            CROSS APPLY(SELECT IIF(o.codigo_pessoa_origem=@a AND o.versao_interna=1,1,0) AS rejeitada)x
            WHERE r.linkage_run_id=@run;
            IF @@ROWCOUNT<>3 THROW 52989,'Fixture perdeu linhas do lote misto.',1;

            """;
        cmd.CommandText = prepareRun + "\nEXEC identidade.sp_publicar_resolucao_progressiva_linkage_lote @run;";
        var rejected = Assert.ThrowsAsync<SqlException>((Func<Task>)(async () => await cmd.ExecuteNonQueryAsync()));
        Assert.That(rejected!.Number, Is.EqualTo(51835), "A #1199 deve reproduzir a rejeição da irmã histórica.");
        cmd.CommandText = "IF @@TRANCOUNT>0 ROLLBACK;";
        await cmd.ExecuteNonQueryAsync();
        await SqlBatchRunner.ExecuteFileAsync(conn, Path.Combine(db, "migrations", "20261203_V9_Incremental_Corte_SQL.sql"));
        await SqlBatchRunner.ExecuteFileAsync(conn, Path.Combine(db, "migrations", "20261206_Vinculo_Vigente_Por_Observacao.sql"));
        await SqlBatchRunner.ExecuteFileAsync(conn, Path.Combine(db, "migrations", "20261206_Vinculo_Vigente_Recalculo_Dirigido.sql"));
        await SqlBatchRunner.ExecuteFileAsync(conn, Path.Combine(db, "migrations", "20261206_Cpf_Vigente_Na_Origem.sql"));
        forjada.Value = true;
        cmd.CommandText = prepareRun + "\nEXEC identidade.sp_publicar_resolucao_progressiva_linkage_lote @run;";
        var malformed = Assert.ThrowsAsync<SqlException>((Func<Task>)(async () => await cmd.ExecuteNonQueryAsync()));
        forjada.Value = false;
        Assert.That(malformed!.Number, Is.EqualTo(51835), "A abstencao de B nunca neutraliza sua ausencia literal forjada.");
        cmd.CommandText = """
            IF @@TRANCOUNT>0 ROLLBACK;
            SELECT (SELECT COUNT(*) FROM identidade.linkage_run_decisao_origem WHERE linkage_run_id=@fixtureRun)
                 + (SELECT COUNT(*) FROM identidade.pessoa_origem_progressiva_evento WHERE linkage_run_id=@fixtureRun);
            """;
        Assert.That(await cmd.ExecuteScalarAsync(), Is.EqualTo(0), "Nem a origem válida deixa efeitos parciais.");
        var receiptQuery = await File.ReadAllTextAsync(Path.Combine(db, "tests", "20261129_DT10_Vigencia_Contagens.sql"));
        cmd.Parameters.Add("@receiptSql", System.Data.SqlDbType.NVarChar, -1).Value =
            receiptQuery.Replace("'$(RunId)'", "@receiptRun", StringComparison.Ordinal);
        cmd.CommandText = prepareRun + "\n" + """
            DECLARE @obs bigint=(SELECT pessoa_observacao_id FROM silver.pessoa_observacao WHERE codigo_pessoa_origem=@a AND versao_interna=1),
                    @scalar bigint;
            SAVE TRANSACTION before_scalar;
            EXEC identidade.sp_publicar_resolucao_progressiva_linkage @run,@obs,@scalar OUTPUT;
            IF (SELECT COUNT(*) FROM identidade.linkage_run_decisao_origem WHERE linkage_run_id=@run)<>1
                THROW 52989,'A escalar escreveu outra origem.',1;
            ROLLBACK TRANSACTION before_scalar;

            EXEC identidade.sp_publicar_resolucao_progressiva_linkage_lote @run;
            EXEC identidade.sp_publicar_resolucao_progressiva_linkage_lote @run;
            IF (SELECT COUNT(*) FROM identidade.pessoa_origem_progressiva_evento WHERE linkage_run_id=@run)<>1
                THROW 52989,'Somente a origem com decisao vigente emite evento no retry.',1;
            IF NOT EXISTS(SELECT 1 FROM identidade.linkage_resultado r JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=r.pessoa_observacao_id
                  JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=o.pessoa_origem_id
                  WHERE r.linkage_run_id=@run AND o.codigo_pessoa_origem=@a AND o.versao_interna=2
                    AND r.resultado_publicacao='NOVA_IDENTIDADE' AND r.pessoa_uuid_publicado=p.initial_uuid
                    AND r.progressiva_versao=@scalar AND p.estado='REFERENCIA')
                THROW 52989,'A versao vigente nao decidiu com paridade escalar/lote.',1;
            IF NOT EXISTS(SELECT 1 FROM identidade.linkage_resultado r JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=r.pessoa_observacao_id
                  JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=o.pessoa_origem_id
                  WHERE r.linkage_run_id=@run AND o.codigo_pessoa_origem=@a AND o.versao_interna=1
                    AND r.melhor_candidato_uuid=@target AND r.pessoa_uuid_publicado=p.initial_uuid
                    AND r.motivo_publicacao='REFERENCIA_PROGRESSIVA_PROPAGADA_NA_ORIGEM')
                THROW 52989,'Propagacao ou evidencia bruta da irma foi alterada.',1;
            IF NOT EXISTS(SELECT 1 FROM identidade.linkage_resultado r JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=r.pessoa_observacao_id
                  JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=o.pessoa_origem_id
                  JOIN identidade.linkage_run_decisao_origem d ON d.linkage_run_id=r.linkage_run_id AND d.pessoa_origem_id=p.pessoa_origem_id
                  WHERE r.linkage_run_id=@run AND o.codigo_pessoa_origem=@b AND r.pessoa_uuid_publicado IS NULL
                    AND r.motivo_publicacao='SEM_PROPOSTA_VIGENTE' AND p.estado='PROVISORIA'
                    AND p.canonical_uuid IS NULL AND d.representante_observacao_id=(
                        SELECT pessoa_observacao_id FROM silver.pessoa_observacao WHERE pessoa_origem_id=p.pessoa_origem_id AND versao_interna=2))
                THROW 52989,'A origem com vigente ausente recebeu publicacao indevida.',1;
            DECLARE @fim datetimeoffset=SYSDATETIMEOFFSET();
            UPDATE identidade.linkage_run SET status='PUBLICADO',finalizado_em=@fim,publicado_em=@fim WHERE linkage_run_id=@run;
            EXEC sp_executesql @assignSql,N'@run_id uniqueidentifier',@run_id=@run;
            IF NOT EXISTS (
                SELECT 1 FROM silver.pessoa_observacao po
                JOIN identidade.v_vinculo_corrente vc ON vc.pessoa_observacao_id=po.pessoa_observacao_id
                JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=po.pessoa_origem_id
                JOIN silver.registro_observacao ro ON ro.pessoa_observacao_id=po.pessoa_observacao_id
                JOIN gold.beneficio_concedido b ON b.registro_observacao_id=ro.registro_observacao_id
                JOIN serving.registro_integrado s ON s.registro_observacao_id=ro.registro_observacao_id
                WHERE po.codigo_pessoa_origem=@a AND po.versao_interna=3 AND po.nome_mae=N'Filiacao historica'
                  AND vc.metodo_resolucao='PROPAGACAO_NA_ORIGEM' AND vc.score IS NULL AND vc.linkage_run_id=@run
                  AND vc.pessoa_uuid=p.canonical_uuid AND b.pessoa_uuid=vc.pessoa_uuid AND s.pessoa_uuid=vc.pessoa_uuid
                  AND b.data_inicio_concessao='20251231'
                  AND NOT EXISTS (SELECT 1 FROM identidade.linkage_run_item i WHERE i.linkage_run_id=@run AND i.pessoa_observacao_id=po.pessoa_observacao_id)
                  AND NOT EXISTS (SELECT 1 FROM identidade.linkage_resultado r WHERE r.pessoa_observacao_id=po.pessoa_observacao_id))
                THROW 52989,'A referencia publicada deve alcancar o fato anterior fora do universo sem novo score.',1;
            DECLARE @counts TABLE(payload nvarchar(2048));
            INSERT @counts EXEC sp_executesql @receiptSql,N'@receiptRun uniqueidentifier',@receiptRun=@run;
            IF (SELECT COUNT(*) FROM @counts)<>1 OR NOT EXISTS(SELECT 1 FROM @counts
                WHERE payload=N'[{"estado":"SEM_PROPOSTA_VIGENTE","origens":1},{"estado":"VIGENTE_NO_RUN","origens":1}]')
                THROW 52989,'O recibo deve contar duas origens, embora o run contenha tres observacoes.',1;
            ROLLBACK;
            """;
        await cmd.ExecuteNonQueryAsync();
    }

    internal static async Task<Guid> CreatePendingFactualBatchCloneAsync(string connectionString, string idempotencyKey, DateTimeOffset? referenceDate = null, bool isolatedSystem = false, Guid? templateDelivery = null, string nature = "BENEFICIO")
    {
        await using var connection = new SqlConnection(connectionString);
        await connection.OpenAsync();
        await using var command = connection.CreateCommand();
        command.CommandText = """
            DECLARE @template UNIQUEIDENTIFIER=(
                SELECT TOP(1) e.entrega_id
                FROM ingestao.entrega e
                WHERE e.natureza=@nature AND (@templateDelivery IS NULL OR e.entrega_id=@templateDelivery)
                ORDER BY e.recebido_em,e.entrega_id);
            IF @template IS NULL THROW 51298,'Fixture sem Entrega factual BENEFICIO.',1;

            DECLARE @system bigint=(SELECT sistema_origem_id FROM ingestao.entrega WHERE entrega_id=@template);
            IF @isolated=1
            BEGIN
                DECLARE @manager bigint=(SELECT gestor_id FROM ingestao.entrega WHERE entrega_id=@template);
                DECLARE @code varchar(80)=CONCAT('DT10',REPLACE(UPPER(CONVERT(char(36),NEWID())),'-',''));
                INSERT ref.sistema_origem(gestor_id,codigo,nome) VALUES(@manager,@code,@code);
                SET @system=SCOPE_IDENTITY();
                INSERT ref.base_pessoa_origem(codigo,nome,gestor_custodiante_id) VALUES(CONCAT('SYS_',@system),@code,@manager);
                DECLARE @base bigint=SCOPE_IDENTITY();
                INSERT ref.sistema_origem_base_pessoa(sistema_origem_id,base_pessoa_origem_id,padrao,ativo)
                    VALUES(@system,@base,1,1);
            END;
            DECLARE @entrega UNIQUEIDENTIFIER=NEWID();
            DECLARE @sha CHAR(64)=LOWER(CONVERT(varchar(64),HASHBYTES('SHA2_256',@idempotency),2));
            INSERT ingestao.entrega(
                entrega_id,gestor_id,sistema_origem_id,gestor_pessoa_versao_id,
                natureza,tipo_registro_id,tipo_registro_versao_id,idempotency_key,
                payload_sha256,bytes_recebidos,status,data_referencia,recebido_em,ultima_atualizacao)
            SELECT @entrega,gestor_id,@system,gestor_pessoa_versao_id,
                   natureza,tipo_registro_id,tipo_registro_versao_id,@idempotency,
                   @sha,1,'RECEBIDA',COALESCE(@reference_date,data_referencia),
                   TODATETIMEOFFSET(SYSUTCDATETIME(),'+00:00'),
                   TODATETIMEOFFSET(SYSUTCDATETIME(),'+00:00')
            FROM ingestao.entrega
            WHERE entrega_id=@template;

            INSERT bronze.entrega_arquivo(
                entrega_id,nome_arquivo,content_type,objeto_chave,payload_sha256,tamanho_bytes,recebido_em)
            VALUES(
                @entrega,CONCAT('RNCT12_',@sha,'.zip'),'application/zip',
                CONCAT('sha256/rn/ct/',@sha,'.zip'),@sha,1,
                TODATETIMEOFFSET(SYSUTCDATETIME(),'+00:00'));

            INSERT ingestao.lote(
                lote_id,entrega_id,lote_seq,lote_total,qtd_pessoas,qtd_registros,status)
            VALUES(NEWID(),@entrega,1,1,0,0,'PENDENTE');
            SELECT @entrega;
            """;
        command.Parameters.Add("@nature", System.Data.SqlDbType.VarChar, 20).Value = nature;
        command.Parameters.Add("@templateDelivery", System.Data.SqlDbType.UniqueIdentifier).Value = (object?)templateDelivery ?? DBNull.Value;
        command.Parameters.AddWithValue("@isolated", isolatedSystem);
        command.Parameters.Add("@reference_date", System.Data.SqlDbType.DateTimeOffset).Value = (object?)referenceDate ?? DBNull.Value;
        command.Parameters.AddWithValue("@idempotency", idempotencyKey + "-" + Guid.NewGuid().ToString("N"));
        return (Guid)(await command.ExecuteScalarAsync())!;
    }

    private static async Task SetOneCadastralBatchPendingAsync(string connectionString)
    {
        await using var connection = new SqlConnection(connectionString);
        await connection.OpenAsync();
        await using var command = connection.CreateCommand();
        command.CommandText = """
            DECLARE @lote UNIQUEIDENTIFIER=(
                SELECT TOP(1) l.lote_id
                FROM ingestao.lote l
                JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
                WHERE e.natureza IS NULL
                ORDER BY l.criado_em,l.lote_id);
            IF @lote IS NULL THROW 51299,'Fixture sem lote cadastral.',1;
            UPDATE ingestao.lote
               SET status='PENDENTE',erro_codigo=NULL,tentativa_count=0,recuperacao_count=0,
                   lease_id=NULL,lease_owner=NULL,lease_adquirido_em=NULL,heartbeat_em=NULL,lease_expira_em=NULL,
                   ultima_tentativa_em=NULL,proxima_tentativa_em=NULL,poison_em=NULL,atualizado_em=SYSUTCDATETIME()
             WHERE lote_id=@lote;
            UPDATE e SET status='RECEBIDA',ultima_atualizacao=SYSUTCDATETIME()
            FROM ingestao.entrega e
            JOIN ingestao.lote l ON l.entrega_id=e.entrega_id
            WHERE l.lote_id=@lote;
            """;
        await command.ExecuteNonQueryAsync();
    }

    private static async Task SetOnePendingAsync(string connectionString)
    {
        await using var connection = new SqlConnection(connectionString);
        await connection.OpenAsync();
        using var command = connection.CreateCommand();
        command.CommandText = """
            DECLARE @lote UNIQUEIDENTIFIER=(SELECT TOP(1) lote_id FROM ingestao.lote ORDER BY criado_em,lote_id);
            UPDATE ingestao.lote SET status='PENDENTE',erro_codigo=NULL,tentativa_count=0,recuperacao_count=0,
                lease_id=NULL,lease_owner=NULL,lease_adquirido_em=NULL,heartbeat_em=NULL,lease_expira_em=NULL,
                ultima_tentativa_em=NULL,proxima_tentativa_em=NULL,poison_em=NULL,atualizado_em=SYSUTCDATETIME() WHERE lote_id=@lote;
            UPDATE e SET status='RECEBIDA',ultima_atualizacao=SYSUTCDATETIME()
            FROM ingestao.entrega e JOIN ingestao.lote l ON l.entrega_id=e.entrega_id WHERE l.lote_id=@lote;
            """;
        await command.ExecuteNonQueryAsync();
    }

    internal static SqlProcessorRepository CreateRepository(string connectionString)
    {
        return new SqlProcessorRepository(
            new OperationalSqlAdapter(connectionString!),
            new RegistryQualityEngine(new IRegistryQualityEvaluator[]
            {
                new PositiveGrantedValueRegistryQcEvaluator("AA01", 1),
                new PositiveGrantedValueRegistryQcEvaluator("POT1", 1)
            }));
    }

    private static string RequireIntegrationConnection()
    {
        var connectionString = Environment.GetEnvironmentVariable("JORNADA_TEST_SQL_CONNECTION");
        if (string.IsNullOrWhiteSpace(connectionString)) Assert.Ignore("Defina JORNADA_TEST_SQL_CONNECTION para executar testes SQL Server.");
        var csb = new SqlConnectionStringBuilder(connectionString);
        var db = csb.InitialCatalog ?? string.Empty;
        if (!db.Contains("test", StringComparison.OrdinalIgnoreCase) && !db.Contains("dev", StringComparison.OrdinalIgnoreCase) && !db.Contains("local", StringComparison.OrdinalIgnoreCase))
            Assert.Fail("Por segurança, o banco de integração deve conter 'Test', 'Dev' ou 'Local' no nome.");
        return connectionString!;
    }

    private static async Task PrepareDatabaseAsync(string connectionString)
    {
        await using var connection = new SqlConnection(connectionString);
        await connection.OpenAsync();
        var databaseDir = Path.Combine(AppContext.BaseDirectory, "database");
        await SqlBatchRunner.ExecuteCanonicalSchemaAsync(connection, databaseDir);
        await SqlBatchRunner.ExecuteFileAsync(connection, Path.Combine(databaseDir, "Jornada_Seed_Dev.sql"));
        await SqlBatchRunner.ExecuteFileAsync(connection,
            Path.Combine(databaseDir, "migrations", "20260913_Base_Pessoa_Origem.sql"));
        await SqlBatchRunner.ExecuteFileAsync(connection,
            Path.Combine(databaseDir, "migrations", "20260913_Pessoa_Identificadores_Multiplos.sql"));
        await SqlBatchRunner.ExecuteFileAsync(connection,
            Path.Combine(databaseDir, "migrations", "20260913_Pessoa_Observacao_Sem_Identificador.sql"));
        await SqlBatchRunner.ExecuteFileAsync(connection,
            Path.Combine(databaseDir, "migrations", "20260919_Pessoa_Origem_Runtime_V4_Cutover.sql"));
        await SqlBatchRunner.ExecuteFileAsync(connection,
            Path.Combine(databaseDir, "migrations", "20260921_Nis_Rg_Identificadores_Secundarios.sql"));
        using var reset = connection.CreateCommand();
        reset.CommandText = """
            UPDATE ingestao.lote SET status='PROCESSADO',erro_codigo=NULL,lease_id=NULL,lease_owner=NULL,lease_adquirido_em=NULL,heartbeat_em=NULL,lease_expira_em=NULL,proxima_tentativa_em=NULL,poison_em=NULL,atualizado_em=SYSUTCDATETIME();
            UPDATE ingestao.entrega SET status='PROCESSADA',ultima_atualizacao=SYSDATETIMEOFFSET();
            """;
        await reset.ExecuteNonQueryAsync();
    }
    // Persistent keys are declared by each synthetic source, never derived from CPF/UUID/line.
    private static ParsedPersonIdentifier SyntheticOriginIdentifier(string code) =>
        new("CODIGO_BASE_ORIGEM", null, code, code, null, null, "DECLARADO", null, null, true);

}
