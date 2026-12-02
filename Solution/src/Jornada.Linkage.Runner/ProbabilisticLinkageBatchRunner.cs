using System.Collections.Concurrent;
using System.Data;
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Parameters.Worker;
using Jornada.Pipeline.Coordination;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Linkage.Runner;

/// <summary>
/// Executa o score probabilístico em lotes e publica o run de forma logicamente atômica.
/// Resultados físicos são gravados append-only durante a execução, mas somente runs com
/// status PUBLICADO participam de identidade.v_vinculo_corrente. Assim, uma execução de
/// milhões de Pessoas não mantém uma transação SQL aberta por horas. Na Fase 1, o Runner
/// obtém janela exclusiva do corpus integrado durante o run inteiro; a API/Bronze permanece disponível
/// e o Processor acumula backlog sem materializar Silver/Gold enquanto o linkage está ativo.
/// </summary>
public sealed class ProbabilisticLinkageBatchRunner(
    IConfiguration configuration,
    IOperationalSqlAdapter operationalSql,
    IProbabilisticIdentityLinkage linkage,
    SqlPipelineCoordinator pipelineCoordinator,
    Dt05ReplaySql replaySql,
    Dt05ReplayManifestPublisher replayManifestPublisher,
    Dt05CandidateStateSnapshotPublisher candidateStateSnapshotPublisher,
    Dt05BlockingProjectionSnapshotPublisher blockingProjectionSnapshotPublisher,
    Dt05HistoricalCandidateStateVerifier historicalCandidateStateVerifier,
    Dt05HistoricalBlockingProjectionVerifier historicalBlockingProjectionVerifier,
    ILogger<ProbabilisticLinkageBatchRunner> logger) : IProbabilisticLinkageBatchRunner
{
    // Installed only by the verified disposable DEV diagnostic CLI.
    internal Action<string>? DevPhaseObserver { get; set; }

    /// <summary>
    /// File-pinned typed V9 handoff into the real operational candidate SQL
    /// retrieval, but strictly diagnostic in disposable JornadaHarness.
    /// Never reloads scientific parameters from SQL or certifies RunV9Async.
    /// </summary>
    public async Task<V9NonPublishingBatchExecutionReceipt> RehearseV9PinnedFileNonPublishingAsync(
        V9OperationalRunBoundary boundary,
        IReadOnlyCollection<V9PhysicalCalibrationObservation> syntheticTest,
        IReadOnlyList<(int A, int B)> physicalSqlEdges,
        int batchSize,
        CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(boundary);
        ArgumentNullException.ThrowIfNull(syntheticTest);
        ArgumentNullException.ThrowIfNull(physicalSqlEdges);
        cancellationToken.ThrowIfCancellationRequested();
        // Fail before opening any SQL connection for malformed diagnostic input.
        // The deeper audit independently revalidates these invariants.
        ArgumentOutOfRangeException.ThrowIfLessThan(batchSize, 1);
        ArgumentOutOfRangeException.ThrowIfGreaterThan(
            batchSize, V9OperationalPinnedCohortRuntime.MaximumAuditObservations);
        if (syntheticTest.Count is < 2 or > V9OperationalPinnedCohortRuntime.MaximumAuditObservations)
            throw new InvalidDataException("Ensaio V9 exige coorte TEST sintética entre 2 e 128 observações.");
        // CompareTestAsync checks DB_NAME() before querying candidates.
        // The runtime is passed from the immutable file boundary, not SQL.
        await using var connection = await operationalSql.OpenAsync(cancellationToken);
        var proof = await V9OperationalCandidateGraphParityAudit.CompareTestAsync(
            connection, boundary.Runtime, syntheticTest, physicalSqlEdges,
            batchSize, cancellationToken);
        if (proof.ProductionBatchPipelineCertified
            || proof.ObservationCount != syntheticTest.Count
            || proof.ObservationCount != proof.Resolved + proof.Unresolved + proof.Conflicts
            || proof.NoCandidateInBlock > proof.Unresolved
            || proof.WinnerSha256 != boundary.Runtime.WinnerSha256
            || proof.CanonicalEdgesSha256.Length != 64
            || proof.DecisionsSha256 is not { Length: 64 }
            || proof.IdentityGroupsSha256 is not { Length: 64 })
            throw new InvalidDataException("Recibo V9 de arquivo pinado não reconciliado.");
        return new(boundary.Runtime.ModelId, proof.WinnerSha256,
            LinkageRunStatus.CONCLUIDO_SEM_PUBLICACAO,
            proof.ObservationCount, proof.ObservationCount,
            proof.Resolved, proof.Unresolved, proof.Conflicts,
            proof.NoCandidateInBlock, proof.BatchSize, proof.BatchCount,
            proof.CanonicalEdgesSha256, proof.DecisionsSha256,
            proof.IdentityGroupsSha256);
    }

    public async Task<V9NonPublishingBatchExecutionReceipt> RehearseV9NonPublishingSyntheticTestAsync(
        Guid pinnedModelId,
        string pinnedWinnerSha256,
        IReadOnlyCollection<V9PhysicalCalibrationObservation> syntheticTest,
        IReadOnlyList<(int A, int B)> physicalSqlEdges,
        int batchSize,
        CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(syntheticTest);
        ArgumentNullException.ThrowIfNull(physicalSqlEdges);
        if (pinnedModelId == Guid.Empty || string.IsNullOrWhiteSpace(pinnedWinnerSha256))
            throw new InvalidDataException("Ensaio V9 exige vencedor SQL pinado, sem fallback.");
        cancellationToken.ThrowIfCancellationRequested();

        await using var connection = await operationalSql.OpenAsync(cancellationToken);
        var proof = await V9ReadOnlyTestBatchRunner.RunAsync(connection,
            pinnedModelId, pinnedWinnerSha256, syntheticTest, physicalSqlEdges,
            batchSize, cancellationToken);
        if (proof.ObservationCount != syntheticTest.Count ||
            proof.ObservationCount != proof.Resolved + proof.Unresolved + proof.Conflicts
            || proof.NoCandidateInBlock > proof.Unresolved
            || proof.WinnerSha256 != pinnedWinnerSha256
            || proof.ProductionBatchPipelineCertified ||
            proof.CanonicalEdgesSha256.Length != 64 ||
            proof.DecisionsSha256 is not { Length: 64 } ||
            proof.IdentityGroupsSha256 is not { Length: 64 })
            throw new InvalidDataException(
                "Recibo V9 não reconcilia contadores e hashes do lote inteiro.");

        // Project the production nonpublication accounting contract, but never
        // invent a linkage_run_id or claim that an actual SQL transition ran.
        return new(pinnedModelId, proof.WinnerSha256,
            LinkageRunStatus.CONCLUIDO_SEM_PUBLICACAO,
            proof.ObservationCount, proof.ObservationCount,
            proof.Resolved, proof.Unresolved, proof.Conflicts,
            proof.NoCandidateInBlock, proof.BatchSize, proof.BatchCount,
            proof.CanonicalEdgesSha256, proof.DecisionsSha256,
            proof.IdentityGroupsSha256);
    }

    /// <summary>
    /// Optional, strictly disposable-SQL persistence proof for the V9 synthetic
    /// TEST rehearsal. The real RunAsync and production linkage tables are
    /// never accessed; the target synthetic ledger has a distinct schema.
    /// All batches/status transitions commit atomically, or none do.
    /// </summary>
    public async Task<V9SyntheticNonPublishingLedgerReceipt> PersistV9SyntheticRehearsalLedgerAsync(
        Guid rehearsalId,
        Guid pinnedModelId,
        string pinnedWinnerSha256,
        IReadOnlyCollection<V9PhysicalCalibrationObservation> syntheticTest,
        IReadOnlyList<(int A, int B)> physicalSqlEdges,
        int batchSize,
        CancellationToken cancellationToken)
    {
        ArgumentNullException.ThrowIfNull(syntheticTest);
        ArgumentNullException.ThrowIfNull(physicalSqlEdges);
        if (rehearsalId == Guid.Empty)
            throw new InvalidDataException("Ledger de ensaio exige ID próprio não vazio.");

        // This already fails on any non-JornadaHarness database before
        // reading a model, fitting, scoring or touching a production table.
        var proof = await RehearseV9NonPublishingSyntheticTestAsync(
            pinnedModelId, pinnedWinnerSha256, syntheticTest,
            physicalSqlEdges, batchSize, cancellationToken);
        await using var connection = await operationalSql.OpenAsync(cancellationToken);
        return await V9SyntheticNonPublishingSqlLedger.PersistAsync(
            connection, rehearsalId, proof, syntheticTest, physicalSqlEdges, cancellationToken);
    }

    public Task<ProbabilisticLinkageRunSummary> RunV9Async(
        ProbabilisticLinkageRunRequest request,
        V9OperationalRunBoundary boundary,
        CancellationToken ct)
    {
        ArgumentNullException.ThrowIfNull(request);
        ArgumentNullException.ThrowIfNull(boundary);
        ct.ThrowIfCancellationRequested();
        if (request.Mode == LinkageRunType.REPLAY)
            throw new InvalidOperationException(
                "RUNNER_V9_REPLAY_NOT_SUPPORTED: REPLAY histórico deve usar o caminho DT-05.");
        if (request.ModelVersion is int version && version != 9)
            throw new InvalidOperationException(
                "RUNNER_V9_SELECTION_VERSION_MISMATCH: despacho tipado exige modelo V9.");
        boundary.EnsureProductiveCertified();
        throw new InvalidOperationException(
            "RUNNER_V9_PRODUCTIVE_ADAPTER_NOT_CERTIFIED");
    }

    /// <summary>
    /// Explicit stage-3 DEV entry. It shares the exact RunAsync universe,
    /// scoring, SQL ledger, run counters and atomic Gold publication path.
    /// It does not change Program.cs or authorize productive V9 dispatch.
    /// </summary>
    public async Task<ProbabilisticLinkageRunSummary> RunV9ControlledDevAsync(
        ProbabilisticLinkageRunRequest request,
        Guid disposableAttemptId,
        CancellationToken ct)
    {
        ArgumentNullException.ThrowIfNull(request);
        ct.ThrowIfCancellationRequested();
        if (linkage is not IV9ControlledDevCohortScorer devScorer
            || request.ModelVersion != 9 || !request.Publish
            || request.Mode is not (LinkageRunType.FULL or LinkageRunType.INCREMENTAL)
            || request.ReplaySourceRunId is not null)
            throw new InvalidOperationException("RUNNER_V9_DEV_ADAPTER_NOT_CONFIGURED");
        var incremental = request.Mode == LinkageRunType.INCREMENTAL;
        if (incremental && (request.CorrelationId == Guid.Empty || request.GestorCodigo is not null
            || request.PessoaObservacaoId is not null || request.MaxRecords is not null || request.Since is not null
            || !V9DevQueueCommand.QueueEnabled(configuration, disposableAttemptId, devScorer.WinnerSha256)))
            throw new InvalidOperationException("RUNNER_V9_DEV_INCREMENTAL_R1_PENDING");

        DevPhaseObserver?.Invoke("full-admission");
        var boundary = await V9ControlledDevSelection.VerifyAsync(
            configuration, operationalSql, disposableAttemptId, ct);
        if (!string.Equals(boundary.Runtime.WinnerSha256, devScorer.WinnerSha256,
                StringComparison.Ordinal))
            throw new InvalidOperationException("RUNNER_V9_DEV_SCORER_WINNER_MISMATCH");

        // Explicit operational maintenance or explicit historical fixture,
        // never a silent legacy fallback when isolated coverage is missing.
        var enabled = configuration.GetValue<bool>(V9BlockingMaintenanceGate.EnabledSetting);
        var diagnostic = configuration.GetValue<bool>(V9ControlledDevCohortScorer.DiagnosticFixtureSetting);
        var maintenance = (devScorer as V9ControlledDevCohortScorer)?.Maintenance;
        if ((incremental && !enabled) || enabled == diagnostic || (enabled != (maintenance is not null))
            || (maintenance is not null && maintenance.AttemptId != disposableAttemptId))
            throw new InvalidOperationException("RUNNER_V9_BLOCKING_EXPLICIT_PATH_REQUIRED");
        if (enabled && configuration.GetValue("LinkageReplay:CaptureBronzeSources", false))
            throw new InvalidOperationException("RUNNER_V9_BLOCKING_ISOLATED_REPLAY_MANIFEST_PENDING");

        return await RunCoreAsync(request, controlledDev: true, ct);
    }

    public Task<ProbabilisticLinkageRunSummary> RunAsync(
        ProbabilisticLinkageRunRequest request,
        CancellationToken ct) =>
        RunCoreAsync(request, controlledDev: false, ct);

    private async Task<ProbabilisticLinkageRunSummary> RunCoreAsync(
        ProbabilisticLinkageRunRequest request,
        bool controlledDev,
        CancellationToken ct)
    {
        ValidateRequest(request);
        // Defense in depth: RunAsync is also callable outside Program.cs.
        // Until the productive V9 adapter is certified, do not let an explicit
        // V9 selection enter the legacy SQL model loader or acquire a pipeline lock.
        // Historical DT-05 REPLAY retains its separate source-run contract.
        if (!controlledDev && request.Mode != LinkageRunType.REPLAY
            && (request.ModelVersion == 9
                || configuration.GetValue<int?>("Linkage:SelectedModelVersion") == 9
                || !string.IsNullOrWhiteSpace(configuration["Linkage:V9SelectionFile"])))
            throw new InvalidOperationException(
                "RUNNER_V9_PRODUCTIVE_ADAPTER_NOT_CERTIFIED: RunAsync V9 exige adaptador de coorte certificado; fallback SQL proibido.");
        // No DEV V9 scorer can be injected into the normal RunAsync entrypoint:
        // an explicitly controlled and isolated entrypoint is required first.
        // The existing TEST_ONLY fixture retains its stricter guards below.
        if (linkage is IV9RunScopedCohortScorer
            && linkage is not IV9NonPublishingFrozenCohortScorer
            && !controlledDev)
            throw new InvalidOperationException(
                "RUNNER_V9_PRODUCTIVE_ADAPTER_NOT_CERTIFIED: V9 DEV scorer requires controlled invocation.");
        if (controlledDev && linkage is not IV9ControlledDevCohortScorer)
            throw new InvalidOperationException("RUNNER_V9_DEV_ADAPTER_NOT_CONFIGURED");
        if (linkage is IV9NonPublishingFrozenCohortScorer)
        {
            // This is an opt-in, bounded TEST fixture, never the productive
            // dispatch or a substitute for full SQL candidate/Gold parity.
            // Refuse publication and every non-test mode BEFORE pipeline lock
            // acquisition, run creation, model read or any SQL write.
            if (request.Publish || request.Mode != LinkageRunType.MODEL_VALIDATION
                || request.ReplaySourceRunId is not null
                || request.PessoaObservacaoId is not null || request.GestorCodigo is not null
                || request.Since is not null || request.MaxRecords is not null || request.ModelVersion != 1)
                throw new InvalidOperationException(
                    "V9 agrupado só admite MODEL_VALIDATION integral, modelo v1 e Publish=false em JornadaHarness.");
            await using var v9GuardConnection = await operationalSql.OpenAsync(ct);
            await using var v9GuardCommand = v9GuardConnection.CreateCommand();
            v9GuardCommand.CommandText = "SELECT DB_NAME();";
            if (!string.Equals((string?)await v9GuardCommand.ExecuteScalarAsync(ct),
                    "JornadaHarness", StringComparison.Ordinal))
                throw new InvalidOperationException(
                    "V9 agrupado TEST não pode processar banco operacional.");
        }
        // A publicação exige a migration SQL de lote. Falhar antes de adquirir a janela
        // exclusiva do corpus evita avaliar milhares de observações sem poder publicar.
        if (request.Publish)
            await EnsureBatchPublicationProcedureAvailableAsync(ct);

        var drainTimeoutSeconds = Math.Max(30,
            configuration.GetValue("PipelineCoordination:CurrentBatchDrainTimeoutSeconds", 900));
        if (controlledDev) DevPhaseObserver?.Invoke("full-lease");
        await using var pipelineLease = await pipelineCoordinator.AcquireExclusiveJobAsync(
            "Jornada.Linkage.Runner",
            TimeSpan.FromSeconds(drainTimeoutSeconds),
            ct);
        using var workCts = CancellationTokenSource.CreateLinkedTokenSource(ct, pipelineLease.LostToken);
        var workCt = workCts.Token;

        var maintenance = controlledDev ? (linkage as V9ControlledDevCohortScorer)?.Maintenance : null;
        if (maintenance is not null)
        {
            // Verify the previous receipt under the existing exclusive lease.
            // Synchronization itself occurs inside the scoring SNAPSHOT.
            await using var db = await operationalSql.OpenAsync(workCt);
            await using var tx = (SqlTransaction)await db.BeginTransactionAsync(IsolationLevel.Serializable, workCt);
            if (controlledDev && request.Mode == LinkageRunType.INCREMENTAL)
            {
                if (await V9DevDeliveryQueue.HeadAsync(db, true, workCt, tx) != request.CorrelationId)
                    throw new InvalidOperationException("RUNNER_V9_QUEUE_HEAD_NOT_READY");
                // The exclusive corpus lease is now ours. Fence only the unfinished run of
                // this same head; its staged results stay in the ledger, unpublished.
                await using var recover = new SqlCommand("""
                    UPDATE identidade.linkage_run SET status='FALHOU', finalizado_em=SYSDATETIMEOFFSET(),
                        erro_resumo='V9_QUEUE_PREVIOUS_EXECUTOR_DISCONNECTED'
                    WHERE correlation_id=@delivery AND modelo_versao=9 AND tipo_run='INCREMENTAL'
                      AND solicitado_por='V9_DEV_QUEUE' AND status IN ('PREPARANDO','EXECUTANDO');
                    """, db, tx);
                recover.Parameters.AddWithValue("@delivery", request.CorrelationId);
                await recover.ExecuteNonQueryAsync(workCt);
            }
            await maintenance.VerifyIntegrityAsync(db, tx, workCt);
            await tx.CommitAsync(workCt);
        }

        var started = DateTimeOffset.UtcNow;
        Dt05HistoricalRunIdentity? replayIdentity = null;
        if (request.Mode == LinkageRunType.REPLAY)
        {
            if (request.ReplaySourceRunId is not Guid source)
                throw new InvalidOperationException("DT-05: REPLAY exige source run imutável; fallback ao estado corrente recusado.");
            replayIdentity = await replaySql.ReadHistoricalRunIdentityAsync(source, workCt);
            if (request.ModelVersion is int requestedVersion && requestedVersion != replayIdentity.ModelVersion)
                throw new InvalidOperationException("DT-05: --model-version diverge do modelo do source run; replay recusado.");
        }
        var model = replayIdentity is not null
            ? await linkage.GetModelByVersionAsync(replayIdentity.ModelVersion, workCt)
            : request.ModelVersion is int version
                ? await linkage.GetModelByVersionAsync(version, workCt)
                : await linkage.GetActiveModelAsync(workCt);
        if (replayIdentity is not null && model.ModelId != replayIdentity.ModelId)
            throw new InvalidOperationException("DT-05: identidade do modelo histórico diverge do source run; replay recusado.");

        if (controlledDev)
        {
            // Validate the model used by the real run/ledger against the
            // file-pinned DEV winner before SQL run creation.
            if (linkage is not IV9ControlledDevCohortScorer devScorer)
                throw new InvalidOperationException("RUNNER_V9_DEV_ADAPTER_NOT_CONFIGURED");
            V9ControlledDevSelection.VerifyRunModelPin(model, devScorer.WinnerSha256);
        }

        if (request.Mode == LinkageRunType.REPLAY)
        {
            if (request.ReplaySourceRunId is not Guid sourceRunId)
                throw new InvalidOperationException("DT-05: REPLAY exige source run imutável; fallback ao estado corrente recusado.");
            if (linkage is not SqlProbabilisticIdentityLinkage sqlLinkage)
                throw new InvalidOperationException("DT-05: implementação de linkage não suporta candidate-state histórico fail-closed.");
            var binding = await replaySql.ReadHistoricalCandidateStateBindingAsync(sourceRunId, workCt);
            var verified = await historicalCandidateStateVerifier.VerifyAsync(binding, workCt);
            sqlLinkage.UseHistoricalCandidates(sourceRunId, verified.Candidates);
            if(model.BlockingContract is not null)
            {
                var blockingBinding=await replaySql.ReadHistoricalBlockingProjectionBindingAsync(sourceRunId,workCt);
                var blocking=await historicalBlockingProjectionVerifier.VerifyAsync(blockingBinding,workCt);
                sqlLinkage.UseHistoricalBlockingProjection(sourceRunId,blocking.Rows);
                logger.LogInformation(
                    "DT-05 historical blocking projection verified. SourceRunId={SourceRunId}; ManifestSha256={ManifestSha256}; Rows={Rows}.",
                    sourceRunId,blocking.ManifestSha256,blocking.RowCount);
            }
            logger.LogInformation(
                "DT-05 historical candidate-state verified. SourceRunId={SourceRunId}; ManifestSha256={ManifestSha256}; Rows={Rows}.",
                sourceRunId, verified.ManifestSha256, verified.RowCount);
        }

        var runId = Guid.NewGuid();
        long eligible = 0;
        long evaluated = 0;
        long resolved = 0;
        long unresolved = 0;
        long conflicts = 0;
        long noCandidateInBlock = 0;
        long afterObservationId = 0;

        try
        {
            if (controlledDev) DevPhaseObserver?.Invoke("full-freeze-universe");
            var universe = await CreateRunAndMaterializeUniverseAsync(runId, model, request, started, workCt);
            eligible = universe.Eligible;
            // DT-05: pin the entire visible candidate corpus, not only selected run items.
            // This is opt-in until the immutable NAS manifest and replay verification are gated.
            if (request.Mode != LinkageRunType.REPLAY
                && configuration.GetValue("LinkageReplay:CaptureBronzeSources", false))
            {
                // DT-05 Marco B: nenhuma decisão pode ser pontuada antes de o universo lógico,
                // as fontes físicas e as versões executáveis estarem vinculados de forma imutável.
                await CaptureBronzeSourcesAsync(runId, workCt);
                await replaySql.CaptureGovernanceStateAsync(runId, workCt);
                var preparation = await replaySql.ReadPreparationAsync(runId, workCt);
                var inputSnapshotId = Dt05ReplayManifestPublisher.ComputeInputSnapshotId(
                    preparation.HighWatermark, preparation.ObservationIds);
                var ruleSetVersion = model.BlockingContract?.RuleSetVersion
                    ?? throw new InvalidOperationException(
                        "DT-05: modelo sem ruleset versionado não pode publicar manifesto de replay.");
                var projection = model.BlockingContract
                    ?? throw new InvalidOperationException(
                        "DT-05: modelo sem contrato de projeção não pode publicar manifesto de replay.");
                PersonResolutionProjectionContract.ValidateSupported(
                    projection.ProjectionSchemaVersion, projection.ProjectionFingerprintSha256);
                if (string.IsNullOrWhiteSpace(projection.ProjectionSchemaVersion)
                    || string.IsNullOrWhiteSpace(projection.ProjectionFingerprintSha256))
                    throw new InvalidOperationException(
                        "DT-05: modelo sem identidade exata da projeção não pode publicar manifesto de replay.");
                var identity = new Dt05ReplayManifestIdentity(
                    model.AlgorithmVersion,
                    ruleSetVersion,
                    $"modelo:{model.ModelId:D}:v{model.Version}",
                    inputSnapshotId,
                    IdentityComparison.NormalizationVersion,
                    PersonResolutionContractCatalog.CatalogVersion,
                    projection.ProjectionSchemaVersion,
                    projection.ProjectionFingerprintSha256,
                    preparation.CandidateReferenceCount,
                    preparation.CandidateSetSha256,
                    preparation.GovernanceEventHighWatermark);
                var candidateState = await candidateStateSnapshotPublisher.CaptureAsync(
                    runId, preparation, identity, workCt);
                logger.LogInformation(
                    "DT-05 candidate-state frozen before scoring. RunId={RunId}; ManifestSha256={ManifestSha256}; Rows={Rows}.",
                    runId, candidateState.ManifestSha256, candidateState.RowCount);
                var blockingProjection = await blockingProjectionSnapshotPublisher.CaptureAsync(runId, identity, workCt);
                logger.LogInformation(
                    "DT-05 blocking projection frozen before scoring. RunId={RunId}; ManifestSha256={ManifestSha256}; Rows={Rows}.",
                    runId, blockingProjection.ManifestSha256, blockingProjection.RowCount);
                var manifest = await replayManifestPublisher.PublishAsync(
                    runId, preparation.Pins, identity, workCt);
                await replaySql.RegisterAsync(
                    runId, manifest.LogicalPath, manifest.ManifestSha256,
                    manifest.BronzeSetSha256, identity, candidateState, blockingProjection, workCt);
                logger.LogInformation(
                    "DT-05 replay manifest bound before scoring. RunId={RunId}; ManifestSha256={ManifestSha256}; InputSnapshotId={InputSnapshotId}.",
                    runId, manifest.ManifestSha256, inputSnapshotId);
            }

            if (request.Mode == LinkageRunType.INCREMENTAL
                && universe.FreshPending + universe.Reevaluated != universe.Eligible)
                throw new InvalidOperationException(
                    $"Métricas do universo incremental inconsistentes: elegíveis={universe.Eligible}, fresh={universe.FreshPending}, reavaliados={universe.Reevaluated}.");

            if (linkage is IV9RunScopedCohortScorer v9Grouped)
            {
                if (linkage is IV9NonPublishingFrozenCohortScorer
                    && eligible is < 2 or > V9PinnedSyntheticGraphCohortRunScorer.MaximumSyntheticObservations)
                    throw new InvalidDataException("Universo V9 sintético fora do limite 2..512; nenhuma decisão será avaliada.");
                if (eligible > int.MaxValue)
                    throw new InvalidDataException("Universo V9 excede o limite de indexação por run.");
                if (controlledDev) DevPhaseObserver?.Invoke("full-read-frozen");
                var frozen = new List<V9FrozenRunObservation>((int)eligible);
                long frozenAfterId = 0;
                while (frozen.Count < eligible)
                {
                    workCt.ThrowIfCancellationRequested();
                    var take = (int)Math.Min(request.BatchSize, eligible - frozen.Count);
                    var batch = await ReadBatchAsync(runId, frozenAfterId, take, workCt);
                    if (batch.Count == 0 || batch.Count > take)
                        throw new InvalidDataException("Materialização antecipada de coorte V9 incompleta.");
                    foreach (var row in batch)
                    {
                        if (row.PessoaObservacaoId <= frozenAfterId)
                            throw new InvalidDataException("Coorte V9 contém página repetida ou fora de ordem.");
                        frozen.Add(new(row.PessoaObservacaoId, row.Observation));
                        frozenAfterId = row.PessoaObservacaoId;
                    }
                }
                if (frozen.Count != eligible)
                    throw new InvalidDataException("Coorte V9 não reconciliou o universo congelado.");
                // Prepare ALL global FS/complete-link groups once. Only then may
                // RunAsync persist the first SQL batch. Never group by page.
                if (controlledDev) DevPhaseObserver?.Invoke("full-prepare");
                await v9Grouped.PrepareAsync(runId, model, frozen, workCt);
            }

            if (controlledDev) DevPhaseObserver?.Invoke("full-persist-batches");
            while (evaluated < eligible)
            {
                workCt.ThrowIfCancellationRequested();
                var remaining = eligible - evaluated;
                var take = (int)Math.Min(request.BatchSize, remaining);
                var batch = await ReadBatchAsync(
                    runId, afterObservationId, take, workCt);

                if (batch.Count == 0)
                    break;

                var decisions = await ScoreBatchAsync(runId, batch, model, request.MaxParallelism, workCt);
                var batchResolved = decisions.LongCount(x => x.Decision.Status == ResolutionStatus.RESOLVIDO);
                var batchConflicts = decisions.LongCount(x => x.Decision.Status == ResolutionStatus.CONFLITO);
                var batchUnresolved = decisions.Count - batchResolved - batchConflicts;
                var batchNoCandidate = decisions.LongCount(x =>
                    x.Decision.Status == ResolutionStatus.NAO_RESOLVIDO &&
                    IsNoCandidateReason(x.Decision.Motivo));
                var batchLastId = batch[batch.Count - 1].PessoaObservacaoId;

                await PersistBatchAsync(
                    runId, model, decisions,
                    batchResolved, batchUnresolved, batchConflicts, batchNoCandidate, batchLastId, workCt);

                evaluated += decisions.Count;
                resolved += batchResolved;
                unresolved += batchUnresolved;
                conflicts += batchConflicts;
                noCandidateInBlock += batchNoCandidate;
                afterObservationId = batchLastId;

                logger.LogInformation(
                    "Linkage run {RunId}: {Evaluated}/{Eligible} avaliados; modelo v{ModelVersion}.",
                    runId, evaluated, eligible, model.Version);
            }

            // O universo é uma lista imutável de IDs em linkage_run_item. Se algum item não produzir
            // exatamente um resultado, não publicamos silenciosamente uma execução incompleta.
            if (evaluated != eligible)
                throw new InvalidOperationException(
                    $"Execução incompleta: elegíveis={eligible}, avaliados={evaluated}. O run não será publicado.");

            var finished = DateTimeOffset.UtcNow;
            if (controlledDev) DevPhaseObserver?.Invoke("full-publication");
            var status = request.Publish
                ? await PublishAsync(runId, eligible, evaluated, finished, workCt, maintenance,
                    controlledDev && request.Mode == LinkageRunType.INCREMENTAL ? request.CorrelationId : null)
                : await CompleteWithoutPublicationAsync(runId, eligible, evaluated, finished, workCt);

            var publishedAt = status == LinkageRunStatus.PUBLICADO ? finished : (DateTimeOffset?)null;
            logger.LogInformation(
                "Linkage concluído. RunId={RunId}; ModeloId={ModelId}; ModeloVersao={ModelVersion}; Status={Status}; " +
                "Avaliados={Evaluated}; Resolvidos={Resolved}; NaoResolvidos={Unresolved}; Conflitos={Conflicts}; SemCandidatoBloco={NoCandidate}; " +
                "FreshPending={FreshPending}; Reavaliados={Reevaluated}",
                runId, model.ModelId, model.Version, status, evaluated, resolved, unresolved, conflicts, noCandidateInBlock,
                universe.FreshPending, universe.Reevaluated);

            return new ProbabilisticLinkageRunSummary(
                runId, model.ModelId, model.Version, status, eligible, evaluated,
                resolved, unresolved, conflicts, noCandidateInBlock, started, finished, publishedAt)
            {
                FreshPending = universe.FreshPending,
                Reavaliados = universe.Reevaluated
            };
        }
        catch (OperationCanceledException) when (pipelineLease.IsLost)
        {
            await MarkTerminalAsync(runId, LinkageRunStatus.FALHOU, DateTimeOffset.UtcNow, "PIPELINE_COORDINATION_LOST", CancellationToken.None);
            throw new InvalidOperationException(
                $"Sessão coordenadora do pipeline foi perdida durante o linkage (SPID={pipelineLease.SessionId}); run abortado fail-closed.");
        }
        catch (OperationCanceledException) when (ct.IsCancellationRequested)
        {
            await MarkTerminalAsync(runId, LinkageRunStatus.CANCELADO, DateTimeOffset.UtcNow, "CANCELADO", CancellationToken.None);
            throw;
        }
        catch (Exception ex)
        {
            await MarkTerminalAsync(
                runId, LinkageRunStatus.FALHOU, DateTimeOffset.UtcNow,
                ex.Message.Length <= 200 ? ex.Message : ex.Message[..200], CancellationToken.None);
            throw;
        }
    }

    private async Task CaptureBronzeSourcesAsync(Guid runId, CancellationToken ct)
    {
        await using var connection = await operationalSql.OpenAsync(ct);
        await using var command = new SqlCommand(
            "EXEC identidade.sp_capturar_fontes_bronze_linkage @linkage_run_id;",
            connection)
        {
            CommandTimeout = Math.Max(30, configuration.GetValue(
                "LinkageReplay:CaptureCommandTimeoutSeconds", 3600))
        };
        command.Parameters.Add("@linkage_run_id", SqlDbType.UniqueIdentifier).Value = runId;
        await command.ExecuteNonQueryAsync(ct);
        logger.LogInformation("DT-05 Bronze source pins captured for run {RunId}.", runId);
    }

    private async Task EnsureBatchPublicationProcedureAvailableAsync(CancellationToken ct)
    {
        await using var connection = await operationalSql.OpenAsync(ct);
        await using var command = new SqlCommand(
            "SELECT CASE WHEN OBJECT_ID(N'identidade.sp_publicar_resolucao_progressiva_linkage_lote', N'P') IS NULL OR OBJECT_ID(N'identidade.sp_registrar_transicoes_linkage_run', N'P') IS NULL THEN 0 ELSE 1 END;",
            connection);
        var available = Convert.ToInt32(
            await command.ExecuteScalarAsync(ct), System.Globalization.CultureInfo.InvariantCulture);
        if (available != 1)
            throw new InvalidOperationException(
                "DT-10/DT-05: procedure de publicação progressiva ou de transições semânticas ausente. " +
                "Aplicar a migration SQL canônica antes de executar linkage com publicação.");
    }

    private async Task<IReadOnlyList<ScoredRow>> ScoreBatchAsync(
        Guid runId,
        IReadOnlyList<PendingRow> batch,
        ProbabilisticLinkageModelRef model,
        int maxParallelism,
        CancellationToken ct)
    {
        var bag = new ConcurrentBag<ScoredRow>();
        await Parallel.ForEachAsync(
            batch,
            new ParallelOptions { MaxDegreeOfParallelism = maxParallelism, CancellationToken = ct },
            async (row, token) =>
            {
                var decision = linkage is IV9RunScopedCohortScorer v9
                    ? await v9.ResolvePreparedAsync(runId, row.PessoaObservacaoId, row.Observation, model.ModelId, token)
                    : await linkage.ResolveWithoutCpfAsync(row.Observation, model.ModelId, token);
                if (decision.ModeloId != model.ModelId)
                    throw new InvalidOperationException("Uma execução de linkage não pode misturar versões de modelo.");
                bag.Add(new ScoredRow(row.PessoaObservacaoId, decision));
            });

        return bag.OrderBy(x => x.PessoaObservacaoId).ToArray();
    }

    private async Task<MaterializedRunUniverse> CreateRunAndMaterializeUniverseAsync(
        Guid runId,
        ProbabilisticLinkageModelRef model,
        ProbabilisticLinkageRunRequest request,
        DateTimeOffset started,
        CancellationToken ct)
    {
        await using var connection = await operationalSql.OpenAsync(ct);

        var materializeCommandTimeoutSeconds = Math.Max(
            30,
            configuration.GetValue("ProbabilisticLinkage:FreezeUniverseCommandTimeoutSeconds", 900));

        // O corpus está imóvel porque o Runner segura Jornada.Pipeline.Corpus em sessão dedicada.
        // A transação abaixo é curta e serve apenas para tornar a criação do run + lista de IDs atômica.
        await using var transaction = (SqlTransaction)await connection.BeginTransactionAsync(
            IsolationLevel.ReadCommitted,
            ct);
        try
        {
            var command = new SqlCommand(
                $"""
                DECLARE @lock_result INT;
                EXEC @lock_result = sys.sp_getapplock
                    @Resource='Jornada.Linkage.Runner.Start',
                    @LockMode='Exclusive',
                    @LockOwner='Transaction',
                    @LockTimeout=60000;
                IF @lock_result < 0
                    THROW 51100, 'Não foi possível obter lock para iniciar o linkage.', 1;

                IF EXISTS (SELECT 1 FROM identidade.linkage_run
                           WHERE status IN('PREPARANDO','EXECUTANDO'))
                    THROW 51101, 'Já existe um linkage_run em execução.', 1;

                DECLARE @high_watermark BIGINT = (SELECT ISNULL(MAX(pessoa_observacao_id),0) FROM silver.pessoa_observacao);

                INSERT identidade.linkage_run(
                    linkage_run_id,modelo_id,modelo_versao,tipo_run,status,
                    pessoa_observacao_id_filtro,gestor_codigo_filtro,desde_filtro,
                    limite_solicitado,escopo_json,batch_size,max_parallelism,
                    pessoa_observacao_id_high_watermark,registros_elegiveis,
                    avaliados,resolvidos,nao_resolvidos,conflitos,sem_candidato_no_bloco,
                    solicitado_por,motivo,correlation_id,iniciado_em)
                VALUES(
                    @run_id,@modelo_id,@modelo_versao,@tipo_run,'PREPARANDO',
                    @obs,@gestor,@desde,@limite,@escopo,@batch_size,@parallelism,
                    @high_watermark,0,0,0,0,0,0,@solicitado_por,@motivo,@correlation_id,@inicio);

                DECLARE @top_limit BIGINT = COALESCE(@limite,2147483647);
                IF @tipo_run=N'REPLAY'
                BEGIN
                    IF @replay_source_run_id IS NULL
                        THROW 51988, 'DT-05: REPLAY sem source run.', 1;
                    INSERT identidade.linkage_run_item(linkage_run_id,pessoa_observacao_id)
                    SELECT @run_id,li.pessoa_observacao_id
                    FROM identidade.linkage_run_item li
                    WHERE li.linkage_run_id=@replay_source_run_id
                    ORDER BY li.pessoa_observacao_id;
                    IF @limite IS NOT NULL OR @obs IS NOT NULL OR @gestor IS NOT NULL OR @desde IS NOT NULL
                        THROW 51989, 'DT-05: REPLAY histórico não aceita filtros que alterem o universo do source run.', 1;
                END
                ELSE
                BEGIN
                    INSERT identidade.linkage_run_item(linkage_run_id,pessoa_observacao_id)
                    SELECT @run_id,x.pessoa_observacao_id
                    FROM (
                        SELECT TOP (@top_limit) po.pessoa_observacao_id
                        {EligibleFromWhereSql()}
                        ORDER BY po.pessoa_observacao_id
                    ) x;
                END;

                DECLARE @elegiveis BIGINT = (SELECT COUNT_BIG(*) FROM identidade.linkage_run_item WHERE linkage_run_id=@run_id);
                DECLARE @reavaliados BIGINT=0;
                DECLARE @fresh_pendentes BIGINT=0;

                IF @tipo_run=N'INCREMENTAL'
                BEGIN
                    SELECT @reavaliados=COUNT_BIG(*)
                    FROM identidade.linkage_run_item li
                    JOIN identidade.v_vinculo_corrente vc
                      ON vc.pessoa_observacao_id=li.pessoa_observacao_id
                    WHERE li.linkage_run_id=@run_id
                      AND vc.status IN(N'NAO_RESOLVIDO',N'CONFLITO');

                    SET @fresh_pendentes=@elegiveis-@reavaliados;
                END;

                IF @capturar_vigencia=1
                    EXEC identidade.sp_capturar_vigencia_cadastral_linkage @run=@run_id,@replay_de=@replay_source_run_id;

                UPDATE identidade.linkage_run
                SET status='EXECUTANDO', registros_elegiveis=@elegiveis,
                    fresh_pending=CASE WHEN @tipo_run=N'INCREMENTAL' THEN @fresh_pendentes ELSE NULL END,
                    reavaliados=CASE WHEN @tipo_run=N'INCREMENTAL' THEN @reavaliados ELSE NULL END
                WHERE linkage_run_id=@run_id AND status='PREPARANDO';

                SELECT @high_watermark,@elegiveis,@fresh_pendentes,@reavaliados;
                """,
                connection, transaction)
            {
                CommandTimeout = materializeCommandTimeoutSeconds
            };
            command.Parameters.Add("@run_id", SqlDbType.UniqueIdentifier).Value = runId;
            command.Parameters.Add("@modelo_id", SqlDbType.UniqueIdentifier).Value = model.ModelId;
            command.Parameters.Add("@modelo_versao", SqlDbType.Int).Value = model.Version;
            command.Parameters.Add("@tipo_run", SqlDbType.NVarChar, 30).Value = request.Mode.ToString();
            command.Parameters.Add("@obs", SqlDbType.BigInt).Value = (object?)request.PessoaObservacaoId ?? DBNull.Value;
            command.Parameters.Add("@gestor", SqlDbType.NVarChar, 30).Value = (object?)request.GestorCodigo ?? DBNull.Value;
            command.Parameters.Add("@desde", SqlDbType.DateTimeOffset).Value = (object?)request.Since ?? DBNull.Value;
            command.Parameters.Add("@limite", SqlDbType.BigInt).Value = (object?)request.MaxRecords ?? DBNull.Value;
            command.Parameters.Add("@escopo", SqlDbType.NVarChar, -1).Value = BuildScopeJson(request, model);
            command.Parameters.Add("@batch_size", SqlDbType.Int).Value = request.BatchSize;
            command.Parameters.Add("@parallelism", SqlDbType.Int).Value = request.MaxParallelism;
            command.Parameters.Add("@solicitado_por", SqlDbType.NVarChar, 120).Value = (object?)request.RequestedBy ?? DBNull.Value;
            command.Parameters.Add("@motivo", SqlDbType.NVarChar, 400).Value = (object?)request.Reason ?? DBNull.Value;
            command.Parameters.Add("@correlation_id", SqlDbType.UniqueIdentifier).Value = request.CorrelationId;
            command.Parameters.Add("@inicio", SqlDbType.DateTimeOffset).Value = started;
            command.Parameters.Add("@pessoa_observacao_id", SqlDbType.BigInt).Value = (object?)request.PessoaObservacaoId ?? DBNull.Value;
            command.Parameters.Add("@gestor_codigo", SqlDbType.NVarChar, 30).Value = (object?)request.GestorCodigo ?? DBNull.Value;
            command.Parameters.Add("@mode", SqlDbType.NVarChar, 30).Value = request.Mode.ToString();
            command.Parameters.Add("@capturar_vigencia", SqlDbType.Bit).Value =
                request.Publish || request.Mode == LinkageRunType.REPLAY;
            command.Parameters.Add("@replay_source_run_id", SqlDbType.UniqueIdentifier).Value =
                (object?)request.ReplaySourceRunId ?? DBNull.Value;

            await using var reader = await command.ExecuteReaderAsync(ct);
            if (!await reader.ReadAsync(ct))
                throw new InvalidOperationException("Falha ao materializar universo do linkage_run.");
            var materialized = new MaterializedRunUniverse(
                reader.GetInt64(0),
                reader.GetInt64(1),
                reader.GetInt64(2),
                reader.GetInt64(3));
            await reader.CloseAsync();
            await transaction.CommitAsync(ct);
            return materialized;
        }
        catch (SqlException ex) when (ex.Number == -2)
        {
            await transaction.RollbackAsync(CancellationToken.None);
            logger.LogWarning(
                ex,
                "Materialização do universo excedeu {TimeoutSeconds}s; o run não iniciou e pode ser reagendado.",
                materializeCommandTimeoutSeconds);
            throw new TimeoutException(
                $"O comando de materialização do universo excedeu {materializeCommandTimeoutSeconds}s. " +
                "O run não iniciou; verifique carga/índices e calibre o timeout homologado antes de reagendar.",
                ex);
        }
        catch
        {
            await transaction.RollbackAsync(CancellationToken.None);
            throw;
        }
    }

    private async Task<IReadOnlyList<PendingRow>> ReadBatchAsync(
        Guid runId,
        long afterObservationId,
        int take,
        CancellationToken ct)
    {
        await using var connection = await operationalSql.OpenAsync(ct);
        var eligibleAttributes = PersonResolutionContractCatalog.EligibleTransversal
            .Select(static field => field.Code)
            .OrderBy(static code => code, StringComparer.Ordinal)
            .ToArray();
        var eligibleParameters = eligibleAttributes
            .Select((_, index) => $"@eligible_attr_{index}")
            .ToArray();
        if (eligibleParameters.Length == 0)
            throw new InvalidOperationException("O contrato de resolução não possui atributos transversais elegíveis para o runtime.");

        var command = new SqlCommand(
            $"""
            SELECT TOP (@take)
                po.pessoa_observacao_id, po.cpf, po.cpf_ausente_motivo,
                po.nome_completo, po.data_nascimento, po.nome_mae,
                (
                    SELECT pa.atributo_codigo AS [AttributeCode], pa.valor AS [Value]
                    FROM silver.pessoa_atributo_observacao pa
                    WHERE pa.pessoa_observacao_id=po.pessoa_observacao_id
                      AND pa.atributo_codigo IN ({string.Join(",", eligibleParameters)})
                    ORDER BY pa.atributo_codigo,pa.atributo_instancia_chave,pa.pessoa_atributo_observacao_id
                    FOR JSON PATH
                ) AS resolution_attributes_json
            FROM identidade.linkage_run_item ri
            JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=ri.pessoa_observacao_id
            WHERE ri.linkage_run_id=@run_id
              AND po.pessoa_observacao_id > @after_id
              AND NOT EXISTS (
                    SELECT 1 FROM identidade.linkage_resultado x
                    WHERE x.linkage_run_id=@run_id
                      AND x.pessoa_observacao_id=po.pessoa_observacao_id)
            ORDER BY po.pessoa_observacao_id;
            """,
            connection)
        {
            CommandTimeout = Math.Max(1, configuration.GetValue("ProbabilisticLinkage:CommandTimeoutSeconds", 900))
        };

        command.Parameters.Add("@take", SqlDbType.Int).Value = take;
        command.Parameters.Add("@after_id", SqlDbType.BigInt).Value = afterObservationId;
        command.Parameters.Add("@run_id", SqlDbType.UniqueIdentifier).Value = runId;
        for (var index = 0; index < eligibleAttributes.Length; index++)
            command.Parameters.Add(eligibleParameters[index], SqlDbType.NVarChar, 80).Value = eligibleAttributes[index];

        var result = new List<PendingRow>(take);
        await using var reader = await command.ExecuteReaderAsync(CommandBehavior.SequentialAccess, ct);
        while (await reader.ReadAsync(ct))
        {
            var pessoaObservacaoId = reader.GetInt64(0);
            var cpf = reader.IsDBNull(1) ? null : reader.GetString(1);
            var cpfAusenteMotivo = reader.IsDBNull(2) ? null : reader.GetString(2);
            var nomeCompleto = reader.IsDBNull(3) ? null : reader.GetString(3);
            DateOnly? dataNascimento = reader.IsDBNull(4) ? null : DateOnly.FromDateTime(reader.GetDateTime(4));
            var nomeMae = reader.IsDBNull(5) ? null : reader.GetString(5);
            var attributes = reader.IsDBNull(6)
                ? Array.Empty<IdentityResolutionAttributeValue>()
                : JsonSerializer.Deserialize<IdentityResolutionAttributeValue[]>(reader.GetString(6))
                    ?? Array.Empty<IdentityResolutionAttributeValue>();

            result.Add(new PendingRow(
                pessoaObservacaoId,
                new IdentityObservation(
                    cpf,
                    cpfAusenteMotivo,
                    nomeCompleto,
                    dataNascimento,
                    nomeMae,
                    attributes)));
        }
        return result;
    }

    internal static string EligibleFromWhereSql() =>
        """
        FROM silver.pessoa_observacao po
        JOIN ref.gestor g ON g.gestor_id=po.gestor_id
        LEFT JOIN identidade.v_vinculo_corrente vc
          ON vc.pessoa_observacao_id=po.pessoa_observacao_id
        WHERE po.cpf IS NULL
          AND po.pessoa_observacao_id <= @high_watermark
          AND (@pessoa_observacao_id IS NULL OR po.pessoa_observacao_id=@pessoa_observacao_id)
          AND (@gestor_codigo IS NULL OR g.codigo=@gestor_codigo)
          AND (@desde IS NULL OR po.source_as_of>=@desde)
          AND (
                @mode IN('FULL','MODEL_VALIDATION')
                OR (@mode='REPLAY' AND (vc.status IN('NAO_RESOLVIDO','CONFLITO') OR vc.metodo_resolucao='PENDENTE_PROBABILISTICO'))
                OR (@mode='INCREMENTAL' AND (
                    vc.pessoa_observacao_id IS NULL
                    OR vc.status IN('NAO_RESOLVIDO','CONFLITO')
                    OR vc.metodo_resolucao='PENDENTE_PROBABILISTICO'))
                OR (@mode='ON_DEMAND' AND (
                    @pessoa_observacao_id IS NOT NULL
                    OR vc.pessoa_observacao_id IS NULL
                    OR vc.status IN('NAO_RESOLVIDO','CONFLITO')
                    OR vc.metodo_resolucao='PENDENTE_PROBABILISTICO'))
              )
        """;

    internal static string PublicationIntegrityGuardSql() =>
        """
        DECLARE @run_modelo_id UNIQUEIDENTIFIER,
                @run_modelo_versao INT,
                @run_elegiveis BIGINT,
                @run_high_watermark BIGINT,
                @itens BIGINT;

        SELECT @run_modelo_id=modelo_id,
               @run_modelo_versao=modelo_versao,
               @run_elegiveis=registros_elegiveis,
               @run_high_watermark=pessoa_observacao_id_high_watermark
        FROM identidade.linkage_run WITH (UPDLOCK,HOLDLOCK)
        WHERE linkage_run_id=@run_id;

        SELECT @itens=COUNT_BIG(*)
        FROM identidade.linkage_run_item WITH (HOLDLOCK)
        WHERE linkage_run_id=@run_id;

        IF @run_elegiveis IS NULL OR @run_elegiveis<>@elegiveis OR @itens<>@elegiveis
            THROW 51108, 'Universo materializado diverge do cabeçalho/execução; publicação recusada.', 1;

        IF EXISTS (
            SELECT 1
            FROM identidade.linkage_resultado r WITH (HOLDLOCK)
            WHERE r.linkage_run_id=@run_id
              AND (r.modelo_id<>@run_modelo_id OR r.modelo_versao<>@run_modelo_versao)
        )
            THROW 51109, 'Resultados misturam modelo/versão diferentes do linkage_run; publicação recusada.', 1;

        IF EXISTS (
            SELECT 1
            FROM identidade.linkage_resultado r WITH (HOLDLOCK)
            WHERE r.linkage_run_id=@run_id
              AND NOT EXISTS (
                    SELECT 1
                    FROM identidade.linkage_run_item i WITH (HOLDLOCK)
                    WHERE i.linkage_run_id=r.linkage_run_id
                      AND i.pessoa_observacao_id=r.pessoa_observacao_id)
        )
            THROW 51110, 'Resultado fora do universo materializado do linkage_run; publicação recusada.', 1;
        """;

    internal static string ProgressivePublicationSql() =>
        """
        -- Only a physically isolated Gold TRAIN harness may materialize a
        -- lower-band proposal. A scorer reason is never authorization alone.
        DECLARE @experimental_lower_harness bit=0;
        IF DB_NAME()=N'JornadaHarness'
           AND COALESCE(TRY_CONVERT(int,SERVERPROPERTY(N'IsLocalDB')),0)=1
           AND EXISTS (SELECT 1 FROM sys.extended_properties
                       WHERE class=0 AND name=N'Jornada.EnvironmentProfile'
                         AND CONVERT(nvarchar(200),value)=N'Development')
           AND EXISTS (SELECT 1 FROM sys.extended_properties
                       WHERE class=0 AND name=N'Jornada.V9.ExperimentalHarness'
                         AND CONVERT(nvarchar(200),value)=N'PINNED_FIT_PREVIEW_NO_ACTIVATION')
            SET @experimental_lower_harness=1;
        IF @experimental_lower_harness=0
           AND EXISTS (SELECT 1 FROM identidade.linkage_resultado
                       WHERE linkage_run_id=@run_id
                         AND motivo=N'LIMIAR_INFERIOR_GOLD_TRAIN_EXPERIMENTAL')
            THROW 51822,'Limiar inferior experimental recusado fora do harness Gold TRAIN.',1;

        -- A no-candidate label is not evidence of an empty candidate set.
        -- Reject contradictory persisted evidence BEFORE deriving the
        -- publication decision or invoking the DT-10 batch procedure.
        -- This mirrors THROW 51835 in the governed DT-10 candidate (#1199).
        IF EXISTS(
            SELECT 1
            FROM identidade.linkage_resultado r WITH(UPDLOCK,HOLDLOCK)
            WHERE r.linkage_run_id=@run_id
              AND r.status=N'NAO_RESOLVIDO'
              AND r.motivo LIKE N'SEM[_]CANDIDATO[_]%'
              AND (r.melhor_candidato_uuid IS NOT NULL
                   OR r.segundo_candidato_uuid IS NOT NULL
                   OR r.pessoa_uuid_resolvido IS NOT NULL))
            THROW 51835, 'SEM_CANDIDATO contradiz candidatos persistidos; publicacao recusada.',1;
        DECLARE @politica_publicacao NVARCHAR(120)=N'LINKAGE_PROGRESSIVE_PUBLICATION_V1';
        DECLARE @universo_publicacao NVARCHAR(255)=CONCAT(
            N'LINKAGE_RUN:',CONVERT(NVARCHAR(36),@run_id),
            N';HW:',CONVERT(NVARCHAR(30),@run_high_watermark),
            N';ELIGIVEIS:',CONVERT(NVARCHAR(30),@run_elegiveis));

        IF EXISTS(
            SELECT 1
            FROM identidade.linkage_resultado r WITH(HOLDLOCK)
            JOIN silver.pessoa_observacao po WITH(HOLDLOCK)
              ON po.pessoa_observacao_id=r.pessoa_observacao_id
            LEFT JOIN identidade.pessoa_origem_progressiva p WITH(HOLDLOCK)
              ON p.pessoa_origem_id=po.pessoa_origem_id
            WHERE r.linkage_run_id=@run_id
              AND po.pessoa_origem_id IS NOT NULL
              AND p.pessoa_origem_id IS NULL)
            THROW 51819, 'Origem persistente sem initial_uuid; publicação progressiva recusada.', 1;

        ;WITH contexto AS (
            SELECT r.linkage_resultado_id,
                   r.pessoa_observacao_id,
                   r.status AS raw_status,
                   r.motivo AS raw_motivo,
                   r.pessoa_uuid_resolvido AS raw_uuid,
                   po.pessoa_origem_id,
                   p.initial_uuid,
                   p.canonical_uuid,
                   p.estado AS estado_progressivo,
                   p.ultimo_destino_externo_uuid,
                   protegido.metodo_resolucao AS metodo_protegido,
                   protegido.status AS status_protegido,
                   CASE WHEN r.pessoa_uuid_resolvido IS NOT NULL AND (
                        EXISTS(SELECT 1 FROM identidade.cpf_ancora a WITH(HOLDLOCK)
                               WHERE a.pessoa_uuid=r.pessoa_uuid_resolvido)
                        OR EXISTS(SELECT 1 FROM identidade.pessoa_origem_progressiva px WITH(HOLDLOCK)
                                  WHERE px.estado=N'REFERENCIA' AND px.canonical_uuid=r.pessoa_uuid_resolvido)
                        OR EXISTS(SELECT 1 FROM identidade.vinculo_fonte vx WITH(HOLDLOCK)
                                  WHERE vx.ativo=1 AND vx.status=N'RESOLVIDO'
                                    AND vx.pessoa_uuid=r.pessoa_uuid_resolvido
                                    AND vx.metodo_resolucao IN(
                                      N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',N'CORRECAO_GOVERNADA'))
                   ) THEN 1 ELSE 0 END AS destino_estabelecido
            FROM identidade.linkage_resultado r WITH(UPDLOCK,HOLDLOCK)
            JOIN silver.pessoa_observacao po WITH(HOLDLOCK)
              ON po.pessoa_observacao_id=r.pessoa_observacao_id
            LEFT JOIN identidade.pessoa_origem_progressiva p WITH(HOLDLOCK)
              ON p.pessoa_origem_id=po.pessoa_origem_id
            OUTER APPLY(
                SELECT TOP(1) vf.metodo_resolucao,vf.status,vf.pessoa_uuid
                FROM identidade.vinculo_fonte vf WITH(HOLDLOCK)
                WHERE vf.pessoa_observacao_id=r.pessoa_observacao_id
                  AND vf.ativo=1
                  AND vf.metodo_resolucao IN(
                    N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',
                    N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO')
                ORDER BY vf.vinculo_id DESC
            ) protegido
            WHERE r.linkage_run_id=@run_id
        )
        UPDATE r
           SET resultado_publicacao=
               CASE
                 WHEN c.metodo_protegido IS NOT NULL THEN N'INDEFINIDA'
                 WHEN c.estado_progressivo=N'REFERENCIA' AND c.canonical_uuid IS NOT NULL THEN N'ASSOCIACAO_EXISTENTE'
                 WHEN c.raw_status=N'RESOLVIDO' AND c.destino_estabelecido=1 THEN N'ASSOCIACAO_EXISTENTE'
                 WHEN c.raw_status=N'NAO_RESOLVIDO'
                      AND (c.raw_motivo LIKE N'SEM[_]CANDIDATO[_]%' OR (c.raw_motivo=N'LIMIAR_INFERIOR_GOLD_TRAIN_EXPERIMENTAL' AND @experimental_lower_harness=1))
                      AND c.pessoa_origem_id IS NOT NULL
                      AND c.initial_uuid IS NOT NULL
                      AND c.ultimo_destino_externo_uuid IS NULL THEN N'NOVA_IDENTIDADE'
                 ELSE N'INDEFINIDA'
               END,
               pessoa_uuid_publicado=
               CASE
                 WHEN c.metodo_protegido IS NOT NULL THEN NULL
                 WHEN c.estado_progressivo=N'REFERENCIA' AND c.canonical_uuid IS NOT NULL THEN c.canonical_uuid
                 WHEN c.raw_status=N'RESOLVIDO' AND c.destino_estabelecido=1 THEN c.raw_uuid
                 WHEN c.raw_status=N'NAO_RESOLVIDO'
                      AND (c.raw_motivo LIKE N'SEM[_]CANDIDATO[_]%' OR (c.raw_motivo=N'LIMIAR_INFERIOR_GOLD_TRAIN_EXPERIMENTAL' AND @experimental_lower_harness=1))
                      AND c.pessoa_origem_id IS NOT NULL
                      AND c.initial_uuid IS NOT NULL
                      AND c.ultimo_destino_externo_uuid IS NULL THEN c.initial_uuid
                 ELSE NULL
               END,
               status_publicacao=
               CASE
                 WHEN c.metodo_protegido IS NOT NULL
                    THEN CASE WHEN c.status_protegido=N'CONFLITO' THEN N'CONFLITO' ELSE N'NAO_RESOLVIDO' END
                 WHEN c.estado_progressivo=N'REFERENCIA' AND c.canonical_uuid IS NOT NULL THEN N'RESOLVIDO'
                 WHEN c.raw_status=N'RESOLVIDO' AND c.destino_estabelecido=1 THEN N'RESOLVIDO'
                 WHEN c.raw_status=N'NAO_RESOLVIDO'
                      AND (c.raw_motivo LIKE N'SEM[_]CANDIDATO[_]%' OR (c.raw_motivo=N'LIMIAR_INFERIOR_GOLD_TRAIN_EXPERIMENTAL' AND @experimental_lower_harness=1))
                      AND c.pessoa_origem_id IS NOT NULL
                      AND c.initial_uuid IS NOT NULL
                      AND c.ultimo_destino_externo_uuid IS NULL THEN N'RESOLVIDO'
                 WHEN c.raw_status=N'CONFLITO' THEN N'CONFLITO'
                 ELSE N'NAO_RESOLVIDO'
               END,
               motivo_publicacao=
               CASE
                 WHEN c.metodo_protegido IS NOT NULL THEN LEFT(CONCAT(N'PRECEDENCIA_',c.metodo_protegido),160)
                 WHEN c.estado_progressivo=N'REFERENCIA' AND c.canonical_uuid IS NOT NULL
                      AND c.raw_status=N'RESOLVIDO' AND c.raw_uuid=c.canonical_uuid
                    THEN N'REFERENCIA_PROGRESSIVA_CONFIRMADA'
                 WHEN c.estado_progressivo=N'REFERENCIA' AND c.canonical_uuid IS NOT NULL
                      AND c.raw_status=N'RESOLVIDO' AND c.raw_uuid<>c.canonical_uuid
                    THEN N'REFERENCIA_PROGRESSIVA_PRESERVADA_DESTINO_DIVERGENTE'
                 WHEN c.estado_progressivo=N'REFERENCIA' AND c.canonical_uuid IS NOT NULL
                    THEN N'REFERENCIA_PROGRESSIVA_PRESERVADA'
                 WHEN c.raw_status=N'RESOLVIDO' AND c.destino_estabelecido=1
                    THEN N'ASSOCIACAO_EXISTENTE_LINKAGE'
                 WHEN c.raw_status=N'RESOLVIDO'
                    THEN N'DESTINO_LINKAGE_NAO_ESTABELECIDO'
                 WHEN c.raw_status=N'NAO_RESOLVIDO' AND c.raw_motivo LIKE N'SEM[_]CANDIDATO[_]%'
                      AND c.pessoa_origem_id IS NULL
                    THEN N'SEM_ORIGEM_PERSISTENTE_PARA_NOVA_IDENTIDADE'
                 WHEN c.raw_status=N'NAO_RESOLVIDO' AND c.raw_motivo LIKE N'SEM[_]CANDIDATO[_]%'
                      AND c.ultimo_destino_externo_uuid IS NOT NULL
                    THEN N'RECOMPOSICAO_REQUERIDA_ANTES_NOVA_IDENTIDADE'
                 WHEN c.raw_status=N'NAO_RESOLVIDO' AND c.raw_motivo LIKE N'SEM[_]CANDIDATO[_]%'
                      AND c.pessoa_origem_id IS NOT NULL AND c.initial_uuid IS NOT NULL
                    THEN N'NOVA_IDENTIDADE_APOS_BUSCA_COMPLETA'
                 WHEN c.raw_status=N'NAO_RESOLVIDO' AND c.raw_motivo=N'LIMIAR_INFERIOR_GOLD_TRAIN_EXPERIMENTAL'
                      AND @experimental_lower_harness=1 AND c.pessoa_origem_id IS NULL
                    THEN N'SEM_ORIGEM_PERSISTENTE_PARA_NOVA_IDENTIDADE'
                 WHEN c.raw_status=N'NAO_RESOLVIDO' AND c.raw_motivo=N'LIMIAR_INFERIOR_GOLD_TRAIN_EXPERIMENTAL'
                      AND @experimental_lower_harness=1 AND c.ultimo_destino_externo_uuid IS NOT NULL
                    THEN N'RECOMPOSICAO_REQUERIDA_ANTES_NOVA_IDENTIDADE'
                 WHEN c.raw_status=N'NAO_RESOLVIDO' AND c.raw_motivo=N'LIMIAR_INFERIOR_GOLD_TRAIN_EXPERIMENTAL'
                      AND @experimental_lower_harness=1 AND c.pessoa_origem_id IS NOT NULL
                      AND c.initial_uuid IS NOT NULL
                    THEN N'NOVA_IDENTIDADE_LIMIAR_INFERIOR_TRAIN'
                 WHEN c.raw_status=N'CONFLITO' THEN COALESCE(c.raw_motivo,N'LINKAGE_AMBIGUO')
                 ELSE COALESCE(c.raw_motivo,N'LINKAGE_INDEFINIDO')
               END,
               pessoa_origem_id_publicado=c.pessoa_origem_id,
               progressiva_versao=NULL,
               politica_publicacao_versao=@politica_publicacao,
               universo_referencia=@universo_publicacao,
               publicado_em=@fim
        FROM identidade.linkage_resultado r
        JOIN contexto c ON c.linkage_resultado_id=r.linkage_resultado_id;

        IF EXISTS(
            SELECT 1 FROM identidade.linkage_resultado
            WHERE linkage_run_id=@run_id
              AND (resultado_publicacao IS NULL OR status_publicacao IS NULL
                   OR motivo_publicacao IS NULL OR politica_publicacao_versao IS NULL OR publicado_em IS NULL))
            THROW 51820, 'Decisão operacional incompleta; publicação do linkage recusada.', 1;

        -- DT-10: a rotina SQL canônica executa a publicação e a propagação em lote,
        -- na MESMA transação Serializable do cabeçalho. Ela deve aplicar a precedência
        -- determinística/governada à origem inteira e preservar as invariantes do ledger.
        -- Não usar INSERT...EXEC aqui: sp_assegurar_origem_progressiva já utiliza
        -- INSERT...EXEC internamente, e SQL Server proíbe aninhamento.
        EXEC identidade.sp_publicar_resolucao_progressiva_linkage_lote
             @linkage_run_id=@run_id;

        IF EXISTS(
            SELECT 1 FROM identidade.linkage_resultado r
            WHERE r.linkage_run_id=@run_id
              AND r.pessoa_origem_id_publicado IS NOT NULL
              AND NOT EXISTS(
                  SELECT 1
                  FROM identidade.linkage_resultado r2
                  JOIN silver.pessoa_observacao po2
                    ON po2.pessoa_observacao_id=r2.pessoa_observacao_id
                  JOIN identidade.vinculo_fonte vf
                    ON vf.pessoa_observacao_id=r2.pessoa_observacao_id
                   AND vf.ativo=1
                   AND vf.metodo_resolucao IN(
                     N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',
                     N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO')
                  WHERE r2.linkage_run_id=@run_id
                    AND po2.pessoa_origem_id=r.pessoa_origem_id_publicado)
              AND r.progressiva_versao IS NULL)
            THROW 51821, 'Origem persistente ficou sem versão progressiva na publicação.', 1;
        """;

    internal static string ProbabilisticConflictReviewQueueSql() =>
        """
        EXEC qualidade.sp_registrar_conflitos_linkage_publicados
             @linkage_run_id=@run_id;
        """;

    private async Task PersistBatchAsync(
        Guid runId,
        ProbabilisticLinkageModelRef model,
        IReadOnlyList<ScoredRow> decisions,
        long batchResolved,
        long batchUnresolved,
        long batchConflicts,
        long batchNoCandidate,
        long lastObservationId,
        CancellationToken ct)
    {
        if (decisions.Count == 0) return;

        await using var connection = await operationalSql.OpenAsync(ct);
        await using var transaction = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.ReadCommitted, ct);
        try
        {
            var table = BuildResultDataTable(runId, model, decisions);
            using var bulk = new SqlBulkCopy(connection, SqlBulkCopyOptions.CheckConstraints, transaction)
            {
                DestinationTableName = "identidade.linkage_resultado",
                BatchSize = decisions.Count,
                BulkCopyTimeout = Math.Max(1, configuration.GetValue("ProbabilisticLinkage:CommandTimeoutSeconds", 900))
            };
            foreach (DataColumn column in table.Columns)
                bulk.ColumnMappings.Add(column.ColumnName, column.ColumnName);
            await bulk.WriteToServerAsync(table, ct);

            var update = new SqlCommand(
                """
                UPDATE identidade.linkage_run
                SET avaliados=avaliados+@n,
                    resolvidos=resolvidos+@res,
                    nao_resolvidos=nao_resolvidos+@nao,
                    conflitos=conflitos+@conf,
                    sem_candidato_no_bloco=sem_candidato_no_bloco+@sem_bloco,
                    ultimo_observacao_id=@ultimo
                WHERE linkage_run_id=@run_id AND status='EXECUTANDO';
                IF @@ROWCOUNT<>1 THROW 51103, 'Run deixou de estar EXECUTANDO durante persistência do lote.', 1;
                """, connection, transaction);
            update.Parameters.Add("@n", SqlDbType.BigInt).Value = decisions.Count;
            update.Parameters.Add("@res", SqlDbType.BigInt).Value = batchResolved;
            update.Parameters.Add("@nao", SqlDbType.BigInt).Value = batchUnresolved;
            update.Parameters.Add("@conf", SqlDbType.BigInt).Value = batchConflicts;
            update.Parameters.Add("@sem_bloco", SqlDbType.BigInt).Value = batchNoCandidate;
            update.Parameters.Add("@ultimo", SqlDbType.BigInt).Value = lastObservationId;
            update.Parameters.Add("@run_id", SqlDbType.UniqueIdentifier).Value = runId;
            await update.ExecuteNonQueryAsync(ct);

            await transaction.CommitAsync(ct);
        }
        catch
        {
            await transaction.RollbackAsync(ct);
            throw;
        }
    }

    private async Task<LinkageRunStatus> PublishAsync(
        Guid runId, long eligible, long evaluated, DateTimeOffset finished, CancellationToken ct,
        V9ControlledDevBlockingMaintenance? maintenance = null, Guid? queuedDelivery = null)
    {
        await using var connection = await operationalSql.OpenAsync(ct);
        await using var transaction = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.Serializable, ct);
        var commandTimeoutSeconds = Math.Max(1, configuration.GetValue("ProbabilisticLinkage:CommandTimeoutSeconds", 900));
        var publicationStage = "coverage";
        try
        {
            if (maintenance is not null)
                await maintenance.VerifyCoverageAsync(connection, transaction, ct);
            logger.LogInformation(
                "Publicação linkage {RunId}: fase 1/4 - aplicando decisão progressiva e ledger semântico.",
                runId);

            var prepare = new SqlCommand(
                $"""
                DECLARE @lock_result INT;
                EXEC @lock_result = sys.sp_getapplock
                    @Resource='Jornada.Linkage.Runner.Publish',
                    @LockMode='Exclusive',
                    @LockOwner='Transaction',
                    @LockTimeout=60000;
                IF @lock_result < 0
                    THROW 51104, 'Não foi possível obter lock para publicação do linkage.', 1;

                DECLARE @status NVARCHAR(30), @run_avaliados BIGINT, @resultados BIGINT;
                SELECT @status=status, @run_avaliados=avaliados
                FROM identidade.linkage_run WITH (UPDLOCK,HOLDLOCK)
                WHERE linkage_run_id=@run_id;

                SELECT @resultados=COUNT_BIG(*)
                FROM identidade.linkage_resultado WITH (HOLDLOCK)
                WHERE linkage_run_id=@run_id;

                IF @status IS NULL OR @status<>'EXECUTANDO'
                    THROW 51105, 'Somente run EXECUTANDO pode ser publicado.', 1;
                IF @run_avaliados<>@avaliados OR @resultados<>@avaliados OR @avaliados<>@elegiveis
                    THROW 51106, 'Contagens do run não fecham; publicação recusada.', 1;

                {PublicationIntegrityGuardSql()}

                {ProgressivePublicationSql()}

                {ProbabilisticConflictReviewQueueSql()}

                -- DT-05: registrar apenas transições semânticas na mesma transação
                -- SERIALIZABLE e sob o lock exclusivo de publicação. A avaliação
                -- completa permanece em linkage_resultado para auditoria por run.
                EXEC identidade.sp_registrar_transicoes_linkage_run @linkage_run_id=@run_id;

                UPDATE identidade.linkage_run
                SET status='PUBLICADO', finalizado_em=@fim, publicado_em=@fim
                WHERE linkage_run_id=@run_id;

                -- As fases seguintes permanecem na MESMA transação SERIALIZABLE.
                -- Cada comando materializa localmente apenas o conjunto que usa,
                -- evitando depender de escopo de #temp entre RPCs SqlClient.
                """, connection, transaction)
            {
                CommandTimeout = commandTimeoutSeconds
            };
            prepare.Parameters.Add("@run_id", SqlDbType.UniqueIdentifier).Value = runId;
            prepare.Parameters.Add("@avaliados", SqlDbType.BigInt).Value = evaluated;
            prepare.Parameters.Add("@elegiveis", SqlDbType.BigInt).Value = eligible;
            prepare.Parameters.Add("@fim", SqlDbType.DateTimeOffset).Value = finished;
            publicationStage = "progressive-ledger";
            if (maintenance is not null) DevPhaseObserver?.Invoke("publish-progressive-ledger");
            await prepare.ExecuteNonQueryAsync(ct);

            logger.LogInformation(
                "Publicação linkage {RunId}: fase 2/4 - recompondo Gold em lote.",
                runId);
            var recompose = new SqlCommand(
                LinkagePublicationBatchSql.RecomposeAffectedGoldSql,
                connection,
                transaction)
            {
                CommandTimeout = commandTimeoutSeconds
            };
            recompose.Parameters.Add("@run_id", SqlDbType.UniqueIdentifier).Value = runId;
            if (maintenance is not null) DevPhaseObserver?.Invoke("publish-recompose-gold");
            publicationStage = "recompose-gold";
            await recompose.ExecuteNonQueryAsync(ct);

            logger.LogInformation(
                "Publicação linkage {RunId}: fase 3/4 - sincronizando fatos/Serving em lote.",
                runId);
            var serving = new SqlCommand(
                LinkagePublicationBatchSql.RefreshServingAssignmentsSql,
                connection,
                transaction)
            {
                CommandTimeout = commandTimeoutSeconds
            };
            serving.Parameters.Add("@run_id", SqlDbType.UniqueIdentifier).Value = runId;
            if (maintenance is not null) DevPhaseObserver?.Invoke("publish-serving");
            publicationStage = "serving";
            await serving.ExecuteNonQueryAsync(ct);

            var newReferences = new List<Guid>();
            await using (var projected = connection.CreateCommand())
            {
                projected.Transaction = transaction;
                projected.CommandText = """
                    SELECT DISTINCT pessoa_uuid_publicado
                    FROM identidade.linkage_resultado
                    WHERE linkage_run_id=@run_id
                      AND resultado_publicacao='NOVA_IDENTIDADE'
                      AND pessoa_uuid_publicado IS NOT NULL
                    ORDER BY pessoa_uuid_publicado;
                    """;
                projected.Parameters.Add("@run_id", SqlDbType.UniqueIdentifier).Value = runId;
                await using var reader = await projected.ExecuteReaderAsync(ct);
                while (await reader.ReadAsync(ct))
                    newReferences.Add(reader.GetGuid(0));
            }

            logger.LogInformation(
                "Publicação linkage {RunId}: fase 4/4 - atualizando blocking em lote para {ReferenceCount} novas referências.",
                runId, newReferences.Count);
            if (maintenance is not null) DevPhaseObserver?.Invoke("publish-blocking");
            publicationStage = "blocking";
            await BlockingProjectionPersistence.RefreshSqlServerBatchAsync(
                connection, transaction, newReferences, ct);
            if (maintenance is not null)
            {
                DevPhaseObserver?.Invoke("publish-blocking-v9-maintenance");
                await maintenance.RefreshAsync(connection, transaction, ct);
                if (queuedDelivery is Guid delivery)
                {
                    await maintenance.VerifyCoverageAsync(connection, transaction, ct);
                    await V9DevDeliveryQueue.ReceiptAsync(connection, transaction, delivery, runId,
                        maintenance.ProjectionFingerprintSha256, ct);
                }
                DevPhaseObserver?.Invoke("publish-commit");
            }

            publicationStage = "commit";
            await transaction.CommitAsync(ct);
            logger.LogInformation(
                "Publicação linkage {RunId}: commit concluído.",
                runId);
            return LinkageRunStatus.PUBLICADO;
        }
        catch (Exception error)
        {
            try
            {
                await transaction.RollbackAsync(ct);
            }
            catch
            {
                // Preserve the original behavior: a rollback failure remains
                // the propagated failure and is never converted to evidence.
                throw;
            }
            error.Data["V9PublicationStage"] = publicationStage;
            error.Data["V9PublicationTransactionCondition"] = "SERIALIZABLE_ROLLBACK_COMPLETED";
            throw;
        }
    }

    private async Task<LinkageRunStatus> CompleteWithoutPublicationAsync(
        Guid runId, long eligible, long evaluated, DateTimeOffset finished, CancellationToken ct)
    {
        if (eligible != evaluated)
            throw new InvalidOperationException("Run sem publicação também exige processamento completo do universo congelado.");

        await using var connection = await operationalSql.OpenAsync(ct);
        var command = new SqlCommand(
            """
            UPDATE identidade.linkage_run
            SET status='CONCLUIDO_SEM_PUBLICACAO', finalizado_em=@fim
            WHERE linkage_run_id=@run_id AND status='EXECUTANDO' AND avaliados=@avaliados;
            IF @@ROWCOUNT<>1 THROW 51107, 'Não foi possível concluir run sem publicação.', 1;
            """, connection);
        command.Parameters.Add("@run_id", SqlDbType.UniqueIdentifier).Value = runId;
        command.Parameters.Add("@avaliados", SqlDbType.BigInt).Value = evaluated;
        command.Parameters.Add("@fim", SqlDbType.DateTimeOffset).Value = finished;
        await command.ExecuteNonQueryAsync(ct);
        return LinkageRunStatus.CONCLUIDO_SEM_PUBLICACAO;
    }

    private async Task MarkTerminalAsync(
        Guid runId, LinkageRunStatus status, DateTimeOffset finished, string error, CancellationToken ct)
    {
        await using var connection = await operationalSql.OpenAsync(ct);
        var command = new SqlCommand(
            """
            UPDATE identidade.linkage_run
            SET status=@status, finalizado_em=@fim, erro_resumo=@erro
            WHERE linkage_run_id=@run_id AND status IN('PREPARANDO','EXECUTANDO');
            """, connection);
        command.Parameters.Add("@run_id", SqlDbType.UniqueIdentifier).Value = runId;
        command.Parameters.Add("@status", SqlDbType.NVarChar, 30).Value = status.ToString();
        command.Parameters.Add("@fim", SqlDbType.DateTimeOffset).Value = finished;
        command.Parameters.Add("@erro", SqlDbType.NVarChar, 200).Value = error;
        await command.ExecuteNonQueryAsync(ct);
    }

    private static DataTable BuildResultDataTable(
        Guid runId,
        ProbabilisticLinkageModelRef model,
        IReadOnlyList<ScoredRow> decisions)
    {
        var table = new DataTable();
        table.Columns.Add("linkage_run_id", typeof(Guid));
        table.Columns.Add("modelo_id", typeof(Guid));
        table.Columns.Add("modelo_versao", typeof(int));
        table.Columns.Add("pessoa_observacao_id", typeof(long));
        table.Columns.Add("pessoa_uuid_resolvido", typeof(Guid));
        table.Columns.Add("melhor_candidato_uuid", typeof(Guid));
        table.Columns.Add("score_melhor", typeof(decimal));
        table.Columns.Add("segundo_candidato_uuid", typeof(Guid));
        table.Columns.Add("score_segundo", typeof(decimal));
        table.Columns.Add("margem", typeof(decimal));
        table.Columns.Add("status", typeof(string));
        table.Columns.Add("motivo", typeof(string));
        table.Columns.Add("calculado_em", typeof(DateTimeOffset));

        foreach (var row in decisions)
        {
            var d = row.Decision;
            table.Rows.Add(
                runId, model.ModelId, model.Version, row.PessoaObservacaoId,
                (object?)d.PessoaUuidResolvido ?? DBNull.Value,
                (object?)d.MelhorCandidatoUuid ?? DBNull.Value,
                d.MelhorScore,
                (object?)d.SegundoCandidatoUuid ?? DBNull.Value,
                (object?)d.SegundoScore ?? DBNull.Value,
                (object?)d.Margem ?? DBNull.Value,
                d.Status.ToString(),
                (object?)d.Motivo ?? DBNull.Value,
                DateTimeOffset.UtcNow);
        }
        return table;
    }

    internal static bool IsNoCandidateReason(string? reason) =>
        !string.IsNullOrWhiteSpace(reason) &&
        reason.StartsWith("SEM_CANDIDATO_", StringComparison.Ordinal);

    private static void ValidateRequest(ProbabilisticLinkageRunRequest request)
    {
        if (request.BatchSize is < 100 or > 100_000)
            throw new ArgumentOutOfRangeException(nameof(request), request.BatchSize, "BatchSize deve estar entre 100 e 100000.");
        if (request.MaxParallelism is < 1 or > 32)
            throw new ArgumentOutOfRangeException(nameof(request), request.MaxParallelism, "MaxParallelism deve estar entre 1 e 32.");
        if (request.MaxRecords is <= 0)
            throw new ArgumentOutOfRangeException(nameof(request), request.MaxRecords, "MaxRecords deve ser maior que zero quando informado.");
        if (request.Mode == LinkageRunType.MODEL_VALIDATION && request.Publish)
            throw new InvalidOperationException("MODEL_VALIDATION não pode publicar.");
    }

    internal static string BuildScopeJson(
        ProbabilisticLinkageRunRequest request,
        ProbabilisticLinkageModelRef model) =>
        JsonSerializer.Serialize(new
        {
            mode = request.Mode.ToString(),
            modelVersion = request.ModelVersion,
            pessoaObservacaoId = request.PessoaObservacaoId,
            gestorCodigo = request.GestorCodigo,
            since = request.Since,
            maxRecords = request.MaxRecords,
            publish = request.Publish,
            selectedModel = new
            {
                modelId = model.ModelId,
                version = model.Version,
                algorithmVersion = model.AlgorithmVersion
            },
            blocking = new
            {
                mode = model.BlockingContract is null ? "LEGACY" : "RULESET",
                ruleSetVersion = model.BlockingContract?.RuleSetVersion,
                ruleSetFingerprintSha256 = model.BlockingContract?.RuleSetFingerprintSha256,
                projectionSchemaVersion = model.BlockingContract?.ProjectionSchemaVersion,
                projectionFingerprintSha256 = model.BlockingContract?.ProjectionFingerprintSha256
            }
        });

    private sealed record MaterializedRunUniverse(
        long HighWatermarkObservationId,
        long Eligible,
        long FreshPending,
        long Reevaluated);

    private sealed record PendingRow(long PessoaObservacaoId, IdentityObservation Observation);
    private sealed record ScoredRow(long PessoaObservacaoId, ProbabilisticLinkageDecision Decision);
}
