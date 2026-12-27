namespace Scale1931;

internal static class Metrics
{
    private static double? Rate(long count, long total) => total == 0 ? null : (double)count / total;

    private static object Summary(int tp, int fp, int truth, int twins)
    {
        if (truth < tp || twins > fp) throw new InvalidDataException("Truth accounting");
        return new { tp, fp, fn = truth - tp, truth, fdr = Rate(fp, tp + fp), recall = Rate(tp, truth),
            twinFp = twins, otherFp = fp - twins };
    }

    private static string Band(int n) => n switch
    {
        0 => "0", 1 => "1", < 5 => "2-4", < 10 => "5-9", < 20 => "10-19",
        < 50 => "20-49", < 100 => "50-99", _ => "100+"
    };

    private static string Frequency(Row source, V9FittedSnapshotPayload model, NominalFrequencyUnitV9 unit)
    {
        var frequencies = model.UnitTfCalibrations!.Single(x =>
            x.Side == CompositeNominalTfSideV9.Person && x.Unit == unit).Calibration!.Frequencies;
        var token = V9NominalTfTermCoverage.UnitToken(source.PersonName, unit);
        if (token is null || !frequencies.TryGetValue(token, out decimal f)) return "unpublished";
        return f switch { < .0001m => "<0.01%", < .001m => "0.01-0.1%", < .01m => "0.1-1%", _ => "1%+" };
    }

    private sealed class Counts
    {
        internal int Tp, Fp, Conflicts, Unresolved, InsufficientMargin;
        internal object Report(string band)
        {
            int abstain = Conflicts + Unresolved, accepted = Tp + Fp, total = accepted + abstain;
            return new { band, total, tp = Tp, fp = Fp, conflicts = Conflicts, unresolved = Unresolved,
                insufficientMargin = InsufficientMargin, pFalse = Rate(Fp, total), pCorrect = Rate(Tp, total), pAbstain = Rate(abstain, total),
                fdrAmongAccepted = Rate(Fp, accepted) };
        }
    }

    internal static object Measure(Row[] rows, List<Edge> edges, V9FrozenSourceReplayResult result,
        V9FittedSnapshotPayload model, Dictionary<string, string> twins)
    {
        var degree = new int[rows.Length + 1];
        foreach (var (a, b) in edges) { degree[a]++; degree[b]++; }
        int eligible = 0, truePairs = 0;
        foreach (var person in rows.GroupBy(x => x.BasePersonId))
        {
            var members = person.ToArray();
            if (members.Any(x => x.Gestor != members[0].Gestor)) eligible += members.Length;
            foreach (var x in members)
            foreach (var y in members)
                if (x.ObservationId < y.ObservationId && x.Gestor != y.Gestor) truePairs++;
        }
        var groups = rows.GroupBy(x => result.IdentityByObservation[x.ObservationId])
            .ToDictionary(g => g.Key, g => g.ToArray());
        var predicted = new HashSet<Edge>();
        var sourceFp = new List<Row>();
        var pairFp = new List<Edge>();
        int sourceTwins = 0, pairTwins = 0, outsideGraph = 0;
        var distribution = new SortedDictionary<int, int>();
        var bands = new Dictionary<string, Counts>(StringComparer.Ordinal);
        var seen = new bool[degree.Length];
        foreach (var (id, decision) in result.Decisions)
        {
            var source = rows[id - 1];
            if (seen[id] || source.ObservationId != id) throw new InvalidDataException("Decision census");
            seen[id] = true;
            int n = degree[id];
            distribution[n] = distribution.GetValueOrDefault(n) + 1;
            var band = Band(n);
            if (!bands.TryGetValue(band, out var bin)) bands.Add(band, bin = new());
            switch (decision.Status)
            {
                case ResolutionStatus.CONFLITO:
                    if (decision.Motivo == "MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE") bin.InsufficientMargin++;
                    bin.Conflicts++;
                    continue;
                case ResolutionStatus.NAO_RESOLVIDO: bin.Unresolved++; continue;
                case ResolutionStatus.RESOLVIDO: break;
                default: throw new InvalidDataException("Unexpected status");
            }
            var target = groups[decision.PessoaUuidResolvido!.Value];
            if (target.All(y => y.BasePersonId == source.BasePersonId)) bin.Tp++;
            else
            {
                bin.Fp++;
                sourceFp.Add(source);
                if (target.Any(y => y.BasePersonId == twins.GetValueOrDefault(source.BasePersonId))) sourceTwins++;
            }
            foreach (var y in target)
            {
                if (source.Gestor == y.Gestor) continue;
                Edge pair = (Math.Min(id, y.ObservationId), Math.Max(id, y.ObservationId));
                if (!predicted.Add(pair)) continue;
                if (edges.BinarySearch(pair) < 0) outsideGraph++;
                if (source.BasePersonId == y.BasePersonId)
                    continue;
                pairFp.Add(pair);
                if (y.BasePersonId == twins.GetValueOrDefault(source.BasePersonId)) pairTwins++;
            }
        }
        if (result.Decisions.Count != rows.Length || distribution.Values.Sum() != rows.Length)
            throw new InvalidDataException("Incomplete decisions");
        object ByFrequency(NominalFrequencyUnitV9 unit)
        {
            string F(int id) => Frequency(rows[id - 1], model, unit);
            return new
            {
                source = sourceFp.GroupBy(x => F(x.ObservationId)).ToDictionary(g => g.Key, g => g.Count()),
                pair = pairFp.GroupBy(x => string.Join(" / ", new[] { F(x.A), F(x.B) }.Order(StringComparer.Ordinal)))
                    .ToDictionary(g => g.Key, g => g.Count())
            };
        }
        return new
        {
            sources = rows.Length, predictedPairsOutsideGraph = outsideGraph, blockedPairs = edges.Count, distribution,
            byN = bands.OrderBy(x => x.Key, StringComparer.Ordinal).Select(x => x.Value.Report(x.Key)).ToArray(),
            conflicts = bands.Values.Sum(x => x.Conflicts), unresolved = bands.Values.Sum(x => x.Unresolved),
            source = Summary(bands.Values.Sum(x => x.Tp), sourceFp.Count, eligible, sourceTwins),
            pairs = Summary(predicted.Count - pairFp.Count, pairFp.Count, truePairs, pairTwins),
            firstFp = ByFrequency(NominalFrequencyUnitV9.FirstName),
            lastFp = ByFrequency(NominalFrequencyUnitV9.LastContentSurname)
        };
    }

    internal static void Archive(Row[] rows, V9FittedSnapshotPayload model,
        V9FrozenSourceReplayResult replay, Dictionary<string, string> twins, List<Edge> edges, string path)
    {
        using var stream = new System.IO.Compression.GZipStream(
            File.Open(path, FileMode.CreateNew), System.IO.Compression.CompressionLevel.Fastest);
        using var writer = new StreamWriter(stream);
        var degree = new int[rows.Length + 1];
        foreach (var (a, b) in edges) { degree[a]++; degree[b]++; }
        foreach (var (id, decision) in replay.Decisions)
        {
            var source = rows[id - 1];
            writer.WriteLine(System.Text.Json.JsonSerializer.Serialize(new
            {
                id, source.Gestor, source.BasePersonId, twin = twins.GetValueOrDefault(source.BasePersonId),
                first = Frequency(source, model, NominalFrequencyUnitV9.FirstName),
                last = Frequency(source, model, NominalFrequencyUnitV9.LastContentSurname),
                n = degree[id], group = replay.IdentityByObservation[id], decision
            }));
        }
    }
}
