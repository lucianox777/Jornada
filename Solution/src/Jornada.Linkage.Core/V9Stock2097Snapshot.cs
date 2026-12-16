using Jornada.Contracts;

namespace Jornada.Linkage.Runner;

/// <summary>
/// Pure D3 derivation, not training, publication or authorization. The custody
/// caller must independently authenticate the original #38 and bind both
/// digests to the disposable experimental grant. Never replaces its parent.
/// </summary>
public static class V9Stock2097Snapshot
{
    public const string Policy = "V9_STOCK_INDEFINIDA_2097_D1_D4_D8_V2";

    public static V9FittedSnapshot Derive(V9FittedSnapshot parent, string verifiedParentSha256)
    {
        ArgumentNullException.ThrowIfNull(parent);
        if (parent.ContentSha256 != verifiedParentSha256
            || parent.Payload.UnpublishedTermPolicy != V9TfUnpublishedTermPolicyV9.AbstainCandidate
            || parent.Payload.ContextPopulation != V9UnpublishedNominalFrequency.DefaultContextPopulation
            || parent.Payload.UnpublishedOccurrenceCount != V9UnpublishedNominalFrequency.AssumedUnpublishedOccurrences)
            throw new InvalidDataException("STOCK2097_PARENT_POLICY_MISMATCH");
        var derived = V9FittedSnapshot.Create(parent.Payload with
        {
            UnpublishedTermPolicy = V9TfUnpublishedTermPolicyV9.ImputeContextPopulation
        });
        Verify(parent, derived);
        return derived;
    }

    public static void Verify(V9FittedSnapshot parent, V9FittedSnapshot derived)
    {
        ArgumentNullException.ThrowIfNull(parent);
        ArgumentNullException.ThrowIfNull(derived);
        if (parent.Payload.UnpublishedTermPolicy != V9TfUnpublishedTermPolicyV9.AbstainCandidate
            || derived.Payload.UnpublishedTermPolicy != V9TfUnpublishedTermPolicyV9.ImputeContextPopulation
            || derived.ContentSha256 == parent.ContentSha256
            || parent.Payload.ContextPopulation != V9UnpublishedNominalFrequency.DefaultContextPopulation
            || parent.Payload.UnpublishedOccurrenceCount != V9UnpublishedNominalFrequency.AssumedUnpublishedOccurrences
            || V9FittedSnapshot.Create(derived.Payload with
                { UnpublishedTermPolicy = parent.Payload.UnpublishedTermPolicy }).ContentSha256 != parent.ContentSha256)
            throw new InvalidDataException("STOCK2097_DERIVATION_NOT_POLICY_ONLY");
    }
}
