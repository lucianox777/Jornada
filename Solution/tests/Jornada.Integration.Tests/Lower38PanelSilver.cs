using Jornada.Linkage.Parameters.Worker;

namespace Jornada.Tests.Integration;

// Private harness only. The operational SQL signature join is pairwise. Keep its
// complete physical edge set (including weak edges), before using any score.
// Unit zero is the sealed exogenous Silver context. Positive units are isolated
// query bundles assigned by the sampling harness before generating observations.
internal sealed class Lower38PanelSilver
{
    internal sealed record Graph(V9PhysicalCalibrationObservation[] Rows, (int A, int B)[] Edges,
        int[] QueryPositions, int[] OriginalPositions);

    private readonly V9PhysicalCalibrationObservation[] rows;
    private readonly int[] units;
    private readonly Dictionary<int, int[]> queries;
    private readonly List<int>[] contextNeighbors;
    private readonly Dictionary<int, List<(int A, int B)>> overlayEdges;
    private readonly int contextSize;
    private readonly ILookup<DateOnly?, int> contextByBirth;
    // A missing date prevents any merge, but a shared physical peer with a
    // missing date can still change the reverse-direction rank for both queries.
    private readonly record struct RankScope(DateOnly? Birth, int NullPeer);
    private readonly Dictionary<int, RankScope[]> affectedScopes;
    private readonly Dictionary<int, HashSet<int>> otherQueries;

    internal Lower38PanelSilver(IReadOnlyList<V9PhysicalCalibrationObservation> sealedRows,
        IReadOnlyList<int> unitByPosition, IReadOnlyList<(int A, int B)> physicalEdges)
    {
        rows = sealedRows.ToArray();
        units = unitByPosition.ToArray();
        contextSize = units.TakeWhile(unit => unit == 0).Count();
        if (rows.Length != units.Length || units.Skip(contextSize).Any(unit => unit <= 0)
            || rows.Where((row, i) => row.ObservationId != i + 1 || row.Partition != "DEV"
                || string.IsNullOrWhiteSpace(row.Gestor)).Any())
            throw new InvalidDataException("LOWER38_SILVER_PANEL_ROWS");
        queries = rows.Skip(contextSize).GroupBy(row => units[row.ObservationId - 1])
            .ToDictionary(g => g.Key, g => g.Select(row => row.ObservationId).ToArray());
        contextNeighbors = Enumerable.Range(0, contextSize + 1).Select(_ => new List<int>()).ToArray();
        overlayEdges = queries.Keys.ToDictionary(unit => unit, _ => new List<(int, int)>());
        otherQueries = queries.Keys.ToDictionary(unit => unit, _ => new HashSet<int>());
        var previous = (A: 0, B: 0);
        foreach (var edge in physicalEdges)
        {
            var (a, b) = edge;
            if (a < 1 || a >= b || b > rows.Length || edge.CompareTo(previous) <= 0
                || rows[a - 1].Gestor == rows[b - 1].Gestor)
                throw new InvalidDataException("LOWER38_SILVER_PANEL_EDGES");
            previous = edge;
            if (b <= contextSize)
            {
                contextNeighbors[a].Add(b);
                contextNeighbors[b].Add(a);
            }
            else if (a <= contextSize || units[a - 1] == units[b - 1])
                overlayEdges[units[b - 1]].Add(edge);
            else
            {
                otherQueries[units[a - 1]].Add(units[b - 1]);
                otherQueries[units[b - 1]].Add(units[a - 1]);
            }
        }
        contextByBirth = Enumerable.Range(1, contextSize).ToLookup(id => rows[id - 1].BirthDate);
        affectedScopes = queries.ToDictionary(kv => kv.Key, kv => kv.Value.Concat(
            overlayEdges[kv.Key].Where(e => e.A <= contextSize).Select(e => e.A))
            .Select(id => new RankScope(rows[id - 1].BirthDate, rows[id - 1].BirthDate.HasValue ? 0 : id)).Distinct().ToArray());
    }

    internal Graph Project(int unit)
    {
        var query = queries[unit];
        var attached = overlayEdges[unit];
        // Every native complete-link merge requires the same non-null birth
        // date. Keep that entire stratum, plus the complete physical ranking
        // frame (also weak edges) of every stratum member and every focal row.
        // Another date may affect its neighbors' ranks but can never vote as
        // a member of the focal group. A null-birth query cannot merge.
        var candidates = query.Select(id => rows[id - 1].BirthDate).OfType<DateOnly>()
            .Distinct().SelectMany(birth => contextByBirth[birth]).ToArray();
        var ranked = candidates.Concat(attached.Where(e => e.A <= contextSize).Select(e => e.A)).Distinct().ToArray();
        var context = ranked.Concat(ranked.SelectMany(id => contextNeighbors[id])).Distinct().Order().ToArray();
        return MakeGraph(context, query, attached);
    }

    // Separate all potentially affected birth strata, including dates of weak
    // direct context neighbors whose degree changes. Direct cross-query edges
    // are always disallowed. The full oracle reruns the native SQL join and
    // grouping over every exogenous row with only the admitted overlays.
    internal int[][] IndependentBatches()
    {
        var occupied = new Dictionary<RankScope, HashSet<int>>();
        var assigned = new Dictionary<int, int>();
        foreach (var unit in queries.Keys.Order())
        {
            var unavailable = otherQueries[unit].Where(assigned.ContainsKey).Select(u => assigned[u]).ToHashSet();
            foreach (var birth in affectedScopes[unit])
                if (occupied.TryGetValue(birth, out var colors)) unavailable.UnionWith(colors);
            var chosen = 0;
            while (unavailable.Contains(chosen)) chosen++;
            assigned.Add(unit, chosen);
            foreach (var birth in affectedScopes[unit])
            {
                if (!occupied.TryGetValue(birth, out var colors)) occupied.Add(birth, colors = []);
                colors.Add(chosen);
            }
        }
        return assigned.GroupBy(kv => kv.Value).OrderBy(g => g.Key)
            .Select(g => g.Select(kv => kv.Key).ToArray()).ToArray();
    }

    internal Graph FullBatch(IReadOnlyList<int> batch)
    {
        var included = batch.ToHashSet();
        var touched = new HashSet<RankScope>();
        if (batch.Count == 0 || included.Count != batch.Count || included.Any(u => otherQueries[u].Overlaps(included)
            || affectedScopes[u].Any(birth => !touched.Add(birth))))
            throw new InvalidDataException("LOWER38_PANEL_BATCH_EDGE");
        var query = batch.SelectMany(u => queries[u]).Order().ToArray();
        return MakeGraph(Enumerable.Range(1, contextSize).ToArray(), query, batch.SelectMany(u => overlayEdges[u]));
    }

    private Graph MakeGraph(int[] context, int[] query, IEnumerable<(int A, int B)> attached)
    {
        var positions = query.Select((id, i) => (id, position: contextSize + i + 1))
            .ToDictionary(pair => pair.id, pair => pair.position);
        int Position(int id) => id <= contextSize ? id : positions[id];
        var originalPositions = context.Concat(query).ToArray();
        var selected = originalPositions.Select(id => rows[id - 1] with
        {
            ObservationId = Position(id), BasePersonId = "UNLABELED"
        }).ToArray();
        var present = context.ToHashSet();
        var edges = context.SelectMany(a => contextNeighbors[a].Where(b => a < b && present.Contains(b)).Select(b => (a, b)))
            .Concat(attached.Select(edge => (Position(edge.A), Position(edge.B)))).Order().ToArray();
        return new(selected, edges, query.Select(Position).ToArray(), originalPositions);
    }
}
