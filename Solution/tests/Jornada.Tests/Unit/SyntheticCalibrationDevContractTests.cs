namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit")]
public sealed class SyntheticCalibrationDevContractTests
{
    [Test]
    public void Synthetic_calibration_DEV_keeps_truth_out_of_calibration_and_evaluates_only_post_draft()
    {
        var root = FindRepositoryRoot();
        var program = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "src",
            "Jornada.Ensaio",
            "Program.cs"));
        var source = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "src",
            "Jornada.Ensaio",
            "SyntheticCalibrationDevRunner.cs"));
        var csproj = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "src",
            "Jornada.Ensaio",
            "Jornada.Ensaio.csproj"));
        var evaluator = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "src",
            "Jornada.Linkage.Evaluation",
            "SyntheticEvaluationEngine.cs"));
        var evaluatorProgram = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "src",
            "Jornada.Linkage.Evaluation",
            "Program.cs"));
        var evidenceWriter = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "src",
            "Jornada.Linkage.Evaluation",
            "SyntheticEvaluationEvidenceWriter.cs"));
        var evidenceSql = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "database",
            "migrations",
            "20260922_Linkage_Synthetic_Evaluation_Evidence.sql"));
        var retentionSql = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "database",
            "migrations",
            "20260922_Linkage_Synthetic_Evaluation_Retention.sql"));
        var promotionSql = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "database",
            "migrations",
            "20260915_Linkage_Model_Promotion_Contract.sql"));
        var conferenceGovernanceSql = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "database",
            "migrations",
            "20260920_Linkage_Conference_Command_Governance.sql"));
        var syntheticMonitor = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "src",
            "Jornada.Api",
            "SyntheticOperationalMonitor.cs"));
        var operationalMonitor = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "src",
            "Jornada.Api",
            "OperationalMonitorApi.cs"));
        var groupReader = File.ReadAllText(Path.Combine(
            root,
            "Solution",
            "src",
            "Jornada.Linkage.Evaluation",
            "SyntheticEvaluationGroupReader.cs"));

        Assert.Multiple((Action)(() =>
        {
            Assert.That(program, Does.Contain("SyntheticCalibrationDevRunner.Mode"));
            Assert.That(source, Does.Contain("SYNTHETIC_CALIBRATION_DEV"));
            Assert.That(source, Does.Contain("Jornada.EnvironmentProfile"));
            Assert.That(source, Does.Contain("RequiredEnvironment = \"Development\""));
            Assert.That(source, Does.Contain("Jornada.Api"));
            Assert.That(source, Does.Contain("Jornada.Processor.Worker"));
            Assert.That(source, Does.Contain("X-Jornada-Gestor"));
            Assert.That(source, Does.Contain("X-Jornada-Access-Key"));
            Assert.That(source, Does.Contain("LOAD_NAME_FREQUENCY_SNAPSHOT"));
            Assert.That(source, Does.Contain("Referência nominal IBGE ATIVA preservada; recarga omitida."));
            Assert.That(source.IndexOf("await EnsureNameFrequencySnapshotAsync(settings, cancellationToken);",
                StringComparison.Ordinal), Is.LessThan(
                source.IndexOf("await GeneratePackagesAsync(settings, cancellationToken);",
                    StringComparison.Ordinal)),
                "Primeira carga IBGE deve ocorrer antes da primeira entrega.");
            Assert.That(source, Does.Contain("DecisionCalibrationMaxFpValidationBasisPoints"));
            Assert.That(source, Does.Contain("DecisionCalibrationMaxFpTestBasisPoints"));
            Assert.That(source, Does.Contain("GENERATE_DRAFT"));
            Assert.That(source, Does.Contain("--synthetic-evaluate-root"));
            Assert.That(source, Does.Contain("--synthetic-run-group-id"));
            Assert.That(source, Does.Contain("--synthetic-expected-seeds"));
            Assert.That(source, Does.Contain("\"--mode\", \"MODEL_VALIDATION\""));
            Assert.That(source, Does.Contain("\"--publish\", \"false\""));
            Assert.That(source, Does.Contain("CONCLUIDO_SEM_PUBLICACAO"));
            Assert.That(source, Does.Contain("AppendOnlyPersisted: true"));
            Assert.That(source, Does.Contain("Jornada.Linkage.Evaluation"));
            Assert.That(source, Does.Contain("SyntheticTruthConsumed: false"));
            Assert.That(source, Does.Contain("PostDraftEvaluationTruthConsumed: true"));
            Assert.That(source, Does.Contain("ModelPromotionAttempted: false"));
            Assert.That(source, Does.Contain("SCALE-%"));
            Assert.That(source, Does.Not.Contain("bridge-truth.jsonl"));
            Assert.That(source, Does.Not.Contain("BasePersonId"));
            Assert.That(source, Does.Not.Contain("\"VALIDATE\""));
            Assert.That(source, Does.Not.Contain("\"ACTIVATE\""));
            Assert.That(csproj, Does.Not.Contain("Jornada.Linkage.SyntheticCorpus"),
                "O Ensaio deve executar o gerador como processo DEV separado, não acoplar seu assembly.");

            Assert.That(evaluatorProgram, Does.Contain("--synthetic-evaluate-root"));
            Assert.That(evaluatorProgram, Does.Contain("--synthetic-run-group-id"));
            Assert.That(evaluatorProgram, Does.Contain("--synthetic-expected-seeds"));
            Assert.That(evaluatorProgram, Does.Contain("SyntheticEvaluationGroupReader"));
            Assert.That(evaluatorProgram, Does.Contain("SyntheticEvaluationEngine"));
            Assert.That(evaluatorProgram, Does.Contain("SyntheticEvaluationEvidenceWriter"));
            Assert.That(evaluator, Does.Contain("bridge-truth.jsonl"));
            Assert.That(evaluator, Does.Contain("BasePersonId"));
            Assert.That(evaluator, Does.Contain("BlockingProjectionKeyProjector"));
            Assert.That(evaluator, Does.Contain("CONDITIONED_ON_DEDUPLICATED_BLOCKING_CANDIDATE_UNION")
                .Or.Contain("LinkageCalibrationAuditExchangePolicy.UProbabilitySemantics"));
            Assert.That(evaluator, Does.Contain("modelo RASCUNHO"));
            Assert.That(evaluator, Does.Contain("Jornada.EnvironmentProfile"));
            Assert.That(evaluator, Does.Contain("generation-manifest.json"));
            Assert.That(evaluator, Does.Contain("sp_calcular_fingerprint_modelo_linkage"));
            Assert.That(evaluator, Does.Contain("FsDecisionThresholdCalibrator.Calibrate"));
            Assert.That(evaluator, Does.Contain("FsDecisionThresholdCalibrator.Partition"));
            Assert.That(evaluator, Does.Contain("FS_DECISION_CALIBRATION_SEED"));
            Assert.That(evaluator, Does.Contain("FS_DECISION_CALIBRATION_MAX_FP_VALIDATION_BP"));
            Assert.That(evaluator, Does.Contain("FS_DECISION_CALIBRATION_MAX_FP_TEST_BP"),
                "O oracle deve reproduzir o budget congelado e nunca voltar a zero por omissão.");
            Assert.That(evaluator, Does.Contain("CPF_PRESENT"));
            Assert.That(evaluator, Does.Contain("CPF_ABSENT"));
            Assert.That(evaluator, Does.Not.Contain("UPDATE identidade.modelo_linkage"));
            Assert.That(evaluator, Does.Not.Contain("\"VALIDATE\""));
            Assert.That(evaluator, Does.Not.Contain("\"ACTIVATE\""));

            Assert.That(evidenceWriter, Does.Contain("sp_registrar_avaliacao_sintetica_linkage"));
            Assert.That(evidenceWriter, Does.Contain("linkage_avaliacao_sintetica_metrica_tvp"));
            Assert.That(evidenceSql, Does.Contain("append-only"));
            Assert.That(evidenceSql, Does.Contain("NOT_ASSESSED_ISSUE_31"));
            Assert.That(evidenceSql, Does.Contain("promocao_autorizada"));
            Assert.That(evidenceSql, Does.Contain("Jornada.EnvironmentProfile"));
            Assert.That(evidenceSql, Does.Contain("Development"));
            Assert.That(evidenceSql, Does.Contain("sp_calcular_fingerprint_modelo_linkage"));
            Assert.That(evidenceSql, Does.Not.Contain("base_person_id"));
            Assert.That(evidenceSql, Does.Not.Contain("observation_id"));
            Assert.That(evidenceSql, Does.Not.Contain("data_nascimento"));
            Assert.That(promotionSql, Does.Not.Contain("linkage_avaliacao_sintetica"));
            Assert.That(conferenceGovernanceSql, Does.Not.Contain("linkage_avaliacao_sintetica"));

            Assert.That(groupReader, Does.Contain("\"CONCLUIDO\""));
            Assert.That(groupReader, Does.Contain("\"INCOMPLETO\""));
            Assert.That(groupReader, Does.Contain("\"INCONSISTENTE\""));
            Assert.That(groupReader, Does.Contain("ReadDispersionAsync"));
            Assert.That(groupReader, Does.Contain("complete"));
            Assert.That(syntheticMonitor, Does.Contain("SINTÉTICO — NÃO PROMOVÍVEL"));
            Assert.That(syntheticMonitor, Does.Contain("Jornada.EnvironmentProfile"));
            Assert.That(syntheticMonitor, Does.Contain("RequiredProfile = \"Development\""));
            Assert.That(syntheticMonitor, Does.Not.Contain("JOIN identidade.modelo_linkage"),
                "O Monitor deve continuar lendo evidência depois que o RASCUNHO for limpo.");
            Assert.That(retentionSql, Does.Contain("DROP CONSTRAINT"));
            Assert.That(retentionSql, Does.Contain("sys.foreign_keys"));
            Assert.That(retentionSql, Does.Contain("modelo_snapshot_sha256"));
            Assert.That(operationalMonitor, Does.Contain("hostEnvironment.IsDevelopment()"));
            Assert.That(operationalMonitor, Does.Contain("SyntheticOperationalMonitorGate.IsResidentDevelopment"));
            Assert.That(operationalMonitor, Does.Contain("if (syntheticDevelopment)"));
        }));
    }

    [Test]
    public void Synthetic_wave_runner_requires_resident_Development_and_checks_aggregate_manifest_shape()
    {
        var root = FindRepositoryRoot();
        var program = File.ReadAllText(Path.Combine(root,
            "Solution", "src", "Jornada.Ensaio", "Program.cs"));
        var runner = File.ReadAllText(Path.Combine(root,
            "Solution", "src", "Jornada.Ensaio", "SyntheticCalibrationDevRunner.Waves.cs"));
        var generator = File.ReadAllText(Path.Combine(root,
            "Solution", "src", "Jornada.Linkage.SyntheticCorpus", "Program.cs"));
        Assert.Multiple((Action)(() =>
        {
            Assert.That(program, Does.Contain("SyntheticCalibrationDevRunner.WaveMode"));
            Assert.That(runner, Does.Contain("AssertDevelopmentEnvironmentAsync"));
            Assert.That(runner, Does.Contain("GetProperty(\"waves\")"));
            Assert.That(runner, Does.Contain("GetProperty(\"manifestSha256\")"));
            Assert.That(runner, Does.Contain("Hash do manifesto da onda"));
            Assert.That(runner, Does.Contain("ReadOperationalSources"));
            Assert.That(runner, Does.Contain("ReadMaterializedCountsAsync"));
            Assert.That(runner, Does.Contain("RunGenerateDraftAsync"));
            Assert.That(runner.IndexOf("await EnsureNameFrequencySnapshotAsync(settings, cancellationToken);",
                StringComparison.Ordinal), Is.LessThan(
                runner.IndexOf("await GenerateWavePackagesAsync(settings, waveCount, cancellationToken);",
                    StringComparison.Ordinal)));
            Assert.That(runner, Does.Contain("RunModelValidationAsync"));
            Assert.That(runner, Does.Contain("MEDIDO_SHADOW_SEM_PUBLICACAO"));
            Assert.That(runner, Does.Contain("WriteWaveOperationalSnapshotAsync"));
            Assert.That(runner, Does.Contain("RunTemporalTruthEvaluationAsync"));
            Assert.That(runner, Does.Contain("truthConsumedByEvaluation = true"));
            Assert.That(runner, Does.Not.Contain("bridge-truth.jsonl"));
            Assert.That(runner, Does.Not.Contain("BasePersonId"));
            Assert.That(generator, Does.Contain("SyntheticWaveManifestSerializer.Serialize("));
            Assert.That(generator, Does.Contain("waves = reports"));
            Assert.That(generator, Does.Contain("manifestSha256 = materializedWave.ManifestSha256"));
        }));
    }

    [Test]
    public void Local_database_provisioners_set_resident_Development_marker_outside_canonical_DDL()
    {
        var root = FindRepositoryRoot();
        var shell = File.ReadAllText(Path.Combine(root, "Solution", "scripts", "local-db.sh"));
        var powershell = File.ReadAllText(Path.Combine(root, "Solution", "scripts", "local-db.ps1"));
        var ddl = File.ReadAllText(Path.Combine(root, "Solution", "database", "Jornada_Fase1.sql"));

        foreach (var script in new[] { shell, powershell })
        {
            Assert.Multiple((Action)(() =>
            {
                Assert.That(script, Does.Contain("Jornada.EnvironmentProfile"));
                Assert.That(script, Does.Contain("sp_updateextendedproperty"));
                Assert.That(script, Does.Contain("sp_addextendedproperty"));
                Assert.That(script, Does.Contain("Development"));
            }));
        }

        Assert.That(ddl, Does.Not.Contain("Jornada.EnvironmentProfile"),
            "O perfil deve continuar sendo provisionado pelo ambiente, não pelo DDL canônico.");
    }

    [Test]
    public void Local_synthetic_calibration_wrappers_preserve_reference_and_ledger_without_SCALE_and_keep_HMAC_out_of_arguments()
    {
        var root = FindRepositoryRoot();
        var shell = File.ReadAllText(Path.Combine(root, "Solution", "scripts", "local-synthetic-calibration.sh"));
        var powershell = File.ReadAllText(Path.Combine(root, "Solution", "scripts", "local-synthetic-calibration.ps1"));
        var cleanup = File.ReadAllText(Path.Combine(root, "Solution", "database", "Jornada_Dev_SyntheticCalibration_Cleanup.sql"));

        Assert.Multiple((Action)(() =>
        {
            Assert.That(shell, Does.Contain("up --no-synthetic-corpus"));
            Assert.That(shell, Does.Contain("Jornada_Dev_SyntheticCalibration_Cleanup.sql"));
            Assert.That(shell, Does.Contain("Ensaio__SyntheticCalibration__ExpectedSeeds"));
            Assert.That(shell, Does.Contain("Ensaio__SyntheticCalibration__RunGroupId"));
            Assert.That(shell, Does.Contain("JORNADA_SYNTH_PSEUDONYMIZATION_KEY"));
            Assert.That(shell, Does.Contain("SYNTHETIC_CALIBRATION_DEV"));
            Assert.That(shell, Does.Contain("ConnectionStrings__Jornada"));
            Assert.That(shell, Does.Not.Contain("--pseudonymization-key "));

            Assert.That(powershell, Does.Contain("up -NoSyntheticCorpus"));
            Assert.That(powershell, Does.Contain("Jornada_Dev_SyntheticCalibration_Cleanup.sql"));
            Assert.That(powershell, Does.Contain("Ensaio__SyntheticCalibration__ExpectedSeeds"));
            Assert.That(powershell, Does.Contain("Ensaio__SyntheticCalibration__RunGroupId"));
            Assert.That(powershell, Does.Contain("JORNADA_SYNTH_PSEUDONYMIZATION_KEY"));
            Assert.That(powershell, Does.Contain("SYNTHETIC_CALIBRATION_DEV"));
            Assert.That(powershell, Does.Contain("ConnectionStrings__Jornada"));
            Assert.That(powershell, Does.Not.Contain("--pseudonymization-key "));

            Assert.That(cleanup, Does.Contain("Jornada.EnvironmentProfile"));
            Assert.That(cleanup, Does.Contain("ISNULL(CONVERT(NVARCHAR(32)"),
                "A ausência do marcador deve negar a limpeza, não produzir SQL UNKNOWN.");
            Assert.That(cleanup, Does.Contain("Development"));
            Assert.That(cleanup, Does.Contain("ref.frequencia_nome_versao"));
            Assert.That(cleanup, Does.Contain("linkage_avaliacao_sintetica"));
            Assert.That(cleanup, Does.Contain("s.name IN(N'ingestao',N'bronze',N'silver',N'gold',N'serving',N'identidade',N'qualidade',N'auditoria')"));
            Assert.That(cleanup, Does.Contain("child_table.object_id IS NULL"));
            Assert.That(cleanup, Does.Contain("OR (s.name=N'runner_dev' AND t.name=N'stock2097_model')"));
            Assert.That(cleanup, Does.Not.Contain("N'auditoria',N'runner_dev'"),
                "Somente o vínculo descartável conhecido entra na limpeza, sem autorizações/auditoria.");
            Assert.That(cleanup, Does.Contain("qc_registro_implementacao"));
            Assert.That(cleanup, Does.Contain("possibilidade_implementacao"));
        }));
    }

    [Test]
    public void Synthetic_delivery_terminal_failure_includes_stable_lote_error_code()
    {
        var root = FindRepositoryRoot();
        var runner = File.ReadAllText(Path.Combine(
            root, "Solution", "src", "Jornada.Ensaio",
            "SyntheticCalibrationDevRunner.cs"));

        Assert.Multiple((Action)(() =>
        {
            Assert.That(runner, Does.Contain("ReadOptionalStringProperty(body, \"erro\")"),
                "O ensaio deve aproveitar o erro_codigo já devolvido pela API.");
            Assert.That(runner, Does.Contain("erro_codigo={errorCode}"),
                "Rejeição/quarentena devem informar a classificação operacional no console.");
            Assert.That(runner, Does.Contain("NAO_INFORMADO"),
                "A ausência de erro deve ser explícita, sem quebrar o parsing.");
            Assert.That(runner, Does.Contain("item.Value.ValueKind == JsonValueKind.String"),
                "Erros nulos do endpoint de status não podem lançar outra exceção.");
        }));
    }

    [Test]
    public void Synthetic_DEV_refuses_other_online_processors_before_destructive_cleanup_and_before_start()
    {
        var root = FindRepositoryRoot();
        var sql = File.ReadAllText(Path.Combine(
            root, "Solution", "database",
            "Jornada_Dev_SyntheticCalibration_ExclusivePreflight.sql"));
        var powershell = File.ReadAllText(Path.Combine(
            root, "Solution", "scripts", "local-synthetic-calibration.ps1"));
        var shell = File.ReadAllText(Path.Combine(
            root, "Solution", "scripts", "local-synthetic-calibration.sh"));
        var runner = File.ReadAllText(Path.Combine(
            root, "Solution", "src", "Jornada.Ensaio",
            "SyntheticCalibrationDevRunner.cs"));
        var waves = File.ReadAllText(Path.Combine(
            root, "Solution", "src", "Jornada.Ensaio",
            "SyntheticCalibrationDevRunner.Waves.cs"));

        const string guard = "Jornada_Dev_SyntheticCalibration_ExclusivePreflight.sql";
        const string cleanup = "Jornada_Dev_SyntheticCalibration_Cleanup.sql";
        const string runtimeGuard = "await AssertNoExternalProcessorAsync(cancellationToken)";

        Assert.Multiple((Action)(() =>
        {
            Assert.That(sql, Does.Contain("Jornada.EnvironmentProfile"));
            Assert.That(sql, Does.Contain("Development"));
            Assert.That(sql, Does.Contain("controle.runtime_componente"));
            Assert.That(sql, Does.Contain("componente=N'Processor'"));
            Assert.That(sql, Does.Contain("status=N'RUNNING'"));
            Assert.That(sql, Does.Contain("DATEADD(SECOND,-35,SYSUTCDATETIME())"));
            Assert.That(sql, Does.Contain("THROW 51842"));
            Assert.That(powershell.IndexOf(guard, StringComparison.Ordinal),
                Is.GreaterThan(0).And.LessThan(
                    powershell.IndexOf(cleanup, StringComparison.Ordinal)));
            Assert.That(shell.IndexOf(guard, StringComparison.Ordinal),
                Is.GreaterThan(0).And.LessThan(
                    shell.IndexOf(cleanup, StringComparison.Ordinal)));
            Assert.That(runner, Does.Contain("private async Task AssertNoExternalProcessorAsync"));
            Assert.That(runner.Split(runtimeGuard).Length, Is.EqualTo(3),
                "Carga única deve checar antes da geração e antes de iniciar seus processos.");
            Assert.That(waves.Split(runtimeGuard).Length, Is.EqualTo(3),
                "Cargas em ondas também precisam das duas verificações.");
            Assert.That(runner, Does.Contain("RuntimeBronzeDirectory"));
        }));
    }

    [Test]
    public void Failed_synthetic_calibration_diagnostics_are_read_only_and_run_before_next_cleanup()
    {
        var root = FindRepositoryRoot();
        var sql = File.ReadAllText(Path.Combine(
            root, "Solution", "database", "Jornada_Dev_SyntheticCalibration_Diagnostics.sql"));
        var powershell = File.ReadAllText(Path.Combine(
            root, "Solution", "scripts", "local-synthetic-calibration.ps1"));
        var shell = File.ReadAllText(Path.Combine(
            root, "Solution", "scripts", "local-synthetic-calibration.sh"));
        var diagnostics = File.ReadAllText(Path.Combine(
            root, "Solution", "scripts", "local-synthetic-diagnostics.ps1"));

        Assert.Multiple((Action)(() =>
        {
            Assert.That(sql, Does.Contain("Jornada.EnvironmentProfile"));
            Assert.That(sql, Does.Contain("Development"));
            Assert.That(sql, Does.Contain("falha_resumo"));
            Assert.That(sql, Does.Contain("status=N'FALHOU'"));
            Assert.That(sql, Does.Contain("ref.frequencia_nome"));
            Assert.That(sql, Does.Contain("GROUP BY erro_codigo"));
            Assert.That(System.Text.RegularExpressions.Regex.IsMatch(sql,
                @"\b(INSERT|UPDATE|DELETE|TRUNCATE|DROP|MERGE)\b",
                System.Text.RegularExpressions.RegexOptions.IgnoreCase), Is.False,
                "O relatório deve usar somente SELECT, sem mutar dados ou thresholds.");
            Assert.That(powershell, Does.Contain("local-synthetic-diagnostics.ps1"));
            Assert.That(powershell, Does.Contain("$ensaioExitCode = $LASTEXITCODE"));
            Assert.That(shell, Does.Contain("local-synthetic-diagnostics.sh"));
            Assert.That(shell, Does.Contain("exit \"$ensaio_exit\""));
            Assert.That(diagnostics, Does.Contain("-d $db"));
            Assert.That(diagnostics, Does.Not.Contain("Jornada_Dev_SyntheticCalibration_Cleanup.sql"));
        }));
    }

    private static string FindRepositoryRoot()
    {
        var current = new DirectoryInfo(TestContext.CurrentContext.TestDirectory);
        while (current is not null)
        {
            if (File.Exists(Path.Combine(current.FullName, "RELEASE_INFO.txt"))
                && Directory.Exists(Path.Combine(current.FullName, "Solution")))
            {
                return current.FullName;
            }

            current = current.Parent;
        }

        throw new DirectoryNotFoundException("Raiz do repositório Jornada não encontrada.");
    }
}
