// Only in the disposable, single-threaded diagnostic Core assembly.
using System.IO.Compression;
using Jornada.Contracts;
using Jornada.Linkage.Parameters.Worker;

namespace Jornada.Linkage.Runner;

public static class BatchCapture
{
    private static readonly Dictionary<Guid, double[]> Parts = [];
    private static StreamWriter? writer;
    private static int current;
    private static Guid target;
    public static bool G4 { get; private set; }
    internal static bool Active => writer is not null;
    public static long Directions { get; private set; }
    public static long Excluded { get; private set; }
    public static void Open(bool g4, string? path)
    {
        if (Active) throw new InvalidOperationException();
        G4 = g4;
        Directions = Excluded = 0;
        if (path is not null) writer = new StreamWriter(new GZipStream(
            File.Open(path, FileMode.CreateNew), CompressionLevel.Fastest));
    }
    public static void Close()
    {
        writer?.Dispose();
        writer = null;
        G4 = false;
    }
    internal static void Begin(int id)
    {
        current = id;
        Parts.Clear();
    }
    internal static void Target(Guid id) => target = id;
    internal static void Terms(params double[] terms) => Parts.Add(target, terms);

    internal static void End(HashSet<int> neighbors, IReadOnlyList<CandidateScore> values,
        Dictionary<int, V9PhysicalCalibrationObservation> rows)
    {
        if (writer is null) return;
        var scores = values.ToDictionary(v => v.PessoaUuid);
        if (scores.Count != Parts.Count) throw new InvalidDataException("Term census");
        var x = rows[current];
        foreach (int id in neighbors.Order())
        {
            var y = rows[id];
            var key = V9FrozenSourceResolveReplay.ObservationGuid(id);
            var name = CompositeNominalComparisonV9.Classify(x.PersonName, y.PersonName);
            var mother = CompositeNominalComparisonV9.Classify(x.MotherName, y.MotherName);
            int mask = x.BirthDate is { } a && y.BirthDate is { } b
                ? (a.Day == b.Day ? 1 : 0) + (a.Month == b.Month ? 2 : 0) + (a.Year == b.Year ? 4 : 0) : -1;
            bool veto = G4 && ExperimentalG4.Excludes(x.PersonName, x.BirthDate, x.MotherName,
                y.PersonName, y.BirthDate, y.MotherName);
            if (veto) Excluded++;
            Directions++;
            writer.Write(FormattableString.Invariant($"{current},{id},{(int)name},{(int)mother},{mask},{(veto ? 1 : 0)}"));
            if (scores.TryGetValue(key, out var score))
            {
                var p = Parts[key];
                writer.Write(FormattableString.Invariant($",{score.Score},{score.LogOdds},{p[0]:R},{p[1]:R},{p[2]:R},{p[3]:R},{p[4]:R},{p[5]:R}"));
            }
            else writer.Write(",,,,,,,,");
            writer.WriteLine();
        }
    }
}
