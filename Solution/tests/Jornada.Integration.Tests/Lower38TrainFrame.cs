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

    internal static Lower38TrainSelection.Curve Evaluate(byte[] evidence, int cap, bool independent)
    {
        const string winner = V9DevRunnerSetup.Campaign38Winner;
        var frame = JsonSerializer.Deserialize<Frame>(evidence, Options)
            ?? throw new InvalidDataException("LOWER38_TRAIN_FRAME");
        if (frame.Census.Length == 0 || frame.Census.Any(c => c.WithDecision < 0 ||
                c.WithDecision > c.NewOrigins || c.RepresentedBefore < 0 || c.RepresentedBefore > c.NewOrigins) ||
            frame.Census.Sum(c => c.NewOrigins) != frame.Admissions.Length ||
            frame.Census.Sum(c => c.WithDecision) != frame.Rows.Length ||
            frame.Census.Sum(c => c.RepresentedBefore) != frame.Admissions.Count(a => a.RepresentedBefore))
            throw new InvalidDataException("LOWER38_TRAIN_CENSUS");
        var model = V9OperationalSqlModelConverter.ModelIdFromWinnerSha(winner);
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
        // The older selector rejects a real r1 Silver abstention when the Gold
        // union is empty. These witnessed rows are pending at every floor.
        // Their additive constant cancels from Pareto dominance and the normalized
        // knee. All their origins and bases stay in the coverage, FNR and CP frame.
        var sources = frame.Rows.Where(row => !AlwaysPending(row)).Select(row =>
        {
            if (!Enum.TryParse<ResolutionStatus>(row.Status, out var status) || status.ToString() != row.Status ||
                !Enum.IsDefined(status) || (status == ResolutionStatus.RESOLVIDO) != row.Resolved.HasValue)
                throw new InvalidDataException("LOWER38_TRAIN_STATUS");
            var decision = new ProbabilisticLinkageDecision(status, row.Resolved, row.Best, row.Score,
                row.Second, row.SecondScore, row.Margin, model, row.Reason);
            var retrieval = new V9LowerNonMatchPreview.VerifiedRetrieval(winner, row.FrameSha256,
                row.Count, true, true, row.PassAvailable);
            return new V9LowerNonMatchTrainCalibrator.TrainingSource(row.Origin, row.Base, "TRAIN_SELECTION",
                row.RepresentedBefore, true, decision, retrieval);
        }).ToArray();
        var grid = Enumerable.Range(1, 94).Select(i => i / 100m).ToArray();
        var digest = Convert.ToHexStringLower(SHA256.HashData(evidence));
        var policy = new V9LowerNonMatchTrainCalibrator.Policy(winner, digest, .95m, grid, 2, 1, true, false);
        return Lower38TrainSelection.Evaluate(policy, sources, frame.Bases, frame.Admissions, independent, cap);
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
