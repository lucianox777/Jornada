using Jornada.Linkage.SyntheticCorpus;

namespace Homonimos409;

internal static class Synthetic
{
    internal static async Task GenerateAsync(References reference)
    {
        const string file = "data/reference/synthetic-birth-sp/birth_daily_sp_projection2024_2026.json";
        References.Check(file, "8b8498ec2abe7dcbfafed1d361d2a3afaff77cad5bce29a5927da517fc236a9b");
        var options = new SyntheticCorpusOptions(40_000, 41709);
        var sources = await SyntheticCorpusSourceLoader.LoadDemographicPrimaryAsync(References.Root, options);
        var birth = await SyntheticDailyBirthDistribution.LoadAsync(file);
        var generator = new SyntheticCorpusGenerator(sources.PersonFirstNames, sources.PersonSurnames,
            sources.MotherFirstNames, sources.MotherSurnames, birth);
        var population = new Population(true);
        for (ulong batch = 0; batch < 25; batch++)
        {
            var sample = generator.Generate(options with { Seed = options.Seed + batch });
            var waves = SyntheticIngestionWavePlanner.Plan(sample, new SyntheticWaveScenario(2, 0, 0, 1, 1, 1));
            var groups = waves.SelectMany(w => w.Generation.Observations.Select(o => (w.WaveNumber, o)))
                .GroupBy(x => x.o.BasePersonId).OrderBy(x => x.Key, StringComparer.Ordinal);
            foreach (var group in groups)
            {
                population.Add(group.OrderBy(x => x.WaveNumber).ThenBy(x => x.o.Gestor, StringComparer.Ordinal)
                    .Select(x => new Entry(x.o.Gestor[1] - '0', new DateOnly(2026, 11, 22).AddDays(x.WaveNumber),
                        x.o.Name, x.o.MotherName, x.o.BirthDate, x.o.Cpf, x.o.Cpf == null ? "NAO_INFORMADO_ORIGEM" : null))
                    .ToArray());
                if (population.Units is 10000 or 40000 or 100000 or 1000000)
                    Console.WriteLine(population.Snapshot(reference).Serialize());
            }
            if (population.Units != (long)(batch + 1) * options.People)
                throw new InvalidDataException();
        }
    }
}
