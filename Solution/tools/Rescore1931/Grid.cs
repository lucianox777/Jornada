namespace Rescore1931;

internal sealed record Plan(int Seed, string[] R1, string[] R2, string? Choice);

internal static class Grid
{
    public static Rule[] Singles()
    {
        var floors = from a in new[] { .25, .5, 1.0 }
                     from n in new[] { 10, 20, 50 }
                     select new Rule($"R1-{a}-{n}", a, n);
        var margins = from m in new[] { 1, 2, 3 }
                      from n in new[] { 20, 50, 100 }
                      select new Rule($"R2-{m}-{n}", M: m, N1: n);
        return floors.Concat(margins).ToArray();
    }

    public static IEnumerable<Rule> Combine(Rule[] singles, string[] first, string[] second)
    {
        var byId = singles.ToDictionary(x => x.Id);
        foreach (var a in first)
            foreach (var b in second)
                yield return byId[a] with { Id = $"R3-{a}-{b}", M = byId[b].M, N1 = byId[b].N1 };
    }

    private static int Compare(Result x, Result y)
    {
        if (x.Pairs.tp + x.Pairs.fp == 0 || y.Pairs.tp + y.Pairs.fp == 0 || x.Source.truth != y.Source.truth)
            throw new InvalidDataException("Incomparable results");
        return ((long)x.Pairs.fp * y.Pairs.tp).CompareTo((long)y.Pairs.fp * x.Pairs.tp);
    }

    public static string[] Frontier(IEnumerable<Result> family)
    {
        var rows = family.ToArray();
        return rows.Where(x => !rows.Any(y => y.Source.tp >= x.Source.tp && Compare(y, x) <= 0 &&
            (y.Source.tp > x.Source.tp || Compare(y, x) < 0))).Select(x => x.Id).ToArray();
    }

    public static Result? Choose(IEnumerable<Result> candidates, Result baseline) =>
        candidates.Where(x => x.Source.truth == baseline.Source.truth &&
            200L * (baseline.Source.tp - x.Source.tp) <= baseline.Source.truth)
            .Order(Comparer<Result>.Create(Compare)).ThenByDescending(x => x.Source.tp)
            .ThenBy(x => x.Id, StringComparer.Ordinal).FirstOrDefault();
}
