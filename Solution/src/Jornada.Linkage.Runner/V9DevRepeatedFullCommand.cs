using System.Data;
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Configuration;

namespace Jornada.Linkage.Runner;

public static partial class V9DevE2EFullCommand
{
    private static async Task VerifyRepeatedFullAsync(string root, IConfiguration config, OperationalSqlAdapter sql,
        Guid attempt, Guid modelId, long total, long eligible)
    {
        var timer = System.Diagnostics.Stopwatch.StartNew();
        var phaseTimes = new Dictionary<string, long>(StringComparer.Ordinal);
        void Enter(string next)
        {
            phaseTimes[stage] = phaseTimes.GetValueOrDefault(stage) + timer.ElapsedMilliseconds;
            stage = next;
            timer.Restart();
        }

        Enter("repeat-first-receipt");
        using var receipt = JsonDocument.Parse(await ReadPrivateAsync(root, "nucleus-receipt.json"));
        var first = receipt.RootElement;
        var prior = first.GetProperty("runId").GetGuid();
        var sha = Environment.GetEnvironmentVariable("JORNADA_E2E_EXACT_SHA");
        if (prior == Guid.Empty || string.IsNullOrEmpty(sha) || first.GetProperty("commit").GetString() != sha
            || first.GetProperty("scope").GetString() != "DEV_1K_SINGLE_PHYSICAL_FULL_NUCLEUS"
            || !first.GetProperty("E2E_NUCLEO_PASS").GetBoolean() || first.GetProperty("E2E_INTEGRAL_PASS").GetBoolean())
            throw new InvalidDataException("RUNNER_V9_REPEAT_FIRST_RECEIPT_REQUIRED");

        Enter("repeat-open");
        await using var conn = await sql.OpenAsync(CancellationToken.None);
        await V9DisposableAttemptDatabase.VerifyAsync(conn, attempt, CancellationToken.None);
        await using var before = new SqlCommand("""
            IF (SELECT COUNT_BIG(*) FROM identidade.linkage_run)<>1
                OR NOT EXISTS(SELECT 1 FROM identidade.linkage_run r JOIN identidade.modelo_linkage m ON m.modelo_id=r.modelo_id
                    WHERE r.linkage_run_id=@prior AND r.tipo_run=N'FULL' AND r.status=N'PUBLICADO'
                      AND r.modelo_id=@model AND r.modelo_versao=9 AND r.registros_elegiveis=@eligible
                      AND r.avaliados=@eligible AND m.snapshot_referencia=@winner)
                OR (SELECT COUNT_BIG(*) FROM silver.pessoa_observacao)<>@total
                OR EXISTS(SELECT 1 FROM silver.pessoa_observacao WHERE pessoa_origem_id IS NULL OR codigo_pessoa_origem IS NULL
                    OR codigo_pessoa_origem NOT LIKE N'SYNTH-%')
                OR (SELECT COUNT_BIG(*) FROM ingestao.entrega WHERE status=N'PROCESSADA')<>8
                OR EXISTS(SELECT 1 FROM ingestao.entrega WHERE status<>N'PROCESSADA')
                OR EXISTS(SELECT 1 FROM ingestao.lote WHERE status<>N'PROCESSADO')
                THROW 52997,'RUNNER_V9_REPEAT_FRAME',1;
            """, conn);
        before.Parameters.Add("@prior", SqlDbType.UniqueIdentifier).Value = prior;
        before.Parameters.Add("@model", SqlDbType.UniqueIdentifier).Value = modelId;
        before.Parameters.Add("@eligible", SqlDbType.BigInt).Value = eligible;
        before.Parameters.Add("@total", SqlDbType.BigInt).Value = total;
        before.Parameters.Add("@winner", SqlDbType.Char, 64).Value = Winner;
        // Parameterized commands execute in a nested SQL scope. Create the temporary tables
        // in the session's outer scope so both cuts can read the same private snapshot.
        const string snapshots = """
            SELECT pessoa_origem_id,initial_uuid,canonical_uuid,estado INTO #origens FROM identidade.pessoa_origem_progressiva;
            SELECT pessoa_observacao_id,pessoa_uuid,status INTO #vinculos FROM identidade.v_vinculo_corrente;
            SELECT pessoa_uuid,estado_identidade INTO #pessoas FROM serving.v_pessoa;
            CREATE UNIQUE CLUSTERED INDEX ix_orig ON #origens(pessoa_origem_id);
            CREATE UNIQUE CLUSTERED INDEX ix_vinc ON #vinculos(pessoa_observacao_id);
            CREATE UNIQUE CLUSTERED INDEX ix_pes ON #pessoas(pessoa_uuid);
            """;
        Enter("repeat-verify-frame");
        await before.ExecuteNonQueryAsync();
        Enter("repeat-snapshot");
        await using (var snapshot = new SqlCommand(snapshots, conn))
            await snapshot.ExecuteNonQueryAsync();

        var output = Path.Combine(root, "repeat-1k");
        if (Directory.Exists(output)) throw new InvalidDataException("RUNNER_V9_REPEAT_RECEIPT_EXISTS");
        Directory.CreateDirectory(output);
        Enter("repeat-scorer");
        var scorer = await V9ControlledDevCohortScorer.CreateAsync(config, sql, attempt, CancellationToken.None,
            effectiveEnvironment: "Development");
        var runner = V9ControlledDevSelection.CreateRunner(config, sql, scorer, Directory.CreateDirectory(Path.Combine(output, "runner-storage")).FullName);
        var request = new ProbabilisticLinkageRunRequest(LinkageRunType.FULL, 9, null, null, null,
            100, 1, null, "V9_DEV_E2E_FULL_1K", "AFTER_VERIFIED_FIRST_FULL", Guid.NewGuid(), true);
        runner.DevPhaseObserver = phase => Enter("repeat-" + phase);
        var second = await runner.RunV9ControlledDevAsync(request, attempt, CancellationToken.None);
        if (second.RunId == prior || second.Status != LinkageRunStatus.PUBLICADO || second.Elegiveis != eligible
            || second.Avaliados != eligible)
            throw new InvalidDataException("RUNNER_V9_REPEAT_PUBLICATION");

        // Read each current projection once. Both directions of EXCEPT below use the same final cut.
        // Keep the original 30-second comparison budget across materialization and comparison.
        const int comparisonSeconds = 30;
        using var budget = new CancellationTokenSource(TimeSpan.FromSeconds(comparisonSeconds));
        Enter("repeat-final-snapshot");
        var finalSnapshots = snapshots.Replace("#", "#final_", StringComparison.Ordinal);
        await using (var snapshot = new SqlCommand(finalSnapshots, conn))
            await snapshot.ExecuteNonQueryAsync(budget.Token);

        const string differenceSql = """
            SELECT
                (SELECT COUNT_BIG(*) FROM identidade.linkage_run WHERE status=N'PUBLICADO'),
                (SELECT COUNT_BIG(*) FROM (
                    SELECT pessoa_origem_id,initial_uuid,canonical_uuid,estado FROM #origens
                    EXCEPT SELECT pessoa_origem_id,initial_uuid,canonical_uuid,estado FROM #final_origens) d)
                + (SELECT COUNT_BIG(*) FROM (
                    SELECT pessoa_origem_id,initial_uuid,canonical_uuid,estado FROM #final_origens
                    EXCEPT SELECT pessoa_origem_id,initial_uuid,canonical_uuid,estado FROM #origens) d),
                (SELECT COUNT_BIG(*) FROM (
                    SELECT pessoa_observacao_id,pessoa_uuid,status FROM #vinculos
                    EXCEPT SELECT pessoa_observacao_id,pessoa_uuid,status FROM #final_vinculos) d)
                + (SELECT COUNT_BIG(*) FROM (
                    SELECT pessoa_observacao_id,pessoa_uuid,status FROM #final_vinculos
                    EXCEPT SELECT pessoa_observacao_id,pessoa_uuid,status FROM #vinculos) d),
                (SELECT COUNT_BIG(*) FROM (
                    SELECT pessoa_uuid,estado_identidade FROM #pessoas
                    EXCEPT SELECT pessoa_uuid,estado_identidade FROM #final_pessoas) d)
                + (SELECT COUNT_BIG(*) FROM (
                    SELECT pessoa_uuid,estado_identidade FROM #final_pessoas
                    EXCEPT SELECT pessoa_uuid,estado_identidade FROM #pessoas) d),
                (SELECT COUNT_BIG(*) FROM #origens a JOIN #final_origens b
                 ON b.pessoa_origem_id=a.pessoa_origem_id WHERE a.estado=N'REFERENCIA'
                 AND (b.estado<>a.estado OR b.canonical_uuid<>a.canonical_uuid OR b.canonical_uuid IS NULL)),
                (SELECT COUNT_BIG(*) FROM #origens a JOIN #final_origens b
                 ON b.pessoa_origem_id=a.pessoa_origem_id WHERE a.estado=N'INDEFINIDA' AND b.estado=N'REFERENCIA')
            """;
        async Task<(long Fulls, long Origins, long Links, long People, long Changed, long NewlyResolved)> Differences(
            SqlTransaction? transaction, CancellationToken ct)
        {
            await using var compare = new SqlCommand(differenceSql, conn, transaction);
            await using var reader = await compare.ExecuteReaderAsync(ct);
            if (!await reader.ReadAsync(ct)) throw new InvalidDataException("RUNNER_V9_REPEAT_COMPARISON_MISSING");
            return (reader.GetInt64(0), reader.GetInt64(1), reader.GetInt64(2),
                    reader.GetInt64(3), reader.GetInt64(4), reader.GetInt64(5));
        }

        Enter("repeat-compare");
        var (fulls, origins, links, people, changed, newlyResolved) = await Differences(null, budget.Token);
        Console.WriteLine(FormattableString.Invariant($"V9_DEV_REPEAT_COUNTS fulls={fulls} origins={origins} links={links} people={people}"));
        Console.WriteLine(FormattableString.Invariant(
            $"V9_DEV_REPEAT_TRANSITIONS changedReferences={changed} newlyResolved={newlyResolved}"));
        if (fulls != 2 || origins != 0 || links != 0 || people != 0)
            throw new InvalidDataException("RUNNER_V9_REPEAT_MATERIALIZED_DIVERGENCE");

        // Remove different keys from the private copies. Each direction must detect one missing row.
        Enter("repeat-negative-control");
        await using (var tx = (SqlTransaction)await conn.BeginTransactionAsync())
        {
            await using var perturb = new SqlCommand("""
                DELETE FROM #origens WHERE pessoa_origem_id=(SELECT MIN(pessoa_origem_id) FROM #origens);
                DELETE FROM #final_origens WHERE pessoa_origem_id=(SELECT MAX(pessoa_origem_id) FROM #final_origens);
                DELETE FROM #vinculos WHERE pessoa_observacao_id=(SELECT MIN(pessoa_observacao_id) FROM #vinculos);
                DELETE FROM #final_vinculos WHERE pessoa_observacao_id=(SELECT MAX(pessoa_observacao_id) FROM #final_vinculos);
                DELETE FROM #pessoas WHERE pessoa_uuid=(SELECT TOP (1) pessoa_uuid FROM #pessoas ORDER BY pessoa_uuid);
                DELETE FROM #final_pessoas WHERE pessoa_uuid=(SELECT TOP (1) pessoa_uuid FROM #final_pessoas ORDER BY pessoa_uuid DESC);
                """, conn, tx);
            await perturb.ExecuteNonQueryAsync();
            var control = await Differences(tx, CancellationToken.None);
            if (control.Origins != 2 || control.Links != 2 || control.People != 2)
                throw new InvalidDataException("RUNNER_V9_REPEAT_BIDIRECTIONAL_CONTROL");
            await tx.RollbackAsync();
        }
        Enter("repeat-receipt");
        await WriteNewAsync(root, "repeat-receipt.json", JsonSerializer.Serialize(new {
            schema = "V9_DEV_1K_REPEAT", commit = sha, attempt, firstRunId = prior, secondRunId = second.RunId,
            fulls, origins, links, people, eligible, winnerSha256 = Winner, bidirectionalNegativeControl = true, comparisonBudgetSeconds = comparisonSeconds, phaseElapsedMs = phaseTimes
        }));
    }
}
