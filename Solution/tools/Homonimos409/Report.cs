using System.Text.Json;

namespace Homonimos409;

internal sealed class Report
{
    // Municipal publication, PO 23/12. Every number is a lower endpoint, never an exact total.
    internal const int Minimum = 10;
    private readonly Dictionary<string, long?[]> cells = new(StringComparer.Ordinal);
    private readonly HashSet<string> hidden = new(StringComparer.Ordinal);
    private static bool Small(long value) => value is > 0 and < Minimum;

    internal void Cells(string label, long[] values, long[]? support = null, bool protectDifference = false)
    {
        support ??= values;
        if (values.Where((v, i) => Small(v) || (v > 0 && support[i] < Minimum)).Any()
            || (protectDifference && (values.Contains(0L) || Small(values[0] - values[1]))))
            hidden.Add(label);
        cells.Add(label, values.Select(v => (long?)v).ToArray());
    }

    private static readonly string[] Distributions = ["name", "nameBirth", "nameBirthMother",
        "P_FIRST_BIRTH_YEAR", "P_LAST_M_PHON", "P_PHON_M_LAST"];

    // A partial histogram can disclose its missing cell through the total or a sibling view.
    // Withhold entire partitions and coarsen every remaining count, including denominators.
    private void Protect()
    {
        long units = cells["units"][0]!.Value;
        foreach (string name in Distributions)
        {
            string[] detail = [name + ".keys", name + ".members"];
            if (detail.Any(hidden.Contains))
                hidden.UnionWith(detail);
        }
        foreach (var (key, vector) in cells)
        {
            if (key.EndsWith(".eligible", StringComparison.Ordinal) && Small(units - vector[0]!.Value))
            {
                string prefix = key[..key.IndexOf('.', StringComparison.Ordinal)] + ".";
                hidden.UnionWith(cells.Keys.Where(k => k.StartsWith(prefix, StringComparison.Ordinal)));
            }
            if (key.EndsWith(".units", StringComparison.Ordinal))
            {
                string slot = key[..3];
                long size = vector[0]!.Value;
                if (Small(units - size) || Small(cells[slot + ".sent"][0]!.Value - size) ||
                    hidden.Contains(slot + ".cpf") || hidden.Contains(slot + ".coverage"))
                    hidden.UnionWith(cells.Keys.Where(k => k.StartsWith(slot + ".", StringComparison.Ordinal)
                        || k.EndsWith("." + slot, StringComparison.Ordinal)));
            }
        }
        // No exact hierarchy may survive through a sibling partition.
        if (new[] { "cpfLast", "versions", "offices" }.Any(hidden.Contains))
            hidden.Add("units");
        foreach (string nominal in new[] { "first", "last" })
            if (hidden.Contains(nominal + ".local") || hidden.Contains(nominal + ".ibge"))
                hidden.UnionWith([nominal + ".local", nominal + ".ibge", nominal + ".eligible"]);
        if (cells.TryGetValue("referrals", out var total) && Small(units - total[0]!.Value))
            hidden.Add("referrals");
        foreach (string key in new[] { "referrals", "outcomes", "days" })
            if (hidden.Contains(key))
                hidden.UnionWith(["referrals", "outcomes", "days"]);
        foreach (var (key, vector) in cells)
            for (int i = 0; i < vector.Length; i++)
                vector[i] = hidden.Contains(key) || vector[i] < Minimum
                    ? null : vector[i] / Minimum * Minimum;
    }

    // Closed wire format. No labels from the input, free text, IDs, rows or arbitrary metrics.
    private static readonly Dictionary<string, int> Required = Schema();
    private static readonly Dictionary<string, int> Optional = new(StringComparer.Ordinal)
    {
        ["versions"] = 5, ["offices"] = 5, ["referrals"] = 1, ["days"] = 4, ["outcomes"] = 5
    };
    // Historical reports predate CPF pair measurement and remain verifiable.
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
            sizes.Add(name + ".coarse", 2);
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
        if (data.Values.Any(x => x is null)) throw new InvalidDataException();
        // Check totals against the lower and upper ends of every visible partition.
        void Partition(string total, string detail, int index = 0)
        {
            if (data[total][index] is not long n) return;
            var parts = data[detail];
            if (parts.All(x => x == null)) return;
            long lower = parts.Sum(x => x ?? 0);
            long upper = checked(lower + parts.Count(x => x != null) * (Minimum - 1L));
            if (lower > n || upper < n)
                throw new InvalidDataException();
        }
        foreach (var key in new[] { "cpfLast", "offices", "versions" })
            if (data.ContainsKey(key)) Partition("units", key);
        if (data.ContainsKey("outcomes"))
        {
            Partition("referrals", "outcomes");
            Partition("outcomes", "days", 4);
        }
        foreach (var name in new[] { "first", "last" })
        {
            Partition(name + ".eligible", name + ".local");
            Partition(name + ".eligible", name + ".ibge");
        }
        foreach (var name in Distributions)
        {
            Partition(name + ".eligible", name + ".members");
            Partition(name + ".eligible", name + ".coarse");
            if (data[name + ".coarse"] is [long single, long repeated] &&
                data[name + ".eligible"][0] is long eligible &&
                (decimal)single + repeated > eligible)
                throw new InvalidDataException();
            if (data[name + ".coarse"][1] != data[name + ".repeated"][0])
                throw new InvalidDataException();
            if (data[name + ".members"].All(x => x == null) &&
                data[name + ".keys"].Any(x => x != null)) throw new InvalidDataException();
        }
        foreach (var (key, counts) in data)
        {
            if (key is "cpfBirthPairs" or "cpfTwinPairs" or "cpfG4Pairs")
            {
                if (counts.Length != (key switch { "cpfBirthPairs" => 5, "cpfG4Pairs" => 4, _ => 3 }) || counts.Any(n => n.HasValue && (n < Minimum || n % Minimum != 0)))
                    throw new InvalidDataException();
                continue;
            }
            if (key == "twinDeliveries")
            {
                if (counts.Length != 1 || counts[0] is not long pairs || pairs < Minimum || pairs % Minimum != 0 ||
                    data["units"][0] is not long size || 2*pairs > size) throw new InvalidDataException();
                continue;
            }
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
                if (width == 1 && key[4] == 'S' && counts is [long shared] &&
                    (data[key[..3] + ".units"][0] is not long left || data[key[4..] + ".units"][0] is not long right
                     || shared > Math.Min(left, right)))
                    throw new InvalidDataException();
                if (key[4..] == "cpf") Partition(key[..3] + ".sent", key);
                if (width == 2 && counts.Any(n => n != null) && counts.Any(n => n == null))
                    throw new InvalidDataException();
                if (key[4..] != "cpf" && key[4..] != "sent" && counts is [long total, long hit]
                    && (hit > total || total - hit is > 0 and < Minimum))
                    throw new InvalidDataException();
            }
            if (counts.Length != width || counts.Any(n => n.HasValue && (n < Minimum || n % Minimum != 0)))
                throw new InvalidDataException();
        }
    }

    internal string Serialize()
    {
        Protect();
        var json = JsonSerializer.Serialize(cells);
        Verify(json);
        return json;
    }
}
