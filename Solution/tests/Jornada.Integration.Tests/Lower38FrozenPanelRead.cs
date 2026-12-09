using System.Data;
using System.Diagnostics;
using Jornada.Contracts;
using Jornada.Linkage.Parameters.Worker;
using Jornada.Linkage.Runner;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

// Caller supplies the authenticated, frozen exogenous rows first, followed by
// prospective queries. New sources have no established link or CPF review.
// The same read-only snapshot supplies operational blocking, b1 records and the
// complete physical Silver adjacency. No query publishes into a peer's stock.
internal static class Lower38FrozenPanelRead
{
    internal sealed record Input(int Unit, string Manager, IdentityObservation Observation,
        Guid? PriorReference, bool CpfReview);
    internal sealed record Output(int Position, ProbabilisticLinkageDecision Decision,
        V9OperationalCandidateRead.Receipt Candidates, string EvidenceSha256, bool PassAvailable);

    internal sealed record Cost(int ContextRows, int Queries, int FullBatches, long PhysicalEdges,
        long IsolatedRows, long IsolatedEdges, double GraphSeconds, double GoldSeconds, double IsolatedSeconds, double FullSeconds);
    internal sealed record Result(Output[] Rows, Cost Cost);

    internal sealed record WorkEstimate(int Batches, int Finished, int Queries, double WorstSeconds,
        double ProjectedRemainingSeconds, double AvailableSeconds);

    private sealed record EdgeScore(int Peer, decimal? Odds, decimal? Posterior, decimal? ReverseOdds, decimal? ReversePosterior);
    private sealed record Checked(Output Row, int[] Members, EdgeScore[] Silver);

    internal static async Task<Result> ReadAsync(SqlConnection db, SqlTransaction snapshot,
        V9OperationalPinnedCohortRuntime runtime, Guid attempt, IReadOnlyList<Input> inputs, DateTimeOffset workUntil,
        Action<WorkEstimate> reportWork, CancellationToken ct)
    {
        if (runtime.WinnerSha256 != V9DevRunnerSetup.Campaign38Winner
            || snapshot.Connection != db || snapshot.IsolationLevel != IsolationLevel.Snapshot
            || inputs.Any(x => x.Observation.Cpf is not null || x.Observation.ResolutionAttributes is { Count: > 0 }
                || x.Unit > 0 && (x.PriorReference.HasValue || x.CpfReview)))
            throw new InvalidDataException("LOWER38_PANEL_SCOPE");
        await V9DisposableAttemptDatabase.VerifyAsync(db, attempt, ct, snapshot);
        var queryUnits = inputs.Where(x => x.Unit > 0).Select(x => x.Unit).ToArray();
        if (queryUnits.Length == 0 || queryUnits.Distinct().Count() != queryUnits.Length)
            throw new InvalidDataException("LOWER38_PANEL_ONE_QUERY_PER_ORIGIN");
        var winner = runtime.FrozenWinner;
        var planner = V9FittedSnapshotExecutionRuntime.Load(winner.SerializeUtf8(), runtime.WinnerSha256);
        await V9OperationalBlockingManifest.ReadIsolatedAsync(db, snapshot, planner, ct);
        var frozen = inputs.Select((x, i) => new V9FrozenRunObservation(i + 1, x.Observation)).ToArray();
        var managers = inputs.Select((x, i) => ((long)i + 1, x.Manager)).ToDictionary();
        var watch = Stopwatch.StartNew();
        var graph = await V9ControlledDevSilverGraph.ReadAsync(db, snapshot, winner, frozen, managers, ct);
        var graphSeconds = watch.Elapsed.TotalSeconds;
        watch.Restart();
        var frames = new V9OperationalCandidateRead.Receipt[inputs.Count];
        var pass = new bool[inputs.Count];
        for (var i = 0; i < inputs.Count; i++)
        {
            pass[i] = planner.Plan(inputs[i].Observation).Count > 0;
            frames[i] = await V9OperationalCandidateRead.ReadAsync(db, snapshot, planner, inputs[i].Observation,
                ct, useIsolatedProjection: true);
            if (frames[i].CandidateCount > 100_000 || frames[i].CandidateCount != frames[i].CandidateUuids.Count)
                throw new InvalidDataException("LOWER38_PANEL_GOLD_CENSUS");
        }
        var people = frames.SelectMany(f => f.CandidateUuids).Distinct().ToArray();
        var catalog = new Dictionary<Guid, V9ControlledDevOperationalCandidateSource.GoldCandidate>();
        await using (var command = new SqlCommand("""
            SELECT g.pessoa_uuid,g.estado_identidade,g.nome_completo,g.data_nascimento,g.nome_mae
            FROM OPENJSON(@people) WITH (id uniqueidentifier '$') p
            JOIN gold.pessoa g ON g.pessoa_uuid=p.id;
            """, db, snapshot))
        {
            command.Parameters.Add("@people", SqlDbType.NVarChar, -1).Value = System.Text.Json.JsonSerializer.Serialize(people);
            await using var reader = await command.ExecuteReaderAsync(ct);
            while (await reader.ReadAsync(ct))
            {
                var id = reader.GetGuid(0);
                catalog.Add(id, V9ControlledDevOperationalCandidateSource.PreserveReferenceEvidence(id,
                    reader.GetString(1), reader.IsDBNull(2) ? null : reader.GetString(2),
                    reader.IsDBNull(3) ? null : DateOnly.FromDateTime(reader.GetDateTime(3)),
                    reader.IsDBNull(4) ? null : reader.GetString(4)));
            }
        }
        if (!people.ToHashSet().SetEquals(catalog.Keys))
            throw new InvalidDataException("LOWER38_PANEL_GOLD_REFERENCE");
        var evidence = await V9ControlledDevSecureOriginReader.ReadAsync(db, snapshot, people, ct);
        var recordScores = new IReadOnlyList<V9ControlledDevSecureEvidenceScore.RecordScore>[inputs.Count];
        var raw = inputs.Select((x, i) => V9ControlledDevSecureEvidenceScore.ScoreFromOrigins(
            winner, runtime.ModelId, x.Observation, frames[i].CandidateUuids, evidence,
            observe: values => recordScores[i] = values)).ToArray();
        // Repeat the native, authenticated UUID census inside the pinned snapshot.
        // Meter b1 again from an independent read of the secure origin catalog.
        // All individual evidence stays in memory, including abstaining record scores.
        var queryFrames = new Dictionary<int, V9OperationalCandidateRead.Receipt>();
        foreach (var i in Enumerable.Range(0, inputs.Count).Where(i => inputs[i].Unit > 0))
        {
            var check = await V9OperationalCandidateRead.ReadAsync(db, snapshot, planner, inputs[i].Observation,
                ct, useIsolatedProjection: true);
            if (check.CandidateCount != frames[i].CandidateCount || check.CanonicalUuidsSha256 != frames[i].CanonicalUuidsSha256
                || !check.CandidateUuids.SequenceEqual(frames[i].CandidateUuids))
                throw new InvalidDataException("LOWER38_PANEL_GOLD_MEMBERSHIP");
            queryFrames.Add(i, check);
        }
        var repeatedEvidence = await V9ControlledDevSecureOriginReader.ReadAsync(db, snapshot,
            queryFrames.Values.SelectMany(f => f.CandidateUuids).Distinct().ToArray(), ct);
        foreach (var (i, frame) in queryFrames)
        {
            IReadOnlyList<V9ControlledDevSecureEvidenceScore.RecordScore>? repeatedScores = null;
            var check = V9ControlledDevSecureEvidenceScore.ScoreFromOrigins(winner, runtime.ModelId, inputs[i].Observation,
                frame.CandidateUuids, repeatedEvidence, observe: values => repeatedScores = values);
            if (check != raw[i] || repeatedScores == null || !repeatedScores.SequenceEqual(recordScores[i]))
                throw new InvalidDataException("LOWER38_PANEL_GOLD_RANK");
        }

        var goldSeconds = watch.Elapsed.TotalSeconds;
        watch.Restart();
        var rows = inputs.Select((x, i) => new V9PhysicalCalibrationObservation(i + 1, "UNLABELED", "DEV",
            x.Manager, x.Observation.NomeCompleto, x.Observation.NomeMae, x.Observation.DataNascimento)).ToArray();
        var panel = new Lower38PanelSilver(rows, inputs.Select(x => x.Unit).ToArray(),
            graph.Edges.Where(e => !inputs[e.A - 1].CpfReview && !inputs[e.B - 1].CpfReview).ToArray());
        Checked[] Replay(Lower38PanelSilver.Graph sub)
        {
            ct.ThrowIfCancellationRequested();
            IReadOnlyList<V9DevDirectionalScore>? directions = null;
            var replay = runtime.ScoreControlledDevCohort(sub.Rows, sub.Edges, values => directions = values);
            if (replay.SnapshotSha256 != runtime.WinnerSha256 || directions?.Count != 2L * sub.Edges.Length)
                throw new InvalidDataException("LOWER38_PANEL_REPLAY");
            var original = sub.Rows.Select((row, i) => ((long)row.ObservationId, sub.OriginalPositions[i] - 1))
                .ToDictionary();
            var groups = replay.IdentityByObservation.ToDictionary(x => (long)x.Key, x => x.Value);
            var decisions = original.ToDictionary(x => x.Key, x => raw[x.Value].Decision);
            var candidates = original.ToDictionary(x => x.Key,
                x => (IReadOnlyList<V9ControlledDevOperationalCandidateSource.GoldCandidate>)frames[x.Value]
                    .CandidateUuids.Select(id => catalog[id]).ToArray());
            var established = original.Where(x => inputs[x.Value].PriorReference.HasValue)
                .ToDictionary(x => x.Key, x => inputs[x.Value].PriorReference!.Value);
            var neighbors = sub.Edges.SelectMany(e => new long[] {e.A, e.B}).ToHashSet();
            var noPass = original.Where(x => !pass[x.Value]).Select(x => x.Key).ToHashSet();
            var reviewed = original.Where(x => inputs[x.Value].CpfReview).Select(x => x.Key).ToHashSet();
            var translated = V9ControlledDevGroupGoldR1.TranslateWithCpfReviews(groups, decisions, candidates,
                established, neighbors, noPass, reviewed);
            var membership = groups.GroupBy(kv => kv.Value).ToDictionary(g => g.Key,
                g => g.Select(kv => original[kv.Key] + 1).Order().ToArray());
            var directional = directions!.ToDictionary(d => (d.Source, d.Target));
            var outgoing = directional.Values.ToLookup(d => d.Source);
            var results = new List<Checked>();
            foreach (var position in sub.QueryPositions)
            {
                var i = original[position];
                var row = new Output(i + 1, translated[position], frames[i],
                    raw[i].EvidenceReceipt.EvidenceMembershipSha256, pass[i]);
                results.Add(new(row, membership[groups[position]], outgoing[position]
                    .Select(d => {
                        var reverse = directional[(d.Target, d.Source)];
                        return new EdgeScore(original[d.Target] + 1, d.LogOdds, d.Posterior, reverse.LogOdds, reverse.Posterior);
                    }).OrderBy(d => d.Peer).ToArray()));
            }
            return results.ToArray();
        }

        long isolatedRows = 0, isolatedEdges = 0;
        var isolated = new Dictionary<int, Checked>();
        foreach (var unit in queryUnits)
        {
            var slice = panel.Project(unit);
            isolatedRows += slice.Rows.Length;
            isolatedEdges += slice.Edges.Length;
            foreach (var witness in Replay(slice)) isolated.Add(witness.Row.Position, witness);
        }
        var isolatedSeconds = watch.Elapsed.TotalSeconds;
        watch.Restart();
        var batches = panel.IndependentBatches();
        var output = new List<Output>(isolated.Count);
        var finished = 0;
        var worst = 0d;
        foreach (var batch in batches)
        {
            var batchWatch = Stopwatch.StartNew();
            var sub = panel.FullBatch(batch);
            // Re-run the genuine physical blocking join on the full stock and only
            // these queries. The table is connection-local and contains no Gold state.
            await using (var clear = new SqlCommand("DELETE FROM #v9_dev_silver_sig", db, snapshot))
                await clear.ExecuteNonQueryAsync(ct);
            var batchInputs = sub.OriginalPositions.Select(id => inputs[id - 1]).ToArray();
            var nativeRows = batchInputs.Select((x, i) => new V9FrozenRunObservation(i + 1, x.Observation)).ToArray();
            var nativeGraph = await V9ControlledDevSilverGraph.ReadAsync(db, snapshot, winner, nativeRows,
                batchInputs.Select((x, i) => ((long)i + 1, x.Manager)).ToDictionary(), ct);
            var edges = nativeGraph.Edges.Where(e => !batchInputs[e.A - 1].CpfReview && !batchInputs[e.B - 1].CpfReview);
            if (!edges.SequenceEqual(sub.Edges)) throw new InvalidDataException("LOWER38_PANEL_NATIVE_BLOCKING");
            foreach (var native in Replay(sub))
            {
                if (!isolated.Remove(native.Row.Position, out var single) || native.Row.Decision != single.Row.Decision
                    || !single.Members.SequenceEqual(native.Members) || !single.Silver.SequenceEqual(native.Silver))
                    throw new InvalidDataException("LOWER38_PANEL_NATIVE_PARITY");
                output.Add(native.Row);
            }
            finished++;
            worst = Math.Max(worst, batchWatch.Elapsed.TotalSeconds);
            var estimate = new WorkEstimate(batches.Length, finished, queryUnits.Length, worst,
                (batches.Length - finished) * worst * 1.25, (workUntil - DateTimeOffset.UtcNow).TotalSeconds);
            reportWork(estimate);
            if (estimate.AvailableSeconds <= estimate.ProjectedRemainingSeconds)
                throw new InvalidDataException("LOWER38_PANEL_COST_WINDOW");
        }
        if (isolated.Count != 0 || output.Count != queryUnits.Length)
            throw new InvalidDataException("LOWER38_PANEL_INCOMPLETE");
        return new(output.OrderBy(row => row.Position).ToArray(), new(inputs.Count - queryUnits.Length,
            queryUnits.Length, batches.Length, graph.Edges.Count, isolatedRows, isolatedEdges, graphSeconds,
            goldSeconds, isolatedSeconds, watch.Elapsed.TotalSeconds));
    }
}
