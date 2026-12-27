using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.VisualBasic.FileIO;

namespace Scale1931;

internal static class Population
{
    internal static string Digest(string path)
    {
        using var stream = File.OpenRead(path);
        return Convert.ToHexStringLower(SHA256.HashData(stream));
    }

    internal static IEnumerable<string[]> Csv(string path, string firstColumns)
    {
        using var csv = new TextFieldParser(path);
        csv.SetDelimiters(",");
        var header = csv.ReadFields()!;
        if (!string.Join(',', header).StartsWith(firstColumns, StringComparison.Ordinal))
            throw new InvalidDataException("CSV header");
        while (!csv.EndOfData)
        {
            var values = csv.ReadFields()!;
            if (values.Length != header.Length) throw new InvalidDataException("CSV width");
            yield return values;
        }
    }

    internal static Row[] Read(string observations, int population, bool validation = false)
    {
        var rows = new List<Row>();
        var people = new Dictionary<string, int>(StringComparer.Ordinal);
        foreach (var f in Csv(observations, "observacao_id,base_person_id,particao,gestor,nome,nome_mae,data_nascimento,sexo,cpf,"))
        {
            if (string.IsNullOrEmpty(f[1]) || string.IsNullOrEmpty(f[3]) || f[2] != "VALIDATION" && !validation)
                throw new InvalidDataException("Expected single fresh DEV cohort");
            if ((people[f[1]] = people.GetValueOrDefault(f[1]) + 1) > 4)
                throw new InvalidDataException("Multiplicity");
            if (f[2] != "VALIDATION" || !string.IsNullOrWhiteSpace(f[8])) continue;
            rows.Add(new(rows.Count + 1, f[1], "DEV", f[3], f[4], f[5],
                string.IsNullOrWhiteSpace(f[6]) ? null : DateOnly.ParseExact(f[6], "yyyy-MM-dd", CultureInfo.InvariantCulture)));
        }
        if (people.Count != population || rows.Count == 0) throw new InvalidDataException("Population");
        Console.WriteLine($"people={population} versions={people.Values.Sum()} noCpf={rows.Count}");
        return rows.ToArray();
    }

    internal static Dictionary<string, string> Twins(string root, int expected)
    {
        var pairs = new Dictionary<string, string>(StringComparer.Ordinal);
        using var truth = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(root, "gabarito.json")));
        if (truth.RootElement.TryGetProperty("twin_second_ids", out var seconds))
            foreach (var item in seconds.EnumerateArray())
            {
                string second = item.GetString()!;
                string first = FormattableString.Invariant($"P{int.Parse(second.AsSpan(1), CultureInfo.InvariantCulture) - 1:D7}");
                pairs.Add(first, second);
                pairs.Add(second, first);
            }
        if (pairs.Count != 2 * expected) throw new InvalidDataException("Twin census");
        return pairs;
    }

    internal static object Density(string root, int size)
    {
        var names = new Dictionary<string, int>(StringComparer.Ordinal);
        var dated = new Dictionary<(string, string), int>();
        foreach (var f in Csv(Path.Combine(root, "pessoas_verdade.csv"), "base_person_id,particao,nome,nome_mae,data_nascimento,"))
        {
            var name = IdentityComparison.NormalizeText(f[2]) ?? throw new InvalidDataException();
            names[name] = names.GetValueOrDefault(name) + 1;
            dated[(name, f[4])] = dated.GetValueOrDefault((name, f[4])) + 1;
        }
        if (names.Values.Sum() != size) throw new InvalidDataException("Truth population");
        static object Count(IEnumerable<int> values) => new
        {
            repeatedPeople = values.Where(v => v > 1).Sum(),
            pairs = values.Sum(v => (long)v * (v - 1) / 2)
        };
        return new { name = Count(names.Values), nameBirth = Count(dated.Values) };
    }
}
