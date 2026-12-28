using System.Text.Json.Nodes;
using System.Security.Cryptography;
using System.Text;
using Jornada.Linkage.SyntheticCorpus;

namespace Homonimos409;

internal static class Synthetic
{
    internal static async Task GenerateAsync(References reference, bool realistic = false, string? destination = null, bool firstBatchOnly = false, bool extendedWaves = false)
    {
        const string file = "data/reference/synthetic-birth-sp/birth_daily_sp_projection2024_2026.json";
        References.Check(file, "8b8498ec2abe7dcbfafed1d361d2a3afaff77cad5bce29a5927da517fc236a9b");
        if (extendedWaves && (!realistic || destination is null)) throw new InvalidDataException();
        var options = new SyntheticCorpusOptions(extendedWaves ? 100_000 : 40_000, 41709);
        var sources = await SyntheticCorpusSourceLoader.LoadDemographicPrimaryAsync(References.Root, options);
        var birth = await SyntheticDailyBirthDistribution.LoadAsync(file);
        var generator = new SyntheticCorpusGenerator(sources.PersonFirstNames, sources.PersonSurnames,
            sources.MotherFirstNames, sources.MotherSurnames, birth);
        var profile = realistic ? await Decades.LoadAsync(References.Root) : null;
        long pairs = 0;
        var population = new Population(true);
        for (ulong batch = 0; batch < (firstBatchOnly ? 1UL : 25UL); batch++)
        {
            var current = options with { Seed = options.Seed + batch };
            var sample = profile?.Generate(generator, current) ?? generator.Generate(current);
            if (destination is not null)
            {
                await EmitAsync(destination, sample, sources.ToMaterializationSource(birth.Provenance), profile!);
                return;
            }
            var waves = SyntheticIngestionWavePlanner.Plan(sample, new SyntheticWaveScenario(2, 0, 0, 1, 1, 1));
            var groups = waves.SelectMany(w => w.Generation.Observations.Select(o => (w.WaveNumber, o)))
                .GroupBy(x => x.o.BasePersonId).OrderBy(x => x.Key, StringComparer.Ordinal);
            foreach (var group in groups)
            {
                if (profile?.Second.Contains(group.Key) == true) pairs++;
                population.Add(group.OrderBy(x => x.WaveNumber).ThenBy(x => x.o.Gestor, StringComparer.Ordinal)
                    .Select(x => new Entry(x.o.Gestor[1] - '0', new DateOnly(2026, 11, 22).AddDays(x.WaveNumber),
                        x.o.Name, x.o.MotherName, x.o.BirthDate, x.o.Cpf, x.o.Cpf == null ? "NAO_INFORMADO_ORIGEM" : null))
                    .ToArray());
                if (population.Units is 10000 or 40000 or 100000 or 1000000)
                {
                    var report = population.Snapshot(reference);
                    if (profile != null) report.Cells("twinDeliveries", [pairs]);
                    Console.WriteLine(report.Serialize());
                }
            }
            if (population.Units != (long)(batch + 1) * options.People)
                throw new InvalidDataException();
        }
    }

    private static async Task EmitAsync(string output, SyntheticCorpusGeneration sample,
        SyntheticCorpusNominalSource source, Decades profile)
    {
        var manifest = await IbgeProjectionReader.ReadManifestAsync(References.Root);
        var fingerprint = SyntheticCorpusInputIdentity.ComputeFingerprint(sample.Options.Seed,manifest.Files,
            additionalInputs: [Decades.Version, Decades.Source, Decades.Period, source.Demographic!.Birth.Sha256]);
        var corpus = await SyntheticCorpusMaterializer.WriteAsync(Path.Combine(output,"corpus"),sample,source,fingerprint);
        await File.WriteAllLinesAsync(Path.Combine(output, "twins1931.txt"), profile.Second.Order(StringComparer.Ordinal));
        var truth = JsonNode.Parse(File.ReadAllText(corpus.TruthPath))!;
        var record = JsonNode.Parse(File.ReadAllText(corpus.ManifestPath))!;
        foreach (var node in new[]{truth,record})
        {
            node["population_profile"] = Decades.Version;
            node["sinasc_sp_sha256"] = Decades.Source;
            node["period_sha256"] = Decades.Period;
            node["twin_deliveries"] = profile.Second.Count;
            node["base_inputs"] = node["demographic_primary"]!.DeepClone();
            node.AsObject().Remove("demographic_primary");
        }
        File.WriteAllText(corpus.TruthPath, truth.ToJsonString());
        record["outputs"]!.AsArray().Single(x => x!["path"]!.GetValue<string>()=="gabarito.json")!["sha256"] =
            Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(corpus.TruthPath)));
        File.WriteAllText(corpus.ManifestPath,record.ToJsonString());
        string ingestionDirectory = Path.Combine(output,"ingestion");
        string pseudonymizationKey = Environment.GetEnvironmentVariable("JORNADA_SYNTH_PSEUDONYMIZATION_KEY")
            ?? throw new InvalidDataException();
        var dataReferencia = new DateTimeOffset(2026,11,22,0,0,0,TimeSpan.Zero);
        var bridgeOptions = new SyntheticIngestionBridgeOptions(1, dataReferencia, pseudonymizationKey);
        var scenario = new SyntheticWaveScenario(2,0,0,1,1,1);
        var waves = SyntheticIngestionWavePlanner.Plan(sample, scenario);
        var reports = new List<object>();
        var initialSources = sample.Observations
            .GroupBy(x => (x.BasePersonId, x.Gestor))
            .Select(x => x.OrderBy(y => y.ObservationId, StringComparer.Ordinal).First())
            .ToArray();

        foreach (var wave in waves)
        {
            var currentOptions = bridgeOptions with
            {
                StableSourceIdentity = true,
                WaveNumber = wave.WaveNumber,
                DataReferencia = dataReferencia.AddDays(wave.WaveNumber)
            };
            var current = SyntheticIngestionBridge.Build(wave.Generation, currentOptions);
            var directory = Path.Combine(
                ingestionDirectory, "wave-" + (wave.WaveNumber + 1).ToString("D2", System.Globalization.CultureInfo.InvariantCulture));
            var materializedWave = await SyntheticIngestionBridgeMaterializer.WriteAsync(
                directory, current, currentOptions, fingerprint);
            reports.Add(new
            {
                wave = wave.WaveNumber + 1,
                currentOptions.DataReferencia,
                wave.NewSourceCount,
                wave.UpdatedSourceCount,
                wave.CpfRevealedCount,
                wave.BirthDateRecoveredCount,
                current.SourceObservationCount,
                current.MaterializedObservationCount,
                current.ExcludedObservationCount,
                manifestSha256 = materializedWave.ManifestSha256,
                truthSha256 = materializedWave.TruthSha256,
                packages = current.Packages.Select(x => new { x.GestorCodigo, x.FileName, x.Sha256, x.PeopleCount })
            });
        }

        Directory.CreateDirectory(ingestionDirectory);
        var wavesManifest = Path.Combine(ingestionDirectory, "waves-manifest.json");
        await File.WriteAllTextAsync(wavesManifest,
            SyntheticWaveManifestSerializer.Serialize(
                sample.Options.Seed,
                fingerprint,
                Convert.ToHexString(SHA256.HashData(
                    Encoding.UTF8.GetBytes(pseudonymizationKey))),
                initialSources.Count(x => x.Cpf is not null),
                initialSources.Count(x => x.Cpf is null),
                scenario,
                reports));
    }
}
