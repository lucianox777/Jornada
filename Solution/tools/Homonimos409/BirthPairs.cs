using Jornada.Contracts;

namespace Homonimos409;

// Local only. No key, exact date, denominator or complementary subtotal leaves the kit.
internal sealed class BirthPairs
{
    private readonly Dictionary<string, List<int>> history = new(StringComparer.Ordinal);
    private readonly long[] pairs = new long[5], support = new long[5];

    internal void Add(Entry row)
    {
        if (row.InvalidBirthYear && row.Birth.HasValue) throw new InvalidDataException();
        if (Office.State(row) != 0) return;
        string key = CpfRules.NormalizeAndValidate(row.Cpf)!;
        int date = row.InvalidBirthYear ? -2 : row.Birth is not { } b ? -1 :
            b > row.Day || (b.Month == 1 && b.Day == 1) ? -2 : b.DayNumber;
        if (!history.TryGetValue(key, out var dates)) history.Add(key, dates = []);
        dates.Add(date);
    }

    private static int Classify(int x, int y)
    {
        if (x == -2 || y == -2) return 4;
        if (x == -1 || y == -1) return 3;
        if (x == y) return 0;
        var a = DateOnly.FromDayNumber(x);
        var b = DateOnly.FromDayNumber(y);
        return a.Year == b.Year || a.Month == b.Month || a.Day == b.Day ||
            (a.Day == b.Month && a.Month == b.Day) ? 1 : 2;
    }

    internal void Publish(Report report)
    {
        Array.Clear(pairs);
        Array.Clear(support);
        Span<long> counts = stackalloc long[5];
        foreach (var dates in history.Values)
        {
            if (dates.Count < 2) continue;
            counts.Clear();
            for (int i = 1; i < dates.Count; i++)
                for (int j = 0; j < i; j++)
                    counts[Classify(dates[i], dates[j])]++;
            for (int i = 0; i < counts.Length; i++)
            {
                pairs[i] = checked(pairs[i] + counts[i]);
                if (counts[i] > 0) support[i]++;
            }
        }
        // Independent cells without a released sum. Suppress also when many pairs
        // arise from fewer than ten distinct CPFs.
        report.Cells("cpfBirthPairs", pairs.Select((n,i) => support[i] >= Report.Minimum ? n : 0).ToArray());
    }
}
