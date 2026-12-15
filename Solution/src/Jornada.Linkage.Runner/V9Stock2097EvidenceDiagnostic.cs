using System.Collections.ObjectModel;

namespace Jornada.Linkage.Runner;

/// <summary>Read-only D7 decomposition. Never consulted by b1 or publication.</summary>
internal static class V9Stock2097EvidenceDiagnostic
{
    internal sealed record Receipt(int CandidateIncidences, int WithoutOrigins, int WithoutSecureRecords,
        int WithSecureRecords, int AllSecureRecordsAbstained, long SecureRecords, long ComparedRecords,
        long ScoreableRecords, bool ExplicitLimit, IReadOnlyDictionary<string, long> CandidateReasons,
        IReadOnlyDictionary<string, long> ExcludedOriginReasons);

    internal static Receipt Capture(IReadOnlyList<Guid> people,
        IReadOnlyDictionary<Guid, IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>> facts,
        V9ControlledDevSecureEvidenceScore.Receipt scored, bool explicitLimit = false)
    {
        var candidates = new Dictionary<string, long>(StringComparer.Ordinal);
        var origins = new Dictionary<string, long>(StringComparer.Ordinal);
        var noOrigins = 0; var noRecords = 0; var withRecords = 0; long records = 0;
        void Add(Dictionary<string, long> counts, string reason) =>
            counts[reason] = counts.GetValueOrDefault(reason) + 1;
        foreach (var person in people)
        {
            if (!facts.TryGetValue(person, out var rows))
                throw new InvalidDataException("STOCK2097_D7_CENSUS_MISSING");
            if (rows.Count == 0)
            {
                noOrigins++; noRecords++;
                Add(candidates, "NO_ORIGIN_IN_AUTHENTICATED_CENSUS");
                continue;
            }
            long safeRecords = 0;
            var reasons = new HashSet<string>(StringComparer.Ordinal);
            foreach (var origin in rows)
            {
                if (V9ControlledDevSecureEvidenceScore.IsSecureOrigin(origin))
                    safeRecords += origin.Observations.Count;
                else
                {
                    var reason = Reason(origin);
                    reasons.Add(reason);
                    Add(origins, reason);
                }
            }
            records += safeRecords;
            if (safeRecords > 0) { withRecords++; continue; }
            noRecords++;
            Add(candidates, reasons.Count == 1 ? reasons.Single() : "MULTIPLE_EXCLUDED_ORIGIN_REASONS");
        }
        if (people.Distinct().Count() != people.Count || scored.CandidatePeople != people.Count
            || records != scored.SecureRecords || noRecords + withRecords != people.Count
            || scored.SecureRecords < 0 || scored.ComparedRecords < 0 || scored.ScoreableRecords < 0
            || scored.ScoreableRecords > scored.ComparedRecords || scored.ComparedRecords > scored.SecureRecords
            || candidates.Values.Sum() != noRecords
            || (!explicitLimit && (scored.ComparedRecords != records
                || scored.PeopleWithoutScoreableEvidence < noRecords
                || scored.PeopleWithoutScoreableEvidence > people.Count)))
            throw new InvalidDataException("STOCK2097_D7_CENSUS_INCONSISTENT_STOP");
        return new(people.Count, noOrigins, noRecords, withRecords,
            explicitLimit ? 0 : scored.PeopleWithoutScoreableEvidence - noRecords,
            records, scored.ComparedRecords, scored.ScoreableRecords, explicitLimit,
            new ReadOnlyDictionary<string, long>(candidates), new ReadOnlyDictionary<string, long>(origins));
    }

    private static string Reason(V9ControlledDevSecureOriginReader.OriginFacts o)
    {
        if (o.HasConflictingProtectedLink) return "CURRENT_PROTECTED_CONFLICT";
        if (o.State is not ("REFERENCIA" or "PROVISORIA")) return "ORIGIN_STATE_NOT_ELIGIBLE";
        if (o.State == "REFERENCIA" && o.CanonicalUuid != o.PersonUuid
            || o.State == "PROVISORIA" && o.CanonicalUuid is not null) return "CURRENT_CANONICAL_MISMATCH";
        if (o.HasUuidFeedback && o.HasPriorProbabilisticAssociation) return "UUID_ECHO_OF_PROBABILISTIC_ASSOCIATION";
        if (o.HasPublishedLowerCreation) return "LOWER_CREATION_WITHOUT_CURRENT_B1_AUTHORITY";
        if (o.PublishedExperimentalCreationKind == 2) return "D1_CREATION_WITHOUT_CURRENT_B1_AUTHORITY";
        if (o.PublishedExperimentalCreationKind == 3) return "D2_CREATION_WITHOUT_CURRENT_B1_AUTHORITY";
        if (o.HasPriorProbabilisticAssociation) return "PROBABILISTIC_ASSOCIATION_WITHOUT_INDEPENDENT_AUTHORITY";
        return "NO_INDEPENDENT_B1_FOUNDATION_PROOF";
    }
}
