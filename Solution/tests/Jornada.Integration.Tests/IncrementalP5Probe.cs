#if INCREMENTAL_RANK_PROBE
using System.Diagnostics;
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Runner;
using Jornada.Operational.Sql;
using Jornada.Linkage.Parameters.Worker;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Hosting;

namespace Jornada.Tests.Integration;

internal static class IncrementalP5Probe
{
    internal static async Task RunAsync(string[] args)
    {
        var config = Host.CreateApplicationBuilder(Array.Empty<string>()).Configuration;
        var attempt = Guid.ParseExact(Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT")!, "D");
        var mode = Environment.GetEnvironmentVariable("JORNADA_P5_MODE");
        var small = (mode is "local-reference" or "local-diagnostic")
            && Environment.GetEnvironmentVariable("GITHUB_ACTIONS") == null
            && (Environment.GetEnvironmentVariable("JORNADA_DIAGNOSTIC_BASES") is "160" or "1000");
        var contrast = mode is "contrast-local" or "contrast-hosted";
        var groupStudy = mode is "groups-hosted" or "groups-local" or "groups-reference" or "lower38-proof";
        var panel = mode is "lower38-small" or "lower38-train" or "lower38-validation";
        var hosted = mode is "hosted" or "contrast-hosted" or "groups-hosted";
        var seed = mode switch {
            "lower38-train" => "61709", "lower38-validation" => "71709",
            _ => hosted ? "41709" : "31709"
        };
        if (args.Length != 3 || !Guid.TryParseExact(args[1], "D", out var delivery)
            || !int.TryParse(args[2], out var cut) || cut is < 1 or > 32
            || (!small && !contrast && !groupStudy && !panel && mode is not ("hosted" or "rehearsal")) || panel && cut > 10 || groupStudy && cut > 16 || (small || contrast) && cut > 8 || mode == "rehearsal" && cut != 1
            || Environment.GetEnvironmentVariable("JORNADA_P5_SEED") != seed
            || Environment.GetEnvironmentVariable("JORNADA_P5_ORDER") != "B"
            || Directory.GetDirectories("/sys/class/net").Length != 1 || !Directory.Exists("/sys/class/net/lo")
            || !V9DevQueueCommand.QueueEnabled(config, attempt, V9DevRunnerSetup.Campaign38Winner))
            throw new InvalidDataException("P5_SCOPE");
        var connection = new SqlConnectionStringBuilder(config.GetConnectionString("Jornada"));
        if (connection.DataSource != "127.0.0.1,1433" || connection.InitialCatalog != $"JornadaV9Dev_{attempt:N}")
            throw new InvalidDataException("P5_DATABASE");
        var sql = new OperationalSqlAdapter(connection.ConnectionString);
        var scorer = await V9ControlledDevCohortScorer.CreateAsync(config, sql, attempt, default, "Development");
        await using var db = await sql.OpenAsync(default);
        if (scorer.WinnerSha256 != V9DevRunnerSetup.Campaign38Winner
            || await V9DevDeliveryQueue.HeadAsync(db, true, default) != delivery)
            throw new InvalidDataException("P5_QUEUE");
        await using var head = new SqlCommand("SELECT COUNT(*) FROM ingestao.v9_fila_entrega WHERE ordinal=@n AND entrega_id=@id AND run_id IS NULL", db);
        head.Parameters.AddWithValue("@n", cut);
        head.Parameters.AddWithValue("@id", delivery);
        if ((int)(await head.ExecuteScalarAsync())! != 1)
            throw new InvalidDataException("P5_ORDINAL");

        var runner = V9DevRunnerSetup.CreateRunner(config, sql, scorer);
        var root = new DirectoryInfo("/private/round-2");
        Func<Guid>? observedRun = null;
        if (mode == "local-diagnostic" || contrast || (groupStudy && mode != "groups-reference"))
        {
            var selection = await V9ControlledDevSelection.VerifyAsync(config, sql, attempt, default);
            var planner = V9FittedSnapshotExecutionRuntime.Load(selection.Runtime.FrozenWinner.SerializeUtf8(),
                selection.Runtime.WinnerSha256);
            scorer.DiagnosticPhaseObserver = phase =>
            {
                if (phase == "full-grouping") IncrementalCausalProjection.BeforeDecision(db, root, cut, planner);
            };
            observedRun = IncrementalRankProbe.AttachWitness(scorer, sql, root, delivery, cut, true);
        }
        Lower38PanelCapture? frozenPanel = null;
        if (panel && cut == 10)
        {
            var selection = await V9ControlledDevSelection.VerifyAsync(config, sql, attempt, default);
            scorer.DiagnosticPhaseObserver = phase =>
            {
                if (phase != "full-grouping") return;
                if (frozenPanel != null) throw new InvalidDataException("LOWER38_DUPLICATE_FREEZE");
                frozenPanel = Lower38PanelCapture.OpenAsync(sql, selection.Runtime, attempt).GetAwaiter().GetResult();
            };
        }
        var clock = Stopwatch.StartNew();
        var marks = new List<object>();
        using var counters = new SqlCommand(File.ReadAllText("scripts/incremental-p5-reads.sql"), db);
        void Mark(string phase)
        {
            using var row = counters.ExecuteReader();
            if (!row.Read()) throw new InvalidDataException("P5_SQL_COUNTERS");
            marks.Add(new { phase, ms = clock.Elapsed.TotalMilliseconds, reads = row.GetInt64(0),
                bytesRead = row.GetInt64(1), pageLookups = row.GetInt64(2),
                rssBytes = Environment.WorkingSet, freeBytes = new DriveInfo("/private").AvailableFreeSpace });
        }
        Lower38NativeProof.Counts? proof = null;
        runner.DevPhaseObserver = phase =>
        {
            Mark(phase);
            if (mode != "lower38-proof" || phase != "full-publication") return;
            if (proof != null || observedRun == null || scorer.Maintenance == null)
                throw new InvalidDataException("LOWER38_PUBLICATION_EPOCH");
            proof = Lower38NativeProof.Compare(db, scorer.Maintenance, attempt, delivery, observedRun(), cut, root);
        };
        Mark("start");
        var request = new ProbabilisticLinkageRunRequest(LinkageRunType.INCREMENTAL, 9, null, null, null,
            100, 1, null, "V9_DEV_QUEUE", "PACKAGE_PROCESSED", delivery, true);
        ProbabilisticLinkageRunSummary result;
        try
        {
            result = await runner.RunV9ControlledDevAsync(request, attempt, default);
            Mark("end");
            if (panel && cut == 10)
                await (frozenPanel ?? throw new InvalidDataException("LOWER38_MISSING_FREEZE")).FinishAsync(root, result.RunId);
        }
        catch (Exception error) when (mode == "lower38-proof")
        {
            var code = error switch
            {
                InvalidDataException e when e.Message is "LOWER38_CUSTODY" or "LOWER38_WITNESS_PROCESS"
                    or "LOWER38_WITNESS_FAILED" or "LOWER38_EPOCH" or "LOWER38_PROTECTION_INVENTORY"
                    or "LOWER38_RAW_OR_REFERENCE_CHANGED" or "LOWER38_PROTECTED_OR_UNEXPLAINED"
                    or "LOWER38_UNEXPLAINED_CREATION" or "LOWER38_PROPAGATION" or "LOWER38_PUBLICATION_CONTRACT"
                    or "LOWER38_PUBLICATION_STATE_MISSING" or "LOWER38_RAW_STATUS_MISSING"
                    or "LOWER38_PUBLICATION_DIGEST" or "LOWER38_ROLLBACK_OR_CENSUS" => e.Message,
                SqlException => "SQL",
                InvalidCastException => "RESULT_TYPE",
                KeyNotFoundException => "MISSING_MEMBER",
                _ => "UNCLASSIFIED"
            };
            File.WriteAllText(Path.Combine(root.FullName, $"lower38-guard-{cut}.txt"), code);
            throw;
        }
        finally
        {
            if (frozenPanel != null) await frozenPanel.DisposeAsync();
        }
        if (await V9DevDeliveryQueue.HeadAsync(db, false, default) != null)
            throw new InvalidDataException("P5_UNPUBLISHED");
        if (observedRun != null)
        {
            if (result.RunId == Guid.Empty || observedRun() != result.RunId) throw new InvalidDataException("P5_DIAGNOSTIC_RUN");
            await IncrementalCausalProjection.CaptureAsync(db, root, cut);
        }
        if (contrast && cut == 8)
        {
            var selected = await V9ControlledDevSelection.VerifyAsync(config, sql, attempt, default);
            await IncrementalP5BatchContrast.RunAsync(db, selected.Runtime, root);
        }
        if (mode == "lower38-proof")
        {
            using var aggregate = new FileStream(Path.Combine(root.FullName, $"lower38-counts-{cut}.json"), FileMode.CreateNew);
            await JsonSerializer.SerializeAsync(aggregate, proof ?? throw new InvalidDataException("LOWER38_PROOF_MISSING"), JsonSerializerOptions.Web);
        }
        using var receipt = new FileStream($"/private/round-2/p5-runner-{cut}.json", FileMode.CreateNew);
        await JsonSerializer.SerializeAsync(receipt, new { delivery, run = result.RunId, cut, marks });
    }
}
#endif
