using Jornada.Linkage.Parameters.Worker;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Integration;

/// <summary>Study-only decision rule; labels and individual scores stay in the evaluator.</summary>
internal static class Lower38TrainSelection
{
    internal sealed record Admission(string Origin, string Base, bool RepresentedBefore);
    internal sealed record Point(decimal Threshold, long Tn, long Fn, long NewOrigins,
        long RepresentedOrigins, double? Coverage, double? For, double? UpperFor, double? Fnr);
    internal sealed record Curve(Point[] Points, decimal? Selected, decimal? Reference005,
        decimal? Reference02, decimal? ParetoKnee, string TrainingEvidenceSha256);

    internal static Curve Evaluate(V9LowerNonMatchTrainCalibrator.Policy policy,
        IReadOnlyList<V9LowerNonMatchTrainCalibrator.TrainingSource> sources,
        IReadOnlyCollection<string> sampledBases, IReadOnlyCollection<Admission> admissions,
        bool independentSamplingSupported, int cap)
    {
        if (policy.FrozenSnapshotSha256 != V9DevRunnerSetup.Campaign38Winner ||
            policy.FixedUpperThreshold != .95m || cap < 1 ||
            sampledBases.Count < 2 || sampledBases.Distinct().Count() != sampledBases.Count)
            throw new InvalidDataException("LOWER38_TRAIN_DESIGN");
        var study = V9LowerNonMatchTrainCalibrator.Search(policy, sources);
        var indices = sampledBases.Select((key, index) => (key, index)).ToDictionary(x => x.key, x => x.index);
        var frame = new Dictionary<string, Admission>(StringComparer.Ordinal);
        foreach (var admission in admissions)
        {
            if (!indices.ContainsKey(admission.Base) || !frame.TryAdd(admission.Origin, admission))
                throw new InvalidDataException("LOWER38_TRAIN_ADMISSIONS");
        }
        if (sources.Any(s => !frame.TryGetValue(s.SourceFingerprintSha256, out var admitted)
                || admitted.Base != s.IndependentBaseIdentityFingerprintSha256
                || admitted.RepresentedBefore != s.GoldAlreadyContainsTrueIdentity))
            throw new InvalidDataException("LOWER38_TRAIN_FRAME");
        var represented = admissions.Count(a => a.RepresentedBefore);
        var newOrigins = admissions.Count - represented;
        var points = new List<Point>();
        foreach (var candidate in study.Candidates.OrderBy(c => c.LowerThreshold))
        {
            var tn = new long[indices.Count];
            var fn = new long[indices.Count];
            foreach (var s in sources)
            {
                var proposal = V9LowerNonMatchPreview.Evaluate(s.OriginalDecision, s.Retrieval,
                    policy.FrozenSnapshotSha256, candidate.LowerThreshold, policy.FixedUpperThreshold);
                if (proposal.Decision != V9LowerNonMatchPreview.Disposition.CandidateRejectedNewReferenceHypothesis)
                    continue;
                var counts = s.GoldAlreadyContainsTrueIdentity ? fn : tn;
                counts[indices[s.IndependentBaseIdentityFingerprintSha256]]++;
            }
            var groups = indices.Select(x => new V9IdentityClusterFdr.IdentityGroup(x.Key,tn[x.Value],fn[x.Value]));
            var bound = V9IdentityClusterFdr.UpperBoundForPopulationMeanRatioByAnyErrorCp(
                groups, cap, study.Candidates.Count, .05);
            if (bound.TotalAccepted != candidate.ProposedNewReferences || bound.FalseAccepted != candidate.FalseNewReferences)
                throw new InvalidDataException("LOWER38_TRAIN_RECONCILIATION");
            points.Add(new(candidate.LowerThreshold, candidate.CorrectNewReferences,
                candidate.FalseNewReferences, newOrigins, represented,
                newOrigins == 0 ? null : (double)candidate.CorrectNewReferences / newOrigins,
                candidate.FalseNewAmongCreates, independentSamplingSupported && bound.DenominatorSupported
                    && candidate.ProposedNewReferences > 0 ? bound.UpperFdrConditional : null,
                (double)candidate.FalseNewReferences / represented));
        }
        decimal? Largest(double limit) => points.Where(p => p.UpperFor is double upper && upper <= limit)
            .Select(p => (decimal?)p.Threshold).Max();
        return new(points.ToArray(), Largest(.01), Largest(.005), Largest(.02),
            study.DescriptiveSuggestedLowerThreshold, study.TrainingEvidenceSha256);
    }
}
