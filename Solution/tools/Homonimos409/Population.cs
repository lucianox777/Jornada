using Jornada.Contracts;
using Jornada.Linkage.Runner;
using Jornada.Linkage.SyntheticCorpus;
using static Jornada.Contracts.BlockingFeatureNames;

namespace Homonimos409;

internal sealed record Entry(int Office, DateOnly Day, string? Name, string? Mother, DateOnly? Birth,
    string? Cpf, string? Reason, bool Referral = false, bool FollowUpDue = false, bool? Expected = null,
    bool InvalidBirthYear = false);

internal sealed class Population(bool linked)
{
    internal long Units { get; private set; }
    private readonly Dictionary<string, int> first = new(StringComparer.Ordinal);
    private readonly Dictionary<string, int> last = new(StringComparer.Ordinal);
    private readonly Dictionary<string, int> names = new(StringComparer.Ordinal);
    private readonly Dictionary<(string, DateOnly), int> births = [];
    private readonly Dictionary<(string, DateOnly, string), int> mothers = [];
    private readonly Dictionary<(string, string), int> firstYear = [], lastPhon = [], phonLast = [];
    private readonly long[] versions = new long[5], offices = new long[5];
    private readonly Dictionary<int, Office> departments = [];
    private readonly Dictionary<(int, int), long> overlap = [];
    private readonly long[] latestCpf = new long[Office.States.Length];
    private readonly BirthPairs birthPairs = new();
    private readonly TwinPairs twinPairs = new();
    private readonly SameCpfNames sameCpfNames = new();
    private readonly FollowUp trajectories = new();

    internal void Expect(int slot, long total) => Department(slot).Expected = total;

    private Office Department(int slot)
    {
        if (!departments.TryGetValue(slot, out var result))
            departments.Add(slot, result = new Office());
        return result;
    }

    internal void Add(Entry[] rows)
    {
        if (rows.Length == 0 || (!linked && rows.Length != 1))
            throw new InvalidDataException();
        Units++;
        foreach (var version in rows) birthPairs.Add(version);
        foreach (var version in rows) sameCpfNames.Add(version);
        twinPairs.Add(rows);
        if (linked)
        {
            versions[Math.Min(rows.Length, 5) - 1]++;
            var slots = rows.Select(x => x.Office).Distinct().Order().ToArray();
            offices[Math.Min(slots.Length, 5) - 1]++;
            for (int i = 0; i < slots.Length; i++)
                for (int j = i + 1; j < slots.Length; j++)
                {
                    var pair = (slots[i], slots[j]);
                    overlap[pair] = overlap.GetValueOrDefault(pair) + 1;
                }
            trajectories.Add(rows);
        }
        foreach (var group in rows.GroupBy(x => x.Office))
            Department(group.Key).Add(group);
        latestCpf[Office.State(rows[^1])]++;
        var row = rows[0];
        var name = IdentityComparison.NormalizeText(row.Name);
        var mother = IdentityComparison.NormalizeText(row.Mother);
        if (name is not null)
        {
            Count(names, name);
            if (row.Birth is { } date)
            {
                Count(births, (name, date));
                if (mother is not null)
                    Count(mothers, (name, date, mother));
            }
        }
        if (V9NominalTfTermCoverage.UnitToken(row.Name, NominalFrequencyUnitV9.FirstName) is { } f)
            Count(first, f);
        if (V9NominalTfTermCoverage.UnitToken(row.Name, NominalFrequencyUnitV9.LastContentSurname) is { } s)
            Count(last, s);

        var projection = BlockingProjectionKeyProjector.Project(row.Name, row.Mother, row.Birth);
        Project(FirstName, BirthYear, firstYear);
        Project(LastName, MotherFullNamePhoneticPtBr, lastPhon);
        Project(FullNamePhoneticPtBr, MotherLastName, phonLast);

        void Project(string left, string right, Dictionary<(string, string), int> counts)
        {
            var a = projection.SingleOrDefault(x => x.Feature == left);
            var b = projection.SingleOrDefault(x => x.Feature == right);
            if (a != null && b != null)
                Count(counts, (a.Value, b.Value));
        }
    }

    private static void Count<T>(Dictionary<T, int> d, T key) where T : notnull =>
        d[key] = checked(d.GetValueOrDefault(key) + 1);

    private static void Distribution(Report output, string label, IEnumerable<int> counts)
    {
        long[] buckets = new long[7], members = new long[7];
        long pairs = 0;
        foreach (long n in counts)
        {
            int band = n switch { 1 => 0, < 5 => 1, < 10 => 2, < 20 => 3, < 50 => 4, < 100 => 5, _ => 6 };
            buckets[band]++;
            members[band] += n;
            pairs = checked(pairs + n * (n - 1) / 2);
        }
        long repeated = members.Sum() - members[0];
        output.Cells(label + ".eligible", [members.Sum()]);
        if (buckets.Skip(1).Sum() < Report.Minimum || members[0] is > 0 and < Report.Minimum)
        {
            // Withhold the entire breakdown when its complement identifies a small group.
            output.Cells(label + ".coarse", [0, 0]);
            output.Cells(label + ".pairs", [0]);
            output.Cells(label + ".repeated", [0]);
            output.Cells(label + ".keys", new long[7]);
            output.Cells(label + ".members", new long[7]);
            return;
        }
        output.Cells(label + ".coarse", [members[0], repeated]);
        output.Cells(label + ".pairs", [pairs], [repeated]);
        output.Cells(label + ".repeated", [repeated]);
        output.Cells(label + ".keys", buckets);
        output.Cells(label + ".members", members, buckets);
    }

    private static int Band(long n, long total) => n * 10000 < total ? 0 :
        n * 1000 < total ? 1 : n * 100 < total ? 2 : 3;

    private static void Frequency(Report output, string label, Dictionary<string, int> counts,
        Dictionary<string, long> reference)
    {
        long[] local = new long[4], published = new long[5];
        long size = counts.Values.Sum(x => (long)x);
        long total = reference.Values.Sum();
        foreach (var (term, n) in counts)
        {
            local[Band(n, size)] += n;
            published[reference.TryGetValue(term, out long v) ? Band(v, total) : 4] += n;
        }
        output.Cells(label + ".eligible", [size]);
        output.Cells(label + ".local", local);
        output.Cells(label + ".ibge", published);
    }

    internal Report Snapshot(References reference)
    {
        var result = new Report();
        birthPairs.Publish(result);
        twinPairs.Publish(result);
        sameCpfNames.Publish(result);
        result.Cells("units", [Units]);
        Frequency(result, "first", first, reference.First);
        Frequency(result, "last", last, reference.Last);
        Distribution(result, "name", names.Values);
        Distribution(result, "nameBirth", births.Values);
        Distribution(result, "nameBirthMother", mothers.Values);
        Distribution(result, "P_FIRST_BIRTH_YEAR", firstYear.Values);
        Distribution(result, "P_LAST_M_PHON", lastPhon.Values);
        Distribution(result, "P_PHON_M_LAST", phonLast.Values);
        result.Cells("cpfLast", latestCpf);
        if (linked)
        {
            result.Cells("versions", versions);
            result.Cells("offices", offices);
            trajectories.Export(result);
            foreach (var ((left, right), shared) in overlap.OrderBy(x => x.Key))
            {
                var smaller = Math.Min(departments[left].Units, departments[right].Units);
                var larger = Math.Max(departments[left].Units, departments[right].Units);
                if (shared >= Report.Minimum && smaller - shared is not (> 0 and < Report.Minimum)
                    && larger - shared is not (> 0 and < Report.Minimum))
                    result.Cells(FormattableString.Invariant($"S{left:D2}.S{right:D2}"), [shared]);
            }
        }
        foreach (var (slot, department) in departments.OrderBy(x => x.Key))
            department.Export(result, slot);
        return result;
    }
}

internal sealed record References(Dictionary<string, long> First, Dictionary<string, long> Last)
{
    internal const string Root = "data/reference/ibge-nomes-2022";
    internal static async Task<References> LoadAsync()
    {
        Check(Path.Combine(Root, "projection-manifest.json"),
            "937d320a7e997c7166783ab6621609083f2f60c0994dc1dba3ac4b4011db8af0");
        var manifest = await IbgeProjectionReader.ReadManifestAsync(Root);
        var data = await IbgeProjectionReader.ReadFilteredAsync(Root, manifest.Files.Single(x => x.Kind == "MUNICIPIO"),
            row => row.EscopoGeografico == "MUNICIPIO" && row.UfCodigo == "35" &&
                   row.MunicipioCodigo == "3550308" && row.Sexo == "TODOS" && row.PeriodoNascimento == "TODOS");
        return new(Terms("NOME"), Terms("SOBRENOME"));

        Dictionary<string, long> Terms(string kind)
        {
            var rows = data.Rows.Where(x => x.Tipo == kind).GroupBy(x => IdentityComparison.NormalizeText(x.Valor)
                ?? throw new InvalidDataException(), StringComparer.Ordinal);
            var terms = rows.ToDictionary(x => x.Key, x => x.Sum(y => y.Frequencia), StringComparer.Ordinal);
            return terms.Count > 0 ? terms : throw new InvalidDataException();
        }
    }

    internal static void Check(string file, string digest)
    {
        using var stream = File.OpenRead(file);
        if (Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(stream)) != digest)
            throw new InvalidDataException();
    }
}
