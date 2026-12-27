namespace Scale1931;

internal static class Checks
{
    internal static void Fixture(V9FittedSnapshot model)
    {
        DateOnly birth = new(2000, 2, 23);
        const string mother = "Maria Silva";
        Row R(int id, string name, DateOnly? date, string? maternal = mother) =>
            new(id, $"P{id}", "DEV", $"G{id}", name, maternal, date);
        Row[] rows = [R(1, "Ana Santos", birth), R(2, "Joao Santos", birth), R(3, "Pedro Gomes", birth),
            R(4, "Ana Santos", birth), R(5, "Pedro Santos", null), R(6, "Pedro Santos", birth.AddDays(1)),
            R(7, "Pedro Santos", birth, null), R(8, "Pedro Santos", birth, "Maria Silveira"),
            R(9, "Ana Costa", birth)];
        var graph = Enumerable.Range(2, rows.Length - 1).Select(i => (1, i)).ToList();
        var runner = rows.Skip(1).Where(y => ExperimentalG4.Excludes(y.PersonName, y.BirthDate,
            y.MotherName, rows[0].PersonName, birth, mother)).Select(y => (1, y.ObservationId)).ToList();
        if (!runner.SequenceEqual([(1, 2), (1, 3)]) || BatchCapture.G4)
            throw new InvalidDataException("Runner fixture");
        var tmp = Path.Combine(Path.GetTempPath(), Path.GetRandomFileName());
        V9FrozenSourceReplayResult on;
        try
        {
            on = Batch.Evaluate(model, rows, graph, true, tmp);
            using var file = File.OpenRead(tmp);
            using var archive = new System.IO.Compression.GZipStream(file, System.IO.Compression.CompressionMode.Decompress);
            using var reader = new StreamReader(archive);
            var veto = reader.ReadToEnd().Split('\n', StringSplitOptions.RemoveEmptyEntries)
                .Select(line => line.Split(',')).Where(f => f[5] == "1").Select(f => f[0] + "-" + f[1]).Order().ToArray();
            if (!veto.SequenceEqual(["1-2", "1-3", "2-1", "3-1"]))
                throw new InvalidDataException("G4 parity");
        }
        finally { File.Delete(tmp); }
        var filtered = graph.Except(runner).ToList();
        if (Batch.Proof(graph, Batch.Evaluate(model, rows, graph)) !=
                Batch.Proof(graph, V9FrozenSourceResolveReplay.ReplayDev(model, rows, graph)) ||
            Batch.Proof(filtered, on) != Batch.Proof(filtered, V9FrozenSourceResolveReplay.ReplayDev(model, rows, filtered)))
            throw new InvalidDataException("Replay parity");
        Console.WriteLine("G4 fixture PASS");
    }

    internal static void Validation(string archive)
    {
        const string sha = "ed31e7a939ec4aa80affcd3677e02b46f3cd7b91b29528c5d378e3f727c421e1";
        var csv = Path.Combine(archive, "validation-people", "observacoes.csv");
        if (Population.Digest(csv) != "a227c2997b6444995cea3c1ec248eaa12325640c94e4be27de480ec7724e00c2")
            throw new InvalidDataException("Wrong archived input");
        var model = V9FittedSnapshot.Load(File.ReadAllBytes(Path.Combine(archive, "17952064673", sha + ".operational.json")), sha);
        var rows = Population.Read(csv, 100000, validation: true);
        var graph = Batch.Block(rows, model.Payload);
        var tmp = Path.Combine(Path.GetTempPath(), Path.GetRandomFileName());
        V9FrozenSourceReplayResult result;
        try { result = Batch.Evaluate(model, rows, graph, capture: tmp); }
        finally { File.Delete(tmp); }
        var proof = Batch.Proof(graph, result);
        Console.WriteLine(proof);
        var metrics = System.Text.Json.JsonSerializer.SerializeToElement(
            Metrics.Measure(rows, graph, result, model.Payload, Population.Twins(Path.Combine(archive, "validation-people"), 1202)));
        var source = metrics.GetProperty("source");
        var pairs = metrics.GetProperty("pairs");
        if (source.GetProperty("tp").GetInt32() != 24395 || source.GetProperty("fp").GetInt32() != 7 ||
            source.GetProperty("fn").GetInt32() != 1253 || metrics.GetProperty("conflicts").GetInt32() != 757 ||
            pairs.GetProperty("tp").GetInt32() != 20385 || pairs.GetProperty("fn").GetInt32() != 1866 ||
            pairs.GetProperty("fp").GetInt32() != 9 || pairs.GetProperty("twinFp").GetInt32() != 9 ||
            metrics.GetProperty("predictedPairsOutsideGraph").GetInt32() != 0)
            throw new InvalidDataException("VALIDATION metrics drift");
        if (proof != new V9FrozenTestReplayEvidence(61510,
            "5705040781839dfeef3620f29f5e88f4c2e152cf40d07297a63815a8fa586b10",
            "397b259eb854c8bf438175c5fe9380d43c7ec8628fd325ea77956b9326e7eb3f"))
            throw new InvalidDataException("VALIDATION drift");
    }

    // The consumed TEST is closed. Verify its independent replay proof by
    // identity of the entire OFF graph and kernel, without reading a TEST row.
    internal static void Archive(string root)
    {
        var receipt = Path.Combine(root, "17952831375", "independent-test.json");
        var reproduction = Path.Combine(root, "TESTnew.json");
        if (Population.Digest(receipt) != "772c62cecf572bcb50896362bc00d8849e989cff9de138ece4cb7b8886440fab" ||
            Population.Digest(reproduction) != "41a8106f1a4d2714738d230a76347c43fd30ca69555ebe69964bce1078111e81")
            throw new InvalidDataException("Archived proof changed");
        var graph = System.Text.Json.JsonSerializer.Deserialize<int[][]>(
            File.ReadAllBytes(Path.Combine(root, "TESTedges.json")))!.Select(e => (e[0], e[1])).ToList();
        if (BatchCapture.G4) throw new InvalidDataException("Default must be OFF");
        using var sealedReceipt = System.Text.Json.JsonDocument.Parse(File.ReadAllBytes(receipt));
        using var replay = System.Text.Json.JsonDocument.Parse(File.ReadAllBytes(reproduction));
        var expected = new V9FrozenTestReplayEvidence(63469,
            "f081ed924a66a6a26c06695697283ac6d0da1e2639b18c691697517390d7d010",
            "77ac2678b0e38464c42ef8f49f9d5acb65857367b2e59a2ffed052ebc92d8941");
        var edgeProof = Batch.Proof(graph, new("", [], new Dictionary<int, Guid>()));
        if (edgeProof.CandidateEdgesSha256 != expected.CandidateEdgesSha256 ||
            System.Text.Json.JsonSerializer.Deserialize<V9FrozenTestReplayEvidence>(
                sealedReceipt.RootElement.GetProperty("replayEvidence")) != expected ||
            System.Text.Json.JsonSerializer.Deserialize<V9FrozenTestReplayEvidence>(
                replay.RootElement.GetProperty("proof")) != expected)
            throw new InvalidDataException("TEST proof drift");
        Console.WriteLine($"TEST archived OFF identity PASS {expected}");
    }
}
