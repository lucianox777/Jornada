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
    private readonly Dictionary<int, int[]> componentsByUnit;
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
        var component = new int[contextSize + 1];
        for (var id = 1; id <= contextSize; id++)
        {
            if (component[id] != 0) continue;
            var pending = new Queue<int>();
            component[id] = id;
            pending.Enqueue(id);
            while (pending.TryDequeue(out var current))
                foreach (var peer in contextNeighbors[current])
                    if (component[peer] == 0)
                    {
                        component[peer] = id;
                        pending.Enqueue(peer);
                    }
        }
        componentsByUnit = overlayEdges.ToDictionary(kv => kv.Key, kv => kv.Value
            .Where(e => e.A <= contextSize).Select(e => component[e.A]).Distinct().ToArray());
    }

    internal Graph Project(int unit)
    {
        var query = queries[unit];
        var attached = overlayEdges[unit];
        // Include complete context components, even if they are reached by
        // different query rows. An isolated query still participates in r1.
        var reached = attached.Where(edge => edge.A <= contextSize).Select(edge => edge.A).ToHashSet();
        var queue = new Queue<int>(reached);
        while (queue.TryDequeue(out var current))
            foreach (var peer in contextNeighbors[current])
                if (reached.Add(peer))
                    queue.Enqueue(peer);

        return MakeGraph(reached.Order().ToArray(), query, attached);
    }

    // A full native replay can check multiple overlays at once only if their
    // complete context components are disjoint AND they share no direct SQL edge.
    // Partition from unscored physical edges, before inspecting any decision.
    internal int[][] IndependentBatches()
    {
        var occupied = new Dictionary<int, HashSet<int>>();
        var assigned = new Dictionary<int, int>();
        foreach (var unit in queries.Keys.Order())
        {
            var touched = componentsByUnit[unit];
            var unavailable = otherQueries[unit].Where(assigned.ContainsKey).Select(u => assigned[u]).ToHashSet();
            foreach (var c in touched)
                if (occupied.TryGetValue(c, out var colors)) unavailable.UnionWith(colors);
            var chosen = 0;
            while (unavailable.Contains(chosen)) chosen++;
            assigned.Add(unit, chosen);
            foreach (var c in touched)
            {
                if (!occupied.TryGetValue(c, out var colors)) occupied.Add(c, colors = []);
                colors.Add(chosen);
            }
        }
        return assigned.GroupBy(kv => kv.Value).OrderBy(g => g.Key)
            .Select(g => g.Select(kv => kv.Key).ToArray()).ToArray();
    }

    internal Graph FullBatch(IReadOnlyList<int> batch)
    {
        var included = batch.ToHashSet();
        var touched = new HashSet<int>();
        if (batch.Count == 0 || included.Count != batch.Count || included.Any(u => otherQueries[u].Overlaps(included)
            || componentsByUnit[u].Any(c => !touched.Add(c))))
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
        var edges = context.SelectMany(a => contextNeighbors[a].Where(b => a < b).Select(b => (a, b)))
            .Concat(attached.Select(edge => (Position(edge.A), Position(edge.B)))).Order().ToArray();
        return new(selected, edges, query.Select(Position).ToArray(), originalPositions);
    }
}
