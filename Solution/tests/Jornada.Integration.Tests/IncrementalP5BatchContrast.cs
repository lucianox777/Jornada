#if INCREMENTAL_RANK_PROBE
using System.Data;
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Parameters.Worker;
using Jornada.Linkage.Runner;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

// Only the projection of the sealed packages is visible here. Truth and SQL publication
// snapshots are reconciled by the harness after the two scientific replays finish.
internal static class IncrementalP5BatchContrast
{
    internal sealed record Input(int Cut, int Position, string Manager, string? Name, string? Mother, DateOnly? Birth);

    internal static async Task RunAsync(SqlConnection db, V9OperationalPinnedCohortRuntime runtime, DirectoryInfo folder)
    {
        var input = JsonSerializer.Deserialize<Input[]>(File.ReadAllBytes(Path.Combine(folder.FullName, "batch-input.json")))
            ?? throw new InvalidDataException("P5_BATCH_INPUT");
        if (input.Length == 0 || !input.Select(x => x.Position).SequenceEqual(Enumerable.Range(1, input.Length))
            || !input.Select(x => x.Cut).Distinct().SequenceEqual(Enumerable.Range(1, 8))
            || !input.Select(x => x.Cut).SequenceEqual(input.Select(x => x.Cut).Order()))
            throw new InvalidDataException("P5_BATCH_ORDER");
        var frozen = input.Select(x => new V9FrozenRunObservation(x.Position,
            new IdentityObservation(null, "SEM_CPF", x.Name, x.Birth, x.Mother))).ToArray();
        await V9ControlledDevSilverGraph.PrepareTempTableAsync(db, default);
        await using var tx = (SqlTransaction)await db.BeginTransactionAsync(IsolationLevel.Snapshot);
        var graph = await V9ControlledDevSilverGraph.ReadAsync(db, tx, runtime.FrozenWinner, frozen,
            input.ToDictionary(x => (long)x.Position, x => x.Manager), default);
        await tx.CommitAsync();

        var grouping = runtime.FrozenWinner.Payload.CandidateGrouping ?? throw new InvalidDataException("P5_BATCH_MODEL");
        var minimumOdds = (decimal)Math.Log((double)grouping.MinimumPairPosterior / (1d - (double)grouping.MinimumPairPosterior));

        async Task ReplayAsync(Input[] ordered, string output)
        {
            var indices = ordered.Select((x, i) => (x.Position, Number: i + 1)).ToDictionary(x => x.Position, x => x.Number);
            var cohort = ordered.Select((x,i) => new V9PhysicalCalibrationObservation(i+1, "UNLABELED", "DEV",
                x.Manager, x.Name, x.Mother, x.Birth)).ToArray();
            var edges = graph.Edges.Select(e => (X:indices[e.A], Y:indices[e.B]))
                .Select(e => (Math.Min(e.X,e.Y), Math.Max(e.X,e.Y))).OrderBy(e=>e.Item1).ThenBy(e=>e.Item2).ToArray();
            IReadOnlyList<V9DevDirectionalScore>? directions = null;
            var replay = runtime.ScoreControlledDevCohort(cohort, edges, scores => directions = scores);
            if (replay.SnapshotSha256 != runtime.WinnerSha256 || directions?.Count != 2L * edges.Length
                || replay.Decisions.Count != input.Length) throw new InvalidDataException("P5_BATCH_REPLAY");
            var groups = replay.IdentityByObservation.GroupBy(x => x.Value).ToDictionary(g => g.Key,
                g => g.Select(x=>ordered[x.Key-1].Position).Min());
            var decisions = replay.Decisions.Select(x => new { position = ordered[x.ObservationId-1].Position,
                group = groups[replay.IdentityByObservation[x.ObservationId]],
                status = x.Decision.Status.ToString(), reason = x.Decision.Motivo,
                target = x.Decision.PessoaUuidResolvido is Guid uuid ? (int?)groups[uuid] : null });
            var normalized = directions!.Select(d => new { source=ordered[d.Source-1].Position,
                target=ordered[d.Target-1].Position, odds=d.LogOdds });
            await using var stream = new FileStream(Path.Combine(folder.FullName,output), FileMode.CreateNew);
            await JsonSerializer.SerializeAsync(stream, new { decisions, directions=normalized, edges=edges.Length, minimumOdds,
                model=runtime.WinnerSha256, graph=graph.CanonicalEdgesSha256 });
        }
        await ReplayAsync(input, "batch-sealed.json");
        await ReplayAsync(input.GroupBy(x => x.Cut).SelectMany(g => g.Reverse()).ToArray(), "batch-reversed.json");
    }
}
#endif
