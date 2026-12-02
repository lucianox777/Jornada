using Jornada.Contracts;
using Jornada.Bronze.Storage;
using Jornada.Pipeline.Coordination;
using Microsoft.Extensions.Logging.Abstractions;
using System.Globalization;
using System.Data;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Configuration;

namespace Jornada.Linkage.Runner;

/// <summary>
/// Fail-closed admission for a single V9 stage-3 attempt in disposable DEV SQL.
/// This does NOT authorize Program.cs activation or RunAsync publication.
/// The caller must still use the existing Runner lifecycle and publication path.
/// </summary>
public static class V9ControlledDevSelection
{
    internal const string Campaign38Winner = "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee";

    internal static async Task InsertDevModelAnchorAsync(SqlConnection connection, Guid modelId, string frame)
    {
        await using var anchor = new SqlCommand("""
            INSERT identidade.modelo_linkage(
                modelo_id,versao,status,algoritmo_versao,normalizacao_versao,
                deduplicacao_metodo,base_referencia,snapshot_referencia,gerado_em)
            VALUES(@id,9,N'RASCUNHO',@algo,@normalization,
                N'V9_DEV_E2E_DISPOSABLE',@frame,
                @sha,SYSDATETIMEOFFSET());
            SELECT @@ROWCOUNT;
            """, connection);
        anchor.Parameters.AddWithValue("@frame", frame);
        anchor.Parameters.Add("@id", SqlDbType.UniqueIdentifier).Value = modelId;
        anchor.Parameters.Add("@algo", SqlDbType.NVarChar, 120).Value =
            LinkageParameterCatalog.CompositeNominalDecisionEvidenceAlgorithmVersion;
        anchor.Parameters.Add("@normalization", SqlDbType.NVarChar, 80).Value = IdentityComparison.NormalizationVersion;
        anchor.Parameters.Add("@sha", SqlDbType.Char, 64).Value = Campaign38Winner;
        if (Convert.ToInt32(await anchor.ExecuteScalarAsync(), CultureInfo.InvariantCulture) != 1)
            throw new InvalidDataException("RUNNER_V9_DEV_E2E_MODEL_LEDGER_INVALID");
    }

    internal static ProbabilisticLinkageBatchRunner CreateRunner(IConfiguration config,
        IOperationalSqlAdapter runnerSql, V9ControlledDevCohortScorer scorer, string storeRoot) =>
        new(config, runnerSql, scorer,
            new SqlPipelineCoordinator(runnerSql), new Dt05ReplaySql(runnerSql),
            new Dt05ReplayManifestPublisher(new FileSystemBronzeObjectStore(storeRoot), storeRoot),
            new Dt05CandidateStateSnapshotPublisher(runnerSql, storeRoot),
            new Dt05BlockingProjectionSnapshotPublisher(runnerSql, storeRoot),
            new Dt05HistoricalCandidateStateVerifier(storeRoot),
            new Dt05HistoricalBlockingProjectionVerifier(storeRoot),
            NullLogger<ProbabilisticLinkageBatchRunner>.Instance);

    /// <summary>
    /// Bind the run ledger model identity to the file-pinned winner before
    /// any run is created. The ordinary SQL model metadata is never trusted
    /// to choose another V9 winner or an alternate blocking projection.
    /// </summary>
    public static void VerifyRunModelPin(
        ProbabilisticLinkageModelRef model, string winnerSha256)
    {
        ArgumentNullException.ThrowIfNull(model);
        if (string.IsNullOrWhiteSpace(winnerSha256)
            || winnerSha256.Length != 64
            || winnerSha256.Any(c => !((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))))
            throw new InvalidDataException("RUNNER_V9_DEV_WINNER_SHA_INVALID");
        if (model.Version != 9
            || model.ModelId != V9OperationalSqlModelConverter.ModelIdFromWinnerSha(winnerSha256)
            || model.BlockingContract is null
            || !string.Equals(model.BlockingContract.RuleSetFingerprintSha256,
                winnerSha256, StringComparison.Ordinal))
            throw new InvalidDataException("RUNNER_V9_DEV_MODEL_PIN_MISMATCH");
    }

    public static async Task<V9OperationalRunBoundary> VerifyAsync(
        IConfiguration configuration,
        IOperationalSqlAdapter operationalSql,
        Guid attemptId,
        CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(configuration);
        ArgumentNullException.ThrowIfNull(operationalSql);
        if (attemptId == Guid.Empty)
            throw new InvalidOperationException("RUNNER_V9_DEV_ATTEMPT_MISSING");

        // A typed, SHA-verified selection is mandatory. Never fall back to
        // identity.model_linkage SQL parameters or an implicit active model.
        if (configuration.GetValue<int?>("Linkage:SelectedModelVersion") != 9
            || string.IsNullOrWhiteSpace(configuration["Linkage:V9SelectionFile"]))
            throw new InvalidOperationException("RUNNER_V9_DEV_SELECTION_REQUIRED");

        var runtime = await V9ConfiguredArtifactLoader.LoadCohortRuntimeAsync(
            configuration["Linkage:V9SelectionFile"]!, cancellationToken);
        var boundary = new V9OperationalRunBoundary(runtime);

        // No SQL mutation or run creation is permitted by this preflight.
        await using var connection = await operationalSql.OpenAsync(cancellationToken);
        await VerifyDisposableAttemptDatabaseAsync(connection, attemptId, cancellationToken);
        return boundary;
    }
    /// <summary>
    /// Physical, read-only guard for the exact disposable DEV attempt.
    /// Also exposed to opt-in SQL-negative tests without requiring scientific
    /// model selection, so a rejected connection cannot start a V9 run.
    /// </summary>
    public static Task VerifyDisposableAttemptDatabaseAsync(
        SqlConnection connection, Guid attemptId, CancellationToken cancellationToken) =>
        V9DisposableAttemptDatabase.VerifyAsync(connection, attemptId, cancellationToken);
}
