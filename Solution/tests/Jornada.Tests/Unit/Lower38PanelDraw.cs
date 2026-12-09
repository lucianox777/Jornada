using System.Buffers.Binary;
using System.Security.Cryptography;
using Jornada.Linkage.SyntheticCorpus;

namespace Jornada.Tests.Unit;

// Evaluator-side only. The generator sees the latent person. The scorer gets only
// the one-cut operational projections, with an opaque ID per origin, never a base ID.
internal static class Lower38PanelDraw
{
    internal sealed record Origin(Guid Token, string Manager, int Cut);
    internal sealed record Base(SyntheticPerson Person, Origin[] Origins);
    internal sealed record Query(Guid Token, string Manager, int Cut, string? Name, string? Mother,
        DateOnly? Birth, bool HasCpf);
    internal sealed record Seed(string BaseId, ulong Value);

#if LOWER38_DRAW_PROBE
    // The evaluator alone can read this directory. Its only product mounted
    // for the scorer is queries.json. Never forward input, seeds or labels.
    public static async Task Main(string[] args)
    {
        if (args is not [var partition, var directory] || partition is not ("TRAIN" or "VALIDATION"))
            throw new ArgumentException("LOWER38_DRAW_ARGUMENTS");
        var folder = new DirectoryInfo(directory);
        if (OperatingSystem.IsWindows() || !folder.Exists || folder.LinkTarget != null ||
            (File.GetUnixFileMode(folder.FullName) & (UnixFileMode)63) != 0)
            throw new InvalidDataException("LOWER38_DRAW_PRIVATE_DIRECTORY");
        var opts = System.Text.Json.JsonSerializerOptions.Web;
        var roster = System.Text.Json.JsonSerializer.Deserialize<Base[]>(
            await File.ReadAllBytesAsync(Path.Combine(folder.FullName, "roster.json")), opts)
            ?? throw new InvalidDataException("LOWER38_DRAW_ROSTER");
        var seeds = SealStreams(roster);
        async Task Write<T>(string name, T data)
        {
            await using var file = new FileStream(Path.Combine(folder.FullName, name), FileMode.CreateNew);
            await System.Text.Json.JsonSerializer.SerializeAsync(file, data, opts);
        }
        await Write("streams.json", seeds);
        await Write("queries.json", Draw(roster, seeds, partition));
    }
#endif

    internal static Seed[] SealStreams(IReadOnlyList<Base> roster)
    {
        if (roster.Count == 0 || roster.Select(b => b.Person.BasePersonId).Distinct().Count() != roster.Count)
            throw new InvalidDataException("LOWER38_ROSTER_DUPLICATE");
        return roster.Select(b => new Seed(b.Person.BasePersonId,
            BinaryPrimitives.ReadUInt64LittleEndian(RandomNumberGenerator.GetBytes(sizeof(ulong))))).ToArray();
    }

    internal static Query[] Draw(IReadOnlyList<Base> roster, IReadOnlyList<Seed> sealedStreams,
        string partition)
    {
        if (partition is not ("TRAIN" or "VALIDATION") || roster.Count == 0 || roster.Count != sealedStreams.Count)
            throw new InvalidDataException("LOWER38_PANEL_PARTITION");
        var ids = roster.Select(b => b.Person.BasePersonId).ToHashSet(StringComparer.Ordinal);
        var seeds = sealedStreams.ToDictionary(s => s.BaseId, s => s.Value, StringComparer.Ordinal);
        if (ids.Count != roster.Count || !ids.SetEquals(seeds.Keys))
            throw new InvalidDataException("LOWER38_PANEL_STREAMS");
        var seen = new HashSet<Guid>();
        var rows = new List<Query>();
        var options = new SyntheticCorpusOptions();
        var routes = SyntheticIngestionBridge.DefaultRoutes.ToDictionary(route => route.GestorCodigo);
        foreach (var entry in roster)
        {
            var origins = entry.Origins;
            if (entry.Person.Partition != partition || origins.Length > 4
                || origins.Select(o => o.Manager).Distinct().Count() != origins.Length
                || origins.Any(o => o.Cut < 1 || !routes.ContainsKey(o.Manager)
                    || o.Token == Guid.Empty || !seen.Add(o.Token)))
                throw new InvalidDataException("LOWER38_PANEL_ORIGINS");
            var random = new Xoshiro256StarStar(seeds[entry.Person.BasePersonId]);
            for (var i = 0; i < origins.Length; i++)
            {
                var origin = origins[i];
                var obs = SyntheticCorpusGenerator.Observe(entry.Person, random,
                    SyntheticCorpusV2Rules.Profiles["clean"], routes[origin.Manager].SyntheticGestor, i,
                    options.CpfObservationRetention, options.CnsObservationRetention);
                rows.Add(new(origin.Token, origin.Manager, origin.Cut, obs.Name,
                    obs.MotherName, obs.BirthDate, obs.Cpf is not null));
            }
        }
        return rows.OrderBy(row => row.Cut).ThenBy(row => row.Token).ToArray();
    }
}
