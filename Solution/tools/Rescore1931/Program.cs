using Rescore1931;
using Scale1931;

CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
if (args is ["fixture"])
{
    Fixture.Run();
    return;
}
if (args.Length is not (3 or 4) || args[0] is not ("prove" or "select" or "evaluate") ||
    (args.Length == 4) != (args[0] == "evaluate"))
    throw new ArgumentException("prove|select|evaluate prefix observations.csv [frozen.json]");
var mode = args[0];
var graph = Graph.Read(args[1], args[2], mode != "prove");
var replay = new Replay(graph, false);
replay.Prepare();
var measurement = new Measurement(graph);
var current = measurement.Measure(new Rule("current"), replay, true);
Console.WriteLine($"PASS {args[1]} {graph.Count} {graph.Targets.Length / 2} {current.Groups} {current.Source.fp} {current.Pairs.fp}");
var receipt = graph.Receipt;
var seed = receipt.GetProperty("seed").GetInt32();
var size = receipt.GetProperty("size").GetInt32();
var profile = receipt.GetProperty("profile").GetString();
var proof = new
{
    seed, size, profile, snapshot = receipt.GetProperty("snapshot"),
    evidence = receipt.GetProperty("evidence"), decisions = graph.Count,
    edges = graph.Targets.Length / 2, current.Groups, current.Source, current.Pairs, current.Outside
};
var options = new JsonSerializerOptions { IncludeFields = true };
void Save(string file, object data) => File.WriteAllText(file, JsonSerializer.Serialize(data, options));
Save("proof.json", proof);
if (mode == "prove") return;
var results = new List<Result> { current };
void Add(Rule rule)
{
    Console.WriteLine("Measure " + rule.Id);
    var result = measurement.Measure(rule, replay);
    if (result.Pairs.tp != current.Pairs.tp + result.NewTruePairs - result.LostTruePairs ||
        result.Pairs.fp != current.Pairs.fp + result.CreatedPairs - result.RemovedPairs ||
        result.Source.tp != current.Source.tp + result.Bands.Values.Sum(b => b.NewTp - b.LostTp) ||
        result.Source.fp != current.Source.fp + result.Bands.Values.Sum(b => b.NewFp - b.AvoidedFp))
        throw new InvalidDataException("Delta mismatch");
    results.Add(result);
}
var singles = Grid.Singles();
string pin;
if (mode == "select")
{
    if (seed != 2026122708 || size != 400000) throw new InvalidDataException("Selection split");
    foreach (var rule in singles) Add(rule);
    string[] Frontier(string family) => Grid.Frontier(results.Where(x => x.Id.StartsWith(family, StringComparison.Ordinal)));
    var a = Frontier("R1");
    var b = Frontier("R2");
    foreach (var rule in Grid.Combine(singles, a, b)) Add(rule);
    var choice = Grid.Choose(results.Skip(1), current);
    var plan = new Plan(seed, a, b, choice?.Id);
    Save("frozen.json", plan);
    pin = Population.Digest("frozen.json");
}
else
{
    var plan = JsonSerializer.Deserialize<Plan>(File.ReadAllBytes(args[3]))!;
    if (plan.Seed != 2026122708 || seed == plan.Seed) throw new InvalidDataException("Frozen split");
    pin = Population.Digest(args[3]);
    foreach (var rule in singles.Concat(Grid.Combine(singles, plan.R1, plan.R2))) Add(rule);
    if (plan.Choice != null && !results.Any(x => x.Id == plan.Choice)) throw new InvalidDataException("Rule missing");
}
// Diagnostic comparator only, never participates in the choice.
var free = new Replay(graph, true);
free.Prepare();
results.Add(measurement.Measure(new Rule("free", Prior: true), free));
Save("results.json", new { proof, pin, results });
