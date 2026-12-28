using Jornada.Contracts;

namespace Jornada.Linkage.SyntheticCorpus;

internal sealed partial class Decades
{
    internal SyntheticCorpusGeneration Generate(SyntheticCorpusGenerator generator, SyntheticCorpusOptions options)
    {
        if (options.People is not (40000 or 100000) || options != new SyntheticCorpusOptions(options.People, options.Seed)) throw new InvalidDataException();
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
}
