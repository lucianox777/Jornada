using System.Data;
using System.Globalization;
using Jornada.Contracts;
using Jornada.Pipeline.Coordination;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Linkage.Parameters.Worker;

/// <summary>
/// Gera, valida e ativa os parâmetros estatísticos do fallback probabilístico.
///
/// Escala: não carrega a Gold inteira em memória e não persiste uma cópia de frequências
/// de alta cardinalidade por versão. A população é perfilada no SQL Server e m/u são
/// estimados a partir de amostras limitadas e reprodutíveis por ordenação da PK UUID.
/// As probabilidades m usam pares entre observações de Gestores distintos ligadas pelo
/// mesmo CPF/UUID determinístico, evitando circularidade Silver→Gold→treino.
///
/// Concorrência Fase 1: GENERATE_DRAFT obtém janela exclusiva do corpus integrado. A API continua
/// recebendo Entregas/Bronze, mas o Processor termina o lote corrente e não inicia outro até o fim
/// da geração. Assim estatísticas e amostras leem um corpus imóvel sem depender de SQL SNAPSHOT.
/// VALIDATE/ACTIVATE não precisam do gate do corpus e mantêm seus locks transacionais específicos.
/// </summary>
public sealed class LinkageParametersWorker(
    ILogger<LinkageParametersWorker> logger,
    IConfiguration configuration,
    IOperationalSqlAdapter operationalSql,
    SqlPipelineCoordinator pipelineCoordinator,
    IHostApplicationLifetime applicationLifetime) : BackgroundService
{
    private const string DraftOperation = "GENERATE_DRAFT";
    private const string ValidateOperation = "VALIDATE";
    private const string ActivateOperation = "ACTIVATE";
    private const string CurrentAlgorithmVersion = LinkageParameterCatalog.OperationalDecisionEvidenceAlgorithmVersion;
    private const string SqlServerSampleMethod = "M_INTERGESTOR_U_BLOCKING_CONDITIONED_IBGE_BOOTSTRAP_V5";
    private static readonly string DefaultConferenceToleranceRelativePath =
        Path.Combine("config", "linkage", "implementation-conference-tolerance.json");
    private static readonly string DefaultModelBundleRelativePath = Path.Combine("config", "linkage");

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        var operation = configuration.GetValue("LinkageParameters:Operation", DraftOperation)!
            .Trim()
            .ToUpperInvariant();

        logger.LogInformation("Linkage Parameters Worker iniciado. Operação={Operation}; corpus=gold.pessoa", operation);

        if (operation is ValidateOperation or ActivateOperation)
        {
            try
            {
                var targetVersion = configuration.GetValue<int?>("LinkageParameters:TargetVersion")
                    ?? throw new InvalidOperationException(
                        "LinkageParameters:TargetVersion é obrigatório para VALIDATE/ACTIVATE.");

                if (operation == ValidateOperation)
                    await ValidateDraftAsync(targetVersion, stoppingToken);
                else
                    await ActivateValidatedAsync(targetVersion, stoppingToken);
            }
            catch (Exception ex)
            {
                logger.LogError(ex, "Falha na operação explícita {Operation} dos parâmetros de linkage.", operation);
                Environment.ExitCode = 1;
            }
            finally
            {
                applicationLifetime.StopApplication();
            }
            return;
        }

        if (operation != DraftOperation)
            throw new InvalidOperationException(
                $"Operação de parâmetros desconhecida: {operation}. Use {DraftOperation}, {ValidateOperation} ou {ActivateOperation}.");

        var runOnce = configuration.GetValue("LinkageParameters:RunOnce", true);
        var intervalMinutes = Math.Max(1, configuration.GetValue("LinkageParameters:RefreshMinutes", 10_080));

        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                await GenerateDraftFromGoldAsync(stoppingToken);
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception ex)
            {
                logger.LogError(ex, "Falha ao gerar versão RASCUNHO dos parâmetros de linkage a partir da Gold.");
                Environment.ExitCode = 1;
            }

            if (runOnce)
            {
                applicationLifetime.StopApplication();
                return;
            }

            await Task.Delay(TimeSpan.FromMinutes(intervalMinutes), stoppingToken);
        }
    }

    private async Task GenerateDraftFromGoldAsync(CancellationToken cancellationToken)
    {
        var algorithmVersion = configuration.GetValue("LinkageParameters:AlgorithmVersion", CurrentAlgorithmVersion)!.Trim();
        if (!string.Equals(algorithmVersion, CurrentAlgorithmVersion, StringComparison.Ordinal))
            throw new InvalidOperationException($"Novos modelos SQL Server devem declarar AlgorithmVersion={CurrentAlgorithmVersion}; recebido={algorithmVersion}.");

        var normalizationVersion = configuration.GetValue("LinkageParameters:NormalizationVersion", "IDENTITY_NORMALIZATION_V1")!;
        var sampleSize = Math.Max(1_000, configuration.GetValue("LinkageParameters:TrainingSampleSize", 250_000));
        var samplePoolSize = Math.Max(sampleSize, configuration.GetValue("LinkageParameters:TrainingSamplePoolSize", 1_000_000));
        var minimumIndependentMatchedPairs = Math.Max(100, configuration.GetValue("LinkageParameters:MinimumIndependentMatchedPairs", 5_000));
        var smoothingAlpha = Math.Max(0.0001m, configuration.GetValue("LinkageParameters:SmoothingAlpha", 0.5m));
        var decisionCalibrationSeed = Math.Max(0, configuration.GetValue("LinkageParameters:DecisionCalibration:Seed", 20260919));
        var decisionValidationBasisPoints = Math.Clamp(
            configuration.GetValue("LinkageParameters:DecisionCalibration:ValidationBasisPoints", 2_000),
            100,
            4_900);
        var decisionTestBasisPoints = Math.Clamp(
            configuration.GetValue("LinkageParameters:DecisionCalibration:TestBasisPoints", 2_000),
            100,
            4_900);
        if (decisionValidationBasisPoints + decisionTestBasisPoints >= 10_000)
            throw new InvalidOperationException("DecisionCalibration VALIDATION + TEST deve deixar partição TRAIN não vazia.");
        // Configuração prévia do orçamento: não ajustar a partir da observação de TEST.
        var maxFpValidationBp = configuration.GetValue(
            "LinkageParameters:DecisionCalibrationMaxFpValidationBasisPoints", 100);
        var maxFpTestBp = configuration.GetValue(
            "LinkageParameters:DecisionCalibrationMaxFpTestBasisPoints", 100);
        if (maxFpValidationBp is < 0 or > 10_000 || maxFpTestBp is < 0 or > 10_000)
            throw new InvalidOperationException("Limites FS de FP precisam estar entre 0 e 10000 bp.");
        var blockingSearchOptions = BlockingRuleSetSearchConfiguration.FromConfiguration(configuration);
        var readCommandTimeoutSeconds = Math.Max(30, configuration.GetValue("LinkageParameters:ReadCommandTimeoutSeconds", 900));
        var ibgeNominalUPairCount = Math.Clamp(
            configuration.GetValue("LinkageParameters:IbgeNominalU:PairCount", 1_000_000),
            10_000,
            5_000_000);
        var ibgeNominalUSeed = configuration.GetValue("LinkageParameters:IbgeNominalU:Seed", 20260917);
        var nominalUConvergenceOptions = new NominalUConvergenceOptions(
            MinimumConditionedPairs: Math.Max(
                100,
                configuration.GetValue("LinkageParameters:NominalUConvergence:MinimumConditionedPairs", 5_000)),
            MinimumConditionedPairsPerPass: Math.Max(
                50,
                configuration.GetValue("LinkageParameters:NominalUConvergence:MinimumConditionedPairsPerPass", 1_000)));
        nominalUConvergenceOptions.Validate();

        await using var connection = await operationalSql.OpenAsync(cancellationToken);
        var drainTimeoutSeconds = Math.Max(30, configuration.GetValue("PipelineCoordination:CurrentBatchDrainTimeoutSeconds", 900));
        await using var pipelineLease = await pipelineCoordinator.AcquireExclusiveJobAsync(
            "Jornada.Linkage.Parameters.GENERATE_DRAFT", TimeSpan.FromSeconds(drainTimeoutSeconds), cancellationToken);
        using var workCts = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken, pipelineLease.LostToken);
        var workCt = workCts.Token;
        var modelId = Guid.NewGuid();
        var modelBundle = LoadModelConfigurationBundle();

        try
        {
            // Resolve antes de criar o modelo: ausência do primeiro bootstrap falha
            // sem deixar modelo GERANDO. A fonte pode estar OBSOLETA/VALIDADA;
            // os derivados PRONTA e seus hashes são imutáveis.
            var ibgeReference = await PersistedIbgeBootstrapReferenceQuery.RequireAsync(
                connection, ibgeNominalUSeed, ibgeNominalUPairCount, workCt);
            var version = await CreateGeneratingModelAsync(
                connection, modelId, algorithmVersion, normalizationVersion,
                samplePoolSize, ibgeReference.Id, modelBundle, workCt);
            PopulationStatistics statistics;
            IReadOnlyList<IdentityTrainingPair> matchedPairs;
            IReadOnlyList<IdentityTrainingPair> unmatchedCandidatePairs;
            DateTime corpusCapturedAtUtc;

            try
            {
                corpusCapturedAtUtc = await ReadCorpusTimestampAsync(connection, workCt);
                statistics = await ReadPopulationStatisticsAsync(connection, workCt);
                if (statistics.PopulationSize <= 0)
                    throw new InvalidOperationException("Gold Pessoas vazia. A primeira ingestão cadastral elegível deve formar o baseline da Gold antes da geração de parâmetros.");

                matchedPairs = await ReadDeterministicMatchedPairsAsync(
                    connection, sampleSize, samplePoolSize,
                    decisionCalibrationSeed, decisionValidationBasisPoints, decisionTestBasisPoints, workCt);
                unmatchedCandidatePairs = await ReadGoldUnmatchedPairsAsync(
                    connection, normalizationVersion, sampleSize, samplePoolSize,
                    decisionCalibrationSeed, decisionValidationBasisPoints, decisionTestBasisPoints, workCt);

                if (matchedPairs.Count < minimumIndependentMatchedPairs)
                    throw new InvalidOperationException($"Amostra m independente insuficiente: {matchedPairs.Count} pares inter-Gestores; mínimo={minimumIndependentMatchedPairs}. O modelo permanece sem publicação até existir evidência independente suficiente.");
                if (unmatchedCandidatePairs.Count == 0)
                    throw new InvalidOperationException("Amostra u do universo de chaves de blocking vazia. O modelo permanece sem publicação.");
            }
            catch (SqlException ex) when (ex.Number == -2)
            {
                throw new TimeoutException($"Uma consulta de captura do Parameters Worker excedeu {readCommandTimeoutSeconds}s. Nenhum modelo foi publicado; verifique carga/índices e calibre o timeout homologado antes de reagendar GENERATE_DRAFT.", ex);
            }

            var blockingObservations = BlockingFeatureObservationFactory.Create(matchedPairs, unmatchedCandidatePairs);
            var blocking = BlockingRuleSetSearch.SearchBest(blockingObservations, BlockingCandidateFeatureCatalog.RequiredCalibratorCandidates, blockingSearchOptions);

            // DT-15 etapa 1: comparação parcial sobre o MESMO conjunto de treino.
            // Não é dossiê completo, validação estatística nem autorização de promoção.
            var activeBlocking = await Dt15ActiveBlockingReader.ReadAsync(connection, workCt);
            var dt15Comparison = Dt15BlockingPairDiagnostic.Compare(
                blockingObservations, blocking.Passes, activeBlocking,
                algorithmVersion, normalizationVersion);
            logger.LogInformation(
                "DT-15 blocking pareado de treino: estado={Status}; ATIVO-base=v{BaseVersion}; " +
                "recall_ativo={ActiveRecall}; recall_rascunho={DraftRecall}; " +
                "reducao_ativo={ActiveReduction}; reducao_rascunho={DraftReduction}. " +
                "Sem replay FS, custos SQL ou autorização de promoção.",
                dt15Comparison.Status, dt15Comparison.ActiveModelVersion,
                dt15Comparison.Active?.TrueMatchRecall, dt15Comparison.Draft.TrueMatchRecall,
                dt15Comparison.Active?.ReductionRatio, dt15Comparison.Draft.ReductionRatio);

            // O prior operacional V6 é um escalar global. Antes de substituí-lo, medimos diretamente
            // P(match | par candidato) usando observações resolvidas por CPF como rótulo, mas removendo
            // CPF da geração de candidatos e aplicando o mesmo ruleset vencedor/projeção do Runner.
            // Nesta versão a medição é diagnóstica e não altera o score.
            var candidatePrior = await BlockingCandidatePriorEstimator.EstimateAsync(
                connection,
                normalizationVersion,
                blocking.Passes,
                sampleSize,
                readCommandTimeoutSeconds,
                workCt);

            // Full DISTINCT-pair census is a separate optional heavy SQL
            // read. Enabling it also enables the inexpensive signature
            // incidence preflight used to bound its quadratic work.
            var collectExactV9Pairs = configuration.GetValue<bool>(
                "LinkageParameters:EnableV9ExactUniquePairCensus");
            var unmatchedSample = await BlockingConditionedUnmatchedPairReader.ReadAsync(
                connection, normalizationVersion, blocking.Passes, sampleSize, samplePoolSize,
                decisionCalibrationSeed, decisionValidationBasisPoints, decisionTestBasisPoints,
                readCommandTimeoutSeconds, workCt,
                collectPassPairIncidenceCensus: collectExactV9Pairs ||
                    configuration.GetValue<bool>("LinkageParameters:EnableV9BlockingPairIncidenceCensus"),
                collectExactUniquePairCensus: collectExactV9Pairs,
                maxExactPairIncidences: configuration.GetValue<int>(
                    "LinkageParameters:V9ExactPairCensusMaxIncidences", 100_000));
            var unmatchedPairs = unmatchedSample.Pairs;
            if (unmatchedPairs.Count == 0)
                throw new InvalidOperationException("Amostra u vazia no universo do ruleset vencedor. O modelo permanece sem publicação.");

            // Diagnose coverage of SQL materialized blocking signatures
            // WITHOUT mistaking the deterministic, disjoint-adjacent U sample
            // for a census or known-probability sample of ALL candidate pairs.
            // Incidences may duplicate a physical pair across passes/aliases.
            foreach (var incidence in unmatchedSample.PassPairIncidences
                         ?? Array.Empty<BlockingPassPairIncidenceV9>())
                logger.LogInformation(
                    "Linkage V9 SQL blocking incidence census: " +
                    "pass={PassId}; signatureGroups={SignatureGroups}; " +
                    "recoverableGroups={RecoverableGroups}; " +
                    "fullPairIncidences={FullIncidences}; " +
                    "adjacentPairIncidences={AdjacentIncidences}; " +
                    "sampledUniqueAdjacentPool={SampledPool}; " +
                    "uniqueFullPairPopulationKnown=false; " +
                    "pairInclusionProbabilityKnown=false; certified=false; published=false",
                    incidence.PassId, incidence.SignatureGroups,
                    incidence.RecoverableSignatureGroups, incidence.FullPairIncidences,
                    incidence.AdjacentPairIncidences, unmatchedSample.CandidatePoolSize);

            if (unmatchedSample.ExactUniquePairCensus is { } exactV9Census)
                logger.LogInformation(
                    "Linkage V9 unique SQL candidate-pair subframe census: " +
                    "status={Status}; fullPairIncidences={Incidences}; " +
                    "distinctPhysicalPairs={DistinctPairs}; duplicateIncidences={Duplicates}; " +
                    "maxIncidences={Cap}; inclusionProbabilitiesKnown=false; " +
                    "sqlSnapshotAtomic=false; operationalPopulationCertified=false; " +
                    "scoringChanged=false; published=false",
                    exactV9Census.Status, exactV9Census.PairIncidences,
                    exactV9Census.DistinctPairs, exactV9Census.DuplicateIncidences,
                    exactV9Census.MaximumAllowedIncidences);

            // V9 forward-only, read-only TRAIN evidence using the ACTUAL SQL
            // blocking-conditioned U sample. M pairs are CPF/inter-manager
            // independent but NOT yet conditioned to the selected blocking:
            // these numbers cannot be published as V9 model parameters.
            // No raw names, tokens, candidate identifiers or hashes of names
            // leave this process; only configuration SHA and aggregate support.
            var v9Projection = BlockingCandidateFeatureCatalog.CurrentResolutionProjectionPlan;
            var v9Audit = CompositeNominalBlockingAuditBuilderV9.Build(
                matchedPairs, unmatchedSample, blocking.Passes,
                normalizationVersion, v9Projection.SchemaVersion,
                v9Projection.Fingerprint, smoothingAlpha,
                conditionMatchedPairsOnLogicalBlocking: true);
            logger.LogInformation(
                "Linkage V9 nominal TRAIN audit: status={Status}; " +
                "rulesetConfigurationSha256={RulesetConfiguration}; " +
                "contract={NominalContract}; " +
                "mInput={MatchedInput}; mLogicallyRetained={MatchedLogicallyRetained}; " +
                "uSample={UnmatchedSample}; candidatePool={CandidatePool}; " +
                "scoringChanged=false; modelActivated=false; mSqlMembershipCertified=false",
                v9Audit.Status, v9Audit.BlockingConfigurationSha256,
                v9Audit.NominalContractVersion,
                v9Audit.MatchedInputCount, v9Audit.MatchedLogicallyRetained,
                v9Audit.UnmatchedSampleCount, v9Audit.CandidatePoolSize);
            foreach (var attribute in v9Audit.Attributes)
            {
                var exactM = attribute.M[CompositeNominalLevelV9.ExactFull];
                var exactU = attribute.U[CompositeNominalLevelV9.ExactFull];
                logger.LogInformation(
                    "Linkage V9 nominal TRAIN aggregate: attribute={Attribute}; " +
                    "observedM={ObservedM}; observedU={ObservedU}; " +
                    "missingM={MissingM}; missingU={MissingU}; " +
                    "exactFullM={ExactFullM}; exactFullU={ExactFullU}; " +
                    "certified=false; published=false",
                    attribute.Attribute, attribute.MatchedObserved,
                    attribute.UnmatchedObserved, attribute.MatchedMissing,
                    attribute.UnmatchedMissing, exactM, exactU);
            }

            // Joint person+mother nominal states retain empirical dependence,
            // including missing mother data. Never multiply name marginals
            // or publish these unweighted, uncertified M/U probabilities.
            if (v9Audit.Joint is { } jointNominal)
                logger.LogInformation(
                    "Linkage V9 joint nominal TRAIN audit: status={Status}; " +
                    "matchedPairs={MatchedPairs}; unmatchedPairs={UnmatchedPairs}; " +
                    "exclusiveJointCells={Cells}; bothClassSupportedCells={BothSupported}; " +
                    "zeroClassSupportCells={SparseCells}; " +
                    "scoringChanged=false; independentValidationCertified=false; published=false",
                    jointNominal.Status, jointNominal.MatchedPairCount,
                    jointNominal.UnmatchedPairCount, jointNominal.Cells.Count,
                    jointNominal.BothClassesObservedCells, jointNominal.ZeroClassSupportCells);

            // TF V9: only an aggregate endpoint-support audit on the U sample.
            // Endpoint frequencies of a pair-sampled, blocking-conditioned pool
            // are NOT unbiased population f(value) estimates and cannot be
            // plugged into the scorer. In particular IBGE marginal first-name
            // frequency cannot correct full-name EXACT agreement.
            var v9EndpointTf = CompositeNominalEndpointFrequencyAuditBuilderV9.Analyze(unmatchedPairs);
            foreach (var unit in v9EndpointTf.Units)
            {
                if (unit.Unit is not (NominalFrequencyUnitV9.FullName
                    or NominalFrequencyUnitV9.FirstLastJoint))
                    continue;
                logger.LogInformation(
                    "Linkage V9 TF endpoint diagnostic: status={Status}; " +
                    "attribute={Attribute}; unit={Unit}; " +
                    "candidatePairs={CandidatePairs}; observedEndpoints={ObservedEndpoints}; " +
                    "missingEndpoints={MissingEndpoints}; distinctValues={DistinctValues}; " +
                    "maximumEndpointAppearances={MaximumAppearances}; pairUnitAgreements={Agreements}; " +
                    "populationReference=false; tfWeightApplied=false; published=false",
                    v9EndpointTf.Status, unit.Attribute, unit.Unit,
                    unit.CandidatePairs, unit.ObservedEndpoints, unit.MissingEndpoints,
                    unit.DistinctObservedValues, unit.MaximumEndpointAppearances,
                    unit.PairUnitAgreements);
            }

            // O estimador base já mede u no universo deduplicado que sobrevive ao ruleset.
            // IBGE permanece bootstrap externo para NOME/NOME_MAE enquanto a amostra
            // candidato-condicionada (inclusive por passe) não atinge suficiência explícita.
            // O scorer atual é pass-agnostic após a união, logo o u operacional convergente
            // é o da união do ruleset; os u por passe são persistidos como suporte/diagnóstico.
            var ibgePersonRef = await IbgeNominalUReferenceStore.RequireAsync(
                connection, ibgeReference, "TODOS",
                new IbgeNominalUBootstrapOptions(ibgeNominalUSeed, ibgeNominalUPairCount), workCt);
            var ibgeMotherRef = await IbgeNominalUReferenceStore.RequireAsync(
                connection, ibgeReference, "FEMININO",
                new IbgeNominalUBootstrapOptions(unchecked(ibgeNominalUSeed + 1), ibgeNominalUPairCount), workCt);
            var ibgePersonU = ibgePersonRef.Estimate;
            var ibgeMotherU = ibgeMotherRef.Estimate;

            var modelParameters = ApplyNominalUConvergence(
                // T_LINKAGE e margem abaixo são apenas placeholders transitórios exigidos pelo
                // objeto de parâmetros durante o score. Eles são obrigatoriamente substituídos
                // pela calibração Pareto antes de qualquer persistência de RASCUNHO.
                LinkageParameterEstimator.Estimate(
                    matchedPairs, unmatchedPairs, statistics.PopulationSize, statistics.DistinctBirthDates,
                    smoothingAlpha, 0.5m, 0.000001m,
                    neutralMissingEvidenceV8: true),
                ibgeReference,
                ibgePersonU,
                ibgeMotherU,
                unmatchedSample.PassNominalSupport,
                nominalUConvergenceOptions);
            modelParameters = new Dictionary<string, decimal>(
                modelParameters, StringComparer.Ordinal)
            {
                ["IBGE_U_REFCACHE_V1"] = 1m,
                ["IBGE_U_REFCACHE_PERSON_ID"] = ibgePersonRef.Id,
                ["IBGE_U_REFCACHE_MOTHER_ID"] = ibgeMotherRef.Id
            };
            modelParameters = AbbreviationCompatibilityTrainingDiagnostics.Append(
                modelParameters,
                matchedPairs,
                unmatchedPairs);
            modelParameters = BlockingCandidatePriorEstimator.AppendDiagnostics(
                modelParameters,
                candidatePrior);

            var termFrequency = await NominalTermFrequencyReferenceStore.PrepareAsync(
                connection,
                ibgeReference.Id,
                workCt);
            modelParameters = new Dictionary<string, decimal>(
                modelParameters, StringComparer.Ordinal)
            {
                [LinkageParameterCatalog.TermFrequencyScoring] = 1m,
                [LinkageParameterCatalog.TermFrequencyWeight] = 1m,
                [LinkageParameterCatalog.TermFrequencyMinimumU] = termFrequency.Snapshot.MinimumPublishedFrequency,
                [LinkageParameterCatalog.TermFrequencyFirstTokenContract] = 1m
            };

            // Read-only P0 calibration evidence: record AGGREGATE dimensions,
            // never tokens/names/identifiers, and never alter selected m/u,
            // term-frequency weights, thresholds or the publication decision.
            // The reference u_EXACT describes whole-name exact agreement while
            // the frequency sample describes only a FIRST TOKEN; an adverse
            // ordering margin is a diagnostic, not an automatic model veto.
            var tfCalibrationAudit = LinkageTermFrequencyCalibrationAudit.TryAssess(
                modelParameters, termFrequency.Snapshot);
            if (tfCalibrationAudit is null)
                logger.LogWarning("Linkage V8 TF LLR audit unavailable; no model decision changed.");
            else
                foreach (var factor in tfCalibrationAudit)
                    logger.LogInformation(
                        "Linkage V8 TF LLR diagnostic: attribute={Attribute}; " +
                        "mExact={MExact}; uExact={UExact}; mHigh={MHigh}; uHigh={UHigh}; " +
                        "maxPublishedFirstNameFrequency={MaxFirstNameFrequency}; " +
                        "tfWeight={Weight}; minimumU={MinimumU}; " +
                        "exactBaseLlr={ExactBaseLlr}; highBaseLlr={HighBaseLlr}; " +
                        "worstTfAdjustment={WorstTfAdjustment}; worstExactLlr={WorstExactLlr}; " +
                        "worstExactMinusHigh={WorstMargin}; couldInvert={CouldInvert}; " +
                        "policyChanged=false; scoringChanged=false",
                        factor.Attribute, factor.MExact, factor.UExact, factor.MHigh, factor.UHigh,
                        factor.MaximumPublishedFirstNameFrequency, factor.Weight, factor.MinimumU,
                        factor.ExactBaseLogOdds, factor.HighBaseLogOdds, factor.WorstTfAdjustment,
                        factor.WorstExactLogOdds, factor.WorstExactMinusHigh, factor.CouldInvert);

            var decisionCalibrationScenarios = await BlockingDecisionThresholdCalibrationReader.ReadAsync(
                connection,
                normalizationVersion,
                blocking.Passes,
                algorithmVersion,
                modelParameters,
                termFrequency.Snapshot,
                decisionCalibrationSeed,
                decisionValidationBasisPoints,
                decisionTestBasisPoints,
                readCommandTimeoutSeconds,
                workCt);
            var decisionCalibration = FsDecisionThresholdCalibrator.Calibrate(
                algorithmVersion,
                modelParameters,
                decisionCalibrationScenarios,
                decisionCalibrationSeed,
                decisionValidationBasisPoints,
                decisionTestBasisPoints,
                maxFpValidationBasisPoints: maxFpValidationBp,
                maxFpTestBasisPoints: maxFpTestBp,
                termFrequency: termFrequency.Snapshot);
            modelParameters = FsDecisionThresholdCalibrator.ApplySelected(
                modelParameters,
                decisionCalibration,
                maxFpTest: decisionCalibration.MaxFpTestAbsolute);

            var persistedParameters = BuildPersistedParameters(
                modelParameters, statistics, samplePoolSize, minimumIndependentMatchedPairs,
                unmatchedCandidatePairs.Count, unmatchedSample.SemanticBirthPoolSupport, unmatchedSample.CandidatePoolSize);

            var ruleSet = LinkageDynamicRuleSet.CreateWithPasses($"MODEL_{version}_BLOCKING_V1", algorithmVersion, blocking.Passes, persistedParameters);
            await PublishDraftModelAsync(
                connection, modelId, corpusCapturedAtUtc, statistics, matchedPairs, unmatchedPairs.Count,
                persistedParameters, ruleSet, ibgeReference, termFrequency, dt15Comparison, workCt);

            logger.LogInformation(
                "Modelo probabilístico v{Version} criado em RASCUNHO com ruleset {RuleSetVersion}. População={Population}; m={M}; u_candidatos={UCandidates}; u_condicionado_datas={UConditioned}; u_pool_ruleset={UPool}; IBGE_MC_pares={IbgePairs}; IBGE_ref={IbgeReference}; u_nome_blocking={UNameBlocking}; u_mae_blocking={UMotherBlocking}; abbrev_m_nome={AbbrevMName}; abbrev_u_ref_nome={AbbrevUName}; prior_ativo={ActivePrior}; prior_candidato_par={CandidatePairPrior}; prior_pares={CandidatePairs}; prior_recall={CandidateRecall}; T_calibrado={Threshold}; piso_segundo_candidato={ConflictFloor}; margem_logodds_calibrada={ConflictMargin}; pareto={ParetoCount}; val_fp={ValidationFp}; test_fp={TestFp}; corpus_capturado_em={CorpusCapturedAt:O}; amostra={SampleMethod}; pool={Pool}.",
                version, ruleSet.RuleSetVersion, statistics.PopulationSize, matchedPairs.Count, unmatchedCandidatePairs.Count,
                unmatchedPairs.Count, unmatchedSample.CandidatePoolSize, ibgeNominalUPairCount, ibgeReference.Code,
                persistedParameters["NOMINAL_U_NOME_SOURCE_BLOCKING_CONDITIONED"],
                persistedParameters["NOMINAL_U_NOME_MAE_SOURCE_BLOCKING_CONDITIONED"],
                persistedParameters["DIAG_ABBREV_M_NOME_SUPPORT"], persistedParameters["DIAG_ABBREV_U_NOME_SUPPORT"],
                persistedParameters[LinkageParameterCatalog.PriorMatchProbability],
                candidatePrior.MatchProbability,
                candidatePrior.TotalCandidatePairs,
                candidatePrior.CandidateRecall,
                persistedParameters[LinkageParameterCatalog.Threshold],
                persistedParameters[LinkageParameterCatalog.DualThresholdConflictFloor],
                persistedParameters[LinkageParameterCatalog.LogOddsConflictMargin],
                persistedParameters["FS_DECISION_CALIBRATION_FRONTIER"],
                persistedParameters["FS_DECISION_CALIBRATION_VALIDATION_FP"],
                persistedParameters["FS_DECISION_CALIBRATION_TEST_FP"],
                corpusCapturedAtUtc, SqlServerSampleMethod, samplePoolSize);
        }
        catch (OperationCanceledException) when (pipelineLease.IsLost)
        {
            await MarkModelFailedAsync(connection, modelId, "PIPELINE_COORDINATION_LOST", CancellationToken.None);
            throw new InvalidOperationException($"Sessão coordenadora do pipeline foi perdida durante GENERATE_DRAFT (SPID={pipelineLease.SessionId}); geração abortada fail-closed.");
        }
        catch (Exception ex)
        {
            await MarkModelFailedAsync(connection, modelId, ex.Message, CancellationToken.None);
            throw;
        }
    }

    private static IReadOnlyDictionary<string, decimal> ApplyNominalUConvergence(
        IReadOnlyDictionary<string, decimal> estimatedParameters,
        IbgeNominalUReferenceInfo reference,
        IbgeNominalUBootstrapEstimate personName,
        IbgeNominalUBootstrapEstimate motherName,
        IReadOnlyList<BlockingPassNominalUSupport> passSupport,
        NominalUConvergenceOptions options)
    {
        var result = new Dictionary<string, decimal>(
            NominalUConvergence.Apply(
                estimatedParameters,
                reference,
                personName,
                motherName,
                passSupport,
                options),
            StringComparer.Ordinal);

        // m e u podem vir de fontes diferentes durante bootstrap e também sofrem ruído
        // amostral depois da convergência. A MLE ordenada impede que o LLR aumente quando
        // a concordância nominal degrada, preservando a estimativa irrestrita para auditoria.
        ApplyOrderedNameLikelihoodRatioMle(result, "NOME");
        ApplyOrderedNameLikelihoodRatioMle(result, "NOME_MAE");
        result["ORDER_RESTRICTED_NAME_LLR_MLE_V1"] = 1m;
        return result;
    }

    private static void ApplyOrderedNameLikelihoodRatioMle(
        IDictionary<string, decimal> parameters,
        string field)
    {
        var states = LinkageParameterCatalog.NameStates.ToArray();
        var m = states.Select(state => parameters[$"M_{field}_{state}"]).ToArray();
        var u = states.Select(state => parameters[$"U_{field}_{state}"]).ToArray();

        for (var i = 0; i < states.Length; i++)
        {
            if (m[i] <= 0m || u[i] <= 0m)
                throw new InvalidOperationException($"MLE ordenada exige m/u positivos em {field}_{states[i]}.");
            parameters[$"UNRESTRICTED_M_{field}_{states[i]}"] = m[i];
        }

        var blocks = new List<(int Start, int End, decimal M, decimal U)>();
        for (var i = 0; i < states.Length; i++)
        {
            blocks.Add((i, i, m[i], u[i]));
            while (blocks.Count >= 2)
            {
                var right = blocks[^1];
                var left = blocks[^2];
                // EXACT >= HIGH >= MEDIUM >= LOW em LLR equivale a m/u não crescente.
                if (left.M / left.U >= right.M / right.U)
                    break;

                blocks.RemoveRange(blocks.Count - 2, 2);
                blocks.Add((left.Start, right.End, left.M + right.M, left.U + right.U));
            }
        }

        var adjustedStates = 0;
        var maxAbsoluteDeltaLlr = 0m;
        var blockOrdinal = 0;
        foreach (var block in blocks)
        {
            blockOrdinal++;
            var ratio = block.M / block.U;
            for (var i = block.Start; i <= block.End; i++)
            {
                var unrestrictedRatio = m[i] / u[i];
                var adjustedM = u[i] * ratio;
                parameters[$"M_{field}_{states[i]}"] = adjustedM;
                parameters[$"ORDER_RESTRICTED_BLOCK_{field}_{states[i]}"] = blockOrdinal;

                var deltaLlr = Convert.ToDecimal(Math.Log(Convert.ToDouble(ratio / unrestrictedRatio)));
                parameters[$"ORDER_RESTRICTED_DELTA_LLR_{field}_{states[i]}"] = deltaLlr;
                if (adjustedM != m[i])
                    adjustedStates++;
                maxAbsoluteDeltaLlr = Math.Max(maxAbsoluteDeltaLlr, Math.Abs(deltaLlr));
            }
        }

        parameters[$"ORDER_RESTRICTED_ADJUSTED_STATES_{field}"] = adjustedStates;
        parameters[$"ORDER_RESTRICTED_MAX_ABS_DELTA_LLR_{field}"] = maxAbsoluteDeltaLlr;
    }

    private static IReadOnlyDictionary<string, decimal> BuildPersistedParameters(
        IReadOnlyDictionary<string, decimal> estimatedParameters,
        PopulationStatistics statistics,
        int samplePoolSize,
        int minimumIndependentMatchedPairs,
        int unmatchedCandidateSampleSize,
        IReadOnlyDictionary<string, long> semanticBirthPoolSupport,
        long conditionedCandidatePoolSize)
    {
        var parameters = new Dictionary<string, decimal>(estimatedParameters, StringComparer.Ordinal)
        {
            ["POPULATION_SIZE"] = statistics.PopulationSize,
            ["POPULATION_WITH_CPF"] = statistics.WithCpf,
            ["DISTINCT_FULL_NAME_APPROX"] = statistics.DistinctFullNames,
            ["DISTINCT_MOTHER_NAME_APPROX"] = statistics.DistinctMotherNames,
            ["DISTINCT_BIRTH_DATE"] = statistics.DistinctBirthDates,
            ["TRAINING_SAMPLE_POOL_SIZE"] = samplePoolSize,
            ["MIN_M_INDEPENDENT_PAIRS"] = minimumIndependentMatchedPairs,
            ["BLOCKING_U_CANDIDATE_SAMPLE_SIZE"] = unmatchedCandidateSampleSize,
            ["BLOCKING_U_CONDITIONED_CANDIDATE_POOL_SIZE"] = conditionedCandidatePoolSize
        };
        foreach (var state in BirthDateSemanticEvidence.States)
            parameters[$"POOL_SUPPORT_U_NASCIMENTO_SEMANTICO_{state}"] = semanticBirthPoolSupport.TryGetValue(state, out var count) ? count : 0;

        return parameters.ToDictionary(
            static pair => pair.Key,
            static pair => decimal.Round(pair.Value, 12, MidpointRounding.AwayFromZero),
            StringComparer.Ordinal);
    }

    private async Task<int> CreateGeneratingModelAsync(SqlConnection connection, Guid modelId, string algorithmVersion, string normalizationVersion, int samplePoolSize, long ibgeReferenceId, LinkageModelConfigurationBundle modelBundle, CancellationToken cancellationToken)
    {
        await using var transaction = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.Serializable, cancellationToken);
        try
        {
            var command = new SqlCommand(
                """
                DECLARE @lock_result INT;
                EXEC @lock_result = sys.sp_getapplock @Resource = 'Jornada.Linkage.Parameters.Version', @LockMode = 'Exclusive', @LockOwner = 'Transaction', @LockTimeout = 60000;
                IF @lock_result < 0 THROW 51009, 'Não foi possível obter lock para versionamento do modelo.', 1;
                DECLARE @versao INT = (SELECT ISNULL(MAX(versao),0)+1 FROM identidade.modelo_linkage WITH (UPDLOCK,HOLDLOCK));
                INSERT identidade.modelo_linkage(modelo_id,versao,status,algoritmo_versao,normalizacao_versao,deduplicacao_metodo,base_referencia,snapshot_referencia,registros_lidos,pessoas_unicas,gerado_em,ativado_em,snapshot_capturado_em,amostra_metodo,amostra_pool_tamanho,amostra_m_tamanho,amostra_u_tamanho,falha_resumo,frequencia_nome_versao_id,model_config_bundle_version,model_config_bundle_fingerprint_sha256)
                VALUES(@modelo_id,@versao,'GERANDO',@algoritmo,@normalizacao,'GOLD_PESSOA_UUID_PK','gold.pessoa',NULL,NULL,NULL,SYSDATETIMEOFFSET(),NULL,NULL,@amostra_metodo,@pool,NULL,NULL,NULL,@ibge_ref,@model_bundle_version,@model_bundle_fingerprint);
                SELECT @versao;
                """, connection, transaction);
            command.Parameters.Add("@modelo_id", SqlDbType.UniqueIdentifier).Value = modelId;
            command.Parameters.Add("@algoritmo", SqlDbType.NVarChar, 80).Value = algorithmVersion;
            command.Parameters.Add("@normalizacao", SqlDbType.NVarChar, 80).Value = normalizationVersion;
            command.Parameters.Add("@ibge_ref", SqlDbType.BigInt).Value = ibgeReferenceId;
            command.Parameters.Add("@amostra_metodo", SqlDbType.NVarChar, 80).Value = SqlServerSampleMethod;
            command.Parameters.Add("@pool", SqlDbType.Int).Value = samplePoolSize;
            command.Parameters.Add("@model_bundle_version", SqlDbType.NVarChar, 120).Value = modelBundle.BundleVersion;
            command.Parameters.Add("@model_bundle_fingerprint", SqlDbType.Char, 64).Value = modelBundle.FingerprintSha256;
            var version = Convert.ToInt32(await command.ExecuteScalarAsync(cancellationToken), CultureInfo.InvariantCulture);
            await transaction.CommitAsync(cancellationToken);
            return version;
        }
        catch { await transaction.RollbackAsync(cancellationToken); throw; }
    }

    private async Task<DateTime> ReadCorpusTimestampAsync(SqlConnection connection, CancellationToken cancellationToken)
    {
        var command = new SqlCommand("SELECT SYSUTCDATETIME();", connection);
        return Convert.ToDateTime(await command.ExecuteScalarAsync(cancellationToken), CultureInfo.InvariantCulture);
    }

    private async Task<PopulationStatistics> ReadPopulationStatisticsAsync(SqlConnection connection, CancellationToken cancellationToken)
    {
        var command = new SqlCommand(
            """
            SELECT COUNT_BIG(*) AS population_size,
                   SUM(CONVERT(BIGINT,CASE WHEN g.cpf IS NOT NULL THEN 1 ELSE 0 END)) AS with_cpf,
                   APPROX_COUNT_DISTINCT(g.nome_completo) AS distinct_full_name,
                   APPROX_COUNT_DISTINCT(g.nome_mae) AS distinct_mother_name,
                   APPROX_COUNT_DISTINCT(g.data_nascimento) AS distinct_birth_date,
                   MAX(g.atualizado_em) AS max_updated_at
            FROM gold.pessoa g
            WHERE g.estado_identidade=N'REFERENCIA'
              AND NOT EXISTS (
                SELECT 1
                FROM identidade.vinculo_fonte vf
                JOIN silver.pessoa_observacao po
                  ON po.pessoa_observacao_id=vf.pessoa_observacao_id
                WHERE vf.pessoa_uuid=g.pessoa_uuid
                  AND po.codigo_pessoa_origem LIKE N'SCALE-VAL-%'
            );
            """, connection)
        { CommandTimeout = Math.Max(30, configuration.GetValue("LinkageParameters:ReadCommandTimeoutSeconds", 900)) };
        await using var reader = await command.ExecuteReaderAsync(cancellationToken);
        if (!await reader.ReadAsync(cancellationToken)) return new PopulationStatistics(0, 0, 0, 0, 0, null);
        return new PopulationStatistics(reader.GetInt64(0), reader.IsDBNull(1) ? 0 : reader.GetInt64(1),
            Convert.ToInt64(reader.GetValue(2), CultureInfo.InvariantCulture), Convert.ToInt64(reader.GetValue(3), CultureInfo.InvariantCulture),
            Convert.ToInt64(reader.GetValue(4), CultureInfo.InvariantCulture), reader.IsDBNull(5) ? null : reader.GetFieldValue<DateTimeOffset>(5));
    }

    private async Task<IReadOnlyList<IdentityTrainingPair>> ReadDeterministicMatchedPairsAsync(
        SqlConnection connection,
        int sampleSize,
        int samplePoolSize,
        int decisionCalibrationSeed,
        int validationBasisPoints,
        int testBasisPoints,
        CancellationToken cancellationToken)
    {
        var command = new SqlCommand(
            """
            WITH gold_sample AS (
                SELECT TOP (@pool_size) g.pessoa_uuid
                FROM gold.pessoa g
                WHERE g.estado_identidade=N'REFERENCIA'
                  AND CONVERT(int,SUBSTRING(HASHBYTES('SHA2_256',CONVERT(varchar(100),CONCAT(@decision_seed,':',LOWER(CONVERT(varchar(36),g.pessoa_uuid))))),1,3)) % 10000 < @train_cut
                  AND NOT EXISTS (
                    SELECT 1
                    FROM identidade.vinculo_fonte vf_val
                    JOIN silver.pessoa_observacao po_val
                      ON po_val.pessoa_observacao_id=vf_val.pessoa_observacao_id
                    WHERE vf_val.pessoa_uuid=g.pessoa_uuid
                      AND po_val.codigo_pessoa_origem LIKE N'SCALE-VAL-%'
                )
                ORDER BY g.pessoa_uuid
            ), obs_por_gestor AS (
                SELECT vf.pessoa_uuid,po.gestor_id,po.pessoa_observacao_id,po.nome_completo,po.data_nascimento,po.nome_mae,
                       ROW_NUMBER() OVER (PARTITION BY vf.pessoa_uuid,po.gestor_id ORDER BY po.source_as_of DESC,po.pessoa_observacao_id DESC) AS rn_gestor
                FROM gold_sample gs
                JOIN identidade.vinculo_fonte vf ON vf.pessoa_uuid=gs.pessoa_uuid AND vf.ativo=1 AND vf.status='RESOLVIDO' AND vf.metodo_resolucao='CPF_DETERMINISTICO'
                JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=vf.pessoa_observacao_id
                WHERE po.cpf IS NOT NULL
                  -- CPF2099_TRUTH_LINEAGE_BEGIN
                  AND NOT EXISTS (
                    SELECT 1 FROM identidade.identity_map im
                    JOIN identidade.identity_map_estado_evento ie ON ie.identity_map_id=im.identity_map_id
                    WHERE im.pessoa_uuid=vf.pessoa_uuid AND im.tipo=N'CPF'
                      AND ie.motivo=N'CPF_MAP_PRIMEIRA_ANCORA_GOLD_2099'
                  )
                  -- CPF2099_TRUTH_LINEAGE_END
                  AND po.nome_completo IS NOT NULL
                  AND po.data_nascimento IS NOT NULL
                  AND po.codigo_pessoa_origem NOT LIKE N'SCALE-VAL-%'
            ), fontes_independentes AS (
                SELECT opg.pessoa_uuid,opg.gestor_id,g.codigo AS gestor_codigo,opg.pessoa_observacao_id,opg.nome_completo,opg.data_nascimento,opg.nome_mae,
                       ROW_NUMBER() OVER (PARTITION BY opg.pessoa_uuid ORDER BY HASHBYTES('SHA2_256',CONCAT(CONVERT(nvarchar(36),opg.pessoa_uuid),':',CONVERT(nvarchar(20),opg.gestor_id))),opg.gestor_id,opg.pessoa_observacao_id) AS rn_fonte,
                       COUNT_BIG(*) OVER (PARTITION BY opg.pessoa_uuid) AS qtd_fontes
                FROM obs_por_gestor opg JOIN ref.gestor g ON g.gestor_id=opg.gestor_id WHERE opg.rn_gestor=1
            )
            SELECT TOP (@sample_size) a.nome_completo,a.data_nascimento,a.nome_mae,b.nome_completo,b.data_nascimento,b.nome_mae,a.gestor_codigo,b.gestor_codigo
            FROM fontes_independentes a JOIN fontes_independentes b ON b.pessoa_uuid=a.pessoa_uuid AND a.rn_fonte=1 AND b.rn_fonte=2
            WHERE a.qtd_fontes>=2 AND a.gestor_id<>b.gestor_id
            ORDER BY HASHBYTES('SHA2_256',CONVERT(nvarchar(36),a.pessoa_uuid)),a.pessoa_uuid;
            """, connection)
        { CommandTimeout = Math.Max(30, configuration.GetValue("LinkageParameters:ReadCommandTimeoutSeconds", 900)) };
        command.Parameters.Add("@sample_size", SqlDbType.Int).Value = sampleSize;
        command.Parameters.Add("@pool_size", SqlDbType.Int).Value = samplePoolSize;
        command.Parameters.Add("@decision_seed", SqlDbType.Int).Value = decisionCalibrationSeed;
        command.Parameters.Add("@train_cut", SqlDbType.Int).Value = 10_000 - validationBasisPoints - testBasisPoints;
        return await ReadTrainingPairsAsync(command, cancellationToken);
    }

    private async Task<IReadOnlyList<IdentityTrainingPair>> ReadGoldUnmatchedPairsAsync(
        SqlConnection connection,
        string normalizationVersion,
        int sampleSize,
        int samplePoolSize,
        int decisionCalibrationSeed,
        int validationBasisPoints,
        int testBasisPoints,
        CancellationToken cancellationToken)
    {
        var projection = BlockingCandidateFeatureCatalog.CurrentResolutionProjectionPlan;
        var features = BlockingCandidateFeatureCatalog.RequiredCalibratorCandidates;
        var featureParameters = features.Select((_, index) => $"@feature_{index}").ToArray();
        var command = new SqlCommand(
            $"""
            WITH gold_sample AS (
                SELECT TOP (@pool_size) g.pessoa_uuid,g.nome_completo,g.data_nascimento,g.nome_mae
                FROM gold.pessoa g
                WHERE g.estado_identidade=N'REFERENCIA'
                  -- CPF2099_TRUTH_NEGATIVE_BEGIN
                  AND NOT EXISTS (
                    SELECT 1 FROM identidade.identity_map im
                    JOIN identidade.identity_map_estado_evento ie ON ie.identity_map_id=im.identity_map_id
                    WHERE im.pessoa_uuid=g.pessoa_uuid AND im.tipo=N'CPF'
                      AND ie.motivo=N'CPF_MAP_PRIMEIRA_ANCORA_GOLD_2099'
                  )
                  -- CPF2099_TRUTH_NEGATIVE_END
                  AND CONVERT(int,SUBSTRING(HASHBYTES('SHA2_256',CONVERT(varchar(100),CONCAT(@decision_seed,':',LOWER(CONVERT(varchar(36),g.pessoa_uuid))))),1,3)) % 10000 < @train_cut
                  AND g.nome_completo IS NOT NULL
                  AND g.data_nascimento IS NOT NULL
                  AND NOT EXISTS (
                    SELECT 1
                    FROM identidade.vinculo_fonte vf_val
                    JOIN silver.pessoa_observacao po_val
                      ON po_val.pessoa_observacao_id=vf_val.pessoa_observacao_id
                    WHERE vf_val.pessoa_uuid=g.pessoa_uuid
                      AND po_val.codigo_pessoa_origem LIKE N'SCALE-VAL-%'
                )
                ORDER BY g.pessoa_uuid
            ), eligible_keys AS (
                SELECT DISTINCT k.pessoa_uuid,k.atributo,k.valor_normalizado
                FROM identidade.blocking_chave k JOIN gold_sample gs ON gs.pessoa_uuid=k.pessoa_uuid
                WHERE k.normalizacao_versao=@normalizacao AND k.projection_schema_version=@projection_schema
                  AND k.projection_fingerprint_sha256=@projection_fingerprint AND k.atributo IN ({string.Join(",", featureParameters)})
                  AND (k.semantica_temporal<>'STABLE_IDENTITY_DATUM' OR k.vigencia_fim IS NULL)
            ), ranked_keys AS (
                SELECT pessoa_uuid,atributo,valor_normalizado,
                       ROW_NUMBER() OVER (PARTITION BY atributo,valor_normalizado ORDER BY HASHBYTES('SHA2_256',CONVERT(nvarchar(36),pessoa_uuid)),pessoa_uuid) AS rn
                FROM eligible_keys
            ), candidate_pairs AS (
                SELECT DISTINCT a.pessoa_uuid AS a_uuid,b.pessoa_uuid AS b_uuid
                FROM ranked_keys a JOIN ranked_keys b ON b.atributo=a.atributo AND b.valor_normalizado=a.valor_normalizado AND b.rn=a.rn+1
                WHERE a.rn % 2=1 AND a.pessoa_uuid<>b.pessoa_uuid
            )
            SELECT TOP (@sample_size) a.nome_completo,a.data_nascimento,a.nome_mae,b.nome_completo,b.data_nascimento,b.nome_mae
            FROM candidate_pairs p JOIN gold_sample a ON a.pessoa_uuid=p.a_uuid JOIN gold_sample b ON b.pessoa_uuid=p.b_uuid
            ORDER BY HASHBYTES('SHA2_256',CONCAT(CONVERT(nvarchar(36),p.a_uuid),':',CONVERT(nvarchar(36),p.b_uuid))),p.a_uuid,p.b_uuid;
            """, connection)
        { CommandTimeout = Math.Max(30, configuration.GetValue("LinkageParameters:ReadCommandTimeoutSeconds", 900)) };
        command.Parameters.Add("@sample_size", SqlDbType.Int).Value = sampleSize;
        command.Parameters.Add("@pool_size", SqlDbType.Int).Value = samplePoolSize;
        command.Parameters.Add("@normalizacao", SqlDbType.NVarChar, 80).Value = normalizationVersion;
        command.Parameters.Add("@projection_schema", SqlDbType.NVarChar, 120).Value = projection.SchemaVersion;
        command.Parameters.Add("@projection_fingerprint", SqlDbType.Char, 64).Value = projection.Fingerprint;
        command.Parameters.Add("@decision_seed", SqlDbType.Int).Value = decisionCalibrationSeed;
        command.Parameters.Add("@train_cut", SqlDbType.Int).Value = 10_000 - validationBasisPoints - testBasisPoints;
        for (var index = 0; index < features.Count; index++) command.Parameters.Add(featureParameters[index], SqlDbType.NVarChar, 80).Value = features[index];
        return await ReadTrainingPairsAsync(command, cancellationToken);
    }

    private static async Task<IReadOnlyList<IdentityTrainingPair>> ReadTrainingPairsAsync(SqlCommand command, CancellationToken cancellationToken)
    {
        var result = new List<IdentityTrainingPair>();
        await using var reader = await command.ExecuteReaderAsync(cancellationToken);
        while (await reader.ReadAsync(cancellationToken))
            result.Add(new IdentityTrainingPair(
                reader.GetString(0),
                DateOnly.FromDateTime(reader.GetDateTime(1)),
                reader.IsDBNull(2) ? null : reader.GetString(2),
                reader.GetString(3),
                DateOnly.FromDateTime(reader.GetDateTime(4)),
                reader.IsDBNull(5) ? null : reader.GetString(5),
                reader.FieldCount > 6 && !reader.IsDBNull(6) ? reader.GetString(6) : null,
                reader.FieldCount > 7 && !reader.IsDBNull(7) ? reader.GetString(7) : null));
        return result;
    }

    private async Task PublishDraftModelAsync(
        SqlConnection connection,
        Guid modelId,
        DateTime corpusCapturedAtUtc,
        PopulationStatistics statistics,
        IReadOnlyList<IdentityTrainingPair> matchedPairs,
        int unmatchedSampleSize,
        IReadOnlyDictionary<string, decimal> parameters,
        LinkageDynamicRuleSet ruleSet,
        IbgeNominalUReferenceInfo ibgeReference,
        PreparedNominalTermFrequency termFrequency,
        Dt15BlockingPairDiagnosticResult dt15Comparison,
        CancellationToken cancellationToken)
    {
        await using var transaction = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.ReadCommitted, cancellationToken);
        try
        {
            // A base ATIVA não pode mudar entre a comparação e a publicação
            // do RASCUNHO. O lock cobre inclusive a ausência de ATIVO inicial.
            await using (var guard = new SqlCommand("""
                SELECT modelo_id
                  FROM identidade.modelo_linkage WITH (UPDLOCK,HOLDLOCK)
                 WHERE status=N'ATIVO';
                """, connection, transaction))
            await using (var reader = await guard.ExecuteReaderAsync(cancellationToken))
            {
                Guid? currentActive = null;
                if (await reader.ReadAsync(cancellationToken))
                    currentActive = reader.GetGuid(0);
                if (await reader.ReadAsync(cancellationToken)
                    || currentActive != dt15Comparison.ActiveModelId)
                    throw new InvalidOperationException(
                        "DT-15: modelo ATIVO mudou durante a comparação; " +
                        "RASCUNHO não será publicado com base histórica incorreta.");
            }

            foreach (var (name, value) in parameters)
            {
                var command = new SqlCommand("INSERT identidade.parametro_linkage(modelo_id,nome,valor) VALUES(@modelo_id,@nome,@valor);", connection, transaction);
                command.Parameters.Add("@modelo_id", SqlDbType.UniqueIdentifier).Value = modelId;
                command.Parameters.Add("@nome", SqlDbType.NVarChar, 100).Value = name;
                var valueParameter = command.Parameters.Add("@valor", SqlDbType.Decimal); valueParameter.Precision = 30; valueParameter.Scale = 12; valueParameter.Value = value;
                await command.ExecuteNonQueryAsync(cancellationToken);
            }

            var statisticsRows = new (string Name, decimal Value, string Method)[]
            {
                ("POPULATION_SIZE", statistics.PopulationSize, "COUNT_BIG"),
                ("POPULATION_WITH_CPF", statistics.WithCpf, "SUM_CASE"),
                ("DISTINCT_FULL_NAME", statistics.DistinctFullNames, "APPROX_COUNT_DISTINCT"),
                ("DISTINCT_MOTHER_NAME", statistics.DistinctMotherNames, "APPROX_COUNT_DISTINCT"),
                ("DISTINCT_BIRTH_DATE", statistics.DistinctBirthDates, "APPROX_COUNT_DISTINCT")
            };
            foreach (var row in statisticsRows)
            {
                var command = new SqlCommand("INSERT identidade.estatistica_linkage(modelo_id,nome,valor,metodo) VALUES(@modelo_id,@nome,@valor,@metodo);", connection, transaction);
                command.Parameters.Add("@modelo_id", SqlDbType.UniqueIdentifier).Value = modelId;
                command.Parameters.Add("@nome", SqlDbType.NVarChar, 100).Value = row.Name;
                var valueParameter = command.Parameters.Add("@valor", SqlDbType.Decimal); valueParameter.Precision = 30; valueParameter.Scale = 6; valueParameter.Value = row.Value;
                command.Parameters.Add("@metodo", SqlDbType.NVarChar, 80).Value = row.Method;
                await command.ExecuteNonQueryAsync(cancellationToken);
            }

            // Estatísticas agregadas de comparação PARCIAL. O método inclui o
            // identificador do ATIVO-base (não é identidade de cidadão).
            // Incomparável != delta zero: não persistir métricas de baseline
            // nem diferenças se o ruleset anterior não for elegível.
            var dt15Method = Dt15BlockingPairDiagnostic.MethodVersion + ":" +
                (dt15Comparison.ActiveModelId?.ToString("N") ?? "SEM_ATIVO");
            var dt15Rows = new List<(string Name, decimal Value)>
            {
                ("DT15_BLOCKING_PAIR_COMPARABLE", dt15Comparison.IsComparable ? 1m : 0m),
                ("DT15_BLOCKING_PAIR_STATUS_CODE", dt15Comparison.StatusCode),
                ("DT15_BLOCKING_PAIR_M_WEIGHT", dt15Comparison.MatchedPairWeight),
                ("DT15_BLOCKING_PAIR_U_WEIGHT", dt15Comparison.NonMatchedPairWeight),
                ("DT15_BLOCKING_DRAFT_RECALL", Convert.ToDecimal(dt15Comparison.Draft.TrueMatchRecall)),
                ("DT15_BLOCKING_DRAFT_REDUCTION", Convert.ToDecimal(dt15Comparison.Draft.ReductionRatio)),
                ("DT15_BLOCKING_DRAFT_M_COVERAGE", Convert.ToDecimal(dt15Comparison.Draft.CompleteMatchCoverage))
            };
            if (dt15Comparison.ActiveModelVersion is int activeVersion)
                dt15Rows.Add(("DT15_BLOCKING_BASE_VERSION", activeVersion));
            if (dt15Comparison.Active is { } activeDiagnostic)
            {
                dt15Rows.Add(("DT15_BLOCKING_ACTIVE_RECALL", Convert.ToDecimal(activeDiagnostic.TrueMatchRecall)));
                dt15Rows.Add(("DT15_BLOCKING_ACTIVE_REDUCTION", Convert.ToDecimal(activeDiagnostic.ReductionRatio)));
                dt15Rows.Add(("DT15_BLOCKING_RECALL_DELTA", Convert.ToDecimal(dt15Comparison.RecallDelta!.Value)));
                dt15Rows.Add(("DT15_BLOCKING_REDUCTION_DELTA", Convert.ToDecimal(dt15Comparison.ReductionDelta!.Value)));
                dt15Rows.Add(("DT15_BLOCKING_ACTIVE_M_COVERAGE", Convert.ToDecimal(activeDiagnostic.CompleteMatchCoverage)));
            }
            foreach (var (name, value) in dt15Rows)
            {
                await using var evidence = new SqlCommand("""
                    INSERT identidade.estatistica_linkage(modelo_id,nome,valor,metodo)
                    VALUES(@model_id,@name,@value,@method);
                    """, connection, transaction);
                evidence.Parameters.Add("@model_id", SqlDbType.UniqueIdentifier).Value = modelId;
                evidence.Parameters.Add("@name", SqlDbType.NVarChar, 100).Value = name;
                var metric = evidence.Parameters.Add("@value", SqlDbType.Decimal);
                metric.Precision = 30; metric.Scale = 6; metric.Value = Math.Round(value, 6);
                evidence.Parameters.Add("@method", SqlDbType.NVarChar, 80).Value = dt15Method;
                await evidence.ExecuteNonQueryAsync(cancellationToken);
            }

            var gestorPairDistribution = matchedPairs.Where(p => !string.IsNullOrWhiteSpace(p.LeftSourceCode) && !string.IsNullOrWhiteSpace(p.RightSourceCode))
                .GroupBy(p => string.CompareOrdinal(p.LeftSourceCode, p.RightSourceCode) <= 0 ? $"{p.LeftSourceCode}__{p.RightSourceCode}" : $"{p.RightSourceCode}__{p.LeftSourceCode}", StringComparer.Ordinal)
                .OrderBy(g => g.Key, StringComparer.Ordinal);
            foreach (var pair in gestorPairDistribution)
            {
                var command = new SqlCommand("INSERT identidade.estatistica_linkage(modelo_id,nome,valor,metodo) VALUES(@modelo_id,@nome,@valor,@metodo);", connection, transaction);
                command.Parameters.Add("@modelo_id", SqlDbType.UniqueIdentifier).Value = modelId;
                command.Parameters.Add("@nome", SqlDbType.NVarChar, 100).Value = $"M_GESTOR_PAIR_{pair.Key}";
                var valueParameter = command.Parameters.Add("@valor", SqlDbType.Decimal); valueParameter.Precision = 30; valueParameter.Scale = 6; valueParameter.Value = pair.LongCount();
                command.Parameters.Add("@metodo", SqlDbType.NVarChar, 80).Value = "STABLE_HASH_PAIR_SAMPLE";
                await command.ExecuteNonQueryAsync(cancellationToken);
            }

            await NominalTermFrequencyReferenceStore.WriteAsync(
                connection, transaction, modelId, termFrequency, cancellationToken);
            await LinkageRuleSetWriter.WriteAsync(connection, transaction, modelId, ruleSet, cancellationToken);
            var goldSnapshot = statistics.MaxGoldUpdatedAt is null
                ? $"gold.pessoa;corpus_utc={corpusCapturedAtUtc:O}"
                : $"gold.pessoa;corpus_utc={corpusCapturedAtUtc:O};max_atualizado={statistics.MaxGoldUpdatedAt:O}";
            var snapshotReference = $"{goldSnapshot};ibge={ibgeReference.Code};ibge_sha={ibgeReference.ContentSha256}";
            var update = new SqlCommand(
                """
                UPDATE identidade.modelo_linkage
                SET status='RASCUNHO',snapshot_referencia=@snapshot_referencia,registros_lidos=@population,pessoas_unicas=@population,
                    snapshot_capturado_em=@snapshot_capturado_em,amostra_m_tamanho=@m_size,amostra_u_tamanho=@u_size,falha_resumo=NULL
                WHERE modelo_id=@modelo_id AND status='GERANDO';
                IF @@ROWCOUNT<>1 THROW 51020, 'Modelo deixou de estar em GERANDO antes da publicação do RASCUNHO.', 1;
                """, connection, transaction);
            update.Parameters.Add("@modelo_id", SqlDbType.UniqueIdentifier).Value = modelId;
            update.Parameters.Add("@snapshot_referencia", SqlDbType.NVarChar, 300).Value = snapshotReference;
            update.Parameters.Add("@population", SqlDbType.BigInt).Value = statistics.PopulationSize;
            update.Parameters.Add("@snapshot_capturado_em", SqlDbType.DateTime2).Value = corpusCapturedAtUtc;
            update.Parameters.Add("@m_size", SqlDbType.Int).Value = matchedPairs.Count;
            update.Parameters.Add("@u_size", SqlDbType.Int).Value = unmatchedSampleSize;
            await update.ExecuteNonQueryAsync(cancellationToken);
            await transaction.CommitAsync(cancellationToken);
        }
        catch { await transaction.RollbackAsync(cancellationToken); throw; }
    }

    private async Task MarkModelFailedAsync(SqlConnection connection, Guid modelId, string message, CancellationToken cancellationToken)
    {
        if (connection.State != ConnectionState.Open) return;
        var summary = message.Length <= 500 ? message : message[..500];
        var command = new SqlCommand("UPDATE identidade.modelo_linkage SET status='FALHOU',falha_resumo=@falha WHERE modelo_id=@modelo_id AND status='GERANDO';", connection);
        command.Parameters.Add("@modelo_id", SqlDbType.UniqueIdentifier).Value = modelId;
        command.Parameters.Add("@falha", SqlDbType.NVarChar, 500).Value = summary;
        await command.ExecuteNonQueryAsync(cancellationToken);
    }

    private async Task ValidateDraftAsync(int version, CancellationToken cancellationToken)
    {
        var conferenceTolerance = LoadPromotionConferenceTolerance();
        await using var connection = await operationalSql.OpenAsync(cancellationToken);
        await using var transaction = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.Serializable, cancellationToken);
        try
        {
            var command = new SqlCommand(
                $"""
                DECLARE @modelo_id UNIQUEIDENTIFIER; DECLARE @status NVARCHAR(20); DECLARE @registros BIGINT; DECLARE @pessoas BIGINT; DECLARE @amostra_metodo NVARCHAR(80); DECLARE @algoritmo_versao NVARCHAR(80);
                SELECT @modelo_id=modelo_id,@status=status,@registros=registros_lidos,@pessoas=pessoas_unicas,@amostra_metodo=amostra_metodo,@algoritmo_versao=algoritmo_versao FROM identidade.modelo_linkage WITH (UPDLOCK,HOLDLOCK) WHERE versao=@versao;
                IF @modelo_id IS NULL THROW 51001, 'Modelo de linkage não encontrado.', 1;
                IF @status<>'RASCUNHO' THROW 51002, 'Somente modelo RASCUNHO pode ser validado.', 1;
                IF @pessoas IS NULL OR @pessoas<=0 OR @registros IS NULL OR @registros<>@pessoas THROW 51003, 'População de referência inválida.', 1;
                IF NOT EXISTS(SELECT 1 FROM identidade.estatistica_linkage WHERE modelo_id=@modelo_id) THROW 51004, 'Modelo sem estatísticas populacionais persistidas.', 1;
                IF EXISTS (SELECT req.nome FROM (VALUES
                    ('M_NOME_EXACT'),('M_NOME_HIGH'),('M_NOME_MEDIUM'),('M_NOME_LOW'),('U_NOME_EXACT'),('U_NOME_HIGH'),('U_NOME_MEDIUM'),('U_NOME_LOW'),
                    ('M_NOME_MAE_EXACT'),('M_NOME_MAE_HIGH'),('M_NOME_MAE_MEDIUM'),('M_NOME_MAE_LOW'),('U_NOME_MAE_EXACT'),('U_NOME_MAE_HIGH'),('U_NOME_MAE_MEDIUM'),('U_NOME_MAE_LOW'),
                    ('PRIOR_MATCH_PROBABILITY'),('PRIOR_BLOCK_MIN'),('PRIOR_BLOCK_MAX'),('T_LINKAGE'),('CONFLICT_MARGIN'),('M_SAMPLE_SIZE'),('U_SAMPLE_SIZE'),('POPULATION_SIZE'),('DISTINCT_BIRTH_DATE')) req(nome)
                    WHERE NOT EXISTS (SELECT 1 FROM identidade.parametro_linkage p WHERE p.modelo_id=@modelo_id AND p.nome=req.nome))
                    THROW 51010, 'Modelo probabilístico incompleto: parâmetros obrigatórios ausentes.', 1;
                IF @algoritmo_versao=@semantic_algorithm_version
                BEGIN
                    IF NOT EXISTS(SELECT 1 FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND nome='SCORING_BIRTH_SEMANTIC_EVIDENCE_V5' AND valor>=1) THROW 51015, 'Modelo V5 sem scoring semântico de nascimento habilitado.', 1;
                    IF EXISTS (SELECT req.nome FROM (VALUES
                        ('M_NASCIMENTO_SEMANTICO_EXACT'),('M_NASCIMENTO_SEMANTICO_DAY_MONTH_SWAP'),('M_NASCIMENTO_SEMANTICO_CENTURY_SHIFT'),('M_NASCIMENTO_SEMANTICO_ONE_DIGIT_ERROR'),('M_NASCIMENTO_SEMANTICO_TWO_DIGIT_ERROR'),('M_NASCIMENTO_SEMANTICO_PARTIAL_COMPONENT_AGREEMENT'),('M_NASCIMENTO_SEMANTICO_OTHER_DISAGREEMENT'),
                        ('U_NASCIMENTO_SEMANTICO_EXACT'),('U_NASCIMENTO_SEMANTICO_DAY_MONTH_SWAP'),('U_NASCIMENTO_SEMANTICO_CENTURY_SHIFT'),('U_NASCIMENTO_SEMANTICO_ONE_DIGIT_ERROR'),('U_NASCIMENTO_SEMANTICO_TWO_DIGIT_ERROR'),('U_NASCIMENTO_SEMANTICO_PARTIAL_COMPONENT_AGREEMENT'),('U_NASCIMENTO_SEMANTICO_OTHER_DISAGREEMENT')) req(nome)
                        WHERE NOT EXISTS (SELECT 1 FROM identidade.parametro_linkage p WHERE p.modelo_id=@modelo_id AND p.nome=req.nome)) THROW 51016, 'Modelo V5 sem distribuição semântica de nascimento completa.', 1;
                END
                IF EXISTS (SELECT 1 FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND (((((nome LIKE 'M[_]%' OR nome LIKE 'U[_]%') AND nome NOT IN('M_SAMPLE_SIZE','U_SAMPLE_SIZE')) OR nome IN('PRIOR_MATCH_PROBABILITY','PRIOR_BLOCK_MIN','PRIOR_BLOCK_MAX')) AND (valor<=0 OR valor>=1)) OR (nome='T_LINKAGE' AND (valor<=0 OR valor>1)) OR (nome='CONFLICT_MARGIN' AND (valor<=0 OR valor>=1)))) THROW 51011, 'Parâmetros probabilísticos fora do domínio esperado.', 1;
                IF (SELECT valor FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND nome='PRIOR_BLOCK_MIN') > (SELECT valor FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND nome='PRIOR_BLOCK_MAX') THROW 51012, 'PRIOR_BLOCK_MIN não pode ser maior que PRIOR_BLOCK_MAX.', 1;
                IF @amostra_metodo=@sqlserver_amostra_metodo AND @algoritmo_versao=@semantic_algorithm_version
                   AND NOT EXISTS(SELECT 1 FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND nome='MODEL_COHERENCE_ORDERED_NAME_LLR_V1' AND valor>=1)
                    THROW 51019, 'Modelo SQL Server V6 sem proveniência do gate de monotonicidade nominal.', 1;
                IF @amostra_metodo=@sqlserver_amostra_metodo AND @algoritmo_versao=@semantic_algorithm_version
                   AND NOT EXISTS(SELECT 1 FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND nome='FS_DECISION_THRESHOLD_PARETO_V1' AND valor>=1)
                    THROW 51021, 'Modelo SQL Server V6 sem calibração operacional de T_LINKAGE/margem por Pareto.', 1;
                IF @amostra_metodo=@sqlserver_amostra_metodo AND @algoritmo_versao=@semantic_algorithm_version
                   AND NOT EXISTS(SELECT 1 FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND nome='FS_DECISION_CALIBRATION_BASE_PERSON_SPLIT_V1' AND valor>=1)
                    THROW 51023, 'Modelo SQL Server V6 sem split por pessoa-base antes dos pares de treino.', 1;
                IF @amostra_metodo=@sqlserver_amostra_metodo AND @algoritmo_versao=@semantic_algorithm_version
                   AND NOT EXISTS(SELECT 1 FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND nome='NOMINAL_U_CONVERGENCE_V1' AND valor>=1)
                    THROW 51027, 'Modelo SQL Server V6 sem proveniência da convergência de u nominal condicionado ao blocking.', 1;
                IF @amostra_metodo=@sqlserver_amostra_metodo AND @algoritmo_versao=@semantic_algorithm_version
                   AND NOT EXISTS(SELECT 1 FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND nome='SCORING_DUAL_THRESHOLD_CONFLICT_FLOOR_V2' AND valor>=1)
                    THROW 51024, 'Modelo SQL Server V6 sem guarda de ambiguidade desacoplada de T_LINKAGE.', 1;
                IF @amostra_metodo=@sqlserver_amostra_metodo AND @algoritmo_versao=@semantic_algorithm_version
                   AND EXISTS(SELECT 1 FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND nome='SCORING_NON_UNIQUE_DEMOGRAPHIC_EXACT_GUARD_V1')
                    THROW 51026, 'Modelo V8 não admite guarda demográfica fixa legada.', 1;
                IF @amostra_metodo=@sqlserver_amostra_metodo AND @algoritmo_versao=@semantic_algorithm_version
                   AND EXISTS (
                       SELECT req.nome FROM (VALUES
                           ('SCORING_TERM_FREQUENCY_V1'),
                           ('TERM_FREQUENCY_WEIGHT'),
                           ('TERM_FREQUENCY_MIN_U'),
                           ('TF_NOMINAL_FIRST_TOKEN_V1')) req(nome)
                       WHERE NOT EXISTS(
                           SELECT 1 FROM identidade.parametro_linkage p
                           WHERE p.modelo_id=@modelo_id AND p.nome=req.nome AND p.valor>0))
                    THROW 51028, 'Modelo V8 sem contrato TF completo.', 1;
                IF @amostra_metodo=@sqlserver_amostra_metodo AND @algoritmo_versao=@semantic_algorithm_version
                   AND (
                       NOT EXISTS(SELECT 1 FROM identidade.frequencia_linkage WHERE modelo_id=@modelo_id AND atributo=N'NOME_PRENOME')
                       OR NOT EXISTS(SELECT 1 FROM identidade.frequencia_linkage WHERE modelo_id=@modelo_id AND atributo=N'NOME_MAE_PRENOME'))
                    THROW 51029, 'Modelo V8 sem snapshot TF persistido de pessoa e mãe.', 1;
                IF @amostra_metodo=@sqlserver_amostra_metodo AND @algoritmo_versao=@semantic_algorithm_version
                   AND NOT EXISTS(SELECT 1 FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND nome='DUAL_THRESHOLD_CONFLICT_FLOOR' AND valor>=0 AND valor<=1)
                    THROW 51025, 'Modelo SQL Server V6 sem piso calibrado válido para segundo candidato.', 1;
                IF @amostra_metodo=@sqlserver_amostra_metodo AND NOT EXISTS(SELECT 1 FROM identidade.linkage_ruleset r WHERE r.modelo_id=@modelo_id AND EXISTS(SELECT 1 FROM identidade.linkage_ruleset_passe rp WHERE rp.ruleset_id=r.ruleset_id) AND NOT EXISTS(SELECT 1 FROM identidade.linkage_ruleset_passe rp WHERE rp.ruleset_id=r.ruleset_id AND NOT EXISTS(SELECT 1 FROM identidade.linkage_ruleset_passe_campo rc WHERE rc.ruleset_id=rp.ruleset_id AND rc.passe_ordem=rp.passe_ordem))) THROW 51013, 'Modelo SQL Server sem ruleset dinâmico completo.', 1;
                {DecisionCalibrationRateGateSql}
                EXEC auditoria.sp_assert_conferencia_linkage_conforme
                    @modelo_id=@modelo_id,
                    @metodo_versao=@conference_method_version,
                    @tolerancia_versao=@conference_tolerance_version,
                    @max_llr_par_permitido=@conference_max_llr;
                EXEC auditoria.sp_assert_aprovacao_modelo_linkage @modelo_id=@modelo_id,@acao=N'VALIDATE';
                UPDATE identidade.modelo_linkage SET status='VALIDADO' WHERE modelo_id=@modelo_id;
                """, connection, transaction);
            command.Parameters.Add("@versao", SqlDbType.Int).Value = version;
            command.Parameters.Add("@sqlserver_amostra_metodo", SqlDbType.NVarChar, 80).Value = SqlServerSampleMethod;
            command.Parameters.Add("@semantic_algorithm_version", SqlDbType.NVarChar, 80).Value = CurrentAlgorithmVersion;
            AddConferenceGateParameters(command, conferenceTolerance);
            await command.ExecuteNonQueryAsync(cancellationToken);
            await transaction.CommitAsync(cancellationToken);
            logger.LogInformation("Modelo de linkage v{Version} validado explicitamente.", version);
        }
        catch { await transaction.RollbackAsync(cancellationToken); throw; }
    }

    private async Task ActivateValidatedAsync(int version, CancellationToken cancellationToken)
    {
        var conferenceTolerance = LoadPromotionConferenceTolerance();
        await using var connection = await operationalSql.OpenAsync(cancellationToken);
        await using var transaction = (SqlTransaction)await connection.BeginTransactionAsync(IsolationLevel.Serializable, cancellationToken);
        try
        {
            var command = new SqlCommand(
                $"""
                DECLARE @lock_result INT; EXEC @lock_result=sys.sp_getapplock @Resource='Jornada.Linkage.Parameters.Activation',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=60000;
                IF @lock_result<0 THROW 51006, 'Não foi possível obter lock para ativação do modelo.', 1;
                DECLARE @modelo_id UNIQUEIDENTIFIER; DECLARE @status NVARCHAR(20); DECLARE @amostra_metodo NVARCHAR(80); DECLARE @algoritmo_versao NVARCHAR(80);
                SELECT @modelo_id=modelo_id,@status=status,@amostra_metodo=amostra_metodo,@algoritmo_versao=algoritmo_versao FROM identidade.modelo_linkage WITH (UPDLOCK,HOLDLOCK) WHERE versao=@versao;
                IF @modelo_id IS NULL THROW 51007, 'Modelo de linkage não encontrado.', 1; IF @status='ATIVO' RETURN; IF @status<>'VALIDADO' THROW 51008, 'Somente modelo VALIDADO pode ser ativado.', 1;
                IF @algoritmo_versao=@semantic_algorithm_version
                BEGIN
                    IF NOT EXISTS(SELECT 1 FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND nome='SCORING_BIRTH_SEMANTIC_EVIDENCE_V5' AND valor>=1) THROW 51017, 'Modelo V5 validado sem scoring semântico de nascimento habilitado.', 1;
                    IF EXISTS (SELECT req.nome FROM (VALUES
                        ('M_NASCIMENTO_SEMANTICO_EXACT'),('M_NASCIMENTO_SEMANTICO_DAY_MONTH_SWAP'),('M_NASCIMENTO_SEMANTICO_CENTURY_SHIFT'),('M_NASCIMENTO_SEMANTICO_ONE_DIGIT_ERROR'),('M_NASCIMENTO_SEMANTICO_TWO_DIGIT_ERROR'),('M_NASCIMENTO_SEMANTICO_PARTIAL_COMPONENT_AGREEMENT'),('M_NASCIMENTO_SEMANTICO_OTHER_DISAGREEMENT'),
                        ('U_NASCIMENTO_SEMANTICO_EXACT'),('U_NASCIMENTO_SEMANTICO_DAY_MONTH_SWAP'),('U_NASCIMENTO_SEMANTICO_CENTURY_SHIFT'),('U_NASCIMENTO_SEMANTICO_ONE_DIGIT_ERROR'),('U_NASCIMENTO_SEMANTICO_TWO_DIGIT_ERROR'),('U_NASCIMENTO_SEMANTICO_PARTIAL_COMPONENT_AGREEMENT'),('U_NASCIMENTO_SEMANTICO_OTHER_DISAGREEMENT')) req(nome)
                        WHERE NOT EXISTS (SELECT 1 FROM identidade.parametro_linkage p WHERE p.modelo_id=@modelo_id AND p.nome=req.nome)) THROW 51018, 'Modelo V5 validado sem distribuição semântica de nascimento completa.', 1;
                    IF EXISTS(SELECT 1 FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id AND nome='SCORING_NON_UNIQUE_DEMOGRAPHIC_EXACT_GUARD_V1')
                        THROW 51030, 'Modelo V8 validado não pode reintroduzir guarda demográfica fixa.', 1;
                    IF EXISTS (
                        SELECT req.nome FROM (VALUES
                            ('SCORING_TERM_FREQUENCY_V1'),
                            ('TERM_FREQUENCY_WEIGHT'),
                            ('TERM_FREQUENCY_MIN_U'),
                            ('TF_NOMINAL_FIRST_TOKEN_V1')) req(nome)
                        WHERE NOT EXISTS(
                            SELECT 1 FROM identidade.parametro_linkage p
                            WHERE p.modelo_id=@modelo_id AND p.nome=req.nome AND p.valor>0))
                        THROW 51031, 'Modelo V8 validado sem contrato TF completo.', 1;
                    IF NOT EXISTS(SELECT 1 FROM identidade.frequencia_linkage WHERE modelo_id=@modelo_id AND atributo=N'NOME_PRENOME')
                       OR NOT EXISTS(SELECT 1 FROM identidade.frequencia_linkage WHERE modelo_id=@modelo_id AND atributo=N'NOME_MAE_PRENOME')
                        THROW 51032, 'Modelo V8 validado sem snapshot TF persistido.', 1;
                END
                IF @amostra_metodo=@sqlserver_amostra_metodo AND NOT EXISTS(SELECT 1 FROM identidade.linkage_ruleset r WHERE r.modelo_id=@modelo_id AND EXISTS(SELECT 1 FROM identidade.linkage_ruleset_passe rp WHERE rp.ruleset_id=r.ruleset_id) AND NOT EXISTS(SELECT 1 FROM identidade.linkage_ruleset_passe rp WHERE rp.ruleset_id=r.ruleset_id AND NOT EXISTS(SELECT 1 FROM identidade.linkage_ruleset_passe_campo rc WHERE rc.ruleset_id=rp.ruleset_id AND rc.passe_ordem=rp.passe_ordem))) THROW 51014, 'Modelo SQL Server validado sem ruleset dinâmico completo.', 1;
                {DecisionCalibrationRateGateSql}
                EXEC auditoria.sp_assert_conferencia_linkage_conforme
                    @modelo_id=@modelo_id,
                    @metodo_versao=@conference_method_version,
                    @tolerancia_versao=@conference_tolerance_version,
                    @max_llr_par_permitido=@conference_max_llr;
                EXEC auditoria.sp_assert_aprovacao_modelo_linkage @modelo_id=@modelo_id,@acao=N'ACTIVATE';
                UPDATE identidade.modelo_linkage SET status='INATIVO' WHERE status='ATIVO' AND modelo_id<>@modelo_id;
                UPDATE identidade.modelo_linkage SET status='ATIVO',ativado_em=SYSDATETIMEOFFSET() WHERE modelo_id=@modelo_id;
                """, connection, transaction);
            command.Parameters.Add("@versao", SqlDbType.Int).Value = version;
            command.Parameters.Add("@sqlserver_amostra_metodo", SqlDbType.NVarChar, 80).Value = SqlServerSampleMethod;
            command.Parameters.Add("@semantic_algorithm_version", SqlDbType.NVarChar, 80).Value = CurrentAlgorithmVersion;
            AddConferenceGateParameters(command, conferenceTolerance);
            await command.ExecuteNonQueryAsync(cancellationToken);
            await transaction.CommitAsync(cancellationToken);
            logger.LogInformation("Modelo de linkage v{Version} ativado explicitamente; modelo anterior foi preservado como INATIVO.", version);
        }
        catch { await transaction.RollbackAsync(cancellationToken); throw; }
    }


    // Reaplicado nos dois gates de promoção. Limite congelado no modelo é
    // verificado contra a mesma amostra e não pode ser inflado no banco.
    private const string DecisionCalibrationRateGateSql = """
        IF @amostra_metodo=@sqlserver_amostra_metodo AND @algoritmo_versao=@semantic_algorithm_version
        BEGIN
            DECLARE @vb DECIMAL(30,12),@tb DECIMAL(30,12),
                    @vl DECIMAL(30,12),@tl DECIMAL(30,12),
                    @vf DECIMAL(30,12),@tf DECIMAL(30,12),
                    @vn DECIMAL(30,12),@tn DECIMAL(30,12),
                    @vt DECIMAL(30,12),@tt DECIMAL(30,12),
                    @vp DECIMAL(30,12),@tp DECIMAL(30,12),
                    @vneg DECIMAL(30,12),@tneg DECIMAL(30,12);
            SELECT
                @vb=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_MAX_FP_VALIDATION_BP' THEN valor END),
                @tb=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_MAX_FP_TEST_BP' THEN valor END),
                @vl=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_VALIDATION_FP_LIMIT' THEN valor END),
                @tl=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_TEST_FP_LIMIT' THEN valor END),
                @vf=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_VALIDATION_FP' THEN valor END),
                @tf=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_TEST_FP' THEN valor END),
                @vn=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_VALIDATION_DENOMINATOR' THEN valor END),
                @tn=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_TEST_DENOMINATOR' THEN valor END),
                @vt=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_VALIDATION_TOTAL_SCENARIOS' THEN valor END),
                @tt=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_TEST_TOTAL_SCENARIOS' THEN valor END),
                @vp=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_VALIDATION_POSITIVE' THEN valor END),
                @tp=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_TEST_POSITIVE' THEN valor END),
                @vneg=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_VALIDATION_NEGATIVE' THEN valor END),
                @tneg=MAX(CASE WHEN nome='FS_DECISION_CALIBRATION_TEST_NEGATIVE' THEN valor END)
            FROM identidade.parametro_linkage WHERE modelo_id=@modelo_id;
            IF @vb IS NULL OR @tb IS NULL OR @vl IS NULL OR @tl IS NULL
                OR @vf IS NULL OR @tf IS NULL OR @vn IS NULL OR @tn IS NULL
                OR @vt IS NULL OR @tt IS NULL
                OR @vp IS NULL OR @tp IS NULL OR @vneg IS NULL OR @tneg IS NULL
                THROW 51028, 'Calibração FS sem evidência completa do orçamento FP.', 1;
            IF @vb NOT BETWEEN 0 AND 10000 OR @tb NOT BETWEEN 0 AND 10000
                OR @vb<>FLOOR(@vb) OR @tb<>FLOOR(@tb)
                OR @vp<=0 OR @tp<=0 OR @vneg<=0 OR @tneg<=0
                OR @vn<>@vp OR @tn<>@tp
                OR @vt<>@vp+@vneg OR @tt<>@tp+@tneg
                OR @vl<>CEILING(@vn*@vb/10000.0)
                OR @tl<>CEILING(@tn*@tb/10000.0)
                THROW 51029, 'Orçamento FP inconsistente com as partições congeladas.', 1;
            IF @vf<0 OR @tf<0 OR @vf>@vl OR @tf>@tl
                THROW 51022, 'Calibração FS excedeu o limite de FP de VALIDATION/TEST.', 1;
        END;
        """;

    private LinkageModelConfigurationBundle LoadModelConfigurationBundle()
    {
        var configured = configuration["LinkageParameters:ModelConfigurationBundlePath"]?.Trim();
        var currentDirectoryPath = Path.GetFullPath(DefaultModelBundleRelativePath);
        var applicationPath = Path.Combine(AppContext.BaseDirectory, DefaultModelBundleRelativePath);
        var path = !string.IsNullOrWhiteSpace(configured)
            ? configured
            : File.Exists(Path.Combine(currentDirectoryPath, "model-config-bundle.json"))
                ? currentDirectoryPath
                : applicationPath;
        return LinkageModelConfigurationBundleValidator.LoadAndValidate(path);
    }

    private ImplementationConferenceToleranceContract LoadPromotionConferenceTolerance()
    {
        var configured = configuration["LinkageParameters:ConferenceToleranceConfigPath"]?.Trim();
        var currentDirectoryPath = Path.GetFullPath(DefaultConferenceToleranceRelativePath);
        var applicationPath = Path.Combine(
            AppContext.BaseDirectory,
            DefaultConferenceToleranceRelativePath);

        var path = !string.IsNullOrWhiteSpace(configured)
            ? configured
            : File.Exists(currentDirectoryPath)
                ? currentDirectoryPath
                : applicationPath;

        var governed = ImplementationConferenceToleranceConfiguration.Load(path);
        var tolerance = governed.ToContract();
        if (!tolerance.TryGetFrozen(out _, out var reason))
            throw new InvalidOperationException(
                $"Promoção do modelo bloqueada pela conferência de implementação: {reason}. " +
                "Congele/versione config/linkage/implementation-conference-tolerance.json " +
                "e execute Jornada.Linkage.Conference antes de VALIDATE/ACTIVATE.");

        return tolerance;
    }

    private static void AddConferenceGateParameters(
        SqlCommand command,
        ImplementationConferenceToleranceContract tolerance)
    {
        if (!tolerance.TryGetFrozen(out var maxLlr, out var reason))
            throw new InvalidOperationException(
                $"Tolerância da conferência não está congelada: {reason}.");

        command.Parameters.Add(
            "@conference_method_version",
            SqlDbType.NVarChar,
            120).Value = ImplementationConferenceGovernanceContract.MethodVersion;
        command.Parameters.Add(
            "@conference_tolerance_version",
            SqlDbType.NVarChar,
            120).Value = tolerance.Version;

        var max = command.Parameters.Add(
            "@conference_max_llr",
            SqlDbType.Decimal);
        max.Precision = 28;
        max.Scale = 16;
        max.Value = maxLlr;
    }

    private sealed record PopulationStatistics(long PopulationSize, long WithCpf, long DistinctFullNames, long DistinctMotherNames, long DistinctBirthDates, DateTimeOffset? MaxGoldUpdatedAt);
}
