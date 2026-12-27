global using Jornada.Contracts;
global using Jornada.Linkage.Parameters.Worker;
global using Jornada.Linkage.Runner;
global using Row = Jornada.Linkage.Parameters.Worker.V9PhysicalCalibrationObservation;
global using Edge = (int A, int B);
using System.Reflection;

namespace Scale1931;

internal static class Batch
{
    // Only the disposable adapter depends on the Worker's internal signature and
    // evidence formats. Do not open a new entry point in the scientific Worker.
    private static object Worker(string method, params object[] args) =>
        typeof(V9PhysicalSqlAdaptiveCalibrationProbe)
            .GetMethod(method, BindingFlags.NonPublic | BindingFlags.Static)!.Invoke(null, args)!;

    internal static V9FrozenTestReplayEvidence Proof(List<Edge> edges, V9FrozenSourceReplayResult replay) =>
        (V9FrozenTestReplayEvidence)Worker("BuildTestReplayEvidence", edges, replay);

    internal static List<Edge> Block(Row[] rows, V9FittedSnapshotPayload model)
    {
        var k = V9CalibrationBlockingProjection.ResolveFrozenPrefixLength(
            model.ProjectionSchemaVersion, model.ProjectionFingerprintSha256);
        var blocks = new Dictionary<(string, string), List<int>>();
        var graph = new List<Edge>();
        // Chunk projection only. All chunks join against the same accumulated
        // postings, including cross-chunk hits. No cap on the number of neighbours.
        foreach (var chunk in rows.Chunk(32768))
        {
            var signatures = (System.Collections.IEnumerable)Worker("BuildSignatures", chunk,
                model.BlockingPasses, k, V9PhysicalSqlAdaptiveCalibrationProbe.HardProjectedSignatureCap);
            foreach (var signature in signatures)
            {
                object Get(string name) => signature.GetType().GetProperty(name)!.GetValue(signature)!;
                int id = (int)Get("ObservationId");
                var key = ((string)Get("PassId"), (string)Get("Signature"));
                if (!blocks.TryGetValue(key, out var ids)) blocks.Add(key, ids = []);
                foreach (int earlier in ids)
                {
                    if (earlier >= id) throw new InvalidDataException("Unordered signature postings");
                    if (rows[earlier - 1].Gestor != rows[id - 1].Gestor) graph.Add((earlier, id));
                }
                ids.Add(id);
            }
        }
        graph.Sort();
        int count = 0;
        for (int i = 0; i < graph.Count; ++i)
            if (count == 0 || graph[count - 1] != graph[i]) graph[count++] = graph[i];
        graph.RemoveRange(count, graph.Count - count);
        return graph;
    }

    internal static V9FrozenSourceReplayResult Evaluate(V9FittedSnapshot model, Row[] rows,
        List<Edge> graph, bool g4 = false, string? capture = null)
    {
        Console.WriteLine($"blocked={graph.Count} g4={g4}");
        BatchCapture.Open(g4, capture);
        try
        {
            var replay = V9FrozenSourceResolveReplay.ReplayDev(model, rows, graph);
            if (capture is not null && BatchCapture.Directions != 2L * graph.Count)
                throw new InvalidDataException("Candidate coverage");
            return replay;
        }
        finally { BatchCapture.Close(); }
    }
}
