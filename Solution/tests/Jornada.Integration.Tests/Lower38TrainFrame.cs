using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Serialization;
using Jornada.Contracts;
using Jornada.Linkage.Parameters.Worker;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Integration;

internal static class Lower38TrainFrame
{
    internal sealed record Row(string Origin, string Base, bool RepresentedBefore, string Status,
        string? Reason, Guid? Best, decimal Score, Guid? Second, decimal? SecondScore,
        decimal? Margin, Guid? Resolved, string FrameSha256, int Count, bool PassAvailable);
    internal sealed record Census(int NewOrigins, int WithDecision, int RepresentedBefore);
    internal sealed record Frame(Row[] Rows, Lower38TrainSelection.Admission[] Admissions,
        Census[] Census, string[] Bases);

    private static readonly JsonSerializerOptions Options = new(JsonSerializerDefaults.Web)
    {
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        RespectRequiredConstructorParameters = true
    };

    private const string Winner = V9DevRunnerSetup.Campaign38Winner;

    private static Frame Read(byte[] evidence)
    {
        var frame = JsonSerializer.Deserialize<Frame>(evidence, Options)
            ?? throw new InvalidDataException("LOWER38_TRAIN_FRAME");
        if (frame.Census.Length == 0 || frame.Census.Any(c => c.WithDecision < 0 ||
                c.WithDecision > c.NewOrigins || c.RepresentedBefore < 0 || c.RepresentedBefore > c.NewOrigins) ||
            frame.Census.Sum(c => c.NewOrigins) != frame.Admissions.Length ||
            frame.Census.Sum(c => c.WithDecision) != frame.Rows.Length ||
            frame.Census.Sum(c => c.RepresentedBefore) != frame.Admissions.Count(a => a.RepresentedBefore))
            throw new InvalidDataException("LOWER38_TRAIN_CENSUS");
        if (frame.Rows.Select(row => row.Origin).Distinct().Count() != frame.Rows.Length)
            throw new InvalidDataException("LOWER38_TRAIN_DUPLICATE_DECISION");
        var admissions = frame.Admissions.ToDictionary(a => a.Origin, StringComparer.Ordinal);
        foreach (var row in frame.Rows)
        {
            if (!admissions.TryGetValue(row.Origin, out var a) || a.Base != row.Base ||
                a.RepresentedBefore != row.RepresentedBefore || row.FrameSha256.Length != 64 ||
                !row.FrameSha256.All(Uri.IsHexDigit) || row.Count < 0)
                throw new InvalidDataException("LOWER38_TRAIN_DECISION_BINDING");
        }
        var bases = frame.Bases.ToHashSet(StringComparer.Ordinal);
        if (bases.Count < 2 || bases.Count != frame.Bases.Length || admissions.Values.Any(a => !bases.Contains(a.Base)))
            throw new InvalidDataException("LOWER38_PANEL_BASES");
        return frame;
    }

    private static (ProbabilisticLinkageDecision Decision, V9LowerNonMatchPreview.VerifiedRetrieval Retrieval) Inputs(Row row)
    {
        if (!Enum.TryParse<ResolutionStatus>(row.Status, out var status) || status.ToString() != row.Status ||
            !Enum.IsDefined(status) || (status == ResolutionStatus.RESOLVIDO) != row.Resolved.HasValue)
            throw new InvalidDataException("LOWER38_TRAIN_STATUS");
        var model = V9OperationalSqlModelConverter.ModelIdFromWinnerSha(Winner);
        return (new(status, row.Resolved, row.Best, row.Score, row.Second, row.SecondScore, row.Margin, model, row.Reason),
            new(Winner, row.FrameSha256, row.Count, true, true, row.PassAvailable));
    }

    internal static bool HasTrainingSupport(byte[] evidence)
    {
        var frame = Read(evidence);
        var supported = frame.Rows.Where(row => !AlwaysPending(row)).Select(row =>
        {
            _ = Inputs(row);
            return row;
        }).ToArray();
        return frame.Admissions.Any(a => !a.RepresentedBefore)
            && supported.Any(row => row.RepresentedBefore)
            && supported.Select(row => row.Base).Distinct().Take(2).Count() == 2;
    }

    internal static Lower38TrainSelection.Curve Evaluate(byte[] evidence, int cap, bool independent)
    {
        var frame = Read(evidence);
        // These verified abstentions have zero proposals at every floor. Their
        // constant pending count cancels from Pareto comparisons and the knee.
        // Retain their admissions and bases in every denominator.
        var sources = frame.Rows.Where(row => !AlwaysPending(row)).Select(row =>
        {
            var input = Inputs(row);
            return new V9LowerNonMatchTrainCalibrator.TrainingSource(row.Origin, row.Base, "TRAIN_SELECTION",
                row.RepresentedBefore, true, input.Decision, input.Retrieval);
        }).ToArray();
        var grid = Enumerable.Range(1, 94).Select(i => i / 100m).ToArray();
        var digest = Convert.ToHexStringLower(SHA256.HashData(evidence));
        var policy = new V9LowerNonMatchTrainCalibrator.Policy(Winner, digest, .95m, grid, 2, 1, true, false);
        return Lower38TrainSelection.Evaluate(policy, sources, frame.Bases, frame.Admissions, independent, cap);
    }

    // Independent evaluation accepts only one floor, already frozen on TRAIN.
    // Keep the approved 94-way uncertainty correction in this contrast too.
    internal static Lower38TrainSelection.Point ValidateFrozen(byte[] evidence, decimal floor, int cap)
    {
        if (floor is < .01m or > .94m || floor * 100 != decimal.Truncate(floor * 100))
            throw new InvalidDataException("LOWER38_VALIDATION_FLOOR");
        var frame = Read(evidence);
        if (cap < 1 || frame.Admissions.GroupBy(a => a.Base).Any(g => g.Count() > cap))
            throw new InvalidDataException("LOWER38_PANEL_ADMISSION_CAP");
        var groups = frame.Bases.ToDictionary(b => b, b => new V9IdentityClusterFdr.IdentityGroup(b, 0, 0));
        foreach (var row in frame.Rows)
        {
            if (AlwaysPending(row)) continue;
            var input = Inputs(row);
            var proposal = V9LowerNonMatchPreview.Evaluate(input.Decision, input.Retrieval, Winner, floor, .95m);
            if (proposal.Decision != V9LowerNonMatchPreview.Disposition.CandidateRejectedNewReferenceHypothesis) continue;
            var group = groups[row.Base];
            groups[row.Base] = row.RepresentedBefore
                ? group with { FalseAccepted = group.FalseAccepted + 1 }
                : group with { TrueAccepted = group.TrueAccepted + 1 };
        }
        var bound = V9IdentityClusterFdr.UpperBoundForPopulationMeanRatioByAnyErrorCp(groups.Values, cap, 94, .05);
        var represented = frame.Admissions.Count(a => a.RepresentedBefore);
        var newOrigins = frame.Admissions.Length - represented;
        var tn = bound.TotalAccepted - bound.FalseAccepted;
        return new(floor, tn, bound.FalseAccepted, newOrigins, represented,
            newOrigins == 0 ? null : (double)tn / newOrigins, bound.ObservedFdr,
            newOrigins > 0 && represented > 0 && bound.DenominatorSupported ? bound.UpperFdrConditional : null,
            represented == 0 ? null : (double)bound.FalseAccepted / represented);
    }

    private static bool AlwaysPending(Row row)
    {
        if (row.Status != "NAO_RESOLVIDO" || row.Best != null) return false;
        var noGold = row.Count == 0 && row.Reason is ("V9_R1_SILVER_CANDIDATO_NAO_RESOLVIDO"
            or "V9_R1_INDEFINIDO_SEM_INDICIO" or "V9_R1_INDEFINIDO_CANDIDATO_FRACO"
            or "V9_R1_INDEFINIDO_COM_INDICIO");
        var noScore = row.Count > 0 && row.Reason == V9ControlledDevSecureEvidenceScore.NoSecureEvidence;
        if (!noGold && !noScore) return false;
        if (row.Resolved.HasValue || row.Second.HasValue || row.SecondScore.HasValue ||
            row.Margin.HasValue || row.Score != 0 || !row.PassAvailable)
            throw new InvalidDataException("LOWER38_TRAIN_ABSTENTION_WITNESS");
        return true;
    }

}
