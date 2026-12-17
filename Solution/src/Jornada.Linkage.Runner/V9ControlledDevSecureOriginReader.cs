using System.Collections.ObjectModel;
using System.Data;
using System.Text.Json;
using Microsoft.Data.SqlClient;

namespace Jornada.Linkage.Runner;

/// <summary>
/// Read-only b1 provenance census, bound to the already authenticated Gold
/// candidate UUID union and the caller's SQL SNAPSHOT. No Gold summary is
/// evidence. This stage returns origin facts, not an authorization to score.
/// </summary>
internal static class V9ControlledDevSecureOriginReader
{
    internal sealed record OriginFacts(
        Guid PersonUuid, long OriginId, Guid InitialUuid, Guid? CanonicalUuid,
        string State, long Version, bool HasCpf, bool HasGovernedCorrection,
        bool HasUuidFeedback, bool HasConflictingProtectedLink,
        bool HasPriorProbabilisticAssociation, bool HasPublishedFounderProof,
        IReadOnlyList<V9ControlledDevSecureEvidenceScore.Evidence> Observations)
    {
        internal bool HasPublishedLowerCreation { get; init; }
        internal int PublishedExperimentalCreationKind { get; init; }
        internal bool HasPublishedStockCreationFoundation { get; init; }
    }

    // Read ALL versions, not only blocking hits, latest observations or
    // observations with a protected link. The authority is per origin.
    // Retain separate provenance flags for the b1 eligibility policy and
    // physical revocation/feedback regressions.
    internal static Task<IReadOnlyDictionary<Guid, IReadOnlyList<OriginFacts>>> ReadAsync(
        SqlConnection connection, SqlTransaction snapshot,
        IReadOnlyCollection<Guid> candidatePeople, CancellationToken ct,
        bool captureCreationProvenance = false, string? stock2097WinnerSha256 = null)
        => ReadCoreAsync(connection, snapshot, candidatePeople, captureCreationProvenance,
            stock2097WinnerSha256, revalidateCpf2099: false, ct);

    internal static Task<IReadOnlyDictionary<Guid, IReadOnlyList<OriginFacts>>> RevalidateCpf2099Async(
        SqlConnection connection, SqlTransaction transaction, IReadOnlyCollection<Guid> candidatePeople,
        string winner, CancellationToken ct) =>
        ReadCoreAsync(connection, transaction, candidatePeople, true, winner, revalidateCpf2099: true, ct);

    private static async Task<IReadOnlyDictionary<Guid, IReadOnlyList<OriginFacts>>> ReadCoreAsync(
        SqlConnection connection, SqlTransaction snapshot, IReadOnlyCollection<Guid> candidatePeople,
        bool captureCreationProvenance, string? stock2097WinnerSha256, bool revalidateCpf2099, CancellationToken ct)
    {
        ArgumentNullException.ThrowIfNull(connection);
        ArgumentNullException.ThrowIfNull(snapshot);
        ArgumentNullException.ThrowIfNull(candidatePeople);
        if (!ReferenceEquals(snapshot.Connection, connection)
            || snapshot.IsolationLevel != (revalidateCpf2099 ? IsolationLevel.Serializable : IsolationLevel.Snapshot))
            throw new InvalidOperationException("RUNNER_V9_DEV_B1_SNAPSHOT_REQUIRED");
        var ids = candidatePeople.ToHashSet();
        if (ids.Count != candidatePeople.Count || ids.Contains(Guid.Empty))
            throw new InvalidDataException("RUNNER_V9_DEV_B1_CANDIDATE_UNIVERSE_INVALID");

        if (stock2097WinnerSha256 is not null && (stock2097WinnerSha256.Length != 64
            || !stock2097WinnerSha256.All(Uri.IsHexDigit)))
            throw new InvalidDataException("STOCK2097_D8_WINNER_BINDING");
        var byPerson = ids.ToDictionary(x => x, _ => new List<OriginFacts>());
        if (ids.Count == 0)
            return Freeze(byPerson);

        // The effective current link view implements the existing protected
        // link precedence. Keep canonical state and direct link provenance
        // separate: neither a matching UUID nor a probabilistic link is
        // sufficient to establish secure origin membership.
        var lowerCreation = captureCreationProvenance ? """
            COALESCE((SELECT TOP(1) CASE prior.motivo_publicacao
                WHEN N'NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO' THEN 1
                WHEN N'NOVA_IDENTIDADE_ESTOQUE_2097_ISOLADO' THEN 2
                WHEN N'NOVA_IDENTIDADE_ESTOQUE_2097_GRUPO_COESO' THEN 3 END
                FROM identidade.linkage_resultado prior
                JOIN identidade.linkage_run pr ON pr.linkage_run_id=prior.linkage_run_id
                JOIN silver.pessoa_observacao ps ON ps.pessoa_observacao_id=prior.pessoa_observacao_id
                WHERE ps.pessoa_origem_id=f.pessoa_origem_id AND prior.pessoa_origem_id_publicado=f.pessoa_origem_id
                  AND prior.pessoa_uuid_publicado=f.pessoa_uuid AND prior.resultado_publicacao=N'NOVA_IDENTIDADE'
                  AND prior.status_publicacao=N'RESOLVIDO'
                  AND prior.motivo_publicacao IN(N'NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO',
                      N'NOVA_IDENTIDADE_ESTOQUE_2097_ISOLADO',N'NOVA_IDENTIDADE_ESTOQUE_2097_GRUPO_COESO')
                  AND prior.publicado_em IS NOT NULL AND pr.status=N'PUBLICADO' AND pr.publicado_em IS NOT NULL
                ORDER BY prior.motivo_publicacao COLLATE Latin1_General_100_BIN2),0)
            """ : "0";
        // D8 is selected only by the verified experimental grant. The default
        // path emits a literal zero and does not even query this provenance.
        // Proposals, motive text and old substituted events do not suffice.
        var stockFoundationModel = StockFoundationModelSql(stock2097WinnerSha256 is not null);
        var stockFoundation = StockFoundationSql(stock2097WinnerSha256 is not null);
        await using var command = new SqlCommand($$"""
            CREATE TABLE #b1_people(pessoa_uuid uniqueidentifier PRIMARY KEY);
            INSERT #b1_people SELECT pessoa_uuid
            FROM OPENJSON(@people) WITH (pessoa_uuid uniqueidentifier '$');

            -- Bound the search by origin, never by filtering the result history
            -- before selecting the effective current link. Propagated links
            -- originate from the current canonical reference of the same origin.
            CREATE TABLE #b1_scope(pessoa_origem_id bigint PRIMARY KEY);
            INSERT #b1_scope SELECT p.pessoa_origem_id
            FROM #b1_people c JOIN identidade.pessoa_origem_progressiva p
              ON p.canonical_uuid=c.pessoa_uuid AND p.estado=N'REFERENCIA'
            UNION
            SELECT po.pessoa_origem_id FROM #b1_people c
            JOIN identidade.vinculo_fonte v ON v.pessoa_uuid=c.pessoa_uuid AND v.ativo=1
            JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=v.pessoa_observacao_id
            WHERE po.pessoa_origem_id IS NOT NULL
            UNION
            SELECT po.pessoa_origem_id FROM #b1_people c
            JOIN identidade.linkage_resultado r ON r.pessoa_uuid_publicado=c.pessoa_uuid
            JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=r.pessoa_observacao_id
            WHERE po.pessoa_origem_id IS NOT NULL;

            CREATE TABLE #b1_links(
                pessoa_origem_id bigint NOT NULL, pessoa_uuid uniqueidentifier NULL,
                status nvarchar(30) COLLATE DATABASE_DEFAULT NULL,
                metodo_resolucao nvarchar(80) COLLATE DATABASE_DEFAULT NULL,
                INDEX ix_b1_links CLUSTERED(pessoa_origem_id));
            INSERT #b1_links SELECT po.pessoa_origem_id,v.pessoa_uuid,v.status,v.metodo_resolucao
            FROM #b1_scope s JOIN silver.pessoa_observacao po ON po.pessoa_origem_id=s.pessoa_origem_id
            LEFT JOIN identidade.v_vinculo_corrente v ON v.pessoa_observacao_id=po.pessoa_observacao_id;

            CREATE TABLE #b1_targets(pessoa_uuid uniqueidentifier NOT NULL, pessoa_origem_id bigint NOT NULL,
                                    PRIMARY KEY(pessoa_origem_id,pessoa_uuid));
            INSERT #b1_targets SELECT c.pessoa_uuid,p.pessoa_origem_id
            FROM #b1_people c JOIN identidade.pessoa_origem_progressiva p
              ON p.canonical_uuid=c.pessoa_uuid AND p.estado=N'REFERENCIA'
            UNION
            SELECT c.pessoa_uuid,v.pessoa_origem_id FROM #b1_people c
            JOIN #b1_links v ON v.pessoa_uuid=c.pessoa_uuid AND v.status=N'RESOLVIDO';

            {{stockFoundationModel}}
            WITH origin_links AS (
                SELECT t.pessoa_uuid,t.pessoa_origem_id,
                       MAX(CASE WHEN v.status=N'RESOLVIDO' AND v.pessoa_uuid=t.pessoa_uuid
                                AND v.metodo_resolucao=N'CPF_DETERMINISTICO' THEN 1 ELSE 0 END) AS cpf,
                       MAX(CASE WHEN v.status=N'RESOLVIDO' AND v.pessoa_uuid=t.pessoa_uuid
                                AND v.metodo_resolucao=N'CORRECAO_GOVERNADA' THEN 1 ELSE 0 END) AS correction,
                       MAX(CASE WHEN v.status=N'RESOLVIDO' AND v.pessoa_uuid=t.pessoa_uuid
                                AND v.metodo_resolucao=N'UUID_JORNADA_RETROALIMENTACAO' THEN 1 ELSE 0 END) AS feedback,
                       MAX(CASE WHEN v.metodo_resolucao IN (N'CPF_DETERMINISTICO',
                                N'CORRECAO_GOVERNADA',N'UUID_JORNADA_RETROALIMENTACAO',N'CONFLITO_GOVERNADO')
                                AND (v.status=N'CONFLITO' OR v.metodo_resolucao=N'CONFLITO_GOVERNADO'
                                  OR (v.status=N'RESOLVIDO' AND v.pessoa_uuid<>t.pessoa_uuid))
                                THEN 1 ELSE 0 END) AS conflict
                  FROM #b1_targets t
                  JOIN #b1_links v ON v.pessoa_origem_id=t.pessoa_origem_id
                 GROUP BY t.pessoa_uuid,t.pessoa_origem_id
            ), origin_facts AS (
                SELECT t.pessoa_uuid,p.pessoa_origem_id,p.initial_uuid,p.canonical_uuid,p.estado,p.versao,
                       l.cpf,l.correction,l.feedback,l.conflict,
                       CASE WHEN EXISTS (
                           SELECT 1
                             FROM identidade.pessoa_origem_progressiva_evento e
                             JOIN identidade.linkage_run lr ON lr.linkage_run_id=e.linkage_run_id
                            WHERE e.pessoa_origem_id=p.pessoa_origem_id
                              AND e.resultado=N'ASSOCIACAO_EXISTENTE'
                              AND e.canonical_uuid=t.pessoa_uuid AND lr.status=N'PUBLICADO'
                       ) OR EXISTS (
                           SELECT 1
                             FROM silver.pessoa_observacao historic
                             JOIN identidade.linkage_resultado r
                               ON r.pessoa_observacao_id=historic.pessoa_observacao_id
                             JOIN identidade.linkage_run lr ON lr.linkage_run_id=r.linkage_run_id
                            WHERE historic.pessoa_origem_id=p.pessoa_origem_id
                              AND lr.status=N'PUBLICADO' AND lr.publicado_em IS NOT NULL
                              AND r.publicado_em IS NOT NULL
                              AND r.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
                              AND r.status_publicacao=N'RESOLVIDO'
                              AND r.pessoa_uuid_publicado=t.pessoa_uuid
                              AND r.status=N'RESOLVIDO'
                              AND r.pessoa_uuid_resolvido=t.pessoa_uuid
                       ) THEN 1 ELSE 0 END AS prior_association,
                       CASE WHEN p.estado=N'REFERENCIA' AND p.canonical_uuid=t.pessoa_uuid
                                 AND p.initial_uuid=t.pessoa_uuid AND EXISTS (
                           SELECT 1
                             FROM identidade.pessoa_origem_progressiva_evento e
                             JOIN identidade.linkage_run lr ON lr.linkage_run_id=e.linkage_run_id
                             JOIN identidade.linkage_resultado r ON r.linkage_run_id=lr.linkage_run_id
                             JOIN silver.pessoa_observacao founder
                               ON founder.pessoa_observacao_id=r.pessoa_observacao_id
                            WHERE e.pessoa_origem_id=p.pessoa_origem_id AND e.versao=p.versao
                              AND e.tipo=N'RESOLUCAO' AND e.estado=N'REFERENCIA'
                              AND e.resultado=N'NOVA_IDENTIDADE' AND e.completo=1
                              AND e.canonical_uuid=p.initial_uuid AND e.target_uuid IS NULL
                              AND lr.status=N'PUBLICADO' AND lr.publicado_em IS NOT NULL
                              AND lr.avaliados=lr.registros_elegiveis
                              AND founder.pessoa_origem_id=p.pessoa_origem_id
                              AND r.pessoa_origem_id_publicado=p.pessoa_origem_id
                              AND r.progressiva_versao=e.versao
                              AND r.modelo_id=lr.modelo_id AND r.modelo_versao=lr.modelo_versao
                              AND r.resultado_publicacao=N'NOVA_IDENTIDADE'
                              AND r.status_publicacao=N'RESOLVIDO'
                              AND r.motivo_publicacao=N'NOVA_IDENTIDADE_APOS_BUSCA_COMPLETA'
                              AND r.pessoa_uuid_publicado=p.initial_uuid AND r.publicado_em IS NOT NULL
                              AND r.status=N'NAO_RESOLVIDO' AND r.motivo LIKE N'SEM[_]CANDIDATO[_]%'
                              AND r.melhor_candidato_uuid IS NULL AND r.segundo_candidato_uuid IS NULL
                              AND r.pessoa_uuid_resolvido IS NULL
                              AND e.universo_referencia=r.universo_referencia
                              AND NULLIF(LTRIM(RTRIM(e.universo_referencia)),N'') IS NOT NULL
                              AND e.evidencia_referencia=CONCAT(N'LINKAGE_RUN:',
                                  CONVERT(nvarchar(36),lr.linkage_run_id),N':OBS:',
                                  CONVERT(nvarchar(30),r.pessoa_observacao_id))
                              AND NOT EXISTS (
                                  SELECT 1 FROM identidade.linkage_resultado other
                                  JOIN silver.pessoa_observacao os
                                    ON os.pessoa_observacao_id=other.pessoa_observacao_id
                                  WHERE other.linkage_run_id=lr.linkage_run_id
                                    AND os.pessoa_origem_id=p.pessoa_origem_id
                                    AND (other.melhor_candidato_uuid IS NOT NULL
                                      OR other.segundo_candidato_uuid IS NOT NULL
                                      OR other.pessoa_uuid_resolvido IS NOT NULL))
                       ) THEN 1 ELSE 0 END AS founder_proof
                  FROM #b1_targets t
                  JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=t.pessoa_origem_id
                  JOIN origin_links l ON l.pessoa_uuid=t.pessoa_uuid AND l.pessoa_origem_id=t.pessoa_origem_id
            )
            SELECT f.pessoa_uuid,f.pessoa_origem_id,f.initial_uuid,f.canonical_uuid,f.estado,f.versao,
                   f.cpf,f.correction,f.feedback,f.conflict,f.prior_association,f.founder_proof,
                   po.pessoa_observacao_id,po.nome_completo,po.data_nascimento,po.nome_mae,
                   {{lowerCreation}} AS diagnostic_lower_creation, {{stockFoundation}} AS stock_foundation
              FROM origin_facts f
              JOIN silver.pessoa_observacao po ON po.pessoa_origem_id=f.pessoa_origem_id
             ORDER BY f.pessoa_uuid,f.pessoa_origem_id,po.pessoa_observacao_id;
            """, connection, snapshot) { CommandTimeout = 120 };
        command.Parameters.Add("@people", SqlDbType.NVarChar, -1).Value =
            JsonSerializer.Serialize(ids.OrderBy(x => x).ToArray());
        if (stock2097WinnerSha256 is not null)
            command.Parameters.Add("@stock2097_winner", SqlDbType.VarChar, 64).Value = stock2097WinnerSha256;
        var facts = new Dictionary<(Guid Person, long Origin), (OriginFacts Facts,
            List<V9ControlledDevSecureEvidenceScore.Evidence> Records)>();
        var seen = new HashSet<(Guid Person, long Observation)>();
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
        {
            var person = reader.GetGuid(0);
            var origin = reader.GetInt64(1);
            var observation = reader.GetInt64(12);
            if (!ids.Contains(person) || origin <= 0 || observation <= 0
                || !seen.Add((person, observation)))
                throw new InvalidDataException("RUNNER_V9_DEV_B1_ORIGIN_CENSUS_INVALID");
            var key = (person, origin);
            if (!facts.TryGetValue(key, out var entry))
            {
                var records = new List<V9ControlledDevSecureEvidenceScore.Evidence>();
                var header = new OriginFacts(person, origin, reader.GetGuid(2),
                    reader.IsDBNull(3) ? null : reader.GetGuid(3), reader.GetString(4), reader.GetInt64(5),
                    reader.GetInt32(6) == 1, reader.GetInt32(7) == 1, reader.GetInt32(8) == 1,
                    reader.GetInt32(9) == 1, reader.GetInt32(10) == 1, reader.GetInt32(11) == 1,
                    records.AsReadOnly()) { HasPublishedLowerCreation = reader.GetInt32(16) == 1,
                        PublishedExperimentalCreationKind = reader.GetInt32(16),
                        HasPublishedStockCreationFoundation = reader.GetInt32(17) == 1 };
                entry = (header, records);
                facts.Add(key, entry);
                byPerson[person].Add(header);
            }
            entry.Records.Add(new V9ControlledDevSecureEvidenceScore.Evidence(observation, origin,
                new V9SnapshotCandidate(person, reader.IsDBNull(13) ? null : reader.GetString(13),
                    reader.IsDBNull(14) ? null : DateOnly.FromDateTime(reader.GetDateTime(14)),
                    reader.IsDBNull(15) ? null : reader.GetString(15))));
        }
        return Freeze(byPerson);
    }

    internal static string StockFoundationModelSql(bool enabled)
    {
        return enabled ? """
            DECLARE @stock_foundation_model uniqueidentifier;
            SELECT @stock_foundation_model=modelo_id FROM identidade.modelo_linkage_v9_operacional
            WHERE winner_snapshot_sha256=@stock2097_winner
              AND HASHBYTES('SHA2_256',payload_fitted)=CONVERT(binary(32),@stock2097_winner,2)
              AND JSON_VALUE(CONVERT(varchar(max),payload_fitted),'$.UnpublishedTermPolicy')='2';
            """ : "";
    }

    internal static string StockFoundationSql(bool enabled)
    {
        return enabled ? """
            CASE WHEN f.estado=N'REFERENCIA' AND f.canonical_uuid=f.pessoa_uuid AND EXISTS(
                SELECT 1 FROM identidade.pessoa_origem_progressiva_evento e
                JOIN identidade.linkage_run lr ON lr.linkage_run_id=e.linkage_run_id
                JOIN identidade.linkage_resultado r ON r.linkage_run_id=lr.linkage_run_id
                JOIN silver.pessoa_observacao founder ON founder.pessoa_observacao_id=r.pessoa_observacao_id
                WHERE e.pessoa_origem_id=f.pessoa_origem_id AND e.versao=f.versao
                  AND e.tipo=N'RESOLUCAO' AND e.estado=N'REFERENCIA' AND e.resultado=N'NOVA_IDENTIDADE'
                  AND e.completo=1 AND e.canonical_uuid=f.pessoa_uuid AND e.target_uuid IS NULL
                  AND lr.status=N'PUBLICADO' AND lr.publicado_em IS NOT NULL
                  AND lr.avaliados=lr.registros_elegiveis
                  AND founder.pessoa_origem_id=f.pessoa_origem_id
                  AND r.pessoa_origem_id_publicado=f.pessoa_origem_id AND r.progressiva_versao=e.versao
                  AND r.modelo_id=lr.modelo_id AND r.modelo_versao=lr.modelo_versao
                  AND r.resultado_publicacao=N'NOVA_IDENTIDADE' AND r.status_publicacao=N'RESOLVIDO'
                  AND r.motivo_publicacao IN(N'NOVA_IDENTIDADE_ESTOQUE_2097_ISOLADO',N'NOVA_IDENTIDADE_ESTOQUE_2097_GRUPO_COESO')
                  AND r.politica_publicacao_versao=N'RUNNER_STOCK2097_DEV'
                  AND e.politica_versao=r.politica_publicacao_versao
                  AND r.pessoa_uuid_publicado=f.pessoa_uuid AND r.publicado_em IS NOT NULL
                  AND r.status=N'NAO_RESOLVIDO' AND r.pessoa_uuid_resolvido IS NULL
                  AND lr.modelo_id=@stock_foundation_model
                  AND e.universo_referencia=r.universo_referencia
                  AND r.universo_referencia=CONCAT(N'V9_SNAPSHOT_SHA256:',CONVERT(varchar(64),CONVERT(binary(32),@stock2097_winner,2),2))
                  AND e.evidencia_referencia=CONCAT(N'LINKAGE_RUN:',CONVERT(nvarchar(36),lr.linkage_run_id),
                      N':OBS:',CONVERT(nvarchar(30),r.pessoa_observacao_id))) THEN 1 ELSE 0 END
            """ : "0";
    }

    private static IReadOnlyDictionary<Guid, IReadOnlyList<OriginFacts>> Freeze(
        Dictionary<Guid, List<OriginFacts>> source) =>
        new ReadOnlyDictionary<Guid, IReadOnlyList<OriginFacts>>(
            source.ToDictionary(x => x.Key, x => (IReadOnlyList<OriginFacts>)x.Value.AsReadOnly()));
}
