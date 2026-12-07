using Microsoft.Data.SqlClient;
using System.Data;
using Jornada.Operational.Sql;

namespace Jornada.Tests.Integration;

[TestFixture]
[Category("Integration")]
[NonParallelizable]
public sealed class LinkageProgressivePublicationSqlServerTests
{
    [Test]
    public async Task No_candidate_promotes_own_initial_uuid_and_keeps_raw_result_immutable()
    {
        var cs = RequireIntegrationConnection();
        await using var connection = new SqlConnection(cs);
        await connection.OpenAsync();

        var databaseDir = Path.Combine(AppContext.BaseDirectory, "database");
        await SqlBatchRunner.ExecuteCanonicalSchemaAsync(connection, databaseDir);
        await SqlBatchRunner.ExecuteFileAsync(connection, Path.Combine(databaseDir, "Jornada_Seed_Dev.sql"));

        var source = await ProcessProvisionalSourceAsync(connection, cs);
        var model = await ReadModelAsync(connection);
        var runId = Guid.NewGuid();

        await using var tx = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.Serializable);
        try
        {
            await InsertRunAsync(connection, tx, runId, model.ModelId, model.Version, source.ObservationId,
                rawResolved: false, noCandidate: true);

            await using (var result = connection.CreateCommand())
            {
                result.Transaction = tx;
                result.CommandText = """
                    INSERT identidade.linkage_resultado(
                        linkage_run_id,modelo_id,modelo_versao,pessoa_observacao_id,
                        pessoa_uuid_resolvido,melhor_candidato_uuid,score_melhor,segundo_candidato_uuid,score_segundo,margem,
                        status,motivo,calculado_em,
                        resultado_publicacao,pessoa_uuid_publicado,status_publicacao,motivo_publicacao,
                        pessoa_origem_id_publicado,politica_publicacao_versao,universo_referencia,publicado_em)
                    VALUES(
                        @run,@model,@version,@obs,
                        NULL,NULL,0,NULL,NULL,NULL,
                        N'NAO_RESOLVIDO',N'SEM_CANDIDATO_NO_RULESET_BLOCKING',SYSUTCDATETIME(),
                        N'NOVA_IDENTIDADE',@initial,N'RESOLVIDO',N'NOVA_IDENTIDADE_APOS_BUSCA_COMPLETA',
                        @source,N'LINKAGE_PROGRESSIVE_PUBLICATION_V1',N'RUN_COMPLETO_TESTE',SYSUTCDATETIME());
                    """;
                result.Parameters.AddWithValue("@run", runId);
                result.Parameters.AddWithValue("@model", model.ModelId);
                result.Parameters.AddWithValue("@version", model.Version);
                result.Parameters.AddWithValue("@obs", source.ObservationId);
                result.Parameters.AddWithValue("@initial", source.InitialUuid);
                result.Parameters.AddWithValue("@source", source.SourceId);
                await result.ExecuteNonQueryAsync();
            }

            long firstVersion;
            await using (var publish = connection.CreateCommand())
            {
                publish.Transaction = tx;
                publish.CommandText = """
                    DECLARE @v BIGINT;
                    EXEC identidade.sp_publicar_resolucao_progressiva_linkage
                         @linkage_run_id=@run,
                         @pessoa_observacao_id=@obs,
                         @versao_resultado=@v OUTPUT;
                    SELECT @v;
                    """;
                publish.Parameters.AddWithValue("@run", runId);
                publish.Parameters.AddWithValue("@obs", source.ObservationId);
                firstVersion = Convert.ToInt64(await publish.ExecuteScalarAsync(), System.Globalization.CultureInfo.InvariantCulture);
            }

            long repeatVersion;
            await using (var repeat = connection.CreateCommand())
            {
                repeat.Transaction = tx;
                repeat.CommandText = """
                    DECLARE @v BIGINT;
                    EXEC identidade.sp_publicar_resolucao_progressiva_linkage
                         @linkage_run_id=@run,
                         @pessoa_observacao_id=@obs,
                         @versao_resultado=@v OUTPUT;
                    SELECT @v;
                    """;
                repeat.Parameters.AddWithValue("@run", runId);
                repeat.Parameters.AddWithValue("@obs", source.ObservationId);
                repeatVersion = Convert.ToInt64(await repeat.ExecuteScalarAsync(), System.Globalization.CultureInfo.InvariantCulture);
            }

            await using (var verify = connection.CreateCommand())
            {
                verify.Transaction = tx;
                verify.CommandText = """
                    SELECT p.initial_uuid,p.canonical_uuid,p.estado,p.versao,
                           r.status,r.pessoa_uuid_resolvido,r.motivo,
                           r.resultado_publicacao,r.pessoa_uuid_publicado,r.status_publicacao,
                           (SELECT COUNT(*) FROM identidade.pessoa_origem_progressiva_evento e
                             WHERE e.pessoa_origem_id=@source AND e.linkage_run_id=@run),
                           (SELECT TOP(1) e.resultado FROM identidade.pessoa_origem_progressiva_evento e
                             WHERE e.pessoa_origem_id=@source AND e.linkage_run_id=@run)
                    FROM identidade.pessoa_origem_progressiva p
                    JOIN identidade.linkage_resultado r
                      ON r.linkage_run_id=@run AND r.pessoa_observacao_id=@obs
                    WHERE p.pessoa_origem_id=@source;
                    """;
                verify.Parameters.AddWithValue("@source", source.SourceId);
                verify.Parameters.AddWithValue("@run", runId);
                verify.Parameters.AddWithValue("@obs", source.ObservationId);
                await using var reader = await verify.ExecuteReaderAsync();
                Assert.That(await reader.ReadAsync(), Is.True);
                Assert.Multiple((Action)(() =>
                {
                    Assert.That(reader.GetGuid(0), Is.EqualTo(source.InitialUuid));
                    Assert.That(reader.GetGuid(1), Is.EqualTo(source.InitialUuid));
                    Assert.That(reader.GetString(2), Is.EqualTo("REFERENCIA"));
                    Assert.That(reader.GetInt64(3), Is.EqualTo(firstVersion));
                    Assert.That(repeatVersion, Is.EqualTo(firstVersion), "Retry da mesma publicação não pode avançar a versão.");
                    Assert.That(reader.GetString(4), Is.EqualTo("NAO_RESOLVIDO"), "Resultado bruto do scorer não pode ser reescrito.");
                    Assert.That(reader.IsDBNull(5), Is.True, "Resultado bruto sem candidato continua sem UUID resolvido.");
                    Assert.That(reader.GetString(6), Is.EqualTo("SEM_CANDIDATO_NO_RULESET_BLOCKING"));
                    Assert.That(reader.GetString(7), Is.EqualTo("NOVA_IDENTIDADE"));
                    Assert.That(reader.GetGuid(8), Is.EqualTo(source.InitialUuid));
                    Assert.That(reader.GetString(9), Is.EqualTo("RESOLVIDO"));
                    Assert.That(reader.GetInt32(10), Is.EqualTo(1), "Um run produz no máximo um recibo progressivo por origem.");
                    Assert.That(reader.GetString(11), Is.EqualTo("NOVA_IDENTIDADE"));
                }));
            }
        }
        finally
        {
            await tx.RollbackAsync();
        }
    }

    [Test]
    public async Task Batch_api_matches_scalar_baseline_is_idempotent_and_preserves_raw_score()
    {
        // Caracterização DT-10: a routine set-based ainda deve existir nas migrations
        // canônicas. Enquanto faltar, o teste falha explicitamente (não é Skip).
        var cs = RequireIntegrationConnection();
        await using var connection = new SqlConnection(cs);
        await connection.OpenAsync();
        var databaseDir = Path.Combine(AppContext.BaseDirectory, "database");
        await SqlBatchRunner.ExecuteCanonicalSchemaAsync(connection, databaseDir);
        await SqlBatchRunner.ExecuteFileAsync(connection, Path.Combine(databaseDir, "Jornada_Seed_Dev.sql"));

        var source = await ProcessProvisionalSourceAsync(connection, cs);
        var model = await ReadModelAsync(connection);
        var runId = Guid.NewGuid();

        await using var tx = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.Serializable);
        try
        {
            await InsertRunAsync(connection, tx, runId, model.ModelId, model.Version,
                source.ObservationId, rawResolved: false, noCandidate: true);

            await using (var insert = connection.CreateCommand())
            {
                insert.Transaction = tx;
                insert.CommandText = """
                    INSERT identidade.linkage_resultado(
                        linkage_run_id,modelo_id,modelo_versao,pessoa_observacao_id,
                        pessoa_uuid_resolvido,melhor_candidato_uuid,score_melhor,
                        segundo_candidato_uuid,score_segundo,margem,status,motivo,calculado_em,
                        resultado_publicacao,pessoa_uuid_publicado,status_publicacao,motivo_publicacao,
                        pessoa_origem_id_publicado,politica_publicacao_versao,universo_referencia,publicado_em)
                    VALUES(
                        @run,@model,@version,@obs,
                        NULL,NULL,0,NULL,NULL,NULL,
                        N'NAO_RESOLVIDO',N'SEM_CANDIDATO_NO_RULESET_BLOCKING',SYSUTCDATETIME(),
                        N'NOVA_IDENTIDADE',@initial,N'RESOLVIDO',N'NOVA_IDENTIDADE_APOS_BUSCA_COMPLETA',
                        @source,N'LINKAGE_PROGRESSIVE_PUBLICATION_V1',N'RUN_COMPLETO_TESTE',SYSUTCDATETIME());
                    """;
                insert.Parameters.AddWithValue("@run", runId);
                insert.Parameters.AddWithValue("@model", model.ModelId);
                insert.Parameters.AddWithValue("@version", model.Version);
                insert.Parameters.AddWithValue("@obs", source.ObservationId);
                insert.Parameters.AddWithValue("@source", source.SourceId);
                insert.Parameters.AddWithValue("@initial", source.InitialUuid);
                await insert.ExecuteNonQueryAsync();
            }

            // Comparar o mesmo snapshot e o mesmo run em cada caminho, sem misturar
            // o evento do escalar na expectativa de um único evento do lote.
            tx.Save("before_scalar");
            long expectedVersion;
            await using (var scalar = connection.CreateCommand())
            {
                scalar.Transaction = tx;
                scalar.CommandText = """
                    DECLARE @v BIGINT;
                    EXEC identidade.sp_publicar_resolucao_progressiva_linkage
                         @linkage_run_id=@run,
                         @pessoa_observacao_id=@obs,
                         @versao_resultado=@v OUTPUT;
                    SELECT @v;
                    """;
                scalar.Parameters.AddWithValue("@run", runId);
                scalar.Parameters.AddWithValue("@obs", source.ObservationId);
                expectedVersion = Convert.ToInt64(
                    await scalar.ExecuteScalarAsync(), System.Globalization.CultureInfo.InvariantCulture);
            }
            tx.Rollback("before_scalar");

            for (var attempt = 0; attempt < 2; attempt++)
            {
                await using var batch = connection.CreateCommand();
                batch.Transaction = tx;
                batch.CommandText = """
                    EXEC identidade.sp_publicar_resolucao_progressiva_linkage_lote
                         @linkage_run_id=@run;
                    """;
                batch.Parameters.AddWithValue("@run", runId);
                await batch.ExecuteNonQueryAsync();
            }

            await using var verify = connection.CreateCommand();
            verify.Transaction = tx;
            verify.CommandText = """
                SELECT p.initial_uuid,p.canonical_uuid,p.estado,p.versao,
                       r.status,r.pessoa_uuid_resolvido,r.motivo,
                       r.resultado_publicacao,r.pessoa_uuid_publicado,r.status_publicacao,
                       r.progressiva_versao,
                       (SELECT COUNT_BIG(*)
                          FROM identidade.pessoa_origem_progressiva_evento e
                         WHERE e.pessoa_origem_id=@source AND e.linkage_run_id=@run),
                       (SELECT TOP(1) e.resultado
                          FROM identidade.pessoa_origem_progressiva_evento e
                         WHERE e.pessoa_origem_id=@source AND e.linkage_run_id=@run)
                FROM identidade.pessoa_origem_progressiva p
                JOIN identidade.linkage_resultado r
                  ON r.linkage_run_id=@run AND r.pessoa_observacao_id=@obs
                WHERE p.pessoa_origem_id=@source;
                """;
            verify.Parameters.AddWithValue("@source", source.SourceId);
            verify.Parameters.AddWithValue("@run", runId);
            verify.Parameters.AddWithValue("@obs", source.ObservationId);
            await using var reader = await verify.ExecuteReaderAsync();
            Assert.That(await reader.ReadAsync(), Is.True);
            Assert.Multiple((Action)(() =>
            {
                Assert.That(reader.GetGuid(0), Is.EqualTo(source.InitialUuid));
                Assert.That(reader.GetGuid(1), Is.EqualTo(source.InitialUuid));
                Assert.That(reader.GetString(2), Is.EqualTo("REFERENCIA"));
                Assert.That(reader.GetInt64(3), Is.EqualTo(expectedVersion),
                    "Lote e escalar devem avançar a mesma versão.");
                Assert.That(reader.GetString(4), Is.EqualTo("NAO_RESOLVIDO"),
                    "O resultado bruto não pode ser sobrescrito.");
                Assert.That(reader.IsDBNull(5), Is.True);
                Assert.That(reader.GetString(6), Is.EqualTo("SEM_CANDIDATO_NO_RULESET_BLOCKING"));
                Assert.That(reader.GetString(7), Is.EqualTo("NOVA_IDENTIDADE"));
                Assert.That(reader.GetGuid(8), Is.EqualTo(source.InitialUuid));
                Assert.That(reader.GetString(9), Is.EqualTo("RESOLVIDO"));
                Assert.That(reader.GetInt64(10), Is.EqualTo(expectedVersion),
                    "O lote deve propagar progressiva_versao ao resultado do run.");
                Assert.That(reader.GetInt64(11), Is.EqualTo(1),
                    "Replay idêntico não cria segundo evento.");
                Assert.That(reader.GetString(12), Is.EqualTo("NOVA_IDENTIDADE"));
            }));
        }
        finally
        {
            await tx.RollbackAsync();
        }
    }

    [Test]
    public async Task Probabilistic_conflict_enters_single_governed_queue_with_auditable_result_context()
    {
        var cs = RequireIntegrationConnection();
        await using var connection = new SqlConnection(cs);
        await connection.OpenAsync();

        var databaseDir = Path.Combine(AppContext.BaseDirectory, "database");
        await SqlBatchRunner.ExecuteCanonicalSchemaAsync(connection, databaseDir);
        await SqlBatchRunner.ExecuteFileAsync(connection, Path.Combine(databaseDir, "Jornada_Seed_Dev.sql"));

        var source = await ReadProvisionalSourceAsync(connection);
        var model = await ReadModelAsync(connection);
        var runId = Guid.NewGuid();
        Guid candidate;
        await using (var candidateCommand = connection.CreateCommand())
        {
            candidateCommand.CommandText = "SELECT TOP(1) pessoa_uuid FROM identidade.pessoa WHERE pessoa_uuid<>@initial ORDER BY pessoa_uuid;";
            candidateCommand.Parameters.AddWithValue("@initial", source.InitialUuid);
            candidate = (Guid)(await candidateCommand.ExecuteScalarAsync()
                ?? throw new InvalidOperationException("Fixture sem candidato alternativo."));
        }

        await using var tx = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.Serializable);
        try
        {
            await InsertRunAsync(connection, tx, runId, model.ModelId, model.Version, source.ObservationId,
                rawResolved: false, noCandidate: false, rawConflict: true);

            long resultId;
            await using (var result = connection.CreateCommand())
            {
                result.Transaction = tx;
                result.CommandText = """
                    INSERT identidade.linkage_resultado(
                        linkage_run_id,modelo_id,modelo_versao,pessoa_observacao_id,
                        pessoa_uuid_resolvido,melhor_candidato_uuid,score_melhor,
                        segundo_candidato_uuid,score_segundo,margem,status,motivo,calculado_em,
                        resultado_publicacao,pessoa_uuid_publicado,status_publicacao,motivo_publicacao,
                        pessoa_origem_id_publicado,politica_publicacao_versao,universo_referencia,publicado_em)
                    VALUES(
                        @run,@model,@version,@obs,
                        NULL,@candidate,0.83000000,NULL,NULL,0.01000000,
                        N'CONFLITO',N'MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE',SYSUTCDATETIME(),
                        N'INDEFINIDA',NULL,N'CONFLITO',N'MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE',
                        @source,N'LINKAGE_PROGRESSIVE_PUBLICATION_V1',N'RUN_COMPLETO_TESTE',SYSUTCDATETIME());
                    SELECT CONVERT(bigint,SCOPE_IDENTITY());
                    """;
                result.Parameters.AddWithValue("@run", runId);
                result.Parameters.AddWithValue("@model", model.ModelId);
                result.Parameters.AddWithValue("@version", model.Version);
                result.Parameters.AddWithValue("@obs", source.ObservationId);
                result.Parameters.AddWithValue("@candidate", candidate);
                result.Parameters.AddWithValue("@source", source.SourceId);
                resultId = Convert.ToInt64(await result.ExecuteScalarAsync(), System.Globalization.CultureInfo.InvariantCulture);
            }

            for (var attempt = 0; attempt < 2; attempt++)
            {
                await using var queue = connection.CreateCommand();
                queue.Transaction = tx;
                queue.CommandText = "EXEC qualidade.sp_registrar_conflitos_linkage_publicados @linkage_run_id=@run_id;";
                queue.Parameters.AddWithValue("@run_id", runId);
                await queue.ExecuteNonQueryAsync();
            }

            await using var verify = connection.CreateCommand();
            verify.Transaction = tx;
            verify.CommandText = """
                SELECT
                    (SELECT COUNT(*) FROM qualidade.divergencia_gestor
                      WHERE pessoa_observacao_id=@obs
                        AND status=N'ABERTA'
                        AND tipo=N'DIVERGENCIA_IDENTIDADE'
                        AND linkage_resultado_id IS NOT NULL) fila,
                    d.linkage_resultado_id,
                    c.linkage_run_id,c.modelo_id,c.modelo_versao,
                    c.melhor_candidato_uuid,c.score_melhor,c.margem,c.raw_status,c.raw_motivo
                FROM qualidade.divergencia_gestor d
                JOIN qualidade.v_divergencia_linkage_contexto c
                  ON c.divergencia_id=d.divergencia_id
                WHERE d.pessoa_observacao_id=@obs
                  AND d.status=N'ABERTA'
                  AND d.linkage_resultado_id IS NOT NULL;
                """;
            verify.Parameters.AddWithValue("@obs", source.ObservationId);
            await using var reader = await verify.ExecuteReaderAsync();
            Assert.That(await reader.ReadAsync(), Is.True);
            Assert.Multiple((Action)(() =>
            {
                Assert.That(reader.GetInt32(0), Is.EqualTo(1), "Replay do mesmo conflito não pode duplicar a fila.");
                Assert.That(reader.GetInt64(1), Is.EqualTo(resultId));
                Assert.That(reader.GetGuid(2), Is.EqualTo(runId));
                Assert.That(reader.GetGuid(3), Is.EqualTo(model.ModelId));
                Assert.That(reader.GetInt32(4), Is.EqualTo(model.Version));
                Assert.That(reader.GetGuid(5), Is.EqualTo(candidate));
                Assert.That(reader.GetDecimal(6), Is.EqualTo(0.83000000m));
                Assert.That(reader.GetDecimal(7), Is.EqualTo(0.01000000m));
                Assert.That(reader.GetString(8), Is.EqualTo("CONFLITO"));
                Assert.That(reader.GetString(9), Is.EqualTo("MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE"));
            }));
        }
        finally
        {
            await tx.RollbackAsync();
        }
    }

    [Test]
    public async Task Batch_skips_the_whole_source_when_its_observation_has_deterministic_precedence()
    {
        var cs = RequireIntegrationConnection();
        await using var connection = new SqlConnection(cs);
        await connection.OpenAsync();

        var databaseDir = Path.Combine(AppContext.BaseDirectory, "database");
        await SqlBatchRunner.ExecuteCanonicalSchemaAsync(connection, databaseDir);
        await SqlBatchRunner.ExecuteFileAsync(connection, Path.Combine(databaseDir, "Jornada_Seed_Dev.sql"));

        long observationId;
        long sourceId;
        Guid deterministicUuid;
        await using (var fixture = connection.CreateCommand())
        {
            fixture.CommandText = """
                SELECT TOP(1) po.pessoa_observacao_id,po.pessoa_origem_id,vf.pessoa_uuid
                FROM silver.pessoa_observacao po
                JOIN identidade.vinculo_fonte vf ON vf.pessoa_observacao_id=po.pessoa_observacao_id
                WHERE po.pessoa_origem_id IS NOT NULL
                  AND vf.ativo=1 AND vf.pessoa_uuid IS NOT NULL
                  AND vf.metodo_resolucao=N'CPF_DETERMINISTICO'
                ORDER BY po.pessoa_observacao_id;
                """;
            await using var reader = await fixture.ExecuteReaderAsync();
            Assert.That(await reader.ReadAsync(), Is.True,
                "Fixture deve conter observação com CPF determinístico ativo.");
            observationId = reader.GetInt64(0);
            sourceId = reader.GetInt64(1);
            deterministicUuid = reader.GetGuid(2);
        }

        var model = await ReadModelAsync(connection);
        var runId = Guid.NewGuid();

        await using var tx = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.Serializable);
        try
        {
            long versionBefore;
            await using (var ensure = connection.CreateCommand())
            {
                ensure.Transaction = tx;
                ensure.CommandText = """
                    DECLARE @ensured TABLE(
                      initial_uuid UNIQUEIDENTIFIER NOT NULL,
                      legacy_pessoa_uuid UNIQUEIDENTIFIER NULL,
                      estado VARCHAR(20) NOT NULL,
                      versao BIGINT NOT NULL);
                    INSERT @ensured
                    EXEC identidade.sp_assegurar_origem_progressiva @pessoa_origem_id=@source;
                    SELECT TOP(1) versao FROM @ensured;
                    """;
                ensure.Parameters.AddWithValue("@source", sourceId);
                versionBefore = Convert.ToInt64(
                    await ensure.ExecuteScalarAsync(), System.Globalization.CultureInfo.InvariantCulture);
            }

            await InsertRunAsync(connection, tx, runId, model.ModelId, model.Version,
                observationId, rawResolved: true, noCandidate: false);
            await using (var insert = connection.CreateCommand())
            {
                insert.Transaction = tx;
                insert.CommandText = """
                    INSERT identidade.linkage_resultado(
                        linkage_run_id,modelo_id,modelo_versao,pessoa_observacao_id,
                        pessoa_uuid_resolvido,melhor_candidato_uuid,score_melhor,
                        segundo_candidato_uuid,score_segundo,margem,status,motivo,calculado_em,
                        resultado_publicacao,pessoa_uuid_publicado,status_publicacao,motivo_publicacao,
                        pessoa_origem_id_publicado,politica_publicacao_versao,universo_referencia,publicado_em)
                    VALUES(
                        @run,@model,@version,@obs,
                        @target,@target,0.97000000,NULL,NULL,NULL,
                        N'RESOLVIDO',NULL,SYSUTCDATETIME(),
                        N'ASSOCIACAO_EXISTENTE',@target,N'RESOLVIDO',N'CANDIDATO_ESTABELECIDO',
                        @source,N'LINKAGE_PROGRESSIVE_PUBLICATION_V1',N'RUN_COMPLETO_TESTE',SYSUTCDATETIME());
                    """;
                insert.Parameters.AddWithValue("@run", runId);
                insert.Parameters.AddWithValue("@model", model.ModelId);
                insert.Parameters.AddWithValue("@version", model.Version);
                insert.Parameters.AddWithValue("@obs", observationId);
                insert.Parameters.AddWithValue("@target", deterministicUuid);
                insert.Parameters.AddWithValue("@source", sourceId);
                await insert.ExecuteNonQueryAsync();
            }

            await using (var batch = connection.CreateCommand())
            {
                batch.Transaction = tx;
                batch.CommandText = """
                    EXEC identidade.sp_publicar_resolucao_progressiva_linkage_lote
                         @linkage_run_id=@run;
                    """;
                batch.Parameters.AddWithValue("@run", runId);
                await batch.ExecuteNonQueryAsync();
            }

            await using var verify = connection.CreateCommand();
            verify.Transaction = tx;
            verify.CommandText = """
                SELECT p.versao,r.progressiva_versao,
                       r.status,r.pessoa_uuid_resolvido,
                       (SELECT COUNT_BIG(*) FROM identidade.pessoa_origem_progressiva_evento e
                         WHERE e.pessoa_origem_id=@source AND e.linkage_run_id=@run)
                FROM identidade.pessoa_origem_progressiva p
                JOIN identidade.linkage_resultado r
                  ON r.linkage_run_id=@run AND r.pessoa_observacao_id=@obs
                WHERE p.pessoa_origem_id=@source;
                """;
            verify.Parameters.AddWithValue("@run", runId);
            verify.Parameters.AddWithValue("@obs", observationId);
            verify.Parameters.AddWithValue("@source", sourceId);
            await using var verifyReader = await verify.ExecuteReaderAsync();
            Assert.That(await verifyReader.ReadAsync(), Is.True);
            Assert.Multiple((Action)(() =>
            {
                Assert.That(verifyReader.GetInt64(0), Is.EqualTo(versionBefore),
                    "O Linkage não pode avançar identidade protegida por CPF.");
                Assert.That(verifyReader.IsDBNull(1), Is.True,
                    "Origem protegida não precisa de progressiva_versao deste run.");
                Assert.That(verifyReader.GetString(2), Is.EqualTo("RESOLVIDO"),
                    "Resultado bruto continua auditável sem virar autoridade.");
                Assert.That(verifyReader.GetGuid(3), Is.EqualTo(deterministicUuid));
                Assert.That(verifyReader.GetInt64(4), Is.Zero,
                    "O lote não pode criar evento probabilístico em origem determinística.");
            }));
        }
        finally
        {
            await tx.RollbackAsync();
        }
    }

    [Test]
    public async Task Partial_provisional_shell_is_visible_in_gold_but_only_reference_receives_available_blocking_keys()
    {
        var cs = RequireIntegrationConnection();
        await using var connection = new SqlConnection(cs);
        await connection.OpenAsync();

        var databaseDir = Path.Combine(AppContext.BaseDirectory, "database");
        await SqlBatchRunner.ExecuteCanonicalSchemaAsync(connection, databaseDir);
        await SqlBatchRunner.ExecuteFileAsync(connection, Path.Combine(databaseDir, "Jornada_Seed_Dev.sql"));

        var source = await ReadProvisionalSourceAsync(connection);
        await using var tx = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.Serializable);
        try
        {
            await using (var partial = connection.CreateCommand())
            {
                partial.Transaction = tx;
                partial.CommandText = """
                    UPDATE silver.pessoa_observacao
                       SET nome_completo=N'Maria Parcial',
                           nome_cmp=N'MARIA PARCIAL',
                           data_nascimento=NULL,
                           nome_mae=NULL,
                           nome_mae_cmp=NULL
                     WHERE pessoa_origem_id=@source;

                    EXEC identidade.sp_recompor_gold_pessoa @pessoa_uuid=@initial;
                    """;
                partial.Parameters.AddWithValue("@source", source.SourceId);
                partial.Parameters.AddWithValue("@initial", source.InitialUuid);
                await partial.ExecuteNonQueryAsync();
            }

            await BlockingProjectionPersistence.RefreshSqlServerAsync(
                connection, tx, source.InitialUuid, CancellationToken.None);

            await using (var provisional = connection.CreateCommand())
            {
                provisional.Transaction = tx;
                provisional.CommandText = """
                    SELECT g.estado_identidade,g.completude_nucleo,g.nome_completo,
                           g.data_nascimento,g.nome_mae,
                           (SELECT COUNT(*) FROM identidade.blocking_chave b WHERE b.pessoa_uuid=g.pessoa_uuid)
                    FROM gold.pessoa g
                    WHERE g.pessoa_uuid=@initial;
                    """;
                provisional.Parameters.AddWithValue("@initial", source.InitialUuid);
                await using var reader = await provisional.ExecuteReaderAsync();
                Assert.That(await reader.ReadAsync(), Is.True, "A casca progressiva deve existir na Gold mesmo com núcleo parcial.");
                Assert.Multiple((Action)(() =>
                {
                    Assert.That(reader.GetString(0), Is.EqualTo("PROVISORIA"));
                    Assert.That(reader.GetString(1), Is.EqualTo("PARCIAL"));
                    Assert.That(reader.GetString(2), Is.EqualTo("Maria Parcial"));
                    Assert.That(reader.IsDBNull(3), Is.True);
                    Assert.That(reader.IsDBNull(4), Is.True);
                    Assert.That(reader.GetInt32(5), Is.Zero,
                        "PROVISORIA não pode contaminar o corpus de candidate generation.");
                }));
            }

            await using (var promote = connection.CreateCommand())
            {
                promote.Transaction = tx;
                promote.CommandText = """
                    DECLARE @v BIGINT;
                    EXEC identidade.sp_publicar_referencia_progressiva_deterministica
                         @pessoa_origem_id=@source,
                         @canonical_uuid=@initial,
                         @evidencia_referencia=N'TESTE_GOLD_PROGRESSIVA_PARCIAL',
                         @politica_versao=N'TEST_GOLD_PROGRESSIVA_V1',
                         @versao_resultado=@v OUTPUT;
                    EXEC identidade.sp_recompor_gold_pessoa @pessoa_uuid=@initial;
                    """;
                promote.Parameters.AddWithValue("@source", source.SourceId);
                promote.Parameters.AddWithValue("@initial", source.InitialUuid);
                await promote.ExecuteNonQueryAsync();
            }

            await BlockingProjectionPersistence.RefreshSqlServerAsync(
                connection, tx, source.InitialUuid, CancellationToken.None);

            await using var reference = connection.CreateCommand();
            reference.Transaction = tx;
            reference.CommandText = """
                SELECT g.estado_identidade,g.completude_nucleo,
                       (SELECT COUNT(*) FROM identidade.blocking_chave b WHERE b.pessoa_uuid=g.pessoa_uuid) total_keys,
                       (SELECT COUNT(*) FROM identidade.blocking_chave b
                         WHERE b.pessoa_uuid=g.pessoa_uuid
                           AND b.atributo IN(N'birth_day',N'birth_month',N'birth_year')) birth_keys
                FROM gold.pessoa g
                WHERE g.pessoa_uuid=@initial;
                """;
            reference.Parameters.AddWithValue("@initial", source.InitialUuid);
            await using var referenceReader = await reference.ExecuteReaderAsync();
            Assert.That(await referenceReader.ReadAsync(), Is.True);
            Assert.Multiple((Action)(() =>
            {
                Assert.That(referenceReader.GetString(0), Is.EqualTo("REFERENCIA"));
                Assert.That(referenceReader.GetString(1), Is.EqualTo("PARCIAL"),
                    "Resolver identidade não deve fabricar completude cadastral.");
                Assert.That(referenceReader.GetInt32(2), Is.GreaterThan(0),
                    "A referência deve projetar chaves derivadas do nome disponível.");
                Assert.That(referenceReader.GetInt32(3), Is.Zero,
                    "Data ausente não pode gerar chaves de nascimento sintéticas.");
            }));
        }
        finally
        {
            await tx.RollbackAsync();
        }
    }

    [Test]
    public async Task Existing_established_target_is_associated_without_using_initial_uuid_as_score_evidence()
    {
        var cs = RequireIntegrationConnection();
        await using var connection = new SqlConnection(cs);
        await connection.OpenAsync();

        var databaseDir = Path.Combine(AppContext.BaseDirectory, "database");
        await SqlBatchRunner.ExecuteCanonicalSchemaAsync(connection, databaseDir);
        await SqlBatchRunner.ExecuteFileAsync(connection, Path.Combine(databaseDir, "Jornada_Seed_Dev.sql"));

        var source = await ProcessProvisionalSourceAsync(connection, cs);
        var model = await ReadModelAsync(connection);
        var target = await ReserveSeededAnchorAsync(connection);
        var runId = Guid.NewGuid();
        await using var tx = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.Serializable);
        try
        {
            await PublishAssociationAsync(connection, tx, runId, model, source, target);

            await using var verify = connection.CreateCommand();
            verify.Transaction = tx;
            verify.CommandText = """
                SELECT p.initial_uuid,p.canonical_uuid,p.estado,
                       r.pessoa_uuid_resolvido,r.score_melhor,r.pessoa_uuid_publicado,
                       e.resultado,e.target_uuid
                FROM identidade.pessoa_origem_progressiva p
                JOIN identidade.linkage_resultado r ON r.linkage_run_id=@run AND r.pessoa_observacao_id=@obs
                JOIN identidade.pessoa_origem_progressiva_evento e
                  ON e.pessoa_origem_id=p.pessoa_origem_id AND e.linkage_run_id=@run
                WHERE p.pessoa_origem_id=@source;
                """;
            verify.Parameters.AddWithValue("@run", runId);
            verify.Parameters.AddWithValue("@obs", source.ObservationId);
            verify.Parameters.AddWithValue("@source", source.SourceId);
            await using var reader = await verify.ExecuteReaderAsync();
            Assert.That(await reader.ReadAsync(), Is.True);
            Assert.Multiple((Action)(() =>
            {
                Assert.That(reader.GetGuid(0), Is.EqualTo(source.InitialUuid));
                Assert.That(reader.GetGuid(1), Is.EqualTo(target));
                Assert.That(reader.GetString(2), Is.EqualTo("REFERENCIA"));
                Assert.That(reader.GetGuid(3), Is.EqualTo(target), "Resultado bruto continua apontando o candidato do scorer.");
                Assert.That(reader.GetDecimal(4), Is.EqualTo(0.99000000m), "Score bruto permanece independente do initial_uuid.");
                Assert.That(reader.GetGuid(5), Is.EqualTo(target));
                Assert.That(reader.GetString(6), Is.EqualTo("ASSOCIACAO_EXISTENTE"));
                Assert.That(reader.GetGuid(7), Is.EqualTo(target));
            }));
        }
        finally
        {
            await tx.RollbackAsync();
        }
    }

    [Test]
    public async Task New_cpf_separates_a_source_from_an_existing_probabilistic_association_and_preserves_the_raw_decision()
    {
        var cs = RequireIntegrationConnection();
        await using var db = new SqlConnection(cs);
        await db.OpenAsync();
        var schema = Path.Combine(AppContext.BaseDirectory, "database");
        await SqlBatchRunner.ExecuteCanonicalSchemaAsync(db, schema);
        await SqlBatchRunner.ExecuteFileAsync(db, Path.Combine(schema, "Jornada_Seed_Dev.sql"));

        var source = await ProcessProvisionalSourceAsync(db, cs);
        var prefix = FormattableString.Invariant($"8{source.SourceId % 100000000:D8}");
        var newCpf = Enumerable.Range(0, 100).Select(n => FormattableString.Invariant($"{prefix}{n:D2}"))
            .Single(value => Jornada.Contracts.CpfRules.NormalizeAndValidate(value) is not null);
        var model = await ReadModelAsync(db);
        var oldTarget = await ReserveSeededAnchorAsync(db);
        using var read = db.CreateCommand();
        read.CommandText = """
            SELECT po.codigo_pessoa_origem,l.entrega_id,po.source_as_of,
                (SELECT COUNT(*) FROM identidade.cpf_ancora WHERE cpf=@newCpf)
            FROM silver.pessoa_observacao po
            JOIN ingestao.lote l ON l.lote_id=po.lote_id
            WHERE po.pessoa_observacao_id=@obs;
            """;
        read.Parameters.AddWithValue("@newCpf", newCpf);
        read.Parameters.AddWithValue("@obs", source.ObservationId);
        Guid previous;
        string code;
        DateTimeOffset date;
        await using (var row = await read.ExecuteReaderAsync())
        {
            Assert.That(await row.ReadAsync(), Is.True);
            code = row.GetString(0);
            previous = row.GetGuid(1);
            date = row.GetDateTimeOffset(2).AddDays(1);
            Assert.That(row.GetInt32(3), Is.Zero, "The correction introduces a new CPF");
        }
        var run = Guid.NewGuid();
        await using (var tx = (SqlTransaction)await db.BeginTransactionAsync(IsolationLevel.Serializable))
        {
            await PublishAssociationAsync(db, tx, run, model, source, oldTarget);
            using var published = db.CreateCommand();
            published.Transaction = tx;
            published.CommandText = """
                UPDATE identidade.linkage_run SET status=N'PUBLICADO',publicado_em=SYSDATETIMEOFFSET(),
                    finalizado_em=SYSDATETIMEOFFSET() WHERE linkage_run_id=@run;
                SELECT pessoa_uuid FROM identidade.v_vinculo_corrente WHERE pessoa_observacao_id=@obs;
                """;
            published.Parameters.AddWithValue("@run", run);
            published.Parameters.AddWithValue("@obs", source.ObservationId);
            Assert.That(await published.ExecuteScalarAsync(), Is.EqualTo(oldTarget));
            await tx.CommitAsync();
        }

        var repo = ProcessorRepositoryTests.CreateRepository(cs);
        var delivery = await ProcessorRepositoryTests.CreatePendingFactualBatchCloneAsync(cs, code + "-CPF",
            date, templateDelivery: previous);
        var lot = await repo.ReserveNextAsync(code, TimeSpan.FromMinutes(2), delivery, default)
            ?? throw new InvalidOperationException("CPF_ORIGEM_LOTE_INDISPONIVEL");
        var person = new Jornada.Processor.Worker.ParsedPerson(date, code, code, new string('e',64), null,
            newCpf, null, "Outro nome", new DateOnly(1972,3,1), "Outra mae", [], []);
        var manifest = new Jornada.Contracts.IngestionPackageManifest(2,lot.PessoaSchemaVersao,lot.CodigoSistemaOrigem,
            lot.Natureza,lot.CodigoTipo,lot.TipoVersao,date);
        await repo.PersistValidatedAsync(lot,new Jornada.Processor.Worker.ParsedPackage(manifest,[person],[]),default);

        using var verify = db.CreateCommand();
        verify.CommandText = """
            SELECT r.pessoa_uuid_resolvido,r.pessoa_uuid_publicado,r.score_melhor,a.pessoa_uuid,
                (SELECT COUNT(*) FROM silver.pessoa_observacao po JOIN identidade.v_vinculo_corrente v
                    ON v.pessoa_observacao_id=po.pessoa_observacao_id
                 WHERE po.pessoa_origem_id=@origin AND v.pessoa_uuid=a.pessoa_uuid),
                (SELECT COUNT(*) FROM identidade.reancoragem_cpf_origem e
                 WHERE e.uuid_anterior=@old AND e.uuid_destino=a.pessoa_uuid AND e.lote_id=@lot),
                (SELECT COUNT(*) FROM identidade.cpf_ancora WHERE pessoa_uuid=@old)
            FROM identidade.linkage_resultado r CROSS JOIN identidade.cpf_ancora a
            WHERE r.linkage_run_id=@run AND r.pessoa_observacao_id=@obs AND a.cpf=@cpf;
            """;
        verify.Parameters.AddWithValue("@origin", source.SourceId);
        verify.Parameters.AddWithValue("@old", oldTarget);
        verify.Parameters.AddWithValue("@lot", lot.LoteId);
        verify.Parameters.AddWithValue("@obs", source.ObservationId);
        verify.Parameters.AddWithValue("@run", run);
        verify.Parameters.AddWithValue("@cpf", newCpf);
        await using var result = await verify.ExecuteReaderAsync();
        Assert.That(await result.ReadAsync(), Is.True);
        Assert.That(result.GetGuid(0), Is.EqualTo(oldTarget));
        Assert.That(result.GetGuid(1), Is.EqualTo(oldTarget));
        Assert.That(result.GetDecimal(2), Is.EqualTo(.99m));
        Assert.That(result.GetGuid(3), Is.Not.EqualTo(oldTarget));
        Assert.That(result.GetInt32(4), Is.EqualTo(2), "Both versions move to the new CPF");
        Assert.That(result.GetInt32(5), Is.EqualTo(1));
        Assert.That(result.GetInt32(6), Is.EqualTo(1), "The original person's CPF anchor is preserved");
    }

    private static async Task<Guid> ReserveSeededAnchorAsync(SqlConnection db)
    {
        using var command = db.CreateCommand();
        command.CommandText = """
            DECLARE @cpf char(11)='11144477735',@uuid uniqueidentifier,@anchor uniqueidentifier;
            SELECT @uuid=pessoa_uuid FROM identidade.identity_map
                WHERE tipo='CPF' AND identificador=@cpf AND vigencia_fim IS NULL;
            IF @uuid IS NULL THROW 51000,'CPF sintetico ausente na seed de integracao.',1;
            BEGIN TRANSACTION;
            EXEC identidade.sp_reservar_cpf_ancora @cpf=@cpf,@pessoa_uuid=@uuid,@uuid_resultado=@anchor OUTPUT;
            COMMIT;
            SELECT @anchor;
            """;
        return (Guid)(await command.ExecuteScalarAsync() ?? throw new InvalidOperationException("CPF sem ancora."));
    }

    private static async Task PublishAssociationAsync(SqlConnection connection, SqlTransaction tx, Guid runId,
        ModelFixture model, SourceFixture source, Guid target)
    {
        await InsertRunAsync(connection, tx, runId, model.ModelId, model.Version, source.ObservationId,
            rawResolved: true, noCandidate: false);

        await using (var result = connection.CreateCommand())
        {
            result.Transaction = tx;
            result.CommandText = """
                INSERT identidade.linkage_resultado(
                    linkage_run_id,modelo_id,modelo_versao,pessoa_observacao_id,
                    pessoa_uuid_resolvido,melhor_candidato_uuid,score_melhor,segundo_candidato_uuid,score_segundo,margem,
                    status,motivo,calculado_em,
                    resultado_publicacao,pessoa_uuid_publicado,status_publicacao,motivo_publicacao,
                    pessoa_origem_id_publicado,politica_publicacao_versao,universo_referencia,publicado_em)
                VALUES(
                    @run,@model,@version,@obs,
                    @target,@target,0.99000000,NULL,NULL,NULL,
                    N'RESOLVIDO',NULL,SYSUTCDATETIME(),
                    N'ASSOCIACAO_EXISTENTE',@target,N'RESOLVIDO',N'ASSOCIACAO_EXISTENTE_LINKAGE',
                    @source,N'LINKAGE_PROGRESSIVE_PUBLICATION_V1',N'RUN_COMPLETO_TESTE',SYSUTCDATETIME());
                """;
            result.Parameters.AddWithValue("@run", runId);
            result.Parameters.AddWithValue("@model", model.ModelId);
            result.Parameters.AddWithValue("@version", model.Version);
            result.Parameters.AddWithValue("@obs", source.ObservationId);
            result.Parameters.AddWithValue("@target", target);
            result.Parameters.AddWithValue("@source", source.SourceId);
            await result.ExecuteNonQueryAsync();
        }

        await using (var publish = connection.CreateCommand())
        {
            publish.Transaction = tx;
            publish.CommandText = """
                DECLARE @v BIGINT;
                EXEC identidade.sp_publicar_resolucao_progressiva_linkage
                     @linkage_run_id=@run,
                     @pessoa_observacao_id=@obs,
                     @versao_resultado=@v OUTPUT;
                """;
            publish.Parameters.AddWithValue("@run", runId);
            publish.Parameters.AddWithValue("@obs", source.ObservationId);
            await publish.ExecuteNonQueryAsync();
        }
    }

    private static async Task InsertRunAsync(
        SqlConnection connection, SqlTransaction tx, Guid runId, Guid modelId, int modelVersion,
        long observationId, bool rawResolved, bool noCandidate, bool rawConflict = false)
    {
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        command.CommandText = """
            INSERT identidade.linkage_run(
                linkage_run_id,modelo_id,modelo_versao,tipo_run,status,
                pessoa_observacao_id_filtro,limite_solicitado,escopo_json,batch_size,max_parallelism,
                pessoa_observacao_id_high_watermark,registros_elegiveis,avaliados,resolvidos,nao_resolvidos,conflitos,
                sem_candidato_no_bloco,solicitado_por,motivo,correlation_id,iniciado_em)
            VALUES(
                @run,@model,@version,N'ON_DEMAND',N'PREPARANDO',
                @obs,1,N'{"test":"progressive-publication"}',1,1,
                @obs,0,0,0,0,0,0,
                N'CI',N'progressive publication integration',NEWID(),SYSUTCDATETIME());

            INSERT identidade.linkage_run_item(linkage_run_id,pessoa_observacao_id)
            VALUES(@run,@obs);
            EXEC identidade.sp_capturar_vigencia_cadastral_linkage @run=@run;

            UPDATE identidade.linkage_run
               SET status=N'EXECUTANDO',
                   registros_elegiveis=1,
                   avaliados=1,
                   resolvidos=@resolved,
                   nao_resolvidos=@unresolved,
                   conflitos=@conflicts,
                   sem_candidato_no_bloco=@no_candidate
             WHERE linkage_run_id=@run;


            """;
        command.Parameters.AddWithValue("@run", runId);
        command.Parameters.AddWithValue("@model", modelId);
        command.Parameters.AddWithValue("@version", modelVersion);
        command.Parameters.AddWithValue("@obs", observationId);
        command.Parameters.AddWithValue("@resolved", rawResolved ? 1 : 0);
        command.Parameters.AddWithValue("@unresolved", rawResolved || rawConflict ? 0 : 1);
        command.Parameters.AddWithValue("@conflicts", rawConflict ? 1 : 0);
        command.Parameters.AddWithValue("@no_candidate", noCandidate ? 1 : 0);
        await command.ExecuteNonQueryAsync();
    }

    internal static async Task<SourceFixture> ProcessProvisionalSourceAsync(SqlConnection connection, string cs)
    {
        var key = "PUBLICACAO-" + Guid.NewGuid().ToString("N");
        var deliveryId = await ProcessorRepositoryTests.CreatePendingFactualBatchCloneAsync(cs, key, isolatedSystem: true);
        var repository = ProcessorRepositoryTests.CreateRepository(cs);
        var batch = await repository.ReserveNextAsync(key, TimeSpan.FromMinutes(2), deliveryId, CancellationToken.None)
            ?? throw new InvalidOperationException("Lote de Pessoa ausente.");
        var person = new Jornada.Processor.Worker.ParsedPerson(
            batch.DataReferencia, key, key, new string('a', 64), null, null, "SEM_CPF", "Pessoa Teste",
            new DateOnly(1980, 1, 1), "Mae Teste", [], []);
        var manifest = new Jornada.Contracts.IngestionPackageManifest(2, batch.PessoaSchemaVersao,
            batch.CodigoSistemaOrigem, batch.Natureza, batch.CodigoTipo, batch.TipoVersao, batch.DataReferencia);
        await repository.PersistValidatedAsync(batch, new Jornada.Processor.Worker.ParsedPackage(manifest, [person], []), CancellationToken.None);
        using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT o.pessoa_observacao_id,o.pessoa_origem_id,p.initial_uuid
            FROM silver.pessoa_observacao o
            JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=o.pessoa_origem_id
            WHERE o.lote_id=@batch AND o.id_pessoa_entrega=@key AND p.estado=N'PROVISORIA';
            """;
        command.Parameters.AddWithValue("@batch", batch.LoteId);
        command.Parameters.AddWithValue("@key", key);
        await using var read = await command.ExecuteReaderAsync();
        if (!await read.ReadAsync()) throw new InvalidOperationException("Pessoa processada sem origem provisória.");
        return new SourceFixture(read.GetInt64(0), read.GetInt64(1), read.GetGuid(2));
    }

    private static async Task<SourceFixture> ReadProvisionalSourceAsync(SqlConnection connection)
    {
        await using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT TOP(1) po.pessoa_observacao_id,po.pessoa_origem_id,p.initial_uuid
            FROM silver.pessoa_observacao po
            JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=po.pessoa_origem_id
            WHERE po.pessoa_origem_id IS NOT NULL
              AND po.cpf IS NULL
              AND p.estado=N'PROVISORIA'
            ORDER BY po.pessoa_observacao_id DESC;
            """;
        await using var reader = await command.ExecuteReaderAsync();
        if (!await reader.ReadAsync())
            throw new InvalidOperationException("Fixture sem origem persistente PROVISORIA e sem CPF.");
        return new SourceFixture(reader.GetInt64(0), reader.GetInt64(1), reader.GetGuid(2));
    }

    private static async Task<ModelFixture> ReadModelAsync(SqlConnection connection)
    {
        await using var command = connection.CreateCommand();
        command.CommandText = "SELECT TOP(1) modelo_id,versao FROM identidade.modelo_linkage ORDER BY CASE WHEN status=N'ATIVO' THEN 0 ELSE 1 END,versao DESC;";
        await using var reader = await command.ExecuteReaderAsync();
        if (!await reader.ReadAsync())
            throw new InvalidOperationException("Fixture sem modelo de Linkage.");
        return new ModelFixture(reader.GetGuid(0), reader.GetInt32(1));
    }

    private static string RequireIntegrationConnection()
    {
        var connectionString = Environment.GetEnvironmentVariable("JORNADA_TEST_SQL_CONNECTION");
        if (string.IsNullOrWhiteSpace(connectionString))
            Assert.Ignore("Defina JORNADA_TEST_SQL_CONNECTION para executar testes SQL Server.");

        var db = new SqlConnectionStringBuilder(connectionString!).InitialCatalog ?? string.Empty;
        if (!db.Contains("test", StringComparison.OrdinalIgnoreCase)
            && !db.Contains("dev", StringComparison.OrdinalIgnoreCase)
            && !db.Contains("local", StringComparison.OrdinalIgnoreCase))
            Assert.Fail("Banco de integração deve conter Test, Dev ou Local.");

        return connectionString!;
    }

    internal sealed record SourceFixture(long ObservationId,long SourceId,Guid InitialUuid);
    private sealed record ModelFixture(Guid ModelId,int Version);
}
