using System.Text.Json;
using System.Text.Json.Serialization;
using Homonimos409;

try
{
    switch (args)
    {
        case ["synthetic-40k"]:
        case ["decades-40k"]:
            await Synthetic.GenerateAsync(await References.LoadAsync(), args[0] == "decades-40k", firstBatchOnly: true);
            break;
        case ["decades"]:
            await Synthetic.GenerateAsync(await References.LoadAsync(), true);
            break;
        case ["decades-waves-100k", var extended]:
            await Synthetic.GenerateAsync(await References.LoadAsync(), true, extended, extendedWaves: true);
            break;
        case ["decades-waves", var destination]:
            await Synthetic.GenerateAsync(await References.LoadAsync(), true, destination);
            break;
        case ["synthetic"]:
            await Synthetic.GenerateAsync(await References.LoadAsync());
            break;
        case ["measure"]:
            var population = ReadPopulation(Console.In);
            var report = population.Snapshot(await References.LoadAsync());
            Console.WriteLine(report.Serialize());
            break;
        case ["verify"]:
            Report.Verify(Console.In.ReadToEnd().TrimEnd('\r', '\n'));
            break;
        default:
            Console.Error.WriteLine("Homonimos409 synthetic | decades | synthetic-40k | decades-40k | measure | verify");
            return 2;
    }
    return 0;
}
catch (Exception)
{
    // Deserialization diagnostics can contain individual fields, paths and positions.
    Console.Error.WriteLine("KIT409_REJECTED");
    return 1;
}

static Population ReadPopulation(TextReader input)
{
    var options = new JsonSerializerOptions
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        AllowDuplicateProperties = false,
        RespectNullableAnnotations = true,
        RespectRequiredConstructorParameters = true
    };
    var header = JsonSerializer.Deserialize<Header>(input.ReadLine() ?? "", options) ?? throw new InvalidDataException();
    var population = new Population(header.Linked);
    foreach (var (office, total) in header.Universe)
    {
        if (office is < 0 or > 99 || total < 0)
            throw new InvalidDataException();
        population.Expect(office, total);
    }
    long previous = 0;
    while (input.ReadLine() is { } line)
    {
        var group = JsonSerializer.Deserialize<Unit>(line, options) ?? throw new InvalidDataException();
        if (group.Ordinal <= previous)
            throw new InvalidDataException();
        previous = group.Ordinal;
        DateOnly? prior = null;
        foreach (var row in group.Rows)
        {
            if (row.Office is < 0 or > 99 || row.Day == default || row.Day < prior ||
                row.Expected.HasValue != header.Universe.ContainsKey(row.Office) ||
                (row.FollowUpDue && !row.Referral) || (row.Referral && Office.State(row) == 0))
                throw new InvalidDataException();
            prior = row.Day;
        }
        population.Add(group.Rows);
    }
    return population.Units > 0 ? population : throw new InvalidDataException();
}

internal sealed record Header(bool Linked, Dictionary<int, long> Universe);
internal sealed record Unit(long Ordinal, Entry[] Rows);
