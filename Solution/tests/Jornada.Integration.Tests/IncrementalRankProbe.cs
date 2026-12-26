#if INCREMENTAL_RANK_PROBE
using System.Diagnostics;
using System.Globalization;
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Runner;
using Jornada.Linkage.Parameters.Worker;
using Jornada.Operational.Sql;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Configuration;

namespace Jornada.Tests.Integration;

// Dedicated measurement entry point. The scorer and transaction that publish the
// head are the admitted Runner binaries. Its existing read-only observer receives
// the actual DECIMAL scores before SQL rounds the persisted summary.
internal static class IncrementalRankProbe
{
    private static string? Exact(decimal? value) => value?.ToString("G29", CultureInfo.InvariantCulture);

    public static async Task Main(string[] args)
    {
        if (args is ["decision1931-public", var fixturePath])
        {
            await Decision1931.CheckPublicFixture(fixturePath);
            return;
        }
        if (args.FirstOrDefault() is "stock2099-control-derive" or "stock2099-control-install")
        {
            await Stock2097Probe.Control2099(args);return;
        }
        if (args.FirstOrDefault() is "stock2099-export" or "fusion1931-cpf")
        {
            await Stock2097Probe.Export2099(args);return;
        }
        if (args.FirstOrDefault() == "stock2099-index")
        {
            await Stock2097Probe.Prepare2099Index();return;
        }
        if (args.FirstOrDefault() == "gold2099-reader-profile")
        {
            await GoldOpen2099Probe.ProfileReaderAsync(args);
            return;
        }
        if (args.FirstOrDefault() == "gold2099-query-export")
        {
            await GoldOpen2099Probe.ExportAsync(args);
            return;
        }
        if (args.FirstOrDefault() == "stock2097-control-derive")
        {
            await Stock2097Probe.DeriveEngineeringControl(args);
            return;
        }
        if (args.FirstOrDefault() is "stock2097-derive" or "stock2097-install")
        {
            await Stock2097Probe.Execute(args);
            return;
        }
        if (args.FirstOrDefault() is "threshold-receipts" or "threshold-custody-receipts")
        {
            ThresholdEngineeringCut.Reconcile(args);
            return;
        }
        if (args.FirstOrDefault() is "threshold-engineering" or "threshold-custody")
        {
            await ThresholdEngineeringCut.Execute(args);
            return;
        }
        if (args.FirstOrDefault() == "lower38-evaluate")
        {
            await Lower38FrameEvaluation.RunAsync(args);
            return;
        }
        if (args.FirstOrDefault() == "p5-b40")
        {
            await IncrementalP5Probe.RunAsync(args);
            return;
        }
        string? Env(string key) => Environment.GetEnvironmentVariable(key);
        var config = Host.CreateApplicationBuilder(Array.Empty<string>()).Configuration;
        var attempt = Guid.ParseExact(Env("JORNADA_V9_DEV_ATTEMPT")!, "D");
        var measureBound = args.Length == 3 && args[2] == "source-fdr";
        if ((args.Length != 2 && !measureBound) || !Guid.TryParseExact(args[0], "D", out var delivery)
            || !int.TryParse(args[1], out var cut) || cut < 1 || cut > (Stock2097Probe.Accepted2099Custody ? 11 : 8)
            || Env("JORNADA_INCREMENTAL_RANK_WITNESS") != "true"
            || !V9DevQueueCommand.QueueEnabled(config, attempt, V9DevRunnerSetup.Campaign38Winner))
            throw new InvalidOperationException("INCREMENTAL_PROBE_ADMISSION");
        var root = new DirectoryInfo(Env("JORNADA_V9_E2E_PRIVATE_ROOT")!);
        if (Env("JORNADA_LOCAL_REHEARSAL_SEED") is not null)
        {
            await IncrementalLocalRehearsal.VerifyAsync(config, attempt, delivery, cut, measureBound, root);
        }
        else
        {
            if (Env("GITHUB_REF_PROTECTED") != "true" || Env("GITHUB_REPOSITORY") != "lucianox777/Jornada"
                || Env("GITHUB_REF") != "refs/heads/master" || Env("GITHUB_EVENT_NAME") != "workflow_dispatch"
                || Env("RUNNER_ENVIRONMENT") != "github-hosted")
                throw new InvalidOperationException("INCREMENTAL_PROBE_ADMISSION");
            if (root.Name != "round-" + Env("INCREMENTAL_ROUND") || !root.Exists || root.LinkTarget != null
                || root.Parent?.LinkTarget != null || root.Parent?.Name.StartsWith("winner38.", StringComparison.Ordinal) != true
                || root.Parent.Parent?.FullName != Env("RUNNER_TEMP"))
                throw new InvalidOperationException("INCREMENTAL_PROBE_PRIVATE_ROOT");
        }
        if (measureBound)
        {
            if (Env("JORNADA_INCREMENTAL_ORDER") is not ("A" or "B" or "C"))
                throw new InvalidDataException("INCREMENTAL_PROBE_ORDER");
            var path = new FileInfo(Path.Combine(root.FullName, $"source-groups-{cut}.json"));
            if (!path.Exists || path.LinkTarget != null || path.Length is <= 0 or > 4 * 1024 * 1024)
                throw new InvalidDataException("INCREMENTAL_SOURCE_GROUP_INPUT");
            var groups = JsonSerializer.Deserialize<V9IdentityClusterFdr.IdentityGroup[]>(await File.ReadAllBytesAsync(path.FullName));
            if (groups is not { Length: 10000 })
                throw new InvalidDataException("INCREMENTAL_SOURCE_GROUP_POPULATION");
            var bound = V9IdentityClusterFdr.UpperBoundForPopulationMeanRatioByAnyErrorCp(groups, 8, 24, .05);
            using var output = new FileStream(Path.Combine(root.FullName, $"source-bound-{cut}.json"), FileMode.CreateNew);
            await JsonSerializer.SerializeAsync(output, bound);
            return;
        }
        var diagnostics = Env("JORNADA_ORDER_A_DIAGNOSTIC") == "true" && Env("JORNADA_INCREMENTAL_ORDER") == "A"
            ? new IncrementalDiagnosticPhases(Path.Combine(root.FullName, $"phases-{cut}.log")) : null;
        diagnostics?.Record("ok");
        try
        {
            await DrainAsync(config, attempt, delivery, cut, root, diagnostics);
            diagnostics?.Record("ok");
        }
        catch (Exception ex)
        {
            diagnostics?.Record(IncrementalDiagnosticPhases.Classify(ex));
            throw;
        }
    }

    internal static Func<Guid> AttachWitness(V9ControlledDevCohortScorer scorer, OperationalSqlAdapter sql,
        DirectoryInfo root, Guid delivery, int cut, bool timing)
    {
        Guid observed = Guid.Empty;
        var d7 = scorer.Grant?.Stock2097 == true ? new IncrementalD7Witness() : null;
        if (d7 is not null) scorer.OriginEvidenceDiagnosticObserver = d7.Observe;
        if (timing)
        {
            scorer.DiagnosticTimingObserver = (read, snapshot, grouping, scoring, translation) =>
            {
                using var output = new FileStream(Path.Combine(root.FullName, $"timing-{cut}.json"),
                    FileMode.CreateNew, FileAccess.Write, FileShare.None);
                JsonSerializer.Serialize(output, new { readMs = read, snapshotMs = snapshot, groupingMs = grouping,
                    scoringMs = scoring, translationMs = translation });
            };
        }
        scorer.DiagnosticObserver = (run, ids, edges, groups, directions, scores, candidates) =>
        {
            if (observed != Guid.Empty || ids.Count != groups.Count || ids.Count != candidates.Count)
                throw new InvalidDataException("INCREMENTAL_PROBE_COVERAGE");
            d7?.Verify(run, ids);
            d7?.Write(root, run, delivery, cut, ids.Count);
            observed = run;
            if (Environment.GetEnvironmentVariable("JORNADA_PAIRED_2011") == "true")
            {
                // No later package is admitted until this synchronous observer returns.
                // Re-read the admitted variant's provenance on a separate read-only
                // snapshot for the scorer's actual UUID union, before publication.
                var people = candidates.Values.SelectMany(rows => rows)
                    .Select(row => row.PessoaUuid).Distinct().ToArray();
                using var read = sql.CreateConnection();
                read.Open();
                using var snapshot = read.BeginTransaction(System.Data.IsolationLevel.Snapshot);
                var provenance = V9ControlledDevSecureOriginReader.ReadAsync(read, snapshot, people, default)
                    .GetAwaiter().GetResult();
                using var proof = new FileStream(Path.Combine(root.FullName, $"provenance-{cut}.json"),
                    FileMode.CreateNew, FileAccess.Write, FileShare.None);
                JsonSerializer.Serialize(proof, provenance);
                snapshot.Commit();
            }
            var path = Path.Combine(root.FullName, $"rank-{cut}.json");
            using var file = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None);
            JsonSerializer.Serialize(file, new {
                run, delivery, cut, edges,
                sources = ids.Select((source, i) => new { source, group = groups[i + 1],
                    candidates = candidates[source].Select(c => c.PessoaUuid) }),
                silver = directions.Select(s => new { source = ids[s.Source - 1], target = ids[s.Target - 1],
                    odds = Exact(s.LogOdds), posterior = Exact(s.Posterior) }),
                gold = scores.Select(s => new { source = s.Source, record = s.Record, person = s.Person,
#if DEV_PROFILE_G4
                    excludedByG4 = s.ExcludedByG4,
#endif
                    odds = Exact(s.LogOdds), posterior = Exact(s.Posterior) })
            });
        };
        return () => observed;
    }

    private static async Task DrainAsync(IConfiguration config, Guid attempt, Guid delivery, int cut,
        DirectoryInfo root, IncrementalDiagnosticPhases? diagnostics)
    {
        var sql = new OperationalSqlAdapter(config.GetConnectionString("Jornada")!);
        var scorer = await V9ControlledDevCohortScorer.CreateAsync(config, sql, attempt, default, "Development");
        if (diagnostics != null) scorer.DiagnosticPhaseObserver = diagnostics.Phase;
        if (scorer.WinnerSha256 != V9DevRunnerSetup.Campaign38Winner
            && !(Stock2097Probe.Accepted2099Custody && scorer.Grant?.Stock2097 == true
                 && V9DevQueueCommand.QueueEnabled(config, attempt, scorer.WinnerSha256, scorer.Grant)))
            throw new InvalidOperationException("INCREMENTAL_PROBE_WINNER");
        await using var db = await sql.OpenAsync(default);
        if (await V9DevDeliveryQueue.HeadAsync(db, false, default) != delivery
            || await V9DevDeliveryQueue.HeadAsync(db, true, default) != delivery)
            throw new InvalidOperationException("INCREMENTAL_PROBE_HEAD");
        if (Environment.GetEnvironmentVariable("JORNADA_P3_CAUSAL") == "true"
            && Environment.GetEnvironmentVariable("JORNADA_P3_TARGET_ORDER") is "A" or "B" or "C")
        {
            var selection = await V9ControlledDevSelection.VerifyAsync(config, sql, attempt, default);
            var planner = V9FittedSnapshotExecutionRuntime.Load(selection.Runtime.FrozenWinner.SerializeUtf8(),
                selection.Runtime.WinnerSha256);
            scorer.DiagnosticPhaseObserver = phase =>
            {
                diagnostics?.Phase(phase);
                if (phase == "full-grouping")
                    IncrementalCausalProjection.BeforeDecision(db, root, cut, planner);
            };
        }
        var observedRun = AttachWitness(scorer, sql, root, delivery, cut,
            Environment.GetEnvironmentVariable("JORNADA_INCREMENTAL_ORDER") is "A" or "B" or "C");
#if INCREMENTAL_P1_REFERENCE
        var runner = V9DevRunnerSetup.CreateRunner(config, sql, scorer, root.FullName);
#else
        var runner = V9DevRunnerSetup.CreateRunner(config, sql, scorer);
#endif
        if (diagnostics != null) runner.DevPhaseObserver = diagnostics.Phase;
        var request = new ProbabilisticLinkageRunRequest(LinkageRunType.INCREMENTAL, 9, null, null, null,
            100, 1, null, "V9_DEV_QUEUE", "PACKAGE_PROCESSED", delivery, true);
        var measurePublication = Environment.GetEnvironmentVariable("JORNADA_P3_TARGET_ORDER") is "vinculo-vigente" or "cpf-vigente"
            || Stock2097Probe.Accepted2099Custody && Environment.GetEnvironmentVariable("JORNADA_E2E_ACCEPTED_PROFILE_MODE") == "V10";
        long? publicationStarted = null;
        if (measurePublication)
        {
            runner.DevPhaseObserver = phase =>
            {
                if (phase == "full-publication")
                {
                    if (publicationStarted.HasValue)
                        throw new InvalidDataException("INCREMENTAL_PROBE_DUPLICATE_PUBLICATION");
                    publicationStarted = Stopwatch.GetTimestamp();
                }
            };
        }
        var started = Stopwatch.GetTimestamp();
        var result = await runner.RunV9ControlledDevAsync(request, attempt, default);
        var finished = Stopwatch.GetTimestamp();
        if (measurePublication)
        {
            var boundary = publicationStarted ?? throw new InvalidDataException("INCREMENTAL_PROBE_MISSING_PUBLICATION");
            using var output = new FileStream(Path.Combine(root.FullName, $"runner-phase-{cut}.json"), FileMode.CreateNew);
            JsonSerializer.Serialize(output, new
            {
                beforePublicationMs = Stopwatch.GetElapsedTime(started, boundary).TotalMilliseconds,
                publicationToReturnMs = Stopwatch.GetElapsedTime(boundary, finished).TotalMilliseconds,
                runnerMs = Stopwatch.GetElapsedTime(started, finished).TotalMilliseconds
            });
        }
        if (result.RunId == Guid.Empty || result.RunId != observedRun() || await V9DevDeliveryQueue.HeadAsync(db, false, default) != null)
            throw new InvalidDataException("INCREMENTAL_PROBE_PUBLICATION");
        if (Environment.GetEnvironmentVariable("JORNADA_P3_CAUSAL") == "true"
            && Environment.GetEnvironmentVariable("JORNADA_P3_TARGET_ORDER") is "A" or "B" or "C")
            await IncrementalCausalProjection.CaptureAsync(db, root, cut);
    }
}
#endif
