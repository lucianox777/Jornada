using Jornada.Contracts;

namespace Homonimos409;

internal sealed class Office
{
    internal static readonly string[] States = ["VALIDO", "NAO_INFORMADO_ORIGEM", "SEM_DOCUMENTACAO_BASE_DECLARADA",
        "COM_DOCUMENTACAO_SEM_CPF_CONHECIDO", "EM_REGULARIZACAO", "SEM_CPF", "DESCONHECIDO", "INVALIDO", "CONFLITO"];
    internal long Units => supports[0];
    internal long? Expected { get; set; }
    private readonly long[] counts = new long[6 + States.Length];
    private readonly long[] missingSupports = new long[6];
    private readonly long[] supports = new long[6 + States.Length];
    private long matched, matchedSupport;
    private bool? hasUniverse;

    internal static int State(Entry row)
    {
        if (!string.IsNullOrWhiteSpace(row.Cpf))
            return row.Reason != null ? 8 : CpfRules.NormalizeAndValidate(row.Cpf) == null ? 7 : 0;
        int state = Array.IndexOf(States, row.Reason);
        return state is >= 1 and <= 5 ? state : 6;
    }

    internal void Add(IEnumerable<Entry> rows)
    {
        var before = matched;
        var seen = new bool[counts.Length];
        var missing = new bool[6];
        foreach (var row in rows)
        {
            hasUniverse ??= row.Expected.HasValue;
            if (hasUniverse != row.Expected.HasValue)
                throw new InvalidDataException();
            if (row.Expected == true)
                matched++;
            int state = State(row);
            bool name = !string.IsNullOrWhiteSpace(row.Name);
            bool mother = !string.IsNullOrWhiteSpace(row.Mother);
            bool birth = row.Birth is { } date && date <= row.Day;
            missing[1] |= name;
            missing[2] |= mother;
            missing[3] |= birth;
            missing[4] |= !name || !mother || !birth;
            missing[5] |= !name || !mother || !birth || state > 4;
            Mark(0);
            if (!name) Mark(1);
            if (!mother) Mark(2);
            if (!birth) Mark(3);
            if (name && mother && birth) Mark(4);
            if (name && mother && birth && state is >= 0 and <= 4) Mark(5);
            Mark(6 + state);
        }
        for (int i = 1; i <= 5; i++)
            if (missing[i]) missingSupports[i]++;
        if (before != matched)
            matchedSupport++;

        void Mark(int index)
        {
            counts[index]++;
            if (!seen[index]) supports[index]++;
            seen[index] = true;
        }
    }

    internal void Export(Report result, int slot)
    {
        if (matched > Expected || (hasUniverse != null && hasUniverse != Expected.HasValue))
            throw new InvalidDataException();
        if (Units < Report.Minimum && Expected is null)
            return;
        string tag = FormattableString.Invariant($"S{slot:D2}");
        if (Expected is long n)
            result.Cells(tag + ".coverage", [n, matched], [n, matchedSupport], protectDifference: true);
        result.Cells(tag + ".units", [Units]);
        result.Cells(tag + ".sent", [counts[0]], [supports[0]]);
        result.Cells(tag + ".cpf", counts[6..], supports[6..]);
        for (int i = 1; i <= 5; i++)
            result.Cells(tag + ".quality" + i, [counts[0], counts[i]], [supports[0],
                missingSupports[i] is > 0 and < Report.Minimum ? 0 : supports[i]], protectDifference: true);
    }
}

internal sealed class FollowUp
{
    private readonly long[] outcomes = new long[5], delays = new long[4];
    internal void Add(Entry[] rows)
    {
        int i = Array.FindIndex(rows, x => x.Referral);
        if (i < 0) return;
        if (rows.Take(i).Any(x => Office.State(x) == 0))
            throw new InvalidDataException();
        var later = rows.Skip(i + 1).Where(x => x.Day > rows[i].Day).ToArray();
        if (later.Length == 0)
        {
            outcomes[rows[i].FollowUpDue ? 0 : 1]++;
            return;
        }
        var valid = later.Where(x => Office.State(x) == 0).ToArray();
        if (valid.Length == 0)
        {
            outcomes[later.Any(x => Office.State(x) is 2 or 3 or 4) ? 2 : 3]++;
            return;
        }
        if (rows.Where(x => Office.State(x) == 0).Select(x => CpfRules.NormalizeAndValidate(x.Cpf)).Distinct().Count() > 1)
        {
            outcomes[3]++;
            return;
        }
        outcomes[4]++;
        int days = valid[0].Day.DayNumber - rows[i].Day.DayNumber;
        delays[days switch { <= 30 => 0, <= 90 => 1, <= 365 => 2, _ => 3 }]++;
    }

    internal void Export(Report result)
    {
        result.Cells("referrals", [outcomes.Sum()]);
        result.Cells("outcomes", outcomes);
        result.Cells("days", delays);
    }
}
