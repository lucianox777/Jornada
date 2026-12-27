using System.Diagnostics;
using System.Globalization;
using System.Text.Json;
using Scale1931;

if (args is ["fixture", var fixture]) Checks.Fixture(Load(fixture));
else if (args is ["validation", var archive]) Checks.Validation(archive);
else if (args is ["archive-proof", var proof]) Checks.Archive(proof);
else if (args is ["measure", var path, var root, var profile, var people, var seedArg, var output, ..] &&
    (args.Length == 7 || args is [_, _, _, _, _, _, _, "--g4"]))
{
    var start = Stopwatch.StartNew();
    int size = int.Parse(people, CultureInfo.InvariantCulture);
    ulong seed = ulong.Parse(seedArg, CultureInfo.InvariantCulture);
    var model = Load(path);
    var manifest = Path.Combine(root, "generation-manifest.json");
    using var json = JsonDocument.Parse(File.ReadAllBytes(manifest));
    var meta = json.RootElement;
    var variant = profile switch
    {
        "SP_DECADE_TWINS_V1" => profile, "demographic-primary" => "DEMOGRAPHIC_PRIMARY_V1",
        _ => throw new InvalidDataException("Profile")
    };
    if (meta.GetProperty("population_profile").GetString() != variant ||
        meta.GetProperty("error_profile").GetString() != "clean" ||
        meta.GetProperty("seed").GetUInt64() != seed || meta.GetProperty("synthetic_population").GetInt32() != size ||
        meta.GetProperty("partition_percentages").GetProperty("validation").GetInt32() != 100)
        throw new InvalidDataException("Input binding");
    var hashes = meta.GetProperty("outputs").EnumerateArray()
        .ToDictionary(x => x.GetProperty("path").GetString()!, x => x.GetProperty("sha256").GetString());
    foreach (var file in new[] { "observacoes.csv", "pessoas_verdade.csv", "gabarito.json" })
        if (!string.Equals(hashes[file], Population.Digest(Path.Combine(root, file)), StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("Corpus digest");
    var rows = Population.Read(Path.Combine(root, "observacoes.csv"), size);
    var read = start.Elapsed;
    var edges = Batch.Block(rows, model.Payload);
    var blocked = start.Elapsed;
    bool g4 = args.Length == 8;
    var archiveStem = Path.ChangeExtension(output, null);
    var replay = Batch.Evaluate(model, rows, edges, g4, archiveStem + ".candidates.gz");
    Console.WriteLine($"decisions={replay.Decisions.Count} directions={BatchCapture.Directions} veto={BatchCapture.Excluded}");
    var scored = start.Elapsed;
    var twins = Population.Twins(root, profile == "demographic-primary" ? 0 : meta.GetProperty("twin_deliveries").GetInt32());
    var metrics = Metrics.Measure(rows, edges, replay, model.Payload, twins);
    var density = Population.Density(root, size);
    var evidence = Batch.Proof(edges, replay);
    Metrics.Archive(rows, model.Payload, replay, twins, edges, archiveStem + ".sources.gz");
    var receipt = new
    {
        schema = "BATCH_1931_V1", profile, size, seed, g4, snapshot = model.ContentSha256,
        sha = Environment.GetEnvironmentVariable("GITHUB_SHA"), run = Environment.GetEnvironmentVariable("GITHUB_RUN_ID"),
        attempt = Environment.GetEnvironmentVariable("GITHUB_RUN_ATTEMPT"),
        manifest = Population.Digest(manifest), hashes, twinPairs = twins.Count / 2, excludedDirections = BatchCapture.Excluded, density, metrics, evidence,
        readSeconds = read.TotalSeconds, blockingSeconds = (blocked - read).TotalSeconds,
        scoringSeconds = (scored - blocked).TotalSeconds, seconds = start.Elapsed.TotalSeconds,
        peakBytes = Process.GetCurrentProcess().PeakWorkingSet64
    };
    File.WriteAllText(output + ".tmp", JsonSerializer.Serialize(receipt));
    File.Move(output + ".tmp", output);
}
else throw new ArgumentException("Expected fixture, validation, archive-proof or measure");

static V9FittedSnapshot Load(string path) => V9FittedSnapshot.Load(File.ReadAllBytes(path),
    "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee");
