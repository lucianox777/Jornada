using Jornada.Contracts;
using Jornada.Linkage.Runner;

namespace Homonimos409;

// All unordered version pairs, including versions submitted by different offices.
internal sealed class SameCpfNames
{
    private sealed record Version(string Mother, DateOnly Birth, string First, string[] Words);
    private readonly Dictionary<string, List<Version>> byCpf = new(StringComparer.Ordinal);

    internal void Add(Entry row)
    {
        if (Office.State(row) != 0 || row.InvalidBirthYear || row.Birth is not { } birth || birth > row.Day ||
            IdentityComparison.NormalizeText(row.Mother) is not { } mother ||
            IdentityComparison.NormalizeText(row.Name) is not { } name ||
            V9NominalTfTermCoverage.UnitToken(row.Name, NominalFrequencyUnitV9.FirstName) is not { } first)
            return;

        var key = CpfRules.NormalizeAndValidate(row.Cpf)!;
        if (!byCpf.TryGetValue(key, out var versions)) byCpf.Add(key, versions = []);
        versions.Add(new Version(mother, birth, first, name.Split(' ', StringSplitOptions.RemoveEmptyEntries)));
    }

    private static bool PartialCompound(string[] a, string[] b)
    {
        if (a.Length == b.Length) return false;
        if (a.Length > b.Length) (a, b) = (b, a);
        // Only compare whole words. Require the same remaining surname sequence when present.
        return a.AsSpan(1).SequenceEqual(b.AsSpan(b.Length - a.Length + 1)) &&
            Array.IndexOf(b, a[0], 0, b.Length - a.Length + 1) >= 0;
    }

    internal void Publish(Report report)
    {
        long[] counts = new long[4], support = new long[4];
        foreach (var rows in byCpf.Values)
        {
            int mask = 0;
            for (int i = 1; i < rows.Count; i++)
                for (int j = 0; j < i; j++)
                {
                    var a = rows[i];
                    var b = rows[j];
                    if (a.Mother != b.Mother || a.Birth != b.Birth) continue;
                    int band = PartialCompound(a.Words, b.Words) ? 3 : a.First == b.First ? 0 :
                        IdentityComparison.JaroWinkler(a.First, b.First) >=
                            CompositeNominalComparisonV9.HighSimilarityThreshold ? 1 : 2;
                    counts[band]++;
                    mask |= 1 << band;
                }
            for (int band = 0; band < counts.Length; band++)
                if ((mask & (1 << band)) != 0) support[band]++;
        }
        report.Cells("cpfG4Pairs", counts.Select((n, i) => support[i] >= Report.Minimum ? n : 0).ToArray());
    }
}
