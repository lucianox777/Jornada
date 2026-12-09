#if INCREMENTAL_RANK_PROBE || LOWER38_PHYSICAL_FIXTURE
using System.Data;
using System.Diagnostics;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Jornada.Linkage.Runner;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

internal static class Lower38NativeProof
{
    internal sealed record Counts(int Cut, int Compared, int Creations, int Propagated, int Preserved,
        int Intermediate, int Above, int Conflicts, int Protected, long ProtectedLinks, long Anchors);
    internal sealed record Outcome(long Origin, Guid Initial, string State, Guid? Target, string? Reason,
        string Status, Guid? Best, decimal? Score, Guid? Second, decimal? SecondScore, decimal? Margin, bool Protected);

    internal static Outcome ReadOutcome(SqlDataReader row)
    {
        if (row.IsDBNull(3)) throw new InvalidDataException("LOWER38_PUBLICATION_STATE_MISSING");
        if (row.IsDBNull(6)) throw new InvalidDataException("LOWER38_RAW_STATUS_MISSING");
        return new(
            row.GetInt64(1), row.GetGuid(2), row.GetString(3),
            row.IsDBNull(4) ? null : row.GetGuid(4),
            row.IsDBNull(5) ? null : row.GetString(5),
            row.GetString(6),
            row.IsDBNull(7) ? null : row.GetGuid(7),
            row.IsDBNull(8) ? null : row.GetDecimal(8),
            row.IsDBNull(9) ? null : row.GetGuid(9),
            row.IsDBNull(10) ? null : row.GetDecimal(10),
            row.IsDBNull(11) ? null : row.GetDecimal(11),
            row.GetInt32(12) == 1);
    }

    internal static Counts Compare(SqlConnection db, V9ControlledDevBlockingMaintenance index, Guid attempt,
        Guid delivery, Guid run, int cut, DirectoryInfo root)
    {
        if (Environment.GetEnvironmentVariable("JORNADA_P5_MODE") != "lower38-proof" || run == Guid.Empty
            || root.FullName != "/private/round-2" || db.Database != $"JornadaV9Dev_{attempt:N}"
            || index.AttemptId != attempt || Directory.GetDirectories("/sys/class/net").Length != 1
            || !Directory.Exists("/sys/class/net/lo"))
            throw new InvalidDataException("LOWER38_CUSTODY");
        V9DisposableAttemptDatabase.VerifyAsync(db, attempt, default).GetAwaiter().GetResult();
        var start = new ProcessStartInfo("/usr/bin/python3") { UseShellExecute = false };
        start.ArgumentList.Add("tests/lower38/native_evidence.py");
        start.ArgumentList.Add(cut.ToString(CultureInfo.InvariantCulture));
        using var child = Process.Start(start) ?? throw new InvalidDataException("LOWER38_WITNESS_PROCESS");
        child.WaitForExit();
        if (child.ExitCode != 0) throw new InvalidDataException("LOWER38_WITNESS_FAILED");
        var bytes = File.ReadAllBytes(Path.Combine(root.FullName, $"lower38-witness-{cut}.json"));
        using var doc = JsonDocument.Parse(bytes);
        var frame = doc.RootElement;
        if (frame.GetProperty("run").GetGuid() != run || frame.GetProperty("delivery").GetGuid() != delivery
            || frame.GetProperty("cut").GetInt32() != cut || frame.GetProperty("winner").GetString() != V9DevRunnerSetup.Campaign38Winner)
            throw new InvalidDataException("LOWER38_EPOCH");
        var size = frame.GetProperty("rows").GetArrayLength();
        // This connection lives for a single package. Keep the full protected inventory private,
        // including CPF holders outside the probabilistic universe at this cut.
        const string protectedLinks = """
            SELECT pessoa_observacao_id,pessoa_uuid,metodo_resolucao,status FROM identidade.vinculo_fonte
            WHERE ativo=1 AND metodo_resolucao IN('CPF_DETERMINISTICO','UUID_JORNADA_RETROALIMENTACAO',
                'CORRECAO_GOVERNADA','CONFLITO_GOVERNADO')
            """;
        const string anchors = "SELECT cpf,pessoa_uuid FROM identidade.cpf_ancora";
        using var inventory = new SqlCommand("SELECT * INTO #protected_before FROM (" + protectedLinks
            + ") p; SELECT * INTO #anchors_before FROM (" + anchors + ") a;"
            + " SELECT (SELECT COUNT_BIG(*) FROM #protected_before),(SELECT COUNT_BIG(*) FROM #anchors_before);", db);
        long protectedCount, anchorCount;
        using (var r = inventory.ExecuteReader())
        {
            if (!r.Read()) throw new InvalidDataException("LOWER38_PROTECTION_INVENTORY");
            protectedCount = r.GetInt64(0);
            anchorCount = r.GetInt64(1);
        }
        void Mark(string step) => File.WriteAllText(Path.Combine(root.FullName, $"lower38-stage-{cut}.txt"), step);
        Mark("OPERATIONAL");
        var operational = Replay("operational");
        Mark("REFERENCE");
        var reference = Replay("reference");
        Mark("EXPERIMENTAL");
        var experimental = Replay("experimental");
        Mark("COMPARE");
        var origins = new HashSet<long>();
        var propagated = new List<long>();
        foreach (var (id, baseline) in operational)
        {
            var r = reference[id];
            var e = experimental[id];
            if ((baseline with { Reason = r.Reason }) != r ||
                (baseline.Reason != r.Reason && (baseline.Reason != "ABAIXO_T_LINKAGE" || r.Reason != "LIMIAR_INFERIOR_V9_GOVERNADO")) ||
                (e with { State = r.State, Target = r.Target }) != r)
                throw new InvalidDataException("LOWER38_RAW_OR_REFERENCE_CHANGED");
            if (r.State == e.State && r.Target == e.Target) continue;
            if (r.Protected || r.State != "INDEFINIDA" || r.Target != null || e.Target != r.Initial)
                throw new InvalidDataException("LOWER38_PROTECTED_OR_UNEXPLAINED");
            if (e.State == "ASSOCIACAO_EXISTENTE") propagated.Add(e.Origin);
            else if (e.Reason != "LIMIAR_INFERIOR_V9_GOVERNADO" || e.State != "NOVA_IDENTIDADE"
                || e.Best == null || e.Score is not (>= 0 and < 0.01m) || !origins.Add(e.Origin))
                throw new InvalidDataException("LOWER38_UNEXPLAINED_CREATION");
        }
        if (propagated.Any(origin => !origins.Contains(origin))) throw new InvalidDataException("LOWER38_PROPAGATION");
        return new(cut, size, origins.Count, propagated.Count, size - origins.Count - propagated.Count,
            reference.Values.Count(x => x.Status == "NAO_RESOLVIDO" && x.Score is >= 0.01m and < 0.95m),
            reference.Values.Count(x => x.Status == "RESOLVIDO" && x.Score is >= 0.95m),
            reference.Values.Count(x => x.Status == "CONFLITO"), reference.Values.Count(x => x.Protected), protectedCount, anchorCount);

        Dictionary<long, Outcome> Replay(string arm)
        {
            try
            {
                using var tx = db.BeginTransaction(IsolationLevel.Serializable);
                V9DisposableAttemptDatabase.VerifyAsync(db, attempt, default, tx).GetAwaiter().GetResult();
                index.VerifyCoverageAsync(db, tx, default).GetAwaiter().GetResult();
                using var cmd = new SqlCommand { Connection = db, Transaction = tx, CommandTimeout = 120 };
                cmd.Parameters.AddWithValue("@run_id", run);
                cmd.Parameters.AddWithValue("@model", V9OperationalSqlModelConverter.ModelIdFromWinnerSha(V9DevRunnerSetup.Campaign38Winner));
                cmd.Parameters.AddWithValue("@pin", Convert.FromHexString(V9DevRunnerSetup.Campaign38Winner));
                cmd.Parameters.AddWithValue("@attempt", attempt);
                cmd.Parameters.AddWithValue("@delivery", delivery);
                cmd.Parameters.AddWithValue("@seal", SHA256.HashData(bytes));
                cmd.Parameters.Add("@witness", SqlDbType.NVarChar, -1).Value = Encoding.UTF8.GetString(bytes);
                cmd.Parameters.AddWithValue("@elegiveis", (long)size);
                cmd.Parameters.AddWithValue("@fim", DateTimeOffset.UtcNow);
                var sql = ProbabilisticLinkageBatchRunner.ProgressivePublicationSql();
                if (arm != "operational")
                {
                    const string call = "EXEC identidade.sp_publicar_resolucao_progressiva_linkage_lote";
                    var pos = sql.IndexOf(call, StringComparison.Ordinal);
                    if (pos < 0 || pos != sql.LastIndexOf(call, StringComparison.Ordinal))
                        throw new InvalidDataException("LOWER38_PUBLICATION_CONTRACT");
                    var batch = File.ReadAllText(Path.Combine(root.FullName, $"lower38-{arm}.sql"));
                    var expected = arm == "reference"
                        ? "b852005195090a0292577ac00e4245b4ff1c68a760bf1aa08e166b46e4e034dd"
                        : "e4b5b97a21bb825fea18589865b905c95b73ba3bce76139dfbd74540020c62c8";
                    if (Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(batch))) != expected)
                        throw new InvalidDataException("LOWER38_PUBLICATION_DIGEST");
                    var invoke = "EXEC sys.sp_executesql N'" + batch.Replace("'", "''", StringComparison.Ordinal)
                        + "',N'@linkage_run_id uniqueidentifier,@observacao_escalar bigint',@run_id,NULL;";
                    sql = sql[..pos] + File.ReadAllText("tests/lower38/prepare_native.sql") + "\n" + invoke
                        + "\n" + invoke + sql[(sql.IndexOf(';', pos) + 1)..];
                }
                cmd.CommandText = ProbabilisticLinkageBatchRunner.PublicationIntegrityGuardSql()
                    + "\nEXEC identidade.sp_publicar_reavaliacao_cpf @run_id,@model,0.95,0.5;\n" + sql
                    + "\n" + ProbabilisticLinkageBatchRunner.ProbabilisticConflictReviewQueueSql() + """

                    EXEC identidade.sp_registrar_transicoes_linkage_run @linkage_run_id=@run_id;
                    UPDATE identidade.linkage_run SET status='PUBLICADO',finalizado_em=@fim,publicado_em=@fim
                      WHERE linkage_run_id=@run_id AND status='EXECUTANDO';
                    IF @@ROWCOUNT<>1 THROW 51962,'Native proof run changed.',1;
                    """;
                cmd.ExecuteNonQuery();
                cmd.CommandText = LinkagePublicationBatchSql.RecomposeAffectedGoldSql;
                cmd.ExecuteNonQuery();
                cmd.CommandText = LinkagePublicationBatchSql.RefreshServingAssignmentsSql;
                cmd.ExecuteNonQuery();
                cmd.CommandText = """
                    SELECT pessoa_uuid_publicado FROM identidade.linkage_resultado
                    WHERE linkage_run_id=@run_id AND resultado_publicacao='NOVA_IDENTIDADE' AND pessoa_uuid_publicado IS NOT NULL
                    UNION
                    SELECT u.uuid FROM identidade.reavaliacao_cpf_run t
                    JOIN identidade.reavaliacao_origem_apos_cpf a ON a.evento_id=t.evento_id AND a.pessoa_origem_id=t.pessoa_origem_id
                    JOIN identidade.pessoa_origem_progressiva_evento e ON e.linkage_run_id=t.linkage_run_id
                        AND e.pessoa_origem_id=t.pessoa_origem_id AND e.politica_versao=N'REAVALIACAO_APOS_CPF_D'
                    CROSS APPLY (VALUES(a.uuid_antes),(e.canonical_uuid)) u(uuid)
                    WHERE t.linkage_run_id=@run_id ORDER BY 1;
                    """;
                var projected = new List<Guid>();
                using (var r = cmd.ExecuteReader())
                    while (r.Read()) projected.Add(r.GetGuid(0));
                BlockingProjectionPersistence.RefreshSqlServerBatchAsync(db, tx, projected, default).GetAwaiter().GetResult();
                index.RefreshAsync(db, tx, default).GetAwaiter().GetResult();
                index.VerifyCoverageAsync(db, tx, default).GetAwaiter().GetResult();
                V9DevDeliveryQueue.ReceiptAsync(db, tx, delivery, run, index.ProjectionFingerprintSha256, default)
                    .GetAwaiter().GetResult();
                cmd.CommandText = "IF EXISTS(SELECT * FROM #protected_before EXCEPT " + protectedLinks
                    + ") OR EXISTS(" + protectedLinks + " EXCEPT SELECT * FROM #protected_before)"
                    + " OR EXISTS(SELECT * FROM #anchors_before EXCEPT " + anchors
                    + ") OR EXISTS(" + anchors + " EXCEPT SELECT * FROM #anchors_before)"
                    + " THROW 51964,'Protected links or anchors changed.',1;";
                cmd.ExecuteNonQuery();
                cmd.CommandText = """
                    EXEC identidade.sp_conferir_vinculo_vigente;
                    IF EXISTS(SELECT 1 FROM identidade.linkage_resultado r WHERE r.linkage_run_id=@run_id
                      AND r.motivo='LIMIAR_INFERIOR_V9_GOVERNADO' AND r.resultado_publicacao='NOVA_IDENTIDADE'
                      AND ((SELECT COUNT_BIG(*) FROM identidade.pessoa_origem_progressiva_evento e
                        WHERE e.linkage_run_id=@run_id AND e.pessoa_origem_id=r.pessoa_origem_id_publicado
                        AND e.resultado='NOVA_IDENTIDADE' AND e.canonical_uuid=r.pessoa_uuid_publicado AND e.completo=1)<>1
                      OR NOT EXISTS(SELECT 1 FROM serving.v_pessoa s JOIN gold.pessoa g ON g.pessoa_uuid=s.pessoa_uuid
                        WHERE g.pessoa_uuid=r.pessoa_uuid_publicado AND g.estado_identidade='REFERENCIA' AND s.estado_identidade='REFERENCIA')))
                      THROW 51963,'Native proof ledger or published destination mismatch.',1;
                    SELECT r.pessoa_observacao_id,p.pessoa_origem_id,p.initial_uuid,r.resultado_publicacao,r.pessoa_uuid_publicado,
                      r.motivo,r.status,r.melhor_candidato_uuid,r.score_melhor,r.segundo_candidato_uuid,r.score_segundo,r.margem,
                      IIF(EXISTS(SELECT 1 FROM identidade.vinculo_fonte v WHERE v.pessoa_observacao_id=r.pessoa_observacao_id
                        AND v.ativo=1 AND v.metodo_resolucao IN('CPF_DETERMINISTICO','UUID_JORNADA_RETROALIMENTACAO',
                        'CORRECAO_GOVERNADA','CONFLITO_GOVERNADO')),1,0)
                    FROM identidade.linkage_resultado r JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=r.pessoa_observacao_id
                    JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=o.pessoa_origem_id WHERE r.linkage_run_id=@run_id;
                    """;
                var rows = new Dictionary<long, Outcome>();
                using (var r = cmd.ExecuteReader())
                    while (r.Read())
                        rows.Add(r.GetInt64(0), ReadOutcome(r));
                tx.Rollback();
                using var verify = new SqlCommand("""
                    SELECT COUNT_BIG(*) FROM identidade.linkage_run WHERE linkage_run_id=@id AND status='EXECUTANDO'
                      AND NOT EXISTS(SELECT 1 FROM identidade.pessoa_origem_progressiva_evento WHERE linkage_run_id=@id)
                      AND NOT EXISTS(SELECT 1 FROM identidade.linkage_resultado WHERE linkage_run_id=@id AND publicado_em IS NOT NULL)
                      AND NOT EXISTS(SELECT 1 FROM ingestao.v9_fila_entrega WHERE run_id=@id);
                    """,db);
                verify.Parameters.AddWithValue("@id", run);
                if ((long)verify.ExecuteScalar()! != 1 || rows.Count != size)
                    throw new InvalidDataException("LOWER38_ROLLBACK_OR_CENSUS");
                return rows;
            }
            catch (SqlException ex)
            {
                File.WriteAllText(Path.Combine(root.FullName, $"lower38-failure-{cut}.json"),
                    JsonSerializer.Serialize(new { cut, arm, number = ex.Number }));
                throw;
            }
        }
    }
}
#endif
