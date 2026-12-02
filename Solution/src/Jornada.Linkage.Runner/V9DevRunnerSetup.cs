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

internal static class V9DevRunnerSetup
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
}
