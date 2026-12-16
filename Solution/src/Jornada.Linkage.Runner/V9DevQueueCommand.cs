using Jornada.Contracts;
using Jornada.Linkage.Parameters.Worker;
using Jornada.Operational.Sql;
using Jornada.Pipeline.Coordination;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Hosting;

namespace Jornada.Linkage.Runner;

internal static class V9DevQueueCommand
{
    internal const string Flag = "--v9-dev-incremental-queue";

    internal static bool QueueEnabled(IConfiguration config, Guid attempt, string winner) =>
        winner == V9DevRunnerSetup.Campaign38Winner && QueueSettingsEnabled(config, attempt);

    // The experimental grant is loaded from the authenticated model/configuration
    // selection and revalidated by the Runner boundary and publication transaction.
    // The ordinary three-argument admission remains restricted to the original #38.
    internal static bool QueueEnabled(IConfiguration config, Guid attempt, string winner, RunnerThresholdGrant? grant) =>
        QueueEnabled(config, attempt, winner) || grant is { Stock2097: true }
        && config.GetValue<bool>(V9Stock2097Configuration.EnabledSetting)
        && grant.Id != Guid.Empty && grant.Attempt == attempt
        && string.Equals(grant.WinnerSha256, winner, StringComparison.Ordinal)
        && QueueSettingsEnabled(config, attempt);

    private static bool QueueSettingsEnabled(IConfiguration config, Guid attempt) =>
        Environment.GetEnvironmentVariable("JORNADA_RUNTIME_MODE") == "DEV" &&
        Environment.GetEnvironmentVariable("DOTNET_ENVIRONMENT") == "Development" &&
        config.GetValue<bool>("Linkage:V9DevDeliveryQueue") &&
        Guid.TryParse(Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT"), out var configured)
        && attempt != Guid.Empty && configured == attempt &&
        config[V9BlockingMaintenanceGate.AttemptSetting] == attempt.ToString("D") &&
        config.GetValue<bool>(V9BlockingMaintenanceGate.EnabledSetting) &&
        !config.GetValue<bool>(V9ControlledDevCohortScorer.DiagnosticFixtureSetting);

    internal static async Task RunQueueAsync(string operation, CancellationToken ct)
    {
        var config = Host.CreateApplicationBuilder(Array.Empty<string>()).Configuration;
        if (operation is not ("install" or "drain" or "serve") ||
            !Guid.TryParse(Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT"), out var attempt) ||
            !QueueEnabled(config, attempt, V9DevRunnerSetup.Campaign38Winner))
            throw new InvalidOperationException("RUNNER_V9_QUEUE_DEV_ADMISSION_REQUIRED");
        var sql = new OperationalSqlAdapter(config.GetConnectionString("Jornada")
            ?? throw new InvalidOperationException("RUNNER_V9_QUEUE_SQL_REQUIRED"));
        var boundary = await V9ControlledDevSelection.VerifyAsync(config, sql, attempt, ct);
        if (boundary.Runtime.WinnerSha256 != V9DevRunnerSetup.Campaign38Winner)
            throw new InvalidOperationException("RUNNER_V9_QUEUE_WINNER_MISMATCH");
        await using var db = await sql.OpenAsync(ct);
        if (operation == "install")
        {
            await V9DevDeliveryQueue.InstallAsync(db, attempt, ct);
            // Serialize repeated installations and finish a partially staged draft after a restart.
            await using var bootstrapLock = new SqlCommand("""
                DECLARE @result int;
                EXEC @result=sys.sp_getapplock @Resource='Jornada.V9.QueueModel',@LockMode='Exclusive',@LockOwner='Session';
                IF @result<0 THROW 52965,'V9_QUEUE_MODEL_LOCK',1;
                """, db);
            await bootstrapLock.ExecuteNonQueryAsync(ct);
            try
            {
                var loaded = await V9ConfiguredArtifactLoader.LoadAsync(config["Linkage:V9SelectionFile"]!, ct);
                await using var model = new SqlCommand("""
                    SELECT COUNT(*) FROM identidade.modelo_linkage_v9_operacional WHERE modelo_id=@id
                      AND status='TEST_ONLY' AND winner_snapshot_sha256=@sha
                      AND CONVERT(char(64),HASHBYTES('SHA2_256',payload_fitted),2)=UPPER(@sha);
                    """, db);
                model.Parameters.AddWithValue("@id", boundary.Runtime.ModelId);
                model.Parameters.AddWithValue("@sha", V9DevRunnerSetup.Campaign38Winner);
                if ((int)(await model.ExecuteScalarAsync(ct))! == 0)
                    await V9OperationalSqlModelConverter.MaterializeOnceAsync(db, loaded.Snapshot, ct);
                model.CommandText = """
                    SELECT COUNT(*) FROM identidade.modelo_linkage WHERE modelo_id=@id AND versao=9
                        AND status='RASCUNHO' AND snapshot_referencia=@sha;
                    """;
                if ((int)(await model.ExecuteScalarAsync(ct))! == 0)
                    await V9DevRunnerSetup.InsertDevModelAnchorAsync(db, boundary.Runtime.ModelId, "V9_DEV_INCREMENTAL_QUEUE");
            }
            finally
            {
                await using var unlock = new SqlCommand("EXEC sys.sp_releaseapplock @Resource='Jornada.V9.QueueModel',@LockOwner='Session'", db);
                await unlock.ExecuteNonQueryAsync(CancellationToken.None);
            }
            return;
        }

        var root = Environment.GetEnvironmentVariable("JORNADA_V9_E2E_PRIVATE_ROOT");
        if (root is null || !Path.IsPathFullyQualified(root) || !Directory.Exists(root)
            || new DirectoryInfo(root).LinkTarget is not null)
            throw new InvalidOperationException("RUNNER_V9_QUEUE_PRIVATE_ROOT_REQUIRED");

        // Processor owns reservation/retry. Drain joins its durable head, even after a restart.
        while (true)
        {
            if (await V9DevDeliveryQueue.HeadAsync(db, false, ct) is not Guid delivery)
            {
                if (operation == "drain") return;
                await Task.Delay(TimeSpan.FromSeconds(1), ct);
                continue;
            }
            if (await V9DevDeliveryQueue.HeadAsync(db, true, ct) != delivery)
            {
                await using var status = new SqlCommand("SELECT status FROM ingestao.entrega WHERE entrega_id=@id", db);
                status.Parameters.AddWithValue("@id", delivery);
                if (await status.ExecuteScalarAsync(ct) is "REJEITADA" or "QUARENTENA")
                {
                    await using var lease = await new SqlPipelineCoordinator(sql).AcquireExclusiveJobAsync(
                        "V9_DEV_QUEUE_TERMINAL", TimeSpan.FromSeconds(900), ct);
                    using var stop = CancellationTokenSource.CreateLinkedTokenSource(ct, lease.LostToken);
                    await V9DevQueueTerminal.CloseAsync(db, delivery, stop.Token);
                    continue;
                }
                await Task.Delay(TimeSpan.FromSeconds(1), ct);
                continue;
            }

            var scorer = await V9ControlledDevCohortScorer.CreateAsync(config, sql, attempt, ct, effectiveEnvironment: "Development");
            var runner = V9DevRunnerSetup.CreateRunner(config, sql, scorer);
            var request = new ProbabilisticLinkageRunRequest(LinkageRunType.INCREMENTAL, 9, null, null, null,
                100, 1, null, "V9_DEV_QUEUE", "PACKAGE_PROCESSED", delivery, true);
            try { await runner.RunV9ControlledDevAsync(request, attempt, ct); }
            catch (InvalidOperationException e) when (e.Message == "RUNNER_V9_QUEUE_HEAD_NOT_READY")
            {
                // Another executor may have published this head while this one waited for the corpus lease.
                if (await V9DevDeliveryQueue.HeadAsync(db, false, ct) == delivery) throw;
            }
        }
    }
}
