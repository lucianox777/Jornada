#if INCREMENTAL_RANK_PROBE
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Core;
using Jornada.Linkage.Runner;
using Jornada.Operational.Sql;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Hosting;

namespace Jornada.Tests.Integration;

internal static class ThresholdEngineeringCut
{
    internal static async Task Execute(string[] args)
    {
        const string fixture = "eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09";
        var config = Host.CreateApplicationBuilder(Array.Empty<string>()).Configuration;
        var attempt = Guid.ParseExact(Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT")!, "D");
        if (args.Length != 4 || args[1] is not ("3" or "4") || !Guid.TryParse(args[2], out var delivery)
            || !int.TryParse(args[3], out var cut) || cut is < 1 or > 16
            || Environment.GetEnvironmentVariable("GITHUB_ACTIONS") != null
            || Directory.GetDirectories("/sys/class/net").Length != 1 || !Directory.Exists("/sys/class/net/lo")
            || !V9DevQueueCommand.QueueEnabled(config, attempt, fixture))
            throw new InvalidDataException("ENGINEERING_SCOPE");
        var sql = new OperationalSqlAdapter(config.GetConnectionString("Jornada")!);
        var scorer = await V9ControlledDevCohortScorer.CreateAsync(config, sql, attempt, default, "Development");
        await using var db = await sql.OpenAsync(default);
        if (scorer.WinnerSha256 != fixture || (scorer.Grant != null) != (args[1] == "4")
            || await V9DevDeliveryQueue.HeadAsync(db, true, default) != delivery)
            throw new InvalidDataException("ENGINEERING_HEAD");
        var observations = new Dictionary<long,V9ControlledDevCohortScorer.ThresholdObservation>();
        if (args[1] == "3")
        {
            scorer.ThresholdObserver = new(new V9CalibratorThresholds(), row => observations.Add(row.ObservationId, row));
            scorer.DiagnosticObserver = (run, ids, _, _, _, scores, candidates) =>
            {
                if (!observations.Keys.ToHashSet().SetEquals(ids) || ids.Count != observations.Count)
                    throw new InvalidDataException("ENGINEERING_COVERAGE");
                var records = scores.ToLookup(r => r.Source);
                foreach (var id in ids)
                {
                    var row = observations[id];
                    var census = row.Census;
                    var people = candidates[id].Select(c => c.PessoaUuid).ToHashSet();
                    var evidence = records[id].ToArray();
                    var scored = evidence.Where(r => r.Posterior.HasValue).ToArray();
                    if (row.RunId != run || census.CandidatePeople != people.Count
                        || evidence.Any(r => !people.Contains(r.Person) || r.Posterior.HasValue != r.LogOdds.HasValue)
                        || evidence.Select(r => r.Record).Distinct().Count() != evidence.Length
                        || census.SecureRecords != evidence.Length || census.ComparedRecords != evidence.Length
                        || census.ScoreableRecords != scored.Length || census.PeopleWithoutScoreableEvidence !=
                           people.Except(scored.Select(r => r.Person)).Count())
                        throw new InvalidDataException("ENGINEERING_CENSUS");
                }
            };
        }
        var runner = V9DevRunnerSetup.CreateRunner(config, sql, scorer);
        var result = await runner.RunV9ControlledDevAsync(new(LinkageRunType.INCREMENTAL, 9, null, null, null,
            100, 1, null, "V9_DEV_QUEUE", "PACKAGE_PROCESSED", delivery, true), attempt, default);
        if (result.Status != LinkageRunStatus.PUBLICADO || result.Elegiveis != result.Avaliados
            || args[1] == "3" && (result.Avaliados != observations.Count || observations.Values.Any(r => r.RunId != result.RunId)))
            throw new InvalidDataException("ENGINEERING_PUBLICATION");
        using var stream = new FileStream($"/private/round-2/threshold-{cut}.json", FileMode.CreateNew);
        await JsonSerializer.SerializeAsync(stream, new { attempt, delivery, cut, result, grant = scorer.Grant?.Id,
            observations = observations.Values.OrderBy(r => r.ObservationId) });
    }
}
#endif
