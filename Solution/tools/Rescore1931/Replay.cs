using System.Security.Cryptography;
namespace Rescore1931;

internal sealed record Rule(string Id, double A = 0, int N0 = 0, int M = 0, int N1 = 0, bool Prior = false)
{
    public long Floor(int n) => A == 0 ? long.MinValue :
        (long)Math.Ceiling(Graph.Scale * (Math.Log(19) + A * Math.Log(Math.Max(1d, (double)n / N0))));
    public long Margin(int n) => M > 0 && n >= N1 ? M * Graph.Scale : Graph.Scale / 2;
}

internal readonly record struct Pick(int Id, long L, int Score)
{
    public bool Beats(Pick other) => other.Id == 0 || L > other.L || (L == other.L && Id < other.Id);
}

internal struct Ranking
{
    public Pick Best, Second;
    public void Offer(Pick x)
    {
        if (x.Beats(Best))
        {
            if (x.Id != Best.Id) Second = Best;
            Best = x;
        }
        else if (x.Id != Best.Id && x.Beats(Second)) Second = x;
    }

    public readonly int Status(long floor, long margin) =>
        Best.Score < 95000000 || Best.L < floor ? 1 :
        Second.Id != 0 && Best.L - Second.L < margin ? 2 : 0;

    public readonly Decision Full(int i, int status)
    {
        static Guid? Group(int id) => id == 0 ? null : new Guid(id, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4);
        const decimal scale = Graph.Scale;
        return new(status, status == 0 ? Group(Best.Id) : null, Group(Best.Id), Best.Score / scale,
            Group(Second.Id), Second.Id == 0 ? null : Second.Score / scale,
            Second.Id == 0 ? null : (Best.L - Second.L) / scale, V9FrozenSourceResolveReplay.ObservationGuid(i),
            status == 0 ? null : status == 2 ? "MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE" :
            Best.Id == 0 ? "SEM_CANDIDATO_NO_RULESET_BLOCKING" : "ABAIXO_T_LINKAGE");
    }
}

internal sealed class Replay(Graph graph, bool prior)
{
    private readonly long[] odds = prior ? graph.FreeOdds : graph.Odds;
    private readonly int[] scores = prior ? graph.FreePosterior : graph.Posterior;
    private readonly List<(int A, int B, int Index, int Reverse)> strong = [];
    private readonly Ranking[] raw = new Ranking[graph.Count + 1];

    // The canonical complete-link kernel can never merge a pair weaker than .99
    // in either direction, even in a later internal cross-check.
    public void Prepare()
    {
        const long minimum = 459511986; // ceil(ln(99) * 10^8)
        for (int i = 1; i <= graph.Count; i++)
        {
            raw[i] = Rank(i, null);
            for (int k = graph.Offsets[i]; k < graph.Offsets[i + 1]; k++)
            {
                int j = graph.Targets[k];
                if (j <= i || odds[k] < minimum) continue;
                int rev = Array.BinarySearch(graph.Targets, graph.Offsets[j], graph.Sources[j].n, i);
                if (rev < 0) throw new InvalidDataException("Asymmetric graph");
                if (odds[rev] >= minimum) strong.Add((i, j, k, rev));
            }
        }
    }

    private Ranking Rank(int i, int[]? groups)
    {
        Ranking rank = default;
        for (int k = graph.Offsets[i]; k < graph.Offsets[i + 1]; k++)
        {
            if (odds[k] == Graph.Missing) continue;
            int j = graph.Targets[k];
            rank.Offer(new Pick(groups == null ? j : groups[j], odds[k], scores[k]));
        }
        return rank;
    }

    internal static bool Admit(Rule r, int n, Ranking raw, int target, long l)
    {
        if (l < r.Floor(n)) return false;
        if (r.M == 0 || n < r.N1) return true;
        var other = raw.Best.Id == target ? raw.Second : raw.Best;
        return other.Id == 0 || l - other.L >= r.Margin(n);
    }

    public int[] Groups(Rule r)
    {
        var edges = new List<V9BlindFsSqlEdge>();
        foreach (var (a, b, k, j) in strong)
        {
            if (Admit(r, graph.Sources[a].n, raw[a], b, odds[k]) &&
                Admit(r, graph.Sources[b].n, raw[b], a, odds[j]))
                edges.Add(new(a, b, odds[k] / (decimal)Graph.Scale, odds[j] / (decimal)Graph.Scale));
        }
        var inferred = V9BlindIncrementalIdentityGrouping.BuildDev(graph.Rows, edges, .99m, 16);
        var groups = new int[graph.Count + 1];
        for (int i = 1; i <= graph.Count; i++)
            groups[i] = GroupId(inferred.IdentityByObservation[i]);
        return groups;
    }

    private static int GroupId(Guid g) => BitConverter.ToInt32(g.ToByteArray());

    public (int[] Targets, int[] Status) Resolve(Rule rule, int[] groups, bool proof)
    {
        int[] target = new int[groups.Length], state = new int[groups.Length];
        using var sha = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        sha.AppendData("["u8);
        for (int i = 1; i <= graph.Count; i++)
        {
            var src = graph.Sources[i];
            var rank = Rank(i, groups);
            state[i] = rank.Status(rule.Floor(src.n), rule.Margin(src.n));
            if (state[i] == 0) target[i] = rank.Best.Id;
            if (!proof) continue;
            var d = rank.Full(i, state[i]);
            var root = new Guid(groups[i], 0, 0, 0, 0, 0, 0, 0, 0, 0, 4);
            if (src.group != root || d != src.decision)
                throw new InvalidDataException($"Divergence {i} group={src.group != root} decision={d != src.decision}");
            // Decimal scale in the sealed JSON is significant for the original
            // byte digest. Only reuse that representation after full equality.
            d = src.decision;
            if (i > 1) sha.AppendData(","u8);
            static int? Id(Guid? id) => id.HasValue ? GroupId(id.Value) : null;
            sha.AppendData(JsonSerializer.SerializeToUtf8Bytes(new
            {
                ObservationId = i, Group = groups[i], d.Status, Resolved = Id(d.PessoaUuidResolvido),
                First = Id(d.MelhorCandidatoUuid), Second = Id(d.SegundoCandidatoUuid),
                d.MelhorScore, d.SegundoScore, d.Margem, d.Motivo
            }));
        }
        sha.AppendData("]"u8);
        if (proof && Convert.ToHexStringLower(sha.GetHashAndReset()) !=
            graph.Receipt.GetProperty("evidence").GetProperty("ObservationDecisionsSha256").GetString())
            throw new InvalidDataException("Decision digest");
        return (target, state);
    }
}
