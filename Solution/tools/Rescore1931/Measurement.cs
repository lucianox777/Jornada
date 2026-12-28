namespace Rescore1931;

internal sealed record Metrics(int tp, int fp, int truth, int twinFp)
{
    public int fn => truth - tp;
    public int otherFp => fp - twinFp;
    public double fdr => (double)fp / (tp + fp);
    public double recall => (double)tp / truth;
}

internal sealed class Bin
{
    public int Total, Tp, Fp, TwinFp, Conflicts, Unresolved;
    public int AvoidedFp, LostTp, NewFp, NewTp, AvoidedTwin, NewTwin;
}

internal sealed record Result(string Id, Metrics Source, Metrics Pairs, SortedDictionary<int, Bin> Bands,
    int Outside, int Groups, int CreatedPairs, int RemovedPairs, int LostTruePairs, int NewTruePairs,
    int RemovedTwinPairs, int NewTwinPairs)
{
    public int Conflicts => Bands.Values.Sum(b => b.Conflicts);
    public int Unresolved => Bands.Values.Sum(b => b.Unresolved);
    public int Abstentions => Unresolved + Conflicts;

    public void Verify(JsonElement receipt)
    {
        var m = receipt.GetProperty("metrics");
        foreach (var (key, item) in new[] { ("source", Source), ("pairs", Pairs) })
            foreach (var prop in JsonSerializer.SerializeToElement(item).EnumerateObject())
                if (prop.Value.GetDouble() != m.GetProperty(key).GetProperty(prop.Name).GetDouble())
                    throw new InvalidDataException($"Metric {key}.{prop.Name}");
        if (Outside != m.GetProperty("predictedPairsOutsideGraph").GetInt32() ||
            Conflicts != m.GetProperty("conflicts").GetInt32() || Unresolved != m.GetProperty("unresolved").GetInt32())
            throw new InvalidDataException("Outcomes");
        foreach (var b in m.GetProperty("byN").EnumerateArray())
        {
            var key = int.Parse(b.GetProperty("band").GetString()!.Split('-', '+')[0], CultureInfo.InvariantCulture);
            var x = Bands[key];
            if (x.Total != b.GetProperty("total").GetInt32() || x.Tp != b.GetProperty("tp").GetInt32() ||
                x.Fp != b.GetProperty("fp").GetInt32() || x.Conflicts != b.GetProperty("conflicts").GetInt32() ||
                x.Unresolved != b.GetProperty("unresolved").GetInt32())
                throw new InvalidDataException("Outcomes by n");
        }
    }
}

internal sealed class Measurement
{
    private readonly Graph graph;
    private readonly int sourceTruth, pairTruth;
    private readonly int[] original;
    private readonly HashSet<long> reference = [];
    private static int Band(int n) => n switch
    {
        < 2 => n, < 5 => 2, < 10 => 5, < 20 => 10, < 50 => 20, < 100 => 50, _ => 100
    };

    public Measurement(Graph g)
    {
        graph = g;
        original = new int[g.Count + 1];
        foreach (var group in g.Sources.Skip(1).GroupBy(x => x.BasePersonId))
        {
            var rows = group.ToArray();
            if (rows.Any(x => x.Gestor != rows[0].Gestor)) sourceTruth += rows.Length;
            foreach (var a in rows)
                foreach (var b in rows)
                    if (a.id < b.id && a.Gestor != b.Gestor) pairTruth++;
        }
    }

    public Result Measure(Rule rule, Replay replay, bool proof = false)
    {
        var groups = replay.Groups(rule);
        var (targets, state) = replay.Resolve(rule, groups, proof);
        int n = graph.Count;
        int[] head = new int[n + 1], next = new int[n + 1];
        int roots = 0;
        for (int i = 1; i <= n; i++)
        {
            if (groups[i] == i) roots++;
            next[i] = head[groups[i]];
            head[groups[i]] = i;
        }
        var pairs = new HashSet<long>();
        var bins = new SortedDictionary<int, Bin>();
        int tp = 0, fp = 0, twin = 0, outside = 0, added = 0, removed = 0, lost = 0, gained = 0;
        int lostTwin = 0, addedTwin = 0;
        for (int i = 1; i <= n; i++)
        {
            var a = graph.Sources[i];
            var key = Band(a.n);
            if (!bins.TryGetValue(key, out var bin)) bins.Add(key, bin = new());
            bin.Total++;
            bool pure = true, hasTwin = false;
            for (int j = head[targets[i]]; j != 0; j = next[j])
            {
                var b = graph.Sources[j];
                bool correct = a.BasePersonId == b.BasePersonId, sibling = a.twin == b.BasePersonId;
                pure &= correct;
                hasTwin |= sibling;
                if (a.Gestor == b.Gestor) continue;
                long edge = ((long)Math.Min(i, j) << 32) | (uint)Math.Max(i, j);
                if (!pairs.Add(edge)) continue;
                if (Array.BinarySearch(graph.Targets, graph.Offsets[i], a.n, j) < 0) outside++;
                if (correct) tp++;
                else { fp++; if (sibling) twin++; }
                if (proof) reference.Add(edge);
                else if (!reference.Contains(edge))
                {
                    if (correct) gained++;
                    else { added++; if (sibling) addedTwin++; }
                }
            }
            int outcome = state[i] != 0 ? 0 : pure ? 1 : hasTwin ? 3 : 2;
            if (proof) original[i] = outcome;
            if (state[i] == 1) bin.Unresolved++;
            else if (state[i] == 2) bin.Conflicts++;
            else if (pure) bin.Tp++;
            else { bin.Fp++; if (hasTwin) bin.TwinFp++; }
            if (original[i] >= 2 && outcome < 2) bin.AvoidedFp++;
            if (original[i] == 1 && outcome != 1) bin.LostTp++;
            if (original[i] < 2 && outcome >= 2) bin.NewFp++;
            if (original[i] != 1 && outcome == 1) bin.NewTp++;
            if (original[i] == 3 && outcome != 3) bin.AvoidedTwin++;
            if (original[i] != 3 && outcome == 3) bin.NewTwin++;
        }
        if (!proof)
            foreach (long e in reference)
            {
                if (pairs.Contains(e)) continue;
                var x = graph.Sources[(int)(e >> 32)];
                var y = graph.Sources[(int)e];
                if (x.BasePersonId == y.BasePersonId) lost++;
                else { removed++; if (x.twin == y.BasePersonId) lostTwin++; }
            }
        var source = new Metrics(bins.Values.Sum(b => b.Tp), bins.Values.Sum(b => b.Fp),
            sourceTruth, bins.Values.Sum(b => b.TwinFp));
        var result = new Result(rule.Id, source, new(tp, fp, pairTruth, twin), bins, outside,
            roots, added, removed, lost, gained, lostTwin, addedTwin);
        if (proof) result.Verify(graph.Receipt);
        return result;
    }
}
