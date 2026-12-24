using Jornada.Contracts;
using Jornada.Linkage.Runner;

namespace Homonimos409;

// Candidate twin pairs, not a determination of kinship. No CPF or family key is exported.
internal sealed class TwinPairs
{
    private readonly HashSet<string> seen = new(StringComparer.Ordinal);
    private readonly Dictionary<(string Mother, DateOnly Birth), List<string>> families = [];

    internal void Add(IEnumerable<Entry> versions)
    {
        foreach (var row in versions)
        {
            if (Office.State(row) != 0 || row.Birth is not { } day || day > row.Day ||
                IdentityComparison.NormalizeText(row.Mother) is not { } mother ||
                V9NominalTfTermCoverage.UnitToken(row.Name, NominalFrequencyUnitV9.FirstName) is not { } first)
                continue;
            // One representative per reliable unit, and at most one per validated CPF across units.
            if (seen.Add(CpfRules.NormalizeAndValidate(row.Cpf)!))
            {
                var key = (mother, day);
                if (!families.TryGetValue(key, out var members)) families.Add(key, members = []);
                members.Add(first);
            }
            return;
        }
    }

    internal void Publish(Report report)
    {
        long[] pairs = new long[3], support = new long[3];
        foreach (var members in families.Values)
        {
            if (members.Count < 2) continue;
            var categories = new int[members.Count];
            for (int i = 1; i < members.Count; i++)
                for (int j = 0; j < i; j++)
                {
                    int band = members[i] == members[j] ? 0 :
                        IdentityComparison.JaroWinkler(members[i], members[j]) >=
                            CompositeNominalComparisonV9.HighSimilarityThreshold ? 1 : 2;
                    pairs[band]++;
                    categories[i] |= 1 << band;
                    categories[j] |= 1 << band;
                }
            foreach (var mask in categories)
                for (int band = 0; band < pairs.Length; band++)
                    if ((mask & (1 << band)) != 0) support[band]++;
        }
        // No total or complementary subtotal. Require ten pairs and ten distinct contributors.
        report.Cells("cpfTwinPairs", pairs.Select((n, i) =>
            n >= Report.Minimum && support[i] >= Report.Minimum ? n : 0).ToArray());
    }
}
