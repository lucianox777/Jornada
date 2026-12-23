using System.Text.Json;
using Jornada.Linkage.Parameters.Worker;

namespace Homonimos409;

internal sealed class Report
{
    internal const int Minimum = V9SourceGapAttributionAccumulator.CellDisclosureMinimum;
    private readonly Dictionary<string, long?[]> cells = new(StringComparer.Ordinal);

    internal void Cells(string label, long[] values, long[]? support = null, bool protectDifference = false)
    {
        support ??= values;
        long?[] visible = new long?[values.Length];
        for (int i = 0; i < values.Length; i++)
            if (values[i] >= Minimum && support[i] >= Minimum)
                visible[i] = values[i];
        if (protectDifference)
        {
            if (visible.Contains(null) || values[0] - values[1] is > 0 and < Minimum)
                Array.Clear(visible);
        }
        else if (values.Length > 1 && visible.Where((v, i) => v is null && values[i] > 0).Any())
        {
            int other = Array.FindIndex(visible, v => v != null);
            if (other >= 0)
                visible[other] = null;
        }
        cells.Add(label, visible);
    }

    // Closed wire format. No labels from the input, free text, IDs, rows or arbitrary metrics.
    private static readonly Dictionary<string, int> Required = Schema();
    private static readonly Dictionary<string, int> Optional = new(StringComparer.Ordinal)
    {
        ["versions"] = 5, ["offices"] = 5, ["referrals"] = 1, ["days"] = 4, ["outcomes"] = 5
    };
    private static readonly Dictionary<string, int> Department = new(StringComparer.Ordinal)
    {
        ["units"] = 1, ["sent"] = 1, ["cpf"] = 9, ["coverage"] = 2,
        ["quality1"] = 2, ["quality2"] = 2, ["quality3"] = 2, ["quality4"] = 2, ["quality5"] = 2
    };

    private static Dictionary<string, int> Schema()
    {
        Dictionary<string, int> sizes = new(StringComparer.Ordinal) { ["units"] = 1, ["cpfLast"] = 9 };
        foreach (var name in new[] { "first", "last" })
        {
            sizes.Add(name + ".eligible", 1);
            sizes.Add(name + ".local", 4);
            sizes.Add(name + ".ibge", 5);
        }
        foreach (var name in new[] { "name", "nameBirth", "nameBirthMother",
                     "P_FIRST_BIRTH_YEAR", "P_LAST_M_PHON", "P_PHON_M_LAST" })
        {
            sizes.Add(name + ".eligible", 1);
            sizes.Add(name + ".pairs", 1);
            sizes.Add(name + ".repeated", 1);
            sizes.Add(name + ".keys", 7);
            sizes.Add(name + ".members", 7);
        }
        return sizes;
    }

    internal static void Verify(string json)
    {
        var data = JsonSerializer.Deserialize<Dictionary<string, long?[]>>(json) ?? throw new InvalidDataException();
        if (json != JsonSerializer.Serialize(data) || !Required.Keys.All(data.ContainsKey) ||
            (Optional.Keys.Any(data.ContainsKey) && !Optional.Keys.All(data.ContainsKey)))
            throw new InvalidDataException();
        foreach (var (key, counts) in data)
        {
            if (!Required.TryGetValue(key, out int width) && !Optional.TryGetValue(key, out width))
            {
                if (key.Length < 5 || key[0] != 'S' || !char.IsAsciiDigit(key[1]) || !char.IsAsciiDigit(key[2])
                    || key[3] != '.')
                    throw new InvalidDataException();
                if (key.Length == 7 && key[4] == 'S' && char.IsAsciiDigit(key[5]) && char.IsAsciiDigit(key[6])
                    && string.CompareOrdinal(key[..3], key[4..]) < 0 && data.ContainsKey("offices")
                    && data.ContainsKey(key[..3] + ".units") && data.ContainsKey(key[4..] + ".units"))
                    width = 1;
                else if (!Department.TryGetValue(key[4..], out width))
                    throw new InvalidDataException();
                if (key[4..] != "cpf" && key[4..] != "sent" && counts is [long total, long hit]
                    && (hit > total || total - hit is > 0 and < Minimum))
                    throw new InvalidDataException();
            }
            if (counts.Length != width || counts.Any(n => n is < Minimum))
                throw new InvalidDataException();
        }
    }

    internal string Serialize()
    {
        var json = JsonSerializer.Serialize(cells);
        Verify(json);
        return json;
    }
}
