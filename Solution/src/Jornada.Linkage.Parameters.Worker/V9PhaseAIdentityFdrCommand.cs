using System.Text.Json;

namespace Jornada.Linkage.Parameters.Worker;

internal static class V9PhaseAIdentityFdrCommand
{
    internal const string Flag = "--v9-phase-a-identity-fdr";
    internal const int BaseIdentities = 10_000;
    internal const int MaximumAcceptedPerBaseIdentity = 8;
    internal const int ComparedCohorts = 2;
    internal const double GlobalAlpha = .05d;
    internal const double MaximumConditionalFdr = .01d;
    internal const string Decision = "GOV-V9-PHASE-A-ACCEPTANCE-20261128";

    private sealed record Input(string Schema, V9IdentityClusterFdr.IdentityGroup[] Groups);

    internal static async Task RunAsync(string[] args)
    {
        if (args.Length != 3 || args[0] != Flag
            || Environment.GetEnvironmentVariable("GITHUB_ACTIONS") != "true"
            || Environment.GetEnvironmentVariable("GITHUB_REPOSITORY") != "lucianox777/Jornada"
            || Environment.GetEnvironmentVariable("GITHUB_EVENT_NAME") != "pull_request"
            || Environment.GetEnvironmentVariable("JORNADA_RUNTIME_MODE") != "DEV"
            || Environment.GetEnvironmentVariable("JORNADA_V9_PHASE_A_FDR") != Decision
            || Environment.GetEnvironmentVariable("JORNADA_E2E_HTTP_VOLUME_COUNT") != "10000")
            throw new InvalidOperationException("WORKER_V9_PHASE_A_FDR_ADMISSION");

        var root = Path.GetFullPath(Environment.GetEnvironmentVariable("JORNADA_V9_E2E_PRIVATE_ROOT") ?? "");
        var inputPath = Path.GetFullPath(args[1]);
        var outputPath = Path.GetFullPath(args[2]);
        if (new DirectoryInfo(root).LinkTarget is not null
            || inputPath != Path.Combine(root, "identity-fdr-groups-private.json")
            || outputPath != Path.Combine(root, "identity-fdr-receipt.json"))
            throw new InvalidDataException("WORKER_V9_PHASE_A_FDR_PATH");

        var file = new FileInfo(inputPath);
        if (!file.Exists || file.LinkTarget is not null || file.Length is <= 0 or > 4 * 1024 * 1024)
            throw new InvalidDataException("WORKER_V9_PHASE_A_FDR_INPUT");
        var input = JsonSerializer.Deserialize<Input>(await File.ReadAllBytesAsync(inputPath))
            ?? throw new InvalidDataException("WORKER_V9_PHASE_A_FDR_JSON");
        if (input.Schema != "V9_PHASE_A_IDENTITY_FDR_GROUPS_PRIVATE_V1"
            || input.Groups.Length != BaseIdentities
            || input.Groups.Select(x => x.BaseIdentityFingerprint)
                .Distinct(StringComparer.Ordinal).Count() != BaseIdentities)
            throw new InvalidDataException("WORKER_V9_PHASE_A_FDR_UNIVERSE");

        var capVerified = input.Groups.All(group =>
            group.TrueAccepted >= 0 && group.FalseAccepted >= 0
            && checked(group.TrueAccepted + group.FalseAccepted) <= MaximumAcceptedPerBaseIdentity);
        if (!capVerified)
            throw new InvalidDataException("WORKER_V9_PHASE_A_FDR_CAP_EXCEEDED");
        var bound = V9IdentityClusterFdr.UpperBoundForPopulationMeanRatioByAnyErrorCp(
            input.Groups, MaximumAcceptedPerBaseIdentity, ComparedCohorts, GlobalAlpha);
        var zeroErrorGroups = input.Groups.Select(group =>
            group with { TrueAccepted = checked(group.TrueAccepted + group.FalseAccepted), FalseAccepted = 0 })
            .ToArray();
        var zeroErrorBound = V9IdentityClusterFdr.UpperBoundForPopulationMeanRatioByAnyErrorCp(
            zeroErrorGroups, MaximumAcceptedPerBaseIdentity, ComparedCohorts, GlobalAlpha);
        var status = !bound.DenominatorSupported
            ? "INSUFFICIENT_STATISTICAL_DENOMINATOR"
            : zeroErrorBound.UpperFdrConditional is null
                || zeroErrorBound.UpperFdrConditional > MaximumConditionalFdr
                ? "INSUFFICIENT_STATISTICAL_PRECISION"
                : bound.UpperFdrConditional is not null
                    && bound.UpperFdrConditional <= MaximumConditionalFdr
                    ? "PASS_CONDITIONAL"
                    : "FAIL_QUALITY_BOUND";
        var receipt = new
        {
            schema = "V9_PHASE_A_IDENTITY_FDR_V1", decision = Decision, status,
            method = "V9IdentityClusterFdr.UpperBoundForPopulationMeanRatioByAnyErrorCp",
            alphaGlobal = GlobalAlpha, comparedCohorts = ComparedCohorts,
            maximumConditionalFdr = MaximumConditionalFdr,
            predeclaredMaximumAcceptedPerBaseIdentity = MaximumAcceptedPerBaseIdentity,
            capDerivation = "4_BASE_OBSERVATIONS_DISTINCT_MANAGERS_X_2_INGESTION_WAVES",
            populationEligibleBaseIdentities = BaseIdentities,
            groupsWithoutAcceptedDecisionsIncluded = true,
            unit = "ELIGIBLE_SOURCE_VERSION_RESOLVED_AFTER_R1_GROUPED_BY_SOURCE_BASE_IDENTITY",
            destinationPurity = "PURE_SINGLE_TRUTH_BASE_AND_EQUAL_TO_SOURCE_IS_TRUE_ACCEPT",
            protectedAnchorsExcludedFromAcceptedDecisions = true,
            bound.IndependentGroups, bound.GroupsWithAnyFalseAccepted,
            bound.TotalAccepted, bound.FalseAccepted, bound.ObservedFdr,
            bound.UpperProbabilityOfAnyGroupErrorClopperPearson,
            bound.LowerMeanAcceptedPerGroupHoeffding, bound.UpperFdrConditional,
            zeroErrorUpperFdrAtSameAcceptedCount = zeroErrorBound.UpperFdrConditional,
            bound.DenominatorSupported, capVerifiedForEveryGroup = capVerified,
            publicationContractStatus = "PASS",
            iidClusterAssumptionIndependentlyValidated = false,
            conditionalOnMethodAssumptions = true,
            statisticalCertification = false,
            statisticalCertificationLocation = "SEALED_CALIBRATOR_TEST",
            legacyFusedEqualsZeroCriterionSuperseded = true,
            operationalRiskGuaranteed = false
        };
        await using var stream = new FileStream(outputPath, FileMode.CreateNew, FileAccess.Write);
        await JsonSerializer.SerializeAsync(stream, receipt);
    }
}
