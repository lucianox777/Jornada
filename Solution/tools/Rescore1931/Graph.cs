global using Jornada.Contracts;
global using Jornada.Linkage.Parameters.Worker;
global using Row = Jornada.Linkage.Parameters.Worker.V9PhysicalCalibrationObservation;
global using System.Globalization;
global using System.Text.Json;
using System.Buffers.Binary;
using System.IO.Compression;
using System.Security.Cryptography;
using Scale1931;

namespace Rescore1931;

internal sealed record Decision(int Status, Guid? PessoaUuidResolvido, Guid? MelhorCandidatoUuid, decimal MelhorScore,
    Guid? SegundoCandidatoUuid, decimal? SegundoScore, decimal? Margem, Guid ModeloId, string? Motivo);
internal sealed record Source(int id, string Gestor, string BasePersonId, string? twin, int n, Guid group, Decision decision);
internal sealed record Graph(Row[] Rows, Source[] Sources, int[] Offsets, int[] Targets, long[] Odds, int[] Posterior,
    long[] FreeOdds, int[] FreePosterior, JsonElement Receipt)
{
    internal const long Missing = long.MinValue;
    internal const int Scale = 100000000;
    internal int Count => Rows.Length;
    private static StreamReader Open(string file) => new(new GZipStream(File.OpenRead(file), CompressionMode.Decompress));
    private static long Units(double value) => (long)(Math.Round((decimal)value, 8, MidpointRounding.AwayFromZero) * Scale);
    private static double Probability(double l) => 1 / (1 + Math.Exp(-Math.Clamp(l, -40, 40)));

    internal static Graph Read(string prefix, string csv, bool experiment)
    {
        var r = JsonSerializer.Deserialize<JsonElement>(File.ReadAllBytes(prefix + ".json"));
        var g4 = r.GetProperty("g4").GetBoolean();
        if (r.GetProperty("schema").GetString() != "BATCH_1931_V1" ||
            r.GetProperty("snapshot").GetString() != "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee" ||
            r.GetProperty("run").GetString() != "52206547812" || r.GetProperty("attempt").GetString() != "1" ||
            r.GetProperty("sha").GetString() != "6ac3b23d55de01d75b61812b3a05b388b3d3cd0d" ||
            r.GetProperty("profile").GetString() != (g4 ? "SP_DECADE_TWINS_V1" : "demographic-primary") ||
            (experiment && !g4) || !string.Equals(Population.Digest(csv), r.GetProperty("hashes").GetProperty("observacoes.csv").GetString(), StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("Archive identity");
        var rows = Population.Read(csv, r.GetProperty("size").GetInt32());
        int n = rows.Length;
        var src = new Source[n + 1];
        var offsets = new int[n + 2];
        using (var f = Open(prefix + ".sources.gz"))
        {
            for (int i = 1; i <= n; i++)
            {
                var x = src[i] = JsonSerializer.Deserialize<Source>(f.ReadLine()!)!;
                if (x.id != i || x.Gestor != rows[i - 1].Gestor || x.BasePersonId != rows[i - 1].BasePersonId || x.n < 0)
                    throw new InvalidDataException("Source census");
                offsets[i + 1] = checked(offsets[i] + x.n);
            }
            if (!f.EndOfStream) throw new InvalidDataException("Extra sources");
        }
        var count = offsets[^1];
        if (count != 2 * r.GetProperty("metrics").GetProperty("blockedPairs").GetInt32())
            throw new InvalidDataException("Degree census");
        var graph = new Graph(rows, src, offsets, new int[count], new long[count], new int[count],
            experiment ? new long[count] : [], experiment ? new int[count] : [], r);
        graph.ReadVectors(prefix, g4, experiment);
        return graph;
    }

    private void ReadVectors(string prefix, bool g4, bool experiment)
    {
        using var edges = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        using var file = Open(prefix + ".candidates.gz");
        var reverse = (int[])Offsets.Clone();
        Span<byte> pair = stackalloc byte[8];
        Span<Range> field = stackalloc Range[15];
        int forward = 0, excluded = 0;
        double? prior = null;
        for (int i = 1; i <= Count; i++)
        {
            int last = 0, degree = Sources[i].n;
            double free = degree >= 2 ? -Math.Log(degree - 1) : 0;
            for (int k = Offsets[i]; k < Offsets[i + 1]; k++)
            {
                var s = (file.ReadLine() ?? throw new InvalidDataException("Short vectors")).AsSpan();
                if (s.Split(field, ',') != 14) throw new InvalidDataException("Vector width");
                int a = int.Parse(s[field[0]], CultureInfo.InvariantCulture);
                int b = int.Parse(s[field[1]], CultureInfo.InvariantCulture);
                if (a != i || b <= last || b == i || b > Count || Sources[i].Gestor == Sources[b].Gestor)
                    throw new InvalidDataException("Adjacency order");
                Targets[k] = last = b;
                int name = int.Parse(s[field[2]], CultureInfo.InvariantCulture);
                int mother = int.Parse(s[field[3]], CultureInfo.InvariantCulture);
                int mask = int.Parse(s[field[4]], CultureInfo.InvariantCulture);
                bool veto = g4 && name is 6 or 8 && mother == 1 && mask == 7;
                if (!s[field[5]].SequenceEqual(veto ? "1" : "0")) throw new InvalidDataException("G4");
                if (veto) excluded++;
                Odds[k] = Missing;
                if (!s[field[7]].IsEmpty)
                {
                    double p = double.Parse(s[field[8]], CultureInfo.InvariantCulture);
                    prior ??= p;
                    if (prior != p) throw new InvalidDataException("Prior drift");
                    double joint = double.Parse(s[field[9]], CultureInfo.InvariantCulture);
                    double adj = double.Parse(s[field[10]], CultureInfo.InvariantCulture)
                        + double.Parse(s[field[11]], CultureInfo.InvariantCulture)
                        + double.Parse(s[field[12]], CultureInfo.InvariantCulture);
                    double birth = double.Parse(s[field[13]], CultureInfo.InvariantCulture);
                    double l = p + (joint + adj) + birth;
                    decimal score = decimal.Parse(s[field[6]], CultureInfo.InvariantCulture);
                    decimal log = decimal.Parse(s[field[7]], CultureInfo.InvariantCulture);
                    if (Math.Abs((double)log - l) > 5.01e-9 || Math.Abs((double)score - Probability(l)) > 5.01e-9)
                        throw new InvalidDataException("Frozen terms");
                    if (!veto)
                    {
                        Odds[k] = (long)(log * Scale);
                        Posterior[k] = (int)(score * Scale);
                        if (experiment)
                        {
                            double nl = free + (joint + adj) + birth;
                            FreeOdds[k] = degree < 2 ? Odds[k] : Units(nl);
                            FreePosterior[k] = degree < 2 ? Posterior[k] : (int)Units(Probability(nl));
                        }
                    }
                }
                else
                    for (int j = 6; j < 14; j++)
                        if (!s[field[j]].IsEmpty) throw new InvalidDataException("Partial TF abstention");
                if (experiment && Odds[k] == Missing) FreeOdds[k] = Missing;
                if (i < b)
                {
                    BinaryPrimitives.WriteInt32BigEndian(pair, i);
                    BinaryPrimitives.WriteInt32BigEndian(pair[4..], b);
                    edges.AppendData(pair);
                    forward++;
                }
                else
                {
                    if (reverse[b] == Offsets[b])
                        while (reverse[b] < Offsets[b + 1] && Targets[reverse[b]] < b) reverse[b]++;
                    int j = reverse[b]++;
                    if (j >= Offsets[b + 1] || Targets[j] != i || (Odds[k] == Missing) != (Odds[j] == Missing))
                        throw new InvalidDataException("Missing reverse");
                }
            }
        }
        if (!file.EndOfStream || excluded != Receipt.GetProperty("excludedDirections").GetInt32()
            || 2 * forward != Targets.Length || Convert.ToHexStringLower(edges.GetHashAndReset()) !=
            Receipt.GetProperty("evidence").GetProperty("CandidateEdgesSha256").GetString())
            throw new InvalidDataException("Candidate hash");
    }
}
