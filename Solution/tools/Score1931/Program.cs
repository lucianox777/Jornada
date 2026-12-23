using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Runner;
using static Jornada.Contracts.CompositeNominalLevelV9;
using static Jornada.Contracts.NominalFrequencyUnitV9;
using static Jornada.Linkage.Runner.CompositeNominalTfSideV9;

namespace Score1931;

// Standalone diagnostic of the frozen FS kernel. No ranking, linkage, fitting or model export.
internal static class Program
{
    private const string Winner = "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee";
    private const string Control = "eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09";
    private static readonly DateOnly Birth = new(1984, 7, 23);
    private static readonly DateOnly?[] Dates = [Birth, new(1984, 7, 14), new(1997, 11, 3), null];
    private static readonly CompositeNominalLevelV9[] PersonLevels = [ExactFull, ExactFirstLast, ExactFirst, ExactLast];
    private static readonly CompositeNominalLevelV9[] MotherLevels = [ExactFull, HighFull, Other, Missing];
    private static readonly int[] Sizes = [5, 10, 20, 38];

    private static async Task<int> Main(string[] args)
    {
        try
        {
            bool control = args is ["control"];
            if (!control && (args is not ["diagnostic"] || Environment.GetEnvironmentVariable("GITHUB_ACTIONS") != "true"
                || Environment.GetEnvironmentVariable("GITHUB_REF") != "refs/heads/master"
                || Environment.GetEnvironmentVariable("GITHUB_RUN_ATTEMPT") != "1"
                || Environment.GetEnvironmentVariable("SCORE1931_HOST") != "github-hosted"))
                return 2;
            string root = control ? ".local/threshold-control-b/abstain-control"
                : Path.Combine(Environment.GetEnvironmentVariable("RUNNER_TEMP")!, "score1931-private", "selection");
            string pin = control ? Control : Winner;
            var snapshot = await V9ValidatedOperationalModelFile.ReadPinnedAsync(
                Path.Combine(root, V9ValidatedOperationalModelFile.FileName(pin)));
            if (snapshot.ContentSha256 != pin || snapshot.Payload.Threshold != .95m ||
                snapshot.Payload.ConflictMargin != .5m || snapshot.Payload.UnitTfCalibrations?.Count != 4)
                throw new InvalidDataException();
            var result = Evaluate(snapshot.Payload);
            if (snapshot.ContentSha256 != Convert.ToHexStringLower(
                System.Security.Cryptography.SHA256.HashData(snapshot.SerializeUtf8())))
                throw new InvalidDataException();
            Console.WriteLine(JsonSerializer.Serialize(new { control, result }));
            return 0;
        }
        catch (Exception)
        {
            Console.Error.WriteLine("SCORE1931_REJECTED");
            return 1;
        }
    }

    // Signed half-log-odds intervals. 0 denotes exactly neutral; no raw fits, terms or individual scores.
    private static int Interval(double x)
    {
        if (!double.IsFinite(x)) throw new InvalidDataException();
        return x == 0 ? 0 : Math.Sign(x) * Math.Min(128, 1 + (int)Math.Floor(Math.Abs(x) * 2));
    }

    private static int Region(double score) => score < Math.Log(19) ? 0 : score < Math.Log(99) ? 1 : 2;
    private static int Band(decimal f) => f switch { < .0001m => 0, < .001m => 1, < .01m => 2, _ => 3 };

    private static V9SnapshotUnitTf Slot(V9FittedSnapshotPayload p, CompositeNominalTfSideV9 side,
        NominalFrequencyUnitV9 unit) => p.UnitTfCalibrations!.Single(x => x.Side == side && x.Unit == unit);

    // Select the median published single token by frequency, before any score is observed.
    private static string Token(V9FittedSnapshotPayload p, CompositeNominalTfSideV9 side,
        NominalFrequencyUnitV9 unit, int band)
    {
        var terms = Slot(p, side, unit).Calibration!.Frequencies
            .Where(x => Band(x.Value) == band && x.Key.Length >= 3 && x.Key.All(char.IsLetter)
                && V9NominalTfTermCoverage.UnitToken(unit == FirstName ? x.Key + " ZETA" : "ZETA " + x.Key, unit) == x.Key)
            .Where(x => side != Person || (unit == FirstName
                ? CompositeNominalComparisonV9.Classify(x.Key + " ALVORADA", x.Key + " ZEFIRO") == ExactFirst
                : CompositeNominalComparisonV9.Classify("ALVORADA " + x.Key, "ZEFIRO " + x.Key) == ExactLast))
            .OrderBy(x => x.Value).ThenBy(x => x.Key, StringComparer.Ordinal).ToArray();
        return terms[terms.Length / 2].Key;
    }

    private static CompositeNominalTfPreviewV9? Term(V9FittedSnapshotPayload p, CompositeNominalTfSideV9 side,
        string? left, string? right)
    {
        var level = CompositeNominalComparisonV9.Classify(left, right);
        if (V9NominalTfUnitSelection.ForLevel(level) is not { } unit) return null;
        var slot = Slot(p, side, unit);
        if (slot.State != V9SnapshotTfFitState.Active) return null;
        var fit = slot.Calibration!;
        string value = V9NominalTfTermCoverage.UnitToken(left, unit)!;
        if (V9NominalTfTermCoverage.MissingPublishedFrequency(unit, left, right, fit.Frequencies))
            throw new InvalidDataException();
        return new(side, fit.Reference, value, fit.Frequencies[value],
            fit.NominalUReference!.ResolveTerm(fit.Frequencies, value), fit.Weight ?? p.TfWeight,
            fit.MinimumFrequency, fit.MinimumIndependentSupport, fit.Mode);
    }

    private static object Evaluate(V9FittedSnapshotPayload p)
    {
        var results = new List<int[]>();
        string maternal = Token(p, Mother, FirstName, 2) + " ALVORADA";
        (string?, string?)[] mothers = [(maternal, maternal), ("ALVORADA CELESTE", "ALVORADA CELESTA"),
            ("ALVORADA SOLAR", "ZEFIRO LUNARIS"), (null, null)];
        double? prior = null;
        for (int band = 0; band < 4; band++)
        {
            string first = Token(p, Person, FirstName, band);
            string last = Token(p, Person, LastContentSurname, band);
            string full = first + " " + last;
            (string, string)[] names = [(full, full), (first + " SOLAR " + last, first + " LUNAR " + last),
                (first + " ALVORADA", first + " ZEFIRO"), ("ALVORADA " + last, "ZEFIRO " + last)];
            for (int person = 0; person < names.Length; person++)
            for (int mother = 0; mother < mothers.Length; mother++)
            for (int birth = 0; birth < Dates.Length; birth++)
            {
                var (a, b) = names[person];
                var (c, d) = mothers[mother];
                if (CompositeNominalComparisonV9.Classify(a, b) != PersonLevels[person] ||
                    CompositeNominalComparisonV9.Classify(c, d) != MotherLevels[mother])
                    throw new InvalidDataException();
                FellegiSunterScoreBreakdown Score(CompositeNominalTfPreviewV9? tf) =>
                    FellegiSunterScoring.CalculateCompositeNominalV9PreviewWithBreakdown(p.Parameters,
                        a, b, c, d, p.JointCells, p.NominalContractVersion, leftBirthDate: Birth,
                        rightBirthDate: Dates[birth], nominalTf: tf);
                var plain = Score(null);
                prior ??= (double)plain.PriorLogOdds;
                if (plain.PriorKind != "MODEL_PRIOR" || prior != (double)plain.PriorLogOdds)
                    throw new InvalidDataException();
                var nominal = (double)plain.Contributions.Single(x => x.Evidence == "NOMINAL_CONJUNTO_V9").LogLikelihoodRatio;
                var date = (double)plain.Contributions.Where(x => x.Evidence != "NOMINAL_CONJUNTO_V9")
                    .Sum(x => x.LogLikelihoodRatio);
                double baseline = prior.Value + nominal + date;
                if (Math.Abs((double)plain.Score.LogOdds - baseline) > 5.001e-9)
                    throw new InvalidDataException();
                // Neither maternal ExactLast nor a shared surname occurs in this grid.
                // Bilateral adjustment is additive, one calibrated unit on each side.
                double Delta(CompositeNominalTfPreviewV9? tf) => tf == null ? 0 :
                    (double)Score(tf).Contributions.Single(x => x.Evidence == "NOMINAL_CONJUNTO_V9").LogLikelihoodRatio - nominal;
                var tfPerson = Delta(Term(p, Person, a, b));
                var tfMother = Delta(Term(p, Mother, c, d));
                double total = baseline + tfPerson + tfMother;
                results.Add([Interval(nominal), Interval(date), Interval(tfPerson), Interval(tfMother),
                    Interval(baseline), Interval(total), Region(baseline), Region(total),
                    Region(total - date), Region(total - nominal), Region(total - prior.Value)]);
            }
        }
        return new
        {
            prior = Interval(prior!.Value),
            // n=1 has no finite logit and is never clamped.
            shifts = Sizes.Select(n => Interval(-Math.Log(n - 1) - prior.Value)).ToArray(),
            rows = results
        };
    }
}
