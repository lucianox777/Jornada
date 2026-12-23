using System.Globalization;
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.SyntheticCorpus;

namespace Homonimos409;

// Synthetic comparison only. Does not add a profile to the calibration CLI.
internal sealed class Decades(Dictionary<string, long[]> periods, int deliveries, int twins)
{
    internal const string Version = "SP_DECADE_TWINS_V1";
    internal const string Source = "669675dd59d054911bb88ac78ff4a2ee6ac35b4500c3194006b36ce2512a8551";
    internal const string Period = "a0778b91ca36c03b0dbb8a6fe366169b94cd5631aea1dee70bad12f3f2c96878";
    internal HashSet<string> Second { get; } = new(StringComparer.Ordinal);

    internal static async Task<Decades> LoadAsync()
    {
        const string file = "tools/Homonimos409/sinasc-sp.json";
        References.Check(file, Source);
        using var source = JsonDocument.Parse(File.ReadAllBytes(file));
        var manifest = await IbgeProjectionReader.ReadManifestAsync(References.Root);
        var slot = manifest.Files.Single(x => x.Kind == "BRASIL_PERIODO");
        References.Check(Path.Combine(References.Root,slot.Path), Period);
        var series = await IbgeProjectionReader.ReadFilteredAsync(References.Root, slot,
            r => r.Sexo == "TODOS" && r.Tipo == "NOME");
        Dictionary<string, long[]> weights = new(StringComparer.Ordinal);
        foreach (var row in series.Rows)
        {
            if (!weights.TryGetValue(row.Valor!, out var counts))
                weights.Add(row.Valor!, counts = new long[10]);
            counts[(int.Parse(row.PeriodoNascimento!, CultureInfo.InvariantCulture)-1930)/10] += row.Frequencia;
        }
        if (weights.Count == 0) throw new InvalidDataException();
        return new(weights, source.RootElement.GetProperty("deliveries").GetInt32(),
            source.RootElement.GetProperty("twinDeliveries").GetInt32());
    }

    internal SyntheticCorpusGeneration Generate(SyntheticCorpusGenerator generator, SyntheticCorpusOptions options)
    {
        if (options != new SyntheticCorpusOptions(40000, options.Seed)) throw new InvalidDataException();
        Second.Clear();
        var random = new Xoshiro256StarStar(options.Seed);
        var overlay = new Xoshiro256StarStar(options.Seed ^ 0x4091931UL);
        var people = new SyntheticPerson[options.People];
        for (int i = 0; i < people.Length; i++)
        {
            var p = generator.MakePerson(FormattableString.Invariant($"P{i:D7}"), random,
                options.CpfBasePrevalence, options.CnsBasePrevalence);
            double split = random.NextUnitInterval();
            p.Partition = split < .6 ? "TRAIN" : split < .8 ? "VALIDATION" : "TEST";
            people[i] = p;
        }
        Assign(people, overlay);
        foreach (var (p,i) in people.Select((p,i)=>(p,i)).Where(x=>Second.Contains(x.p.BasePersonId)))
        {
            var first = people[i-1];
            if (p.BasePersonId == first.BasePersonId || p.BirthDate != first.BirthDate ||
                p.MotherName != first.MotherName || p.Name.Split(' ')[0] == first.Name.Split(' ')[0] ||
                p.Name[p.Name.IndexOf(' ')..] != first.Name[first.Name.IndexOf(' ')..])
                throw new InvalidDataException();
        }
        SyntheticCorpusGenerator.ApplyCnsScenarios(people, random, options.CnsInvalidRate,
            options.CnsReuseRate, options.CnsDobConflictRate);
        var observations = new List<SyntheticObservation>();
        foreach (var person in people)
        {
            int count = SyntheticCorpusV2Rules.WeightedChoice(random, SyntheticObservationMultiplicityContract.Counts,
                SyntheticObservationMultiplicityContract.Weights);
            var selected = SyntheticCorpusV2Rules.SampleWithoutReplacement(random,
                Enumerable.Range(0,options.Gestores).ToArray(), Math.Min(count, options.Gestores));
            for (int j = 0; j < count; j++)
                observations.Add(SyntheticCorpusGenerator.Observe(person, random,
                    SyntheticCorpusV2Rules.Profiles[options.ErrorProfile], $"G{selected[j % selected.Count]}",
                    j, options.CpfObservationRetention, options.CnsObservationRetention));
        }
        return new(people, observations, SyntheticCorpusGenerator.ComputeEmpiricalM(observations), options);
    }

    private void Assign(SyntheticPerson[] people, Xoshiro256StarStar rng)
    {
        var names = people.Select(p => p.Name.Split(' ')[0]).ToArray();
        var original = names.ToArray();
        int[] partner = Enumerable.Repeat(-1, people.Length).ToArray();
        // Count maternity events, not children. Select a second, distinct true person.
        for (int i = 0; i+1 < people.Length; i++)
        {
            if (rng.NextInt32(deliveries) >= twins) continue;
            if (names[i] == names[i+1])
            {
                int j = i+2;
                while (j < people.Length && names[j] == names[i]) j++;
                if (j == people.Length) throw new InvalidDataException();
                (names[j],names[i+1]) = (names[i+1],names[j]);
            }
            partner[i] = i+1;
            partner[i+1] = i;
            Second.Add(people[i+1].BasePersonId);
            i++;
        }
        int[] decade = people.Select((p,i) => Math.Clamp(
            ((partner[i] >= 0 && partner[i] < i ? people[partner[i]] : p).BirthDate.Year-1930)/10,0,9)).ToArray();
        var pool = Enumerable.Range(0,names.Length).Where(i => periods.ContainsKey(names[i])).ToArray();
        if (pool.Length < 2) throw new InvalidDataException();
        // Pairwise conditional assignment with fixed row and column totals. Missing period
        // cells have no published mass. No fabricated counts or fallback frequencies.
        for (int k = 0; k < 16*pool.Length; k++)
        {
            int a = pool[rng.NextInt32(pool.Length)], b = pool[rng.NextInt32(pool.Length)];
            if (decade[a] == decade[b] || names[a] == names[b] ||
                (partner[a] >= 0 && names[partner[a]] == names[b]) ||
                (partner[b] >= 0 && names[partner[b]] == names[a])) continue;
            var x = periods[names[a]];
            var y = periods[names[b]];
            double stay = (double)x[decade[a]] * y[decade[b]];
            double swap = (double)y[decade[a]] * x[decade[b]];
            if (swap > 0 && rng.NextUnitInterval() * (stay + swap) < swap)
                (names[a],names[b]) = (names[b],names[a]);
        }
        if (!original.Order(StringComparer.Ordinal).SequenceEqual(names.Order(StringComparer.Ordinal)))
            throw new InvalidDataException();
        for (int i = 0; i < people.Length; i++)
        {
            var self = people[i];
            var family = partner[i] >= 0 && partner[i] < i ? people[partner[i]] : self;
            if (partner[i] >= 0 && names[partner[i]] == names[i]) throw new InvalidDataException();
            people[i] = new SyntheticPerson
            {
                Name = names[i] + family.Name[family.Name.IndexOf(' ')..], MotherName = family.MotherName,
                BirthDate = family.BirthDate, BasePersonId = self.BasePersonId, Sex = self.Sex,
                Cpf = self.Cpf, Cns = self.Cns, EvaluationWeight = self.EvaluationWeight, Partition = self.Partition
            };
        }
    }
}
