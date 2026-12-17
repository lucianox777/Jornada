using System.Data;
using Jornada.Contracts;
using Microsoft.Data.SqlClient;

namespace Jornada.Processor.Worker;

internal sealed partial class SqlProcessorRepository
{
    public async Task PersistValidatedAsync(ReservedBatch batch, ParsedPackage package, CancellationToken ct)
    {
        await using var connection = await connections.OpenAsync(ct);

        // PROCESSANDO é publicado ANTES da transação longa. Silver/item_processado
        // referenciam Lote por FK e podem manter shared locks até o commit; o heartbeat
        // é persistido na tabela independente ingestao.lote_heartbeat.
        await using (var transition = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.ReadCommitted, ct))
        {
            try
            {
                await SetProcessingAsync(connection, transition, batch, ct);
                await transition.CommitAsync(ct);
            }
            catch
            {
                if (transition.Connection is not null)
                    await transition.RollbackAsync(CancellationToken.None);
                throw;
            }
        }

        await using var tx = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.Serializable, ct);
        try
        {
            var peopleByDeliveryId = new Dictionary<string, ProcessedPerson>(StringComparer.Ordinal);

            foreach (var person in package.Pessoas)
            {
                var processed = await PersistPersonAsync(connection, tx, batch, package.Manifest, person, ct);
                peopleByDeliveryId[person.IdPessoaEntrega] = processed;
            }

            foreach (var fact in package.Registros)
            {
                if (!peopleByDeliveryId.TryGetValue(fact.IdPessoaEntrega, out var person))
                    throw new InvalidDataException($"Pessoa da entrega não encontrada para registro: {fact.IdPessoaEntrega}.");
                await PersistFactAsync(connection, tx, batch, person, fact, ct);
            }

            await using (var finish = connection.CreateCommand())
            {
                finish.Transaction = tx;
                finish.CommandText = """
                    UPDATE ingestao.lote
                       SET qtd_pessoas=@qtd_pessoas,qtd_registros=@qtd_registros,status='PROCESSADO',erro_codigo=NULL,
                           lease_id=NULL,lease_owner=NULL,lease_adquirido_em=NULL,lease_expira_em=NULL,heartbeat_em=NULL,
                           proxima_tentativa_em=NULL,atualizado_em=SYSUTCDATETIME()
                     WHERE lote_id=@lote_id AND lease_id=@lease_id AND lease_owner=@lease_owner
                       AND EXISTS(
                          SELECT 1 FROM ingestao.lote_heartbeat h
                          WHERE h.lote_id=@lote_id AND h.lease_id=@lease_id
                            AND h.lease_owner=@lease_owner AND h.lease_expira_em>=SYSUTCDATETIME()
                       );
                    IF @@ROWCOUNT<>1 THROW 51022,'Lease perdido antes da publicação final do lote.',1;
                    DELETE FROM ingestao.lote_heartbeat WHERE lote_id=@lote_id AND lease_id=@lease_id;
                    EXEC ingestao.sp_recalcular_entrega @entrega_id=@entrega_id;
                    """;
                finish.Parameters.AddWithValue("@qtd_pessoas", package.Pessoas.Count);
                finish.Parameters.AddWithValue("@qtd_registros", package.Registros.Count);
                finish.Parameters.AddWithValue("@lote_id", batch.LoteId);
                finish.Parameters.AddWithValue("@lease_id", batch.LeaseId);
                finish.Parameters.Add(new SqlParameter("@lease_owner", SqlDbType.NVarChar, 200) { Value = batch.LeaseOwner });
                finish.Parameters.AddWithValue("@entrega_id", batch.EntregaId);
                await finish.ExecuteNonQueryAsync(ct);
            }
            await tx.CommitAsync(ct);
        }
        catch
        {
            if (tx.Connection is not null) await tx.RollbackAsync(CancellationToken.None);
            throw;
        }
        finally { firstCpf2099?.EndPackage(tx); }
    }

    private async Task<ProcessedPerson> PersistPersonAsync(
        SqlConnection connection,
        SqlTransaction tx,
        ReservedBatch batch,
        IngestionPackageManifest manifest,
        ParsedPerson person,
        CancellationToken ct)
    {
        var deliveryObservation = await GetDeliveryPersonObservationAsync(
            connection, tx, batch.LoteId, person.IdPessoaEntrega, ct);
        if (deliveryObservation is not null)
        {
            if (!string.Equals(deliveryObservation.ConteudoHash, person.ConteudoHash, StringComparison.Ordinal))
                throw new InvalidDataException($"idPessoaEntrega {person.IdPessoaEntrega} já foi persistido neste lote com conteúdo diferente.");

            var replayed = await LoadProcessedPersonAsync(connection, tx, deliveryObservation.ObservationId, ct);
            await RecordProcessedItemAsync(
                connection, tx, batch, "PESSOA", replayed.PessoaOrigemId, null, person.IdPessoaEntrega,
                "RETRANSMITIDO", deliveryObservation.VersaoInterna, person.ConteudoHash, ct, person.DataReferenciaCadastral);
            await RefreshGoldRepresentationsAsync(connection, tx, replayed.PessoaOrigemId, replayed.PessoaUuid, ct);
            return replayed;
        }

        var identifiers = person.Identificadores ?? Array.Empty<ParsedPersonIdentifier>();
        var origin = await ResolvePersonOriginAsync(
            connection, tx, batch.SistemaOrigemId, person.CodigoPessoaOrigem,
            manifest.CodigoBasePessoaOrigem, identifiers, ct);
        long? pessoaOrigemId = origin?.PessoaOrigemId;
        var (matchingVersion, lastAllocated) = pessoaOrigemId.HasValue
            ? await FindPersonVersionByContentAsync(connection, tx, pessoaOrigemId.Value, person.ConteudoHash, ct)
            : (null, 0);
        if (matchingVersion is not null && pessoaOrigemId.HasValue)
        {
            await TouchPersonOriginAsync(connection, tx, pessoaOrigemId.Value, person.DataReferenciaCadastral, ct);
            await RecordProcessedItemAsync(connection, tx, batch, "PESSOA", pessoaOrigemId, null,
                person.IdPessoaEntrega,
                "RETRANSMITIDO", matchingVersion.VersaoInterna, person.ConteudoHash, ct, person.DataReferenciaCadastral);
            if (person.Cpf is not null)
                await ApplyCurrentSourceCpfAsync(connection, tx, pessoaOrigemId.Value, matchingVersion.ObservationId, batch.LoteId, ct);
            var retransmitted = await LoadProcessedPersonAsync(connection, tx, matchingVersion.ObservationId, ct);
            await RefreshGoldRepresentationsAsync(connection, tx, retransmitted.PessoaOrigemId, retransmitted.PessoaUuid, ct,
                person.Cpf is null ? null : (batch.LoteId, matchingVersion.ObservationId));
            return retransmitted;
        }

        var internalVersion = checked(lastAllocated + 1);
        var nomeCmp = IdentityComparison.NormalizeText(person.NomeCompleto);
        var maeCmp = IdentityComparison.NormalizeText(person.NomeMae);
        long observationId;
        await using (var insert = connection.CreateCommand())
        {
            insert.Transaction = tx;
            insert.CommandText = """
                INSERT silver.pessoa_observacao(
                    pessoa_origem_id,lote_id,id_pessoa_entrega,gestor_id,codigo_pessoa_origem,versao_interna,conteudo_hash,
                    cpf,cpf_ausente_motivo,nome_completo,nome_cmp,data_nascimento,nome_mae,nome_mae_cmp,source_as_of)
                OUTPUT INSERTED.pessoa_observacao_id
                VALUES(@pessoa_origem_id,@lote_id,@id_pessoa_entrega,@gestor_id,@codigo,@versao,@hash,
                       @cpf,@cpf_motivo,@nome,@nome_cmp,@nascimento,@mae,@mae_cmp,@source_as_of);
                """;
            insert.Parameters.Add(new SqlParameter("@pessoa_origem_id", SqlDbType.BigInt) { Value = (object?)pessoaOrigemId ?? DBNull.Value });
            insert.Parameters.AddWithValue("@lote_id", batch.LoteId);
            insert.Parameters.Add(new SqlParameter("@id_pessoa_entrega", SqlDbType.NVarChar, 120) { Value = person.IdPessoaEntrega });
            insert.Parameters.AddWithValue("@gestor_id", batch.GestorId);
            AddNullable(insert, "@codigo", SqlDbType.NVarChar, 255, person.CodigoPessoaOrigem);
            insert.Parameters.AddWithValue("@versao", internalVersion);
            insert.Parameters.Add(new SqlParameter("@hash", SqlDbType.Char, 64) { Value = person.ConteudoHash });
            AddNullable(insert, "@cpf", SqlDbType.Char, 11, person.Cpf);
            AddNullable(insert, "@cpf_motivo", SqlDbType.NVarChar, 50, person.CpfAusenteMotivo);
            AddNullable(insert, "@nome", SqlDbType.NVarChar, 500, person.NomeCompleto);
            AddNullable(insert, "@nome_cmp", SqlDbType.NVarChar, 500, nomeCmp);
            AddNullableDate(insert, "@nascimento", person.DataNascimento);
            AddNullable(insert, "@mae", SqlDbType.NVarChar, 500, person.NomeMae);
            AddNullable(insert, "@mae_cmp", SqlDbType.NVarChar, 500, maeCmp);
            insert.Parameters.AddWithValue("@source_as_of", person.DataReferenciaCadastral);
            observationId = Convert.ToInt64(await insert.ExecuteScalarAsync(ct), System.Globalization.CultureInfo.InvariantCulture);
        }

        Guid? uuid = null;
        ResolutionStatus resolutionStatus;
        ResolutionMethod resolutionMethod;
        string? resolutionReason = null;
        var jornadaUuid = await ResolveJornadaUuidAsync(connection, tx, identifiers, ct);
        var cpf = string.IsNullOrWhiteSpace(person.Cpf) ? null : CpfRules.NormalizeAndValidate(person.Cpf);
        if (!string.IsNullOrWhiteSpace(person.Cpf) && cpf is null)
        {
            resolutionStatus = ResolutionStatus.CONFLITO;
            resolutionMethod = ResolutionMethod.CPF_DETERMINISTICO;
            resolutionReason = CpfRules.StructurallyInvalidReason;
        }
        else if (cpf is not null)
        {
            var identity = await SqlIdentityMapRepository.ResolveOrCreateByCpfAsync(
                connection, tx, cpf,
                new IdentityCore(person.NomeCompleto, person.DataNascimento, person.NomeMae),
                batch.GestorId, person.CodigoPessoaOrigem, ct, firstCpf2099, observationId);
            uuid = identity.PessoaUuid;
            resolutionStatus = identity.Status;
            resolutionMethod = identity.MetodoResolucao;
            resolutionReason = identity.Motivo;
        }
        else if (jornadaUuid?.Canonico is Guid canonicalUuid)
        {
            uuid = canonicalUuid;
            resolutionStatus = ResolutionStatus.RESOLVIDO;
            resolutionMethod = ResolutionMethod.UUID_JORNADA_RETROALIMENTACAO;
            resolutionReason = jornadaUuid.Recebido == canonicalUuid
                ? "UUID_JORNADA_CONFIRMADO"
                : "UUID_JORNADA_REDIRECIONADO";
        }
        else if (jornadaUuid is not null)
        {
            resolutionStatus = ResolutionStatus.CONFLITO;
            resolutionMethod = ResolutionMethod.UUID_JORNADA_RETROALIMENTACAO;
            resolutionReason = "UUID_JORNADA_DESCONHECIDO";
        }
        else
        {
            resolutionStatus = ResolutionStatus.NAO_RESOLVIDO;
            resolutionMethod = ResolutionMethod.PENDENTE_PROBABILISTICO;
            resolutionReason = "AGUARDA_LINKAGE_SOB_DEMANDA";
        }

        await RecordProcessedItemAsync(connection, tx, batch, "PESSOA", pessoaOrigemId, null,
            person.IdPessoaEntrega,
            lastAllocated == 0 ? "INCLUIDO" : "VERSIONADO", internalVersion, person.ConteudoHash, ct, person.DataReferenciaCadastral);

        await PersistPersonIdentifiersAsync(connection, tx, observationId, identifiers, origin, jornadaUuid, ct);

        await using (var link = connection.CreateCommand())
        {
            link.Transaction = tx;
            link.CommandText = """
                INSERT identidade.vinculo_fonte(
                    pessoa_observacao_id,pessoa_uuid,metodo_resolucao,score,status,modelo_id,ativo,resolvido_em,motivo)
                VALUES(@obs,@uuid,@metodo,NULL,@status,NULL,1,@resolvido_em,@motivo);
                """;
            link.Parameters.AddWithValue("@obs", observationId);
            link.Parameters.Add(new SqlParameter("@uuid", SqlDbType.UniqueIdentifier) { Value = (object?)uuid ?? DBNull.Value });
            link.Parameters.Add(new SqlParameter("@metodo", SqlDbType.NVarChar, 40) { Value = resolutionMethod.ToString() });
            link.Parameters.Add(new SqlParameter("@status", SqlDbType.NVarChar, 30) { Value = resolutionStatus.ToString() });
            link.Parameters.Add(new SqlParameter("@resolvido_em", SqlDbType.DateTimeOffset) { Value = uuid.HasValue ? DateTimeOffset.UtcNow : DBNull.Value });
            link.Parameters.Add(new SqlParameter("@motivo", SqlDbType.NVarChar, 120) { Value = (object?)resolutionReason ?? DBNull.Value });
            await link.ExecuteNonQueryAsync(ct);
        }

        if (resolutionStatus == ResolutionStatus.CONFLITO)
            await RecordIdentityDivergenceAsync(connection, tx, batch.GestorId, observationId, person.CodigoPessoaOrigem, resolutionReason ?? "CONFLITO_IDENTIDADE", ct);

        if (cpf is not null && uuid.HasValue && jornadaUuid is not null
            && (!jornadaUuid.Canonico.HasValue || jornadaUuid.Canonico.Value != uuid.Value))
        {
            await RecordIdentityDivergenceAsync(
                connection, tx, batch.GestorId, observationId, person.CodigoPessoaOrigem,
                "INCONSISTENCIA_RETROALIMENTACAO", ct);
        }

        foreach (var verification in person.ConferenciasDocumentais)
        {
            await using var verify = connection.CreateCommand();
            verify.Transaction = tx;
            verify.CommandText = """
                INSERT silver.pessoa_campo_verificacao_observacao(
                    pessoa_observacao_id,gestor_id,campo_codigo,evidencia_tipo,referencia_evidencia,verificado_em,source_transaction_id)
                VALUES(@obs,@gestor,@campo,@evidencia,@referencia,@verificado,@source_transaction);
                """;
            verify.Parameters.AddWithValue("@obs", observationId);
            verify.Parameters.AddWithValue("@gestor", batch.GestorId);
            verify.Parameters.Add(new SqlParameter("@campo", SqlDbType.NVarChar, 40) { Value = verification.CampoCodigo });
            verify.Parameters.Add(new SqlParameter("@evidencia", SqlDbType.NVarChar, 80) { Value = verification.EvidenciaTipo });
            AddNullable(verify, "@referencia", SqlDbType.NVarChar, 255, verification.ReferenciaEvidencia);
            verify.Parameters.AddWithValue("@verificado", verification.VerificadoEm);
            AddNullable(verify, "@source_transaction", SqlDbType.NVarChar, 255, person.SourceTransactionId);
            await verify.ExecuteNonQueryAsync(ct);
        }

        await PersistDocumentEvidenceAsync(connection, tx, observationId,
            person.EvidenciasDocumentais ?? Array.Empty<ParsedDocumentEvidence>(),
            manifest.CodigoBasePessoaOrigem, ct);

        var attributes = new List<PersistedAttribute>();
        var attributeInstances = new HashSet<string>(StringComparer.Ordinal);
        foreach (var attribute in person.Atributos)
        {
            // A constraint Silver também protege este contrato, mas a camada de aplicação deve
            // classificar o pacote inválido antes de deixar o SQL Server converter o defeito de
            // entrada em SqlException 547. Mantemos a validação dentro da transação para que os
            // testes de atomicidade ainda cubram rollback após persistência parcial do lote.
            if (string.Equals(attribute.StatusEvidencia, "COMPROVADO", StringComparison.OrdinalIgnoreCase)
                && !attribute.VerificadoEm.HasValue)
            {
                throw new InvalidDataException($"Atributo COMPROVADO sem verificadoEm: {attribute.AtributoCodigo}.");
            }

            var identityRule = await ResolveAttributeIdentityRuleAsync(connection, tx, attribute.AtributoCodigo, ct);
            var instanceKey = TransversalAttributeInstanceKey.Compute(identityRule.Cardinality, identityRule.InstanceKeyRule, attribute.Valor);
            if (!attributeInstances.Add(attribute.AtributoCodigo + "\u001f" + instanceKey))
                throw new InvalidDataException($"pessoas.jsonl: atributo/instância duplicado na mesma Pessoa: {attribute.AtributoCodigo} / {instanceKey}.");
            long attributeObservationId;
            await using (var attr = connection.CreateCommand())
            {
                attr.Transaction = tx;
                attr.CommandText = """
                    INSERT silver.pessoa_atributo_observacao(
                        source_record_id,pessoa_observacao_id,fonte_gestor_id,atributo_codigo,atributo_instancia_chave,valor,status_evidencia,evidencia_tipo,
                        referencia_evidencia,verificado_em,atualizado_em_origem,ingested_at)
                    OUTPUT INSERTED.pessoa_atributo_observacao_id
                    VALUES(@source_record_id,@pessoa_observacao_id,@gestor_id,@codigo,@instancia,@valor,@status,@evidencia_tipo,
                           @referencia,@verificado,@atualizado,SYSDATETIMEOFFSET());
                    """;
                AddNullable(attr, "@source_record_id", SqlDbType.NVarChar, 255, attribute.SourceRecordId);
                attr.Parameters.AddWithValue("@pessoa_observacao_id", observationId);
                attr.Parameters.AddWithValue("@gestor_id", batch.GestorId);
                attr.Parameters.Add(new SqlParameter("@codigo", SqlDbType.NVarChar, 80) { Value = attribute.AtributoCodigo });
                attr.Parameters.Add(new SqlParameter("@instancia", SqlDbType.NVarChar, 512) { Value = instanceKey });
                attr.Parameters.Add(new SqlParameter("@valor", SqlDbType.NVarChar, 2000) { Value = attribute.Valor });
                attr.Parameters.Add(new SqlParameter("@status", SqlDbType.NVarChar, 20) { Value = attribute.StatusEvidencia });
                AddNullable(attr, "@evidencia_tipo", SqlDbType.NVarChar, 80, attribute.EvidenciaTipo);
                AddNullableDto(attr, "@referencia", attribute.ReferenciaEvidencia);
                AddNullableDto(attr, "@verificado", attribute.VerificadoEm);
                AddNullableDto(attr, "@atualizado", attribute.AtualizadoEmOrigem);
                attributeObservationId = Convert.ToInt64(await attr.ExecuteScalarAsync(ct), System.Globalization.CultureInfo.InvariantCulture);
            }
            var persisted = new PersistedAttribute(attributeObservationId, attribute, instanceKey, identityRule.Cardinality);
            attributes.Add(persisted);

            long? subprefeituraId = null;
            long? distritoId = null;
            if (attribute.Geografia is not null)
                (subprefeituraId, distritoId) = await EnsureGeographyIdsAsync(connection, tx, attribute.Geografia, ct);

            if (string.Equals(attribute.AtributoCodigo, "ENDERECO_RESIDENCIAL", StringComparison.OrdinalIgnoreCase))
            {
                // ENDERECO_RESIDENCIAL é dado cadastral de residência. Quando usado como fallback, sua geografia
                // é persistida somente no snapshot de Referência Territorial DOMICILIAR; não há tabela geográfica paralela.
                await InsertTerritorialReferenceAsync(connection, tx, attributeObservationId,
                    TerritorialReferenceState.INFORMADA, TerritorialReferenceNature.DOMICILIAR,
                    "ENDERECO_RESIDENCIAL", subprefeituraId, distritoId, attribute.SituacaoGeografia, attribute.Geografia, batch.DataReferencia, ct);
            }
            else if (string.Equals(attribute.AtributoCodigo, "REFERENCIA_TERRITORIAL", StringComparison.OrdinalIgnoreCase))
            {
                var state = attribute.EstadoReferenciaTerritorial ?? TerritorialReferenceState.INFORMADA;
                if (state == TerritorialReferenceState.INFORMADA && !attribute.NaturezaReferenciaTerritorial.HasValue)
                    throw new InvalidDataException("REFERENCIA_TERRITORIAL informada sem natureza declarada pela fonte.");
                if (state == TerritorialReferenceState.SEM_ENDERECO_FIXO_DECLARADO && attribute.NaturezaReferenciaTerritorial.HasValue)
                    throw new InvalidDataException("SEM_ENDERECO_FIXO_DECLARADO não admite natureza territorial.");
                await InsertTerritorialReferenceAsync(connection, tx, attributeObservationId, state, attribute.NaturezaReferenciaTerritorial,
                    "REFERENCIA_TERRITORIAL", subprefeituraId, distritoId, attribute.SituacaoGeografia, attribute.Geografia, batch.DataReferencia, ct);
            }
        }

        var selectedGeography = await SelectTerritorialReferenceAsync(connection, tx, observationId, ct);
        var assignedUuid = uuid;
        var assignment = ToAssignmentState(resolutionStatus);
        if (pessoaOrigemId.HasValue)
        {
            using var propagated = connection.CreateCommand();
            propagated.Transaction = tx;
            propagated.CommandText = """
                SELECT pessoa_uuid FROM identidade.v_vinculo_corrente
                WHERE pessoa_observacao_id=@obs AND metodo_resolucao='PROPAGACAO_NA_ORIGEM' AND status='RESOLVIDO';
                """;
            propagated.Parameters.AddWithValue("@obs", observationId);
            if (await propagated.ExecuteScalarAsync(ct) is Guid established)
            {
                assignedUuid = established;
                assignment = "ATRIBUIDA";
            }
        }
        await RefreshGoldRepresentationsAsync(connection, tx, pessoaOrigemId, assignedUuid, ct,
            cpf is null ? null : (batch.LoteId, observationId));
        if (uuid.HasValue && assignedUuid.HasValue)
        {
            foreach (var attribute in attributes.Where(a => string.Equals(a.Value.StatusEvidencia, "COMPROVADO", StringComparison.OrdinalIgnoreCase)))
                await PromoteAttributeAsync(connection, tx, batch.GestorId, assignedUuid.Value, attribute, ct);
        }

        if (pessoaOrigemId.HasValue)
            await TouchPersonOriginAsync(connection, tx, pessoaOrigemId.Value, person.DataReferenciaCadastral, ct);

        return new ProcessedPerson(observationId, pessoaOrigemId, batch.SistemaOrigemId, person.CodigoPessoaOrigem, person.Cpf, person.CpfAusenteMotivo, assignedUuid, assignment, selectedGeography.ReferenciaTerritorialObservacaoId, selectedGeography.NaturezaReferenciaTerritorial, selectedGeography.SubprefeituraId, selectedGeography.DistritoId);
    }

    private static async Task<AttributeIdentityRule> ResolveAttributeIdentityRuleAsync(
        SqlConnection connection, SqlTransaction tx, string attributeCode, CancellationToken ct)
    {
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        command.CommandText = "SELECT cardinalidade,chave_instancia_codigo FROM ref.atributo_transversal WHERE atributo_codigo=@codigo AND ativo=1;";
        command.Parameters.Add(new SqlParameter("@codigo", SqlDbType.NVarChar, 80) { Value = attributeCode });
        await using var reader = await command.ExecuteReaderAsync(ct);
        if (!await reader.ReadAsync(ct))
            throw new InvalidDataException($"Atributo transversal inexistente/inativo: {attributeCode}.");
        return new AttributeIdentityRule(reader.GetString(0), reader.GetString(1));
    }

    private static async Task InsertTerritorialReferenceAsync(
        SqlConnection connection, SqlTransaction tx, long attributeObservationId, TerritorialReferenceState state, TerritorialReferenceNature? nature, string semanticSource,
        long? subprefeituraId, long? distritoId, GeographicResolutionStatus? geographyStatus, ReferenceGeography? geography, DateTimeOffset dataReferencia, CancellationToken ct)
    {
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        command.CommandText = """
            INSERT silver.referencia_territorial_observacao(
                pessoa_atributo_observacao_id,estado_referencia,natureza_referencia,fonte_semantica,subprefeitura_id,distrito_id,situacao_geografia,origem_geografia,referencia_malha,resolvido_em)
            VALUES(@atributo,@estado,@natureza,@fonte,@subprefeitura,@distrito,@situacao,@origem,@malha,@resolvido);
            """;
        command.Parameters.AddWithValue("@atributo", attributeObservationId);
        command.Parameters.Add(new SqlParameter("@estado", SqlDbType.NVarChar, 40) { Value = state.ToString() });
        command.Parameters.Add(new SqlParameter("@natureza", SqlDbType.NVarChar, 50) { Value = (object?)nature?.ToString() ?? DBNull.Value });
        command.Parameters.Add(new SqlParameter("@fonte", SqlDbType.NVarChar, 30) { Value = semanticSource });
        command.Parameters.Add(new SqlParameter("@subprefeitura", SqlDbType.BigInt) { Value = (object?)subprefeituraId ?? DBNull.Value });
        command.Parameters.Add(new SqlParameter("@distrito", SqlDbType.BigInt) { Value = (object?)distritoId ?? DBNull.Value });
        AddNullable(command, "@situacao", SqlDbType.NVarChar, 40, geographyStatus?.ToString());
        AddNullable(command, "@origem", SqlDbType.NVarChar, 30, geography?.Origem.ToString());
        AddNullable(command, "@malha", SqlDbType.NVarChar, 120, geography?.ReferenciaMalha);
        command.Parameters.Add(new SqlParameter("@resolvido", SqlDbType.DateTimeOffset) { Value = geography is null ? DBNull.Value : geography.ResolvidoEm ?? dataReferencia });
        await command.ExecuteNonQueryAsync(ct);
    }

    private async Task PersistFactAsync(
        SqlConnection connection,
        SqlTransaction tx,
        ReservedBatch batch,
        ProcessedPerson person,
        ParsedFact fact,
        CancellationToken ct)
    {
        var source = await EnsureRecordOriginAsync(connection, tx, batch, fact.CodigoRegistroOrigem, ct);
        var chronology = await ReadFactChronologyAsync(connection, tx, source.RegistroOrigemId, batch, fact, ct);
        var latest = chronology.Current;

        FactVersionGovernanceDecision governance;
        var proposedGovernance = new FactVersionGovernanceSnapshot(
            batch.Natureza!.Value,
            batch.TipoRegistroId!.Value,
            person.PessoaUuid,
            person.PessoaOrigemId,
            fact.DataInicioConcessao,
            fact.DataHoraServico);
        if (latest is not null)
        {
            governance = FactVersionGovernance.Evaluate(
                new FactVersionGovernanceSnapshot(
                    latest.Natureza,
                    latest.TipoRegistroId,
                    latest.PessoaUuid,
                    latest.PessoaOrigemId,
                    latest.DataInicioConcessao,
                    latest.DataHoraServico),
                proposedGovernance);
        }
        else if (source.Existed)
        {
            governance = FactVersionGovernance.Evaluate(
                new FactVersionGovernanceSnapshot(
                    source.Natureza,
                    source.TipoRegistroId,
                    null,
                    null,
                    null,
                    null),
                proposedGovernance);
        }
        else
        {
            governance = new FactVersionGovernanceDecision(Array.Empty<string>());
        }

        // RN-CT-12: uma chave reaproveitada com outra identidade factual precisa ser
        // preservada como evidência antes de qualquer rejeição de semântica da operação.
        // Somente versões sem conflito seguem o fluxo normal INCLUSAO/ALTERACAO/RETIFICACAO.
        if (!governance.HasRetificationConflict)
        {
            if (latest is null)
            {
                if (fact.Operacao != RegistroOperacao.INCLUSAO)
                    throw new InvalidDataException($"Primeiro envio de {fact.CodigoRegistroOrigem} deve usar operacao=INCLUSAO.");
            }
            else
            {
                var sameContent = string.Equals(latest.ConteudoHash, fact.ConteudoHash, StringComparison.Ordinal);
                if (sameContent && latest.Operacao == fact.Operacao)
                {
                    await TouchRecordOriginAsync(connection, tx, source.RegistroOrigemId, batch.DataReferencia, ct);
                    await RecordProcessedItemAsync(connection, tx, batch, "REGISTRO", null, source.RegistroOrigemId,
                        fact.CodigoRegistroOrigem, "RETRANSMITIDO", latest.VersaoInterna, fact.ConteudoHash, ct);
                    return;
                }

                if (latest.Operacao == RegistroOperacao.EXCLUSAO && chronology.BecomesCurrent)
                {
                    if (fact.Operacao != RegistroOperacao.INCLUSAO)
                        throw new InvalidDataException($"Registro {fact.CodigoRegistroOrigem} está excluído; somente INCLUSAO pode reabri-lo.");
                }
                else
                {
                    if (fact.Operacao == RegistroOperacao.INCLUSAO && chronology.BecomesCurrent)
                        throw new InvalidDataException($"Registro {fact.CodigoRegistroOrigem} já existe; use ALTERACAO, RETIFICACAO ou EXCLUSAO.");
                    if (sameContent && fact.Operacao != RegistroOperacao.EXCLUSAO)
                        throw new InvalidDataException($"Registro {fact.CodigoRegistroOrigem} não mudou de conteúdo; {fact.Operacao} sem alteração de valores não cria nova versão.");
                }
            }
        }

        var internalVersion = checked(chronology.LastAllocated + 1);
        var processingResult = governance.HasRetificationConflict ? "VERSIONADO"
            : latest is null ? "INCLUIDO"
            : latest.Operacao == RegistroOperacao.EXCLUSAO && fact.Operacao == RegistroOperacao.INCLUSAO ? "REABERTO"
            : fact.Operacao == RegistroOperacao.EXCLUSAO ? "EXCLUIDO"
            : "VERSIONADO";
        long recordObservationId;
        await using (var insert = connection.CreateCommand())
        {
            insert.Transaction = tx;
            insert.CommandText = """
                INSERT silver.registro_observacao(
                    registro_origem_id,codigo_registro_origem,versao_interna,operacao,conteudo_hash,
                    lote_id,gestor_id,natureza,tipo_registro_id,tipo_registro_versao_id,pessoa_observacao_id,
                    data_inicio_concessao,data_fim_concessao,data_evento_concessao,data_hora_servico,unidade_servico,situacao,situacao_vigencia,situacao_vigencia_desde,motivo_encerramento,valor_concedido,quantidade,unidade,source_as_of)
                OUTPUT INSERTED.registro_observacao_id
                VALUES(@registro_origem_id,@codigo_registro,@versao_interna,@operacao,@hash,
                       @lote_id,@gestor_id,@natureza,@tipo_id,@tipo_versao_id,@pessoa_obs,
                       @data_inicio_concessao,@data_fim_concessao,@data_evento_concessao,@data_hora,@unidade_servico,@situacao,@situacao_vigencia,@situacao_vigencia_desde,@motivo_encerramento,@valor_concedido,@quantidade,@unidade,@source_as_of);
                """;
            insert.Parameters.AddWithValue("@registro_origem_id", source.RegistroOrigemId);
            insert.Parameters.Add(new SqlParameter("@codigo_registro", SqlDbType.NVarChar, 255) { Value = fact.CodigoRegistroOrigem });
            insert.Parameters.AddWithValue("@versao_interna", internalVersion);
            insert.Parameters.Add(new SqlParameter("@operacao", SqlDbType.NVarChar, 20) { Value = fact.Operacao.ToString() });
            insert.Parameters.Add(new SqlParameter("@hash", SqlDbType.Char, 64) { Value = fact.ConteudoHash });
            insert.Parameters.AddWithValue("@lote_id", batch.LoteId);
            insert.Parameters.AddWithValue("@gestor_id", batch.GestorId);
            insert.Parameters.Add(new SqlParameter("@natureza", SqlDbType.NVarChar, 30) { Value = batch.Natureza!.Value.ToString() });
            insert.Parameters.AddWithValue("@tipo_id", batch.TipoRegistroId!.Value);
            insert.Parameters.AddWithValue("@tipo_versao_id", batch.TipoRegistroVersaoId!.Value);
            insert.Parameters.AddWithValue("@pessoa_obs", person.ObservationId);
            AddNullableDate(insert, "@data_inicio_concessao", fact.DataInicioConcessao);
            AddNullableDate(insert, "@data_fim_concessao", fact.DataFimConcessao);
            AddNullableDate(insert, "@data_evento_concessao", fact.DataEventoConcessao);
            AddNullableDto(insert, "@data_hora", fact.DataHoraServico);
            AddNullable(insert, "@unidade_servico", SqlDbType.NVarChar, 200, fact.UnidadeServico);
            AddNullable(insert, "@situacao", SqlDbType.NVarChar, 80, fact.Situacao);
            AddNullable(insert, "@situacao_vigencia", SqlDbType.NVarChar, 20, fact.SituacaoVigencia);
            AddNullableDate(insert, "@situacao_vigencia_desde", fact.SituacaoVigenciaDesde);
            AddNullable(insert, "@motivo_encerramento", SqlDbType.NVarChar, 30, fact.MotivoEncerramento);
            AddNullableDecimal(insert, "@valor_concedido", SqlDbType.Decimal, 18, 2, fact.ValorConcedido);
            AddNullableDecimal(insert, "@quantidade", SqlDbType.Decimal, 18, 4, fact.Quantidade);
            AddNullable(insert, "@unidade", SqlDbType.NVarChar, 50, fact.Unidade);
            insert.Parameters.AddWithValue("@source_as_of", batch.DataReferencia);
            recordObservationId = Convert.ToInt64(await insert.ExecuteScalarAsync(ct), System.Globalization.CultureInfo.InvariantCulture);
        }

        if (governance.HasRetificationConflict)
        {
            await RecordFactDivergenceAsync(
                connection, tx, batch.GestorId, recordObservationId,
                FactVersionGovernance.ConflictType, governance.CanonicalReason, ct);
            await TouchRecordOriginAsync(connection, tx, source.RegistroOrigemId, batch.DataReferencia, ct);
            await RecordProcessedItemAsync(connection, tx, batch, "REGISTRO", null, source.RegistroOrigemId,
                fact.CodigoRegistroOrigem, "VERSIONADO", internalVersion, fact.ConteudoHash, ct);
            // A observação conflitante fica em Silver. A versão VIGENTE anterior em
            // Gold/Serving permanece intocada até novo envio corrigido/desfecho governado.
            return;
        }

        if (fact.Operacao == RegistroOperacao.EXCLUSAO)
        {
            if (chronology.BecomesCurrent)
                await MarkFactExcludedAsync(connection, tx, source.RegistroOrigemId, batch.Natureza!.Value, ct);
            await TouchRecordOriginAsync(connection, tx, source.RegistroOrigemId, batch.DataReferencia, ct);
            await RecordProcessedItemAsync(connection, tx, batch, "REGISTRO", null, source.RegistroOrigemId,
                fact.CodigoRegistroOrigem, processingResult, internalVersion, fact.ConteudoHash, ct);
            return;
        }

        var evaluation = quality.Evaluate(batch, fact);
        if (evaluation is not null)
        {
            await using var qc = connection.CreateCommand();
            qc.Transaction = tx;
            qc.CommandText = """
                INSERT qualidade.qc_registro_resultado(registro_observacao_id,resultado,regra_codigo,motivo,executado_em)
                VALUES(@registro,@resultado,@regra,@motivo,SYSDATETIMEOFFSET());
                """;
            qc.Parameters.AddWithValue("@registro", recordObservationId);
            qc.Parameters.Add(new SqlParameter("@resultado", SqlDbType.NVarChar, 30) { Value = evaluation.Resultado });
            AddNullable(qc, "@regra", SqlDbType.NVarChar, 80, evaluation.RegraCodigo);
            AddNullable(qc, "@motivo", SqlDbType.NVarChar, 500, evaluation.Motivo);
            await qc.ExecuteNonQueryAsync(ct);
        }

        await TouchRecordOriginAsync(connection, tx, source.RegistroOrigemId, batch.DataReferencia, ct);
        await RecordProcessedItemAsync(connection, tx, batch, "REGISTRO", null, source.RegistroOrigemId,
            fact.CodigoRegistroOrigem, processingResult, internalVersion, fact.ConteudoHash, ct);

        if (await HasExactFactDuplicateAsync(
                connection, tx, batch, person, source.RegistroOrigemId, fact, ct))
        {
            await RecordFactDivergenceAsync(
                connection, tx, batch.GestorId, recordObservationId,
                FactVersionGovernance.DuplicateAlertType,
                FactVersionGovernance.DuplicateExactReason,
                ct);
        }

        // Ocorrência factual e atribuição canônica são dimensões independentes.
        // Alerta de duplicação é não destrutivo; apenas conflito de retificação bloqueia publicação.
        if (batch.Natureza == IntegrationNature.BENEFICIO)
            await MaterializeBenefitGrantedAsync(connection, tx, batch, person, source.RegistroOrigemId, internalVersion, recordObservationId, fact, evaluation, chronology.BecomesCurrent, ct);
        else
            await MaterializeServiceProvidedAsync(connection, tx, batch, person, source.RegistroOrigemId, internalVersion, recordObservationId, fact, evaluation, chronology.BecomesCurrent, ct);
    }

    private static string ToAssignmentState(ResolutionStatus status) => status switch
    {
        ResolutionStatus.RESOLVIDO => "ATRIBUIDA",
        ResolutionStatus.CONFLITO => "CONFLITO_IDENTIDADE",
        _ => "PENDENTE_IDENTIDADE"
    };

    private static async Task RecordIdentityDivergenceAsync(SqlConnection connection, SqlTransaction tx, long gestorId, long pessoaObservacaoId, string? codigoPessoaOrigem, string motivo, CancellationToken ct)
    {
        // Toda publicação de divergência de identidade passa pelo fingerprint causal V1.
        // O conjunto de candidatos é vazio neste caminho determinístico; score/modelo nunca
        // participam da identidade causal, portanto um desfecho governado não renasce sem
        // mudança material do conteudo_hash/motivo.
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        command.CommandType = CommandType.StoredProcedure;
        command.CommandText = "qualidade.sp_registrar_divergencia_causal_v1";
        command.Parameters.AddWithValue("@gestor_id", gestorId);
        command.Parameters.Add(new SqlParameter("@tipo", SqlDbType.NVarChar, 50) { Value = "DIVERGENCIA_IDENTIDADE" });
        command.Parameters.Add(new SqlParameter("@motivo", SqlDbType.NVarChar, 120) { Value = motivo });
        command.Parameters.AddWithValue("@pessoa_observacao_id", pessoaObservacaoId);
        command.Parameters.Add(new SqlParameter("@registro_observacao_id", SqlDbType.BigInt) { Value = DBNull.Value });
        command.Parameters.Add(new SqlParameter("@codigo_pessoa_origem", SqlDbType.NVarChar, 255) { Value = (object?)codigoPessoaOrigem ?? DBNull.Value });
        command.Parameters.Add(new SqlParameter("@candidatos_json", SqlDbType.NVarChar, -1) { Value = "[]" });
        command.Parameters.Add(new SqlParameter("@correlation_id", SqlDbType.UniqueIdentifier) { Value = DBNull.Value });
        command.Parameters.Add(new SqlParameter("@divergencia_id", SqlDbType.BigInt) { Direction = ParameterDirection.Output });
        await command.ExecuteNonQueryAsync(ct);
    }

    private static async Task RecordFactDivergenceAsync(
        SqlConnection connection,
        SqlTransaction tx,
        long gestorId,
        long registroObservacaoId,
        string tipo,
        string motivo,
        CancellationToken ct)
    {
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        command.CommandText = """
            IF NOT EXISTS(
                SELECT 1
                FROM qualidade.divergencia_gestor
                WHERE gestor_id=@gestor
                  AND registro_observacao_id=@registro
                  AND tipo=@tipo
                  AND motivo=@motivo
                  AND status='ABERTA')
            INSERT qualidade.divergencia_gestor(
                gestor_id,tipo,motivo,registro_observacao_id,status)
            VALUES(@gestor,@tipo,@motivo,@registro,'ABERTA');
            """;
        command.Parameters.AddWithValue("@gestor", gestorId);
        command.Parameters.AddWithValue("@registro", registroObservacaoId);
        command.Parameters.Add(new SqlParameter("@tipo", SqlDbType.NVarChar, 50) { Value = tipo });
        command.Parameters.Add(new SqlParameter("@motivo", SqlDbType.NVarChar, 120) { Value = motivo });
        await command.ExecuteNonQueryAsync(ct);
    }

    private static async Task<bool> HasExactFactDuplicateAsync(
        SqlConnection connection,
        SqlTransaction tx,
        ReservedBatch batch,
        ProcessedPerson person,
        long registroOrigemId,
        ParsedFact fact,
        CancellationToken ct)
    {
        // Sem identidade persistente comparável não há base para declarar possível duplicação.
        if (person.PessoaUuid is null && person.PessoaOrigemId is null)
            return false;

        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        var identityPredicate = """
            (
              (@uuid IS NOT NULL AND x.pessoa_uuid=@uuid)
              OR
              (@uuid IS NULL AND @pessoa_origem IS NOT NULL AND x.pessoa_origem_id=@pessoa_origem)
            )
            """;

        if (batch.Natureza == IntegrationNature.BENEFICIO)
        {
            command.CommandText = $"""
                SELECT CASE WHEN EXISTS(
                    SELECT 1
                    FROM gold.beneficio_concedido x
                    WHERE x.registro_origem_id<>@registro_origem
                      AND x.status_analitico='VIGENTE'
                      AND x.gestor_id=@gestor
                      AND x.tipo_registro_id=@tipo
                      AND {identityPredicate}
                      AND ((x.data_inicio_concessao=@data_inicio) OR (x.data_inicio_concessao IS NULL AND @data_inicio IS NULL))
                      AND ((x.data_fim_concessao=@data_fim) OR (x.data_fim_concessao IS NULL AND @data_fim IS NULL))
                      AND ((x.data_evento_concessao=@data_evento) OR (x.data_evento_concessao IS NULL AND @data_evento IS NULL))
                      AND ((x.situacao_vigencia=@situacao_vigencia) OR (x.situacao_vigencia IS NULL AND @situacao_vigencia IS NULL))
                      AND ((x.valor_concedido=@valor) OR (x.valor_concedido IS NULL AND @valor IS NULL))
                      AND ((x.quantidade=@quantidade) OR (x.quantidade IS NULL AND @quantidade IS NULL))
                      AND ((x.unidade=@unidade) OR (x.unidade IS NULL AND @unidade IS NULL))
                ) THEN 1 ELSE 0 END;
                """;
            AddNullableDate(command, "@data_inicio", fact.DataInicioConcessao);
            AddNullableDate(command, "@data_fim", fact.DataFimConcessao);
            AddNullableDate(command, "@data_evento", fact.DataEventoConcessao);
            AddNullable(command, "@situacao_vigencia", SqlDbType.NVarChar, 20, fact.SituacaoVigencia);
            AddNullableDecimal(command, "@valor", SqlDbType.Decimal, 18, 2, fact.ValorConcedido);
            AddNullableDecimal(command, "@quantidade", SqlDbType.Decimal, 18, 4, fact.Quantidade);
            AddNullable(command, "@unidade", SqlDbType.NVarChar, 50, fact.Unidade);
        }
        else
        {
            command.CommandText = $"""
                SELECT CASE WHEN EXISTS(
                    SELECT 1
                    FROM gold.servico_prestado x
                    WHERE x.registro_origem_id<>@registro_origem
                      AND x.status_analitico='VIGENTE'
                      AND x.gestor_id=@gestor
                      AND x.tipo_registro_id=@tipo
                      AND {identityPredicate}
                      AND ((x.data_hora_servico=@data_hora) OR (x.data_hora_servico IS NULL AND @data_hora IS NULL))
                      AND ((x.unidade_servico=@unidade_servico) OR (x.unidade_servico IS NULL AND @unidade_servico IS NULL))
                      AND ((x.situacao=@situacao) OR (x.situacao IS NULL AND @situacao IS NULL))
                ) THEN 1 ELSE 0 END;
                """;
            AddNullableDto(command, "@data_hora", fact.DataHoraServico);
            AddNullable(command, "@unidade_servico", SqlDbType.NVarChar, 200, fact.UnidadeServico);
            AddNullable(command, "@situacao", SqlDbType.NVarChar, 80, fact.Situacao);
        }

        command.Parameters.AddWithValue("@registro_origem", registroOrigemId);
        command.Parameters.AddWithValue("@gestor", batch.GestorId);
        command.Parameters.AddWithValue("@tipo", batch.TipoRegistroId!.Value);
        command.Parameters.Add(new SqlParameter("@uuid", SqlDbType.UniqueIdentifier) { Value = (object?)person.PessoaUuid ?? DBNull.Value });
        command.Parameters.Add(new SqlParameter("@pessoa_origem", SqlDbType.BigInt) { Value = (object?)person.PessoaOrigemId ?? DBNull.Value });
        return Convert.ToInt32(await command.ExecuteScalarAsync(ct), System.Globalization.CultureInfo.InvariantCulture) == 1;
    }

    private static async Task TouchPersonOriginAsync(SqlConnection connection, SqlTransaction tx, long pessoaOrigemId, DateTimeOffset dataReferencia, CancellationToken ct)
    {
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        command.CommandText = "UPDATE silver.pessoa_origem SET ultima_recepcao_em=SYSDATETIMEOFFSET(),ultima_referencia_recebida=CASE WHEN ultima_referencia_recebida IS NULL OR @ref > ultima_referencia_recebida THEN @ref ELSE ultima_referencia_recebida END WHERE pessoa_origem_id=@id;";
        command.Parameters.AddWithValue("@ref", dataReferencia);
        command.Parameters.AddWithValue("@id", pessoaOrigemId);
        await command.ExecuteNonQueryAsync(ct);
    }

    private static async Task TouchRecordOriginAsync(SqlConnection connection, SqlTransaction tx, long registroOrigemId, DateTimeOffset dataReferencia, CancellationToken ct)
    {
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        command.CommandText = "UPDATE silver.registro_origem SET ultima_recepcao_em=SYSDATETIMEOFFSET(),ultima_referencia_recebida=CASE WHEN ultima_referencia_recebida IS NULL OR @ref > ultima_referencia_recebida THEN @ref ELSE ultima_referencia_recebida END WHERE registro_origem_id=@id;";
        command.Parameters.AddWithValue("@ref", dataReferencia);
        command.Parameters.AddWithValue("@id", registroOrigemId);
        await command.ExecuteNonQueryAsync(ct);
    }

    private static async Task ApplyCurrentSourceCpfAsync(
        SqlConnection connection, SqlTransaction tx, long originId, long observationId, Guid batchId, CancellationToken ct)
    {
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        command.CommandType = CommandType.StoredProcedure;
        command.CommandText = "identidade.sp_aplicar_cpf_vigente_origem";
        command.Parameters.Add("@origem", SqlDbType.BigInt).Value = originId;
        command.Parameters.Add("@observacao", SqlDbType.BigInt).Value = observationId;
        command.Parameters.Add("@lote", SqlDbType.UniqueIdentifier).Value = batchId;
        await command.ExecuteNonQueryAsync(ct);
    }

    private static async Task RecordProcessedItemAsync(
        SqlConnection connection, SqlTransaction tx, ReservedBatch batch, string itemClass,
        long? pessoaOrigemId, long? registroOrigemId, string codigoOrigem, string result,
        int internalVersion, string contentHash, CancellationToken ct, DateTimeOffset? cadastralTime = null)
    {
        if (itemClass == "PESSOA" && (!cadastralTime.HasValue || cadastralTime.Value > batch.DataReferencia))
            throw new InvalidDataException("A7_CARIMBO_CADASTRAL_INVALIDO");
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        command.CommandText = """
            IF @classe='PESSOA' AND @pessoa IS NOT NULL AND EXISTS(
                SELECT 1 FROM ingestao.item_processado i WITH(UPDLOCK,HOLDLOCK)
                JOIN silver.pessoa_confirmacao_cadastral c ON c.lote_id=i.lote_id AND c.codigo_entrega=i.codigo_origem
                WHERE i.lote_id=@lote AND i.classe_item=@classe AND i.codigo_origem=@codigo
                  AND i.pessoa_origem_id=@pessoa AND i.conteudo_hash=@hash AND i.versao_interna=@versao
                  AND i.data_referencia=@ref AND i.data_referencia_cadastral=@cadastro
                  AND c.item_processado_id=i.item_processado_id AND c.pessoa_origem_id=@pessoa
                  AND c.data_referencia=@cadastro AND c.conteudo_hash=@hash)
                RETURN;
            INSERT ingestao.item_processado(
                lote_id,classe_item,pessoa_origem_id,registro_origem_id,codigo_origem,resultado,versao_interna,conteudo_hash,data_referencia,data_referencia_cadastral)
            VALUES(@lote,@classe,@pessoa,@registro,@codigo,@resultado,@versao,@hash,@ref,@cadastro);
            IF @classe='PESSOA' AND @pessoa IS NOT NULL
            BEGIN
                DECLARE @item bigint=CONVERT(bigint,SCOPE_IDENTITY());
                INSERT silver.pessoa_confirmacao_cadastral(pessoa_origem_id,pessoa_observacao_id,lote_id,codigo_entrega,
                    conteudo_hash,data_referencia,recebido_em,ordinal_admissao,item_processado_id)
                SELECT @pessoa,p.pessoa_observacao_id,@lote,@codigo,@hash,@cadastro,a.recebido_em,a.ordinal_admissao,@item
                FROM silver.pessoa_observacao p
                JOIN ingestao.lote lote ON lote.lote_id=@lote AND lote.entrega_id=@entrega
                JOIN ingestao.v_admissao_cadastral a ON a.entrega_id=lote.entrega_id
                JOIN ingestao.entrega e ON e.entrega_id=lote.entrega_id AND e.data_referencia=@ref
                WHERE p.pessoa_origem_id=@pessoa AND p.versao_interna=@versao AND p.conteudo_hash=@hash
                  AND (@resultado='RETRANSMITIDO' OR (p.lote_id=@lote AND p.id_pessoa_entrega=@codigo AND p.source_as_of=@cadastro));
                IF @@ROWCOUNT<>1 THROW 52966,'A7_CONFIRMACAO_SEM_VERSAO',1;
            END;
            """;
        command.Parameters.AddWithValue("@entrega", batch.EntregaId);
        command.Parameters.AddWithValue("@lote", batch.LoteId);
        command.Parameters.Add(new SqlParameter("@classe", SqlDbType.NVarChar, 20) { Value = itemClass });
        command.Parameters.Add(new SqlParameter("@pessoa", SqlDbType.BigInt) { Value = (object?)pessoaOrigemId ?? DBNull.Value });
        command.Parameters.Add(new SqlParameter("@registro", SqlDbType.BigInt) { Value = (object?)registroOrigemId ?? DBNull.Value });
        command.Parameters.Add(new SqlParameter("@codigo", SqlDbType.NVarChar, 255) { Value = codigoOrigem });
        command.Parameters.Add(new SqlParameter("@resultado", SqlDbType.NVarChar, 30) { Value = result });
        command.Parameters.AddWithValue("@versao", internalVersion);
        command.Parameters.Add(new SqlParameter("@hash", SqlDbType.Char, 64) { Value = contentHash });
        command.Parameters.AddWithValue("@ref", batch.DataReferencia);
        command.Parameters.Add("@cadastro", SqlDbType.DateTimeOffset).Value = (object?)cadastralTime ?? DBNull.Value;
        await command.ExecuteNonQueryAsync(ct);
    }

    private static async Task<PersonVersionState?> GetDeliveryPersonObservationAsync(
        SqlConnection connection, SqlTransaction tx, Guid loteId, string idPessoaEntrega, CancellationToken ct)
    {
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        command.CommandText = """
            SELECT pessoa_observacao_id,versao_interna,conteudo_hash
            FROM silver.pessoa_observacao WITH (UPDLOCK,HOLDLOCK)
            WHERE lote_id=@lote AND id_pessoa_entrega=@id_pessoa_entrega;
            """;
        command.Parameters.AddWithValue("@lote", loteId);
        command.Parameters.Add(new SqlParameter("@id_pessoa_entrega", SqlDbType.NVarChar, 120) { Value = idPessoaEntrega });
        await using var reader = await command.ExecuteReaderAsync(ct);
        return await reader.ReadAsync(ct)
            ? new PersonVersionState(reader.GetInt64(0), reader.GetInt32(1), reader.GetString(2))
            : null;
    }

    private static async Task<(PersonVersionState? Match, int LastAllocated)> FindPersonVersionByContentAsync(
        SqlConnection connection, SqlTransaction tx, long pessoaOrigemId, string contentHash, CancellationToken ct)
    {
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        command.CommandText = """
            -- Imported pre-A7 origins can also appear after schema installation.
            -- Record the legacy boundary before the first new confirmation.
            IF NOT EXISTS(SELECT 1 FROM silver.pessoa_confirmacao_cadastral WHERE pessoa_origem_id=@origem)
               AND EXISTS(SELECT 1 FROM silver.pessoa_observacao WHERE pessoa_origem_id=@origem)
               AND NOT EXISTS(SELECT 1 FROM silver.pessoa_vigencia_legado WITH(UPDLOCK,HOLDLOCK) WHERE pessoa_origem_id=@origem)
                INSERT silver.pessoa_vigencia_legado(pessoa_origem_id,limite_anterior)
                SELECT pessoa_origem_id,ultima_referencia_recebida FROM silver.pessoa_origem WHERE pessoa_origem_id=@origem;
            SELECT a.ultima,p.pessoa_observacao_id,p.versao_interna,p.conteudo_hash
            FROM (SELECT COALESCE(MAX(versao_interna),0) AS ultima
                  FROM silver.pessoa_observacao WITH(UPDLOCK,HOLDLOCK) WHERE pessoa_origem_id=@origem) a
            OUTER APPLY (
                -- A legacy origin can already contain several copies of the same content.
                -- Retransmit the original observation; its temporal precedence is unchanged.
                SELECT TOP(1) pessoa_observacao_id,versao_interna,conteudo_hash
                FROM silver.pessoa_observacao WITH (UPDLOCK,HOLDLOCK)
                WHERE pessoa_origem_id=@origem AND conteudo_hash=@hash
                ORDER BY versao_interna
            ) p;
            """;
        command.Parameters.AddWithValue("@origem", pessoaOrigemId);
        command.Parameters.Add("@hash", SqlDbType.Char, 64).Value = contentHash;
        await using var reader = await command.ExecuteReaderAsync(ct);
        if (!await reader.ReadAsync(ct)) throw new InvalidDataException("A7_ESTADO_CADASTRAL_AUSENTE");
        var current = reader.IsDBNull(1) ? null : new PersonVersionState(reader.GetInt64(1), reader.GetInt32(2), reader.GetString(3));
        return (current,reader.GetInt32(0));
    }

    private static async Task<ProcessedPerson> LoadProcessedPersonAsync(
        SqlConnection connection, SqlTransaction tx, long observationId, CancellationToken ct)
    {
        long? pessoaOrigemId; long sistemaOrigemId; string? codigo; string? cpf; string? cpfMotivo; Guid? uuid=null; string status="NAO_RESOLVIDO";
        await using (var command = connection.CreateCommand())
        {
            command.Transaction = tx;
            command.CommandText = """
                SELECT po.pessoa_origem_id,COALESCE(pori.sistema_origem_id,e.sistema_origem_id),
                       po.codigo_pessoa_origem,po.cpf,po.cpf_ausente_motivo,
                       vc.pessoa_uuid,COALESCE(vc.status,'NAO_RESOLVIDO')
                FROM silver.pessoa_observacao po
                JOIN ingestao.lote l ON l.lote_id=po.lote_id
                JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
                LEFT JOIN silver.pessoa_origem pori ON pori.pessoa_origem_id=po.pessoa_origem_id
                LEFT JOIN identidade.v_vinculo_corrente vc ON vc.pessoa_observacao_id=po.pessoa_observacao_id
                WHERE po.pessoa_observacao_id=@obs;
                """;
            command.Parameters.AddWithValue("@obs", observationId);
            await using var reader=await command.ExecuteReaderAsync(ct);
            if(!await reader.ReadAsync(ct)) throw new InvalidDataException($"Pessoa observação {observationId} inexistente.");
            pessoaOrigemId=reader.IsDBNull(0)?null:reader.GetInt64(0);
            sistemaOrigemId=reader.GetInt64(1);
            codigo=reader.IsDBNull(2)?null:reader.GetString(2);
            cpf=reader.IsDBNull(3)?null:reader.GetString(3);
            cpfMotivo=reader.IsDBNull(4)?null:reader.GetString(4);
            if(!reader.IsDBNull(5)) uuid=reader.GetGuid(5);
            status=reader.GetString(6);
        }
        var geography = await SelectTerritorialReferenceAsync(connection, tx, observationId, ct);
        var assignment = status == "RESOLVIDO" && uuid.HasValue ? "ATRIBUIDA" : status == "CONFLITO" ? "CONFLITO_IDENTIDADE" : "PENDENTE_IDENTIDADE";
        return new ProcessedPerson(observationId,pessoaOrigemId,sistemaOrigemId,codigo,cpf,cpfMotivo,uuid,assignment,geography.ReferenciaTerritorialObservacaoId,geography.NaturezaReferenciaTerritorial,geography.SubprefeituraId,geography.DistritoId);
    }

    private static async Task<RecordSourceState> EnsureRecordOriginAsync(
        SqlConnection connection, SqlTransaction tx, ReservedBatch batch, string codigo, CancellationToken ct)
    {
        await using (var find = connection.CreateCommand())
        {
            find.Transaction = tx;
            find.CommandText = """
                SELECT registro_origem_id,natureza,tipo_registro_id
                FROM silver.registro_origem WITH (UPDLOCK,HOLDLOCK)
                WHERE sistema_origem_id=@sistema AND codigo_registro_origem=@codigo;
                """;
            find.Parameters.AddWithValue("@sistema", batch.SistemaOrigemId);
            find.Parameters.Add(new SqlParameter("@codigo", SqlDbType.NVarChar, 255) { Value = codigo });
            await using var reader = await find.ExecuteReaderAsync(ct);
            if (await reader.ReadAsync(ct))
            {
                var id = reader.GetInt64(0);
                var nature = Enum.Parse<IntegrationNature>(reader.GetString(1), ignoreCase: false);
                var typeId = reader.GetInt64(2);
                return new RecordSourceState(id, nature, typeId, Existed: true);
            }
        }

        await using var insert = connection.CreateCommand();
        insert.Transaction = tx;
        insert.CommandText = """
            INSERT silver.registro_origem(sistema_origem_id,codigo_registro_origem,natureza,tipo_registro_id)
            OUTPUT INSERTED.registro_origem_id VALUES(@sistema,@codigo,@natureza,@tipo);
            """;
        insert.Parameters.AddWithValue("@sistema", batch.SistemaOrigemId);
        insert.Parameters.Add(new SqlParameter("@codigo", SqlDbType.NVarChar, 255) { Value = codigo });
        insert.Parameters.Add(new SqlParameter("@natureza", SqlDbType.NVarChar, 30) { Value = batch.Natureza!.Value.ToString() });
        insert.Parameters.AddWithValue("@tipo", batch.TipoRegistroId!.Value);
        return new RecordSourceState(
            Convert.ToInt64(await insert.ExecuteScalarAsync(ct), System.Globalization.CultureInfo.InvariantCulture),
            batch.Natureza!.Value,
            batch.TipoRegistroId!.Value,
            Existed: false);
    }

    private static async Task<int> GetMaterializationStateAsync(
        SqlConnection connection, SqlTransaction tx, IntegrationNature nature, long observationId, CancellationToken ct)
    {
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        var goldTable = nature == IntegrationNature.BENEFICIO ? "gold.beneficio_concedido" : "gold.servico_prestado";
        command.CommandText = $"SELECT (SELECT COUNT(*) FROM {goldTable} WHERE registro_observacao_id=@obs) + (SELECT COUNT(*) FROM serving.registro_integrado WHERE registro_observacao_id=@obs);";
        command.Parameters.AddWithValue("@obs", observationId);
        return Convert.ToInt32(await command.ExecuteScalarAsync(ct), System.Globalization.CultureInfo.InvariantCulture);
    }

    private sealed record FactChronology(RecordVersionState? Current, int LastAllocated, bool BecomesCurrent);

    private static async Task<FactChronology> ReadFactChronologyAsync(
        SqlConnection connection, SqlTransaction tx, long origin, ReservedBatch batch, ParsedFact fact, CancellationToken ct)
    {
        // The origin lock is held throughout allocation, materialization and the receipt.
        // Silver also contains conflicts retained under RN-CT-12. They consume a version
        // number but never become an analytically published revision.
        await using var command = connection.CreateCommand();
        command.Transaction = tx;
        command.CommandText = """
            SELECT COALESCE(MAX(versao_interna),0) FROM silver.registro_observacao WITH (UPDLOCK,HOLDLOCK)
            WHERE registro_origem_id=@origin;
            SELECT recebido_em,ordinal_admissao FROM ingestao.v_admissao_cadastral WHERE entrega_id=@delivery;

            SELECT TOP(1) WITH TIES
                ro.registro_observacao_id,ro.versao_interna,ro.conteudo_hash,ro.operacao,
                ro.natureza,ro.tipo_registro_id,po.pessoa_origem_id,vc.pessoa_uuid,
                ro.data_inicio_concessao,ro.data_hora_servico,event_time.fact_date,COALESCE(a.recebido_em,e.recebido_em),a.ordinal_admissao
            FROM silver.registro_observacao ro WITH (UPDLOCK,HOLDLOCK)
            JOIN ingestao.lote l ON l.lote_id=ro.lote_id
            JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
            LEFT JOIN ingestao.v_admissao_cadastral a ON a.entrega_id=l.entrega_id
            JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=ro.pessoa_observacao_id
            LEFT JOIN identidade.v_vinculo_corrente vc ON vc.pessoa_observacao_id=po.pessoa_observacao_id
            CROSS APPLY(VALUES(COALESCE(ro.data_hora_servico,
                CONVERT(datetimeoffset(7),COALESCE(ro.data_evento_concessao,ro.data_inicio_concessao))))) event_time(fact_date)
            WHERE ro.registro_origem_id=@origin
              AND (EXISTS(SELECT 1 FROM serving.registro_integrado s WHERE s.registro_observacao_id=ro.registro_observacao_id)
                OR (ro.operacao='EXCLUSAO' AND NOT EXISTS(SELECT 1 FROM qualidade.divergencia_gestor d
                    WHERE d.registro_observacao_id=ro.registro_observacao_id AND d.tipo='CONFLITO_RETIFICACAO')))
            ORDER BY CASE WHEN event_time.fact_date IS NULL THEN 0 ELSE 1 END, event_time.fact_date DESC,COALESCE(a.recebido_em,e.recebido_em) DESC,a.ordinal_admissao DESC;
            """;
        command.Parameters.AddWithValue("@origin", origin);
        command.Parameters.AddWithValue("@delivery", batch.EntregaId);
        await using var reader = await command.ExecuteReaderAsync(ct);
        await reader.ReadAsync(ct);
        var allocated = reader.GetInt32(0);
        await reader.NextResultAsync(ct);
        if (!await reader.ReadAsync(ct)) throw new InvalidOperationException("D6_ADMISSAO_AUSENTE");
        var received = reader.GetDateTimeOffset(0);
        long? ordinal = reader.IsDBNull(1) ? null : reader.GetInt64(1);
        await reader.NextResultAsync(ct);
        if (!await reader.ReadAsync(ct)) return new FactChronology(null, allocated, true);

        var latest = new RecordVersionState(
            reader.GetInt64(0), reader.GetInt32(1), reader.GetString(2), Enum.Parse<RegistroOperacao>(reader.GetString(3)),
            Enum.Parse<IntegrationNature>(reader.GetString(4)), reader.GetInt64(5),
            reader.IsDBNull(6) ? null : reader.GetInt64(6), reader.IsDBNull(7) ? null : reader.GetGuid(7),
            reader.IsDBNull(8) ? null : DateOnly.FromDateTime(reader.GetDateTime(8)),
            reader.IsDBNull(9) ? null : reader.GetDateTimeOffset(9));
        var proposed = fact.DataHoraServico ?? (fact.DataEventoConcessao ?? fact.DataInicioConcessao) switch
        {
            DateOnly date => new DateTimeOffset(date.ToDateTime(TimeOnly.MinValue), TimeSpan.Zero),
            null => throw new InvalidDataException("D6_DATA_FACTUAL_AUSENTE")
        };
        if (reader.IsDBNull(10)) throw new InvalidOperationException("D6_DATA_FACTUAL_LEGADA_AUSENTE");
        var order = proposed.CompareTo(reader.GetDateTimeOffset(10));
        if (order == 0) order = received.CompareTo(reader.GetDateTimeOffset(11));
        if (order == 0)
        {
            if (ordinal.HasValue && !reader.IsDBNull(12)) order = ordinal.Value.CompareTo(reader.GetInt64(12));
            if (order == 0 && (latest.Operacao != fact.Operacao || latest.ConteudoHash != fact.ConteudoHash))
                throw new InvalidOperationException("D6_ORDEM_ADMISSAO_INDETERMINADA");
        }
        if (await reader.ReadAsync(ct)) throw new InvalidOperationException("D6_VIGENCIA_LEGADA_INDETERMINADA");
        return new FactChronology(latest, allocated, order >= 0);
    }

    private sealed record PersonVersionState(long ObservationId, int VersaoInterna, string ConteudoHash);
    private sealed record RecordSourceState(
        long RegistroOrigemId,
        IntegrationNature Natureza,
        long TipoRegistroId,
        bool Existed);
    private sealed record RecordVersionState(
        long ObservationId,
        int VersaoInterna,
        string ConteudoHash,
        RegistroOperacao Operacao,
        IntegrationNature Natureza,
        long TipoRegistroId,
        long? PessoaOrigemId,
        Guid? PessoaUuid,
        DateOnly? DataInicioConcessao,
        DateTimeOffset? DataHoraServico);
}
