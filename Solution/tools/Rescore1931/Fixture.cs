namespace Rescore1931;

internal static class Fixture
{
    public static void Run()
    {
        static void Check(bool pass)
        {
            if (!pass) throw new InvalidDataException("Rescore fixture");
        }
        var rows = Grid.Singles();
        Check(rows.Length == 18 && rows.Distinct().Count() == 18);
        var floor = rows.Single(r => r.Id == "R1-1-10");
        // Same directed candidates and full 8-place scores for both implementations.
        foreach (var n in new[] { 1, 10, 11, 20, 50, 100, 401 })
        foreach (var l in new[] { floor.Floor(n) - 1, floor.Floor(n), floor.Floor(n) + 1 })
        foreach (var gap in new[] { 49999999, 50000000 })
        {
            var ranking = new Ranking();
            ranking.Offer(new(1, l, 95000000));
            if (n > 1) ranking.Offer(new(2, l - gap, 94000000));
            var prior = ranking.Status(long.MinValue, 50000000);
            var d = new ProbabilisticLinkageDecision((ResolutionStatus)prior,
                prior == 0 ? Guid.NewGuid() : null, Guid.NewGuid(), .95m, null, null, null, Guid.Empty);
            var actual = Jornada.Linkage.Runner.ExperimentalLargeBlock.Apply(d, n, l / (decimal)Graph.Scale);
            Check((int)actual.Status == ranking.Status(floor.Floor(n), 50000000));
            Check((actual.PessoaUuidResolvido != null) == (actual.Status == ResolutionStatus.RESOLVIDO));
            Check(Replay.Admit(floor, n, ranking, 1, l) ==
                Jornada.Linkage.Runner.ExperimentalLargeBlock.Accepts(n, l / (decimal)Graph.Scale));
        }
        var margin = rows.Single(r => r.Id == "R2-2-20");
        var joint = Grid.Combine(rows, [floor.Id], [margin.Id]).Single();
        Check(floor.Floor(20) == (long)Math.Ceiling(Math.Log(38) * Graph.Scale));
        Check(floor.Floor(5) == floor.Floor(10));
        Check(margin.Margin(19) == 50000000 && margin.Margin(20) == 200000000);
        Ranking rank = default;
        Check(rank.Status(floor.Floor(20), 50000000) == 1);
        rank.Offer(new(2, 600000000, 99752738));
        Check(Replay.Admit(joint, 20, rank, 2, 600000000));
        rank.Offer(new(3, 400000000, 98201379));
        Check(Replay.Admit(joint, 20, rank, 2, 600000000));
        rank.Offer(new(4, 400000001, 98201379));
        Check(!Replay.Admit(joint, 20, rank, 2, 600000000));
        Check(Replay.Admit(joint, 19, rank, 2, 600000000));
        Check(!Replay.Admit(floor, 500, rank, 2, 600000000));
        Check(rank.Status(joint.Floor(20), joint.Margin(20)) == 2);
        rank.Offer(new(2, 800000000, 99966465));
        Check(rank.Second.Id == 4 && rank.Status(joint.Floor(20), joint.Margin(20)) == 0);
        rank.Offer(new(1, 800000000, 99966465));
        Check(rank.Best.Id == 1 && rank.Second.Id == 2);
        static Result Row(string id, int tp, int fp) =>
            new(id, new(tp, 1, 1000, 0), new(1000, fp, 1000, 0), [], 0, 1, 0, 0, 0, 0, 0, 0);
        Result[] options = [Row("a", 995, 2), Row("b", 994, 1), Row("c", 995, 3)];
        Check(Grid.Frontier(options).SequenceEqual(["a", "b"]));
        Check(Grid.Choose(options, Row("current", 1000, 5))!.Id == "a");
        Check(Grid.Choose([options[1]], Row("current", 1000, 5)) == null);
        // Two rival observations with indistinguishable literal guard keys.
        // The n=2 fixture source fails the stricter pre-group margin to both rivals.
        Row[] people = Enumerable.Range(1, 3).Select(i =>
            new Row(i, "", "DEV", "G" + i, "Ana Silva", "Maria Silva", new DateOnly(2001, 1, 2))).ToArray();
        var src = Enumerable.Range(0, 4).Select(i =>
            new Source(i, "", "", null, i == 1 ? 2 : 1, Guid.Empty, null!)).ToArray();
        var graph = new Graph(people, src, [0, 0, 2, 3, 4], [2, 3, 1, 1],
            [600000000, 550000000, 600000000, 550000000], [99752738, 99592986, 99752738, 99592986],
            [], [], default);
        var replay = new Replay(graph, false);
        replay.Prepare();
        Check(replay.Groups(new Rule("current")).SequenceEqual([0, 1, 1, 3]));
        Check(replay.Groups(margin with { N1 = 2 }).SequenceEqual([0, 1, 2, 3]));
        Console.WriteLine("PASS ranking, pre-group eligibility, threshold, margin, Pareto and recall budget");
    }
}
