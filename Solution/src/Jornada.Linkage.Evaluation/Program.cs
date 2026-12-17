using System.Data;
using System.Globalization;
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Evaluation;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

const string Purpose = "DEV_HML_ONLY_NO_PUBLICATION";

if (args.Length == 3 && args[0] is
    ("--v9-export-canonical-csv" or "--v9-export-canonical-csv-with-surnames"))
{
    var source = Path.GetFullPath(args[1]);
    var destination = Path.GetFullPath(args[2]);
    using var parser = new Microsoft.VisualBasic.FileIO.TextFieldParser(source);
    parser.SetDelimiters(",");
    parser.HasFieldsEnclosedInQuotes = true;
    var header = parser.ReadFields() ?? throw new InvalidDataException("Missing CSV header.");
    var index = header.Select((name, position) => (name, position))
        .ToDictionary(x => x.name, x => x.position, StringComparer.Ordinal);
    var required = new[] { "observacao_id", "base_person_id", "particao", "gestor",
        "nome", "nome_mae", "data_nascimento", "cpf" };
    if (required.Any(name => !index.ContainsKey(name)))
        throw new InvalidDataException("Missing raw observation columns.");
    var rows = new List<V9CanonicalObservationCsvExporter.Input>();
    while (!parser.EndOfData)
    {
        var fields = parser.ReadFields() ?? throw new InvalidDataException("Invalid CSV record.");
        if (fields.Length != header.Length)
            throw new InvalidDataException("Invalid CSV field count.");
        string Get(string name) => fields[index[name]];
        var birth = Get("data_nascimento");
        rows.Add(new V9CanonicalObservationCsvExporter.Input(
            Get("observacao_id"), Get("base_person_id"), Get("particao"),
            Get("gestor"), Get("nome"), Get("nome_mae"),
            string.IsNullOrWhiteSpace(birth)
                ? null : DateOnly.ParseExact(birth, "yyyy-MM-dd", CultureInfo.InvariantCulture),
            Get("cpf")));
    }
    Directory.CreateDirectory(Path.GetDirectoryName(destination)!);
    if (source == destination) throw new ArgumentException("Input and output paths must differ.");
    using var writer = new StreamWriter(destination, false, new System.Text.UTF8Encoding(false));
    if (args[0] == "--v9-export-canonical-csv-with-surnames")
        V9CanonicalObservationCsvExporter.ExportWithSurnames(writer, rows);
    else
        V9CanonicalObservationCsvExporter.Export(writer, rows);
    Console.WriteLine("Canonical C# blocking projections exported: " + rows.Count);
    return;
}


if (args.Length == 5 && args[0] == "--v9-physical-sql-blocking")
{
    if (!ulong.TryParse(args[4], out var seed) || seed is not (42UL or 43UL or 44UL))
        throw new ArgumentException("Seed inválida.");
    var syntheticSqlConnectionString = Environment.GetEnvironmentVariable("ConnectionStrings__Jornada")
        ?? throw new InvalidOperationException("Conexão de ensaio SQL não configurada.");
    await using var syntheticSqlConnection = new SqlConnection(syntheticSqlConnectionString);
    await syntheticSqlConnection.OpenAsync();
    var result = await V9PhysicalSqlBlockingProbe.RunAsync(
        syntheticSqlConnection, args[1], args[2], seed);
    var syntheticSqlReportPath = Path.GetFullPath(args[3]);
    Directory.CreateDirectory(Path.GetDirectoryName(syntheticSqlReportPath)!);
    await File.WriteAllTextAsync(syntheticSqlReportPath,
        JsonSerializer.Serialize(result));
    Console.WriteLine(JsonSerializer.Serialize(result));
    return;
}


// Strict offline comparison of two independently sampled reports over the SAME public marginals.
if (args.Length == 5 && args[0] == "--compare-ibge-independent-u")
{
    var source = await File.ReadAllTextAsync(Path.GetFullPath(args[1]));
    var csharp = await File.ReadAllTextAsync(Path.GetFullPath(args[2]));
    var splink = await File.ReadAllTextAsync(Path.GetFullPath(args[3]));
    var comparison = IbgeIndependentUConference.Compare(source, csharp, splink);
    var destination = Path.GetFullPath(args[4]);
    Directory.CreateDirectory(Path.GetDirectoryName(destination)!);
    await File.WriteAllTextAsync(destination, comparison, new System.Text.UTF8Encoding(false));
    await File.WriteAllTextAsync(destination + ".sha256",
        SplinkIbgeReplayContract.Sha(comparison) + "  " + Path.GetFileName(destination) +
        Environment.NewLine, new System.Text.UTF8Encoding(false));
    Console.WriteLine("Independent public-marginal u comparison saved; diagnostic only, no SQL or model changes.");
    return;
}
if (args.Contains("--compare-ibge-independent-u"))
    throw new ArgumentException(
        "--compare-ibge-independent-u <public-marginals.json> <csharp-u.json> " +
        "<splink-independent-u-report.json> <comparison.json>.");

// Offline reference for independent comparison: accepts ONLY exported public IBGE marginals.
if (args.Length == 5 && args[0] == "--estimate-ibge-public-marginals" &&
    args[3] == "--pairs")
{
    if (!int.TryParse(args[4], NumberStyles.Integer, CultureInfo.InvariantCulture, out var offlinePairs) ||
        offlinePairs is < 1 or > 100_000)
        throw new ArgumentException("Use --pairs 1..100000.");
    var source = Path.GetFullPath(args[1]);
    var target = Path.GetFullPath(args[2]);
    var marginalJson = await File.ReadAllTextAsync(source);
    var offlineReport = IbgeOfflineUReference.Estimate(marginalJson, offlinePairs);
    Directory.CreateDirectory(Path.GetDirectoryName(target)!);
    await File.WriteAllTextAsync(target, offlineReport, new System.Text.UTF8Encoding(false));
    await File.WriteAllTextAsync(target + ".sha256",
        SplinkIbgeReplayContract.Sha(offlineReport) + "  " + Path.GetFileName(target) +
        Environment.NewLine, new System.Text.UTF8Encoding(false));
    Console.WriteLine("Offline C# public IBGE u reference written. No SQL, citizen data or model changes.");
    return;
}
if (args.Contains("--estimate-ibge-public-marginals"))
    throw new ArgumentException(
        "--estimate-ibge-public-marginals <public-marginals.json> <report.json> --pairs <1..100000>.");

// Export only public IBGE national marginals for independent synthetic external estimation.
if (args.Length == 4 && args[0] == "--export-ibge-public-marginals" &&
    args[2] == "--first-name-sex")
{
    if (args[3] is not ("TODOS" or "FEMININO"))
        throw new ArgumentException("Use --first-name-sex TODOS|FEMININO.");
    var marginalConnectionString = Environment.GetEnvironmentVariable("ConnectionStrings__Jornada")
        ?? throw new InvalidOperationException(
            "Define ConnectionStrings__Jornada only for isolated JornadaSyntheticDev.");
    var adapter = new OperationalSqlAdapter(marginalConnectionString);
    await using var db = await adapter.OpenAsync();
    var exporter = new CalibrationAuditExporter(db, commandTimeoutSeconds: 900);
    var json = await exporter.ExportIbgePublicMarginalsAsync(args[3]);
    var marginalOutput = Path.GetFullPath(args[1]);
    Directory.CreateDirectory(Path.GetDirectoryName(marginalOutput)!);
    await File.WriteAllTextAsync(marginalOutput, json, new System.Text.UTF8Encoding(false));
    await File.WriteAllTextAsync(marginalOutput + ".sha256",
        SplinkIbgeReplayContract.Sha(json) + "  " + Path.GetFileName(marginalOutput) +
        Environment.NewLine, new System.Text.UTF8Encoding(false));
    Console.WriteLine("Public IBGE marginal export completed; sex=" + args[3] +
        "; SHA=" + SplinkIbgeReplayContract.Sha(json) +
        ". No citizen data or model changes.");
    return;
}
if (args.Contains("--export-ibge-public-marginals"))
    throw new ArgumentException(
        "--export-ibge-public-marginals <output.json> --first-name-sex <TODOS|FEMININO>.");

// Conferência de cálculo do IBGE sobre OS MESMOS PARES, sem dados reais:
// o exportador existente é reutilizado, mas só no banco JornadaSyntheticDev.
if (args.Length == 8 && args[0] == "--export-splink-ibge-replay" &&
    args[2] == "--seed" && args[4] == "--pairs" && args[6] == "--first-name-sex")
{
    if (!int.TryParse(args[3], NumberStyles.Integer, CultureInfo.InvariantCulture, out var replaySeed) ||
        !int.TryParse(args[5], NumberStyles.Integer, CultureInfo.InvariantCulture, out var replayPairCount) ||
        replayPairCount is < 1 or > 100_000 ||
        args[7] is not ("TODOS" or "FEMININO"))
        throw new ArgumentException(
            "Replay exige --seed int --pairs 1..100000 --first-name-sex TODOS|FEMININO.");
    var replayConnectionString = Environment.GetEnvironmentVariable("ConnectionStrings__Jornada")
        ?? throw new InvalidOperationException(
            "Defina ConnectionStrings__Jornada APENAS para o banco isolado JornadaSyntheticDev.");
    var replayAdapter = new OperationalSqlAdapter(replayConnectionString);
    await using var replayConnection = await replayAdapter.OpenAsync();
    var exporter = new CalibrationAuditExporter(replayConnection, commandTimeoutSeconds: 900);
    var replayDocument = await exporter.ExportIbgeSyntheticReplayAsync(
        replaySeed, replayPairCount, args[7]);
    var replayJson = SplinkIbgeReplayContract.SerializeInput(replayDocument);
    var replayPath = Path.GetFullPath(args[1]);
    Directory.CreateDirectory(Path.GetDirectoryName(replayPath)!);
    await File.WriteAllTextAsync(replayPath, replayJson, new System.Text.UTF8Encoding(false));
    await File.WriteAllTextAsync(replayPath + ".sha256",
        SplinkIbgeReplayContract.Sha(replayJson) + "  " + Path.GetFileName(replayPath) +
        Environment.NewLine, new System.Text.UTF8Encoding(false));
    Console.WriteLine("Replay sintético IBGE gerado do JornadaSyntheticDev: " +
        replayDocument.PairCount + " pares, código=" + replayDocument.ReferenceCode +
        ", SHA=" + replayDocument.ReferenceContentSha256 +
        ". Não contém dados de cidadãos.");
    return;
}
if (args.Length == 4 && args[0] == "--export-splink-ibge-disagreements")
{
    var inputJson = await File.ReadAllTextAsync(Path.GetFullPath(args[1]));
    var externalJson = await File.ReadAllTextAsync(Path.GetFullPath(args[2]));
    var csv = SplinkIbgeReplayContract.ExportDisagreementsCsv(inputJson, externalJson);
    var outputPath = Path.GetFullPath(args[3]);
    Directory.CreateDirectory(Path.GetDirectoryName(outputPath)!);
    await File.WriteAllTextAsync(outputPath, csv, new System.Text.UTF8Encoding(false));
    await File.WriteAllTextAsync(outputPath + ".sha256",
        SplinkIbgeReplayContract.Sha(csv) + "  " + Path.GetFileName(outputPath) +
        Environment.NewLine, new System.Text.UTF8Encoding(false));
    Console.WriteLine("Divergências sintéticas IBGE × Splink exportadas: " +
        (csv.Split('\n', StringSplitOptions.RemoveEmptyEntries).Length - 1) +
        ". Diagnóstico apenas; não altera o modelo.");
    return;
}
if (args.Length == 4 && args[0] == "--check-splink-ibge-replay")
{
    var inputJson = await File.ReadAllTextAsync(Path.GetFullPath(args[1]));
    var externalJson = await File.ReadAllTextAsync(Path.GetFullPath(args[2]));
    var diagnostic = SplinkIbgeReplayContract.Diagnose(inputJson, externalJson);
    var resultPath = Path.GetFullPath(args[3]);
    Directory.CreateDirectory(Path.GetDirectoryName(resultPath)!);
    await File.WriteAllTextAsync(resultPath,
        SplinkIbgeReplayContract.SerializeDiagnostic(diagnostic),
        new System.Text.UTF8Encoding(false));
    Console.WriteLine("Conferência real Splink×C# IBGE: " + diagnostic.Status +
        "; pares=" + diagnostic.PairCount +
        "; discordâncias=" + diagnostic.PairwiseDisagreements +
        "; TVD=" + diagnostic.TotalVariation.ToString(CultureInfo.InvariantCulture) +
        ". Somente diagnóstico: não altera modelo nem confere #31.");
    return;
}
if (args.Any(x => x is "--export-splink-ibge-replay" or "--check-splink-ibge-replay" or "--export-splink-ibge-disagreements"))
    throw new ArgumentException(
        "--export-splink-ibge-replay <saida> --seed <int> --pairs <1..100000> " +
        "--first-name-sex <TODOS|FEMININO> OU " +
        "--check-splink-ibge-replay <input> <external> <report> OU " +
        "--export-splink-ibge-disagreements <input> <external> <saida.csv>.");

// ÚNICA via de entrada para Splink externo: fixture literal compilada, sem SQL,
// credencial ou argumento de arquivo de origem. Nada invoca Python neste processo.
if (args.Length == 2 && args[0] == "--export-splink-synthetic")
{
    var package = SplinkSyntheticConformanceExchange.CreateFixture();
    var json = SplinkSyntheticConformanceExchange.SerializeFixture(package);
    var outputFile = Path.GetFullPath(args[1]);
    Directory.CreateDirectory(Path.GetDirectoryName(outputFile)!);
    await File.WriteAllTextAsync(outputFile, json, new System.Text.UTF8Encoding(false));
    var inputSha = Convert.ToHexString(
        System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(json)))
        .ToLowerInvariant();
    await File.WriteAllTextAsync(
        outputFile + ".sha256",
        inputSha + "  " + Path.GetFileName(outputFile) + Environment.NewLine,
        new System.Text.UTF8Encoding(false));
    Console.WriteLine("Fixture exclusivamente sintetica exportada; SHA256=" + inputSha +
        "; contrato=" + SplinkSyntheticConformanceExchange.InputSchema +
        "; nao enviar dados reais; diagnostico externo sem efeito na promocao.");
    return;
}
if (args.Length == 4 && args[0] == "--check-splink-estimates")
{
    var input = SplinkSyntheticConformanceExchange.ReadFixture(
        await File.ReadAllTextAsync(Path.GetFullPath(args[1])));
    var externalJson = await File.ReadAllTextAsync(Path.GetFullPath(args[2]));
    var externalDiagnostic = SplinkSyntheticConformanceExchange.Diagnose(input, externalJson);
    var target = Path.GetFullPath(args[3]);
    Directory.CreateDirectory(Path.GetDirectoryName(target)!);
    var externalDiagnosticJson = SplinkSyntheticConformanceExchange.SerializeDiagnostic(externalDiagnostic);
    await File.WriteAllTextAsync(target, externalDiagnosticJson, new System.Text.UTF8Encoding(false));
    Console.WriteLine("Conferencia Splink externa: " + externalDiagnostic.Status +
        "; TVD m=" + externalDiagnostic.MTotalVariation.ToString(CultureInfo.InvariantCulture) +
        "; TVD u=" + externalDiagnostic.UTotalVariation.ToString(CultureInfo.InvariantCulture) +
        ". Nenhuma evidencia governada foi registrada.");
    return;
}
if (args.Any(x => x is "--export-splink-synthetic" or "--check-splink-estimates"))
    throw new ArgumentException(
        "Comando Splink sintetico: --export-splink-synthetic <saida.json> OU " +
        "--check-splink-estimates <entrada.json> <estimativas.json> <relatorio.json>. " +
        "Nao sao aceitos argumentos SQL ou arquivos de dados reais.");

// DT-15: paired read-only synthetic ACTIVE × DRAFT replay of the SAME
// dataset with the shared C# scorer and frozen FS model coordinates.
// No evidence is imported into the production model, ledger or Gold.
if ((args.Length is 5 or 7) && args[0] == "--dt15-compare-synthetic")
{
    if (!Guid.TryParse(args[1], out var activeId) || activeId == Guid.Empty
        || !Guid.TryParse(args[2], out var draftId) || draftId == Guid.Empty
        || activeId == draftId)
        throw new ArgumentException("Exigir GUIDs distintos de modelo ATIVO e RASCUNHO.");

    var maxPairs = 250_000;
    if (args.Length == 7 &&
        (args[5] != "--max-candidate-pairs" ||
         !int.TryParse(args[6], NumberStyles.Integer, CultureInfo.InvariantCulture,
             out maxPairs) || maxPairs is < 1_000 or > 1_000_000))
        throw new ArgumentException("Use --max-candidate-pairs 1000..1000000.");

    var dt15ConnectionString = Environment.GetEnvironmentVariable("ConnectionStrings__Jornada")
        ?? throw new InvalidOperationException(
            "DT-15 requer ConnectionStrings__Jornada apontando para SQL Development isolado.");
    await using var sql = await new OperationalSqlAdapter(dt15ConnectionString).OpenAsync();
    var dossier = await Dt15SyntheticPairCommand.ExecuteAsync(
        sql, activeId, draftId, args[3], maxPairs, 900);
    var path = Path.GetFullPath(args[4]);
    Directory.CreateDirectory(Path.GetDirectoryName(path)!);
    var json = JsonSerializer.Serialize(dossier, EvaluationJson.Options) + Environment.NewLine;
    var content = System.Text.Encoding.UTF8.GetBytes(json);
    // Immutable per invocation; do not overwrite evidence silently.
    await using (var dt15Output = new FileStream(path, FileMode.CreateNew, FileAccess.Write,
        FileShare.None))
        await dt15Output.WriteAsync(content);
    var sha = Convert.ToHexString(
        System.Security.Cryptography.SHA256.HashData(content)).ToLowerInvariant();
    await File.WriteAllTextAsync(path + ".sha256",
        sha + "  " + Path.GetFileName(path) + Environment.NewLine,
        new System.Text.UTF8Encoding(false));

    // Persist the artifact identity as an explicitly non-promotable DEV dossier.
    // Synthetic evidence can be inspected by governance but can never satisfy
    // the COMPLETE dossier assertion used by VALIDATE/ACTIVATE.
    await using (var register = new SqlCommand("""
        DECLARE @dossie UNIQUEIDENTIFIER;
        EXEC auditoria.sp_registrar_dossie_decisao_modelo_linkage
             @modelo_id=@modelo_id,
             @dossie_sha256=@sha,
             @contrato_versao=@contrato,
             @estado=N'INCOMPLETO',
             @origem_evidencia=N'SINTETICA_DEV',
             @valido_ate=@valido_ate,
             @referencia_artefato=@referencia,
             @registrado_por=N'Jornada.Linkage.Evaluation',
             @dossie_id=@dossie OUTPUT;
        """, sql))
    {
        register.CommandTimeout = 900;
        register.Parameters.Add("@modelo_id", SqlDbType.UniqueIdentifier).Value = draftId;
        register.Parameters.Add("@sha", SqlDbType.Binary, 32).Value = Convert.FromHexString(sha);
        register.Parameters.Add("@contrato", SqlDbType.NVarChar, 80).Value =
            Dt15SyntheticPairedComparison.MethodVersion;
        register.Parameters.Add("@valido_ate", SqlDbType.DateTimeOffset).Value =
            DateTimeOffset.UtcNow.AddHours(24);
        register.Parameters.Add("@referencia", SqlDbType.NVarChar, 1000).Value =
            Path.GetFileName(path);
        await register.ExecuteNonQueryAsync();
    }
    Console.WriteLine("DT-15 synthetic ACTIVE × DRAFT FS comparison: " + dossier.Status
        + "; output=" + path + "; SHA256=" + sha
        + "; engineering evidence only; never promotes or approves models.");
    return;
}
if (args.Contains("--dt15-compare-synthetic"))
    throw new ArgumentException(
        "--dt15-compare-synthetic <active-model-guid> <draft-model-guid> " +
        "<generated-corpus-root> <output.json> [--max-candidate-pairs 1000..1000000]. " +
        "ConnectionStrings__Jornada must point to an isolated Development SQL database.");

var options = EvaluationOptions.Parse(args);
if (options.Help)
{
    Console.WriteLine(EvaluationOptions.Usage);
    return;
}

var connectionString = options.ConnectionString
    ?? Environment.GetEnvironmentVariable("ConnectionStrings__Jornada")
    ?? throw new InvalidOperationException("Informe --connection-string ou ConnectionStrings__Jornada.");

var operationalSql = new OperationalSqlAdapter(connectionString);
await using var connection = await operationalSql.OpenAsync();

if (options.SyntheticTemporalEvaluateRoot is not null)
{
    // O avaliador isolado só pode abrir truth depois que o modelo real for RASCUNHO
    // e o marcador residente no SQL comprovar Development.
    await using (var profile = new SqlCommand(
        "SELECT CONVERT(nvarchar(32),(SELECT value FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.EnvironmentProfile'));",
        connection))
    {
        if (!string.Equals(await profile.ExecuteScalarAsync() as string, "Development", StringComparison.Ordinal))
            throw new InvalidOperationException("Avaliador temporal exige Jornada.EnvironmentProfile=Development.");
    }
    await using (var draft = new SqlCommand(
        "SELECT status FROM identidade.modelo_linkage WHERE modelo_id=@modelo_id;", connection))
    {
        draft.Parameters.Add("@modelo_id", SqlDbType.UniqueIdentifier).Value = options.ModelId!.Value;
        if (!string.Equals(await draft.ExecuteScalarAsync() as string, "RASCUNHO", StringComparison.Ordinal))
            throw new InvalidOperationException("Avaliador temporal só aceita modelo RASCUNHO.");
    }
    // Verificar run, modelo RASCUNHO, universo e cada proposta bruta no SQL
    // antes que qualquer sidecar de truth seja aberto.
    await SyntheticTemporalRunEvidenceVerifier.VerifyAsync(
        connection, options.SyntheticTemporalEvaluateRoot, options.CommandTimeoutSeconds,
        CancellationToken.None);
    var temporal = await SyntheticTemporalTruthEvaluator.EvaluateAsync(options.SyntheticTemporalEvaluateRoot);
    var outputPath = Path.GetFullPath(options.OutputPath!);
    Directory.CreateDirectory(Path.GetDirectoryName(outputPath)!);
    var content = JsonSerializer.Serialize(temporal, EvaluationJson.Options) + Environment.NewLine;
    await File.WriteAllTextAsync(outputPath, content, new System.Text.UTF8Encoding(false));
    var fingerprint = Convert.ToHexString(
        System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(content)));
    await File.WriteAllTextAsync(outputPath + ".sha256",
        fingerprint + "  " + Path.GetFileName(outputPath) + Environment.NewLine,
        new System.Text.UTF8Encoding(false));
    Console.WriteLine($"Avaliação temporal gerada; ondas={temporal.Waves.Count}; " +
        $"medidas={temporal.Waves.Count(x => x.MeasurementStatus == "MEDIDO_SHADOW_REAL_SEM_PUBLICACAO")}; " +
        $"sem_run={temporal.Waves.Count(x => x.MeasurementStatus != "MEDIDO_SHADOW_REAL_SEM_PUBLICACAO")}.");
    return;
}

if (options.SyntheticEvaluateRoot is not null)
{
    var syntheticEvaluator = new SyntheticEvaluationEngine(connection, options.CommandTimeoutSeconds);
    var syntheticReport = await syntheticEvaluator.EvaluateAsync(
        new SyntheticEvaluationOptions(
            options.ModelId!.Value,
            options.SyntheticEvaluateRoot,
            options.MaxCandidatePairs,
            options.CommandTimeoutSeconds,
            options.SyntheticExpectedSeeds));

    var syntheticOutput = Path.GetFullPath(options.OutputPath!);
    Directory.CreateDirectory(Path.GetDirectoryName(syntheticOutput)!);
    var json = JsonSerializer.Serialize(syntheticReport, EvaluationJson.Options) + Environment.NewLine;
    await File.WriteAllTextAsync(syntheticOutput, json, new System.Text.UTF8Encoding(false));
    var sha = Convert.ToHexString(
        System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(json)))
        .ToLowerInvariant();
    await File.WriteAllTextAsync(
        syntheticOutput + ".sha256",
        sha + "  " + Path.GetFileName(syntheticOutput) + Environment.NewLine,
        new System.Text.UTF8Encoding(false));

    var runGroupId = options.SyntheticRunGroupId ?? Guid.NewGuid();
    var evidenceWriter = new SyntheticEvaluationEvidenceWriter(connection, options.CommandTimeoutSeconds);
    var persisted = await evidenceWriter.PersistAsync(
        syntheticReport,
        sha,
        runGroupId);

    var groupReader = new SyntheticEvaluationGroupReader(connection, options.CommandTimeoutSeconds);
    var group = await groupReader.ReadAsync(runGroupId);
    var groupPath = syntheticOutput + ".group.json";
    var groupJson = JsonSerializer.Serialize(group, EvaluationJson.Options) + Environment.NewLine;
    await File.WriteAllTextAsync(groupPath, groupJson, new System.Text.UTF8Encoding(false));
    var groupSha = Convert.ToHexString(
        System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(groupJson)))
        .ToLowerInvariant();
    await File.WriteAllTextAsync(
        groupPath + ".sha256",
        groupSha + "  " + Path.GetFileName(groupPath) + Environment.NewLine,
        new System.Text.UTF8Encoding(false));

    Console.WriteLine(
        $"Avaliação sintética gravada em {syntheticOutput}; modelo={syntheticReport.Model.ModelId}; " +
        $"avaliacaoId={persisted.EvaluationId}; runGroupId={persisted.RunGroupId}; " +
        $"groupStatus={group.Status}; completedSeeds={group.CompletedSeeds.Count}/{group.ExpectedSeeds.Count}; " +
        $"mPairs={syntheticReport.MRecovery.PairCount}; uPairs={syntheticReport.URecovery.PairCount}; " +
        $"blockingRecall={syntheticReport.Blocking.TrueMatchRecall.ToString(CultureInfo.InvariantCulture)}.");
    return;
}

if (options.ExportCalibrationPath is not null)
{
    var exporter = new CalibrationAuditExporter(connection, options.CommandTimeoutSeconds);
    var audit = await exporter.ExportAsync(options.ModelId);
    var json = JsonSerializer.Serialize(audit, EvaluationJson.Options);
    var imported = LinkageCalibrationAuditRoundTrip.Import(json);
    LinkageCalibrationAuditRoundTrip.VerifyEquivalent(audit, imported);

    var auditOutput = Path.GetFullPath(options.ExportCalibrationPath);
    Directory.CreateDirectory(Path.GetDirectoryName(auditOutput)!);
    await File.WriteAllTextAsync(auditOutput, json);
    Console.WriteLine(
        $"Exportação de auditoria de calibração gravada em {auditOutput}; round-trip {LinkageCalibrationAuditRoundTrip.MethodVersion}=CONFORME.");
    return;
}

var labels = LabelCsv.Read(options.LabelsPath!);
if (labels.Count == 0)
    throw new InvalidOperationException("A amostra rotulada está vazia.");

var evaluator = new LinkageEvaluation(connection, options.CommandTimeoutSeconds);
var labeledPairs = await evaluator.LoadLabeledNoCpfPairsAsync(labels);
if (labeledPairs.Count != labels.Count)
    throw new InvalidOperationException($"Apenas {labeledPairs.Count} de {labels.Count} rótulos foram encontrados como observações SEM_CPF com UUID verdade presente na Gold.");

var cpfAnchoredPairs = await evaluator.LoadIndependentCpfAnchoredPairsAsync(options.MaxCpfAnchoredPairs, options.SamplePoolSize);
if (cpfAnchoredPairs.Count == 0)
    throw new InvalidOperationException("Não há pares CPF inter-Gestores independentes para a comparação de transportabilidade de m.");

var blocking = await evaluator.EvaluateBlockingAsync(labeledPairs, options.BirthWindowDays);
var transport = TransportabilityMetrics.Compare(cpfAnchoredPairs, labeledPairs, options.SmoothingAlpha);

var report = new
{
    generatedAtUtc = DateTimeOffset.UtcNow,
    purpose = Purpose,
    safeguards = new[]
    {
        "read-only against Jornada operational tables",
        "does not create linkage_run",
        "does not write IDENTITY_MAP/vinculo_fonte",
        "does not update Gold",
        "V2 is experimental evidence only"
    },
    input = new
    {
        labels = Path.GetFullPath(options.LabelsPath!),
        labeledNoCpfPairs = labeledPairs.Count,
        cpfAnchoredIndependentPairs = cpfAnchoredPairs.Count,
        birthWindowDays = options.BirthWindowDays,
        smoothingAlpha = options.SmoothingAlpha,
        commandTimeoutSeconds = options.CommandTimeoutSeconds
    },
    blocking,
    mTransportability = transport,
    interpretation = new
    {
        blocking = "Compare recall do UUID verdadeiro e expansão do conjunto candidato. V2 não é promovido automaticamente.",
        m = "Distâncias maiores entre distribuições CPF-ancorada e SEM_CPF indicam menor transportabilidade das probabilidades m. O relatório produz evidência; não altera parâmetros."
    }
};

var output = Path.GetFullPath(options.OutputPath!);
Directory.CreateDirectory(Path.GetDirectoryName(output)!);
await File.WriteAllTextAsync(output, JsonSerializer.Serialize(report, EvaluationJson.Options));
Console.WriteLine($"Relatório de avaliação gravado em {output}");

internal static class EvaluationJson
{
    public static readonly JsonSerializerOptions Options = new()
    {
        WriteIndented = true,
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        PropertyNameCaseInsensitive = true
    };
}

internal sealed record EvaluationOptions(
    string? LabelsPath,
    string? OutputPath,
    string? ExportCalibrationPath,
    string? SyntheticEvaluateRoot,
    string? SyntheticTemporalEvaluateRoot,
    Guid? SyntheticRunGroupId,
    IReadOnlyList<ulong>? SyntheticExpectedSeeds,
    Guid? ModelId,
    string? ConnectionString,
    int BirthWindowDays,
    int MaxCpfAnchoredPairs,
    int SamplePoolSize,
    decimal SmoothingAlpha,
    int MaxCandidatePairs,
    int CommandTimeoutSeconds,
    bool Help)
{
    public static EvaluationOptions Parse(string[] args)
    {
        var values = new Dictionary<string, string?>(StringComparer.OrdinalIgnoreCase);
        for (var i = 0; i < args.Length; i++)
        {
            var raw = args[i];
            if (raw is "--help" or "-h") return new(null, null, null, null, null, null, null, null, null, 0, 0, 0, 0m, 0, 0, true);
            if (!raw.StartsWith("--", StringComparison.Ordinal)) continue;
            raw = raw[2..];
            var eq = raw.IndexOf('=', StringComparison.Ordinal);
            if (eq >= 0) values[raw[..eq]] = raw[(eq + 1)..];
            else values[raw] = i + 1 < args.Length && !args[i + 1].StartsWith("--", StringComparison.Ordinal) ? args[++i] : null;
        }

        string? Get(string name) => values.TryGetValue(name, out var v) ? v : null;
        int Int(string name, int fallback, int min, int max)
        {
            var value = Get(name);
            if (value is null) return fallback;
            if (!int.TryParse(value, NumberStyles.Integer, CultureInfo.InvariantCulture, out var parsed) || parsed < min || parsed > max)
                throw new ArgumentOutOfRangeException(nameof(args), $"--{name}: valor deve estar entre {min} e {max}.");
            return parsed;
        }
        decimal Decimal(string name, decimal fallback, decimal min, decimal max)
        {
            var value = Get(name);
            if (value is null) return fallback;
            if (!decimal.TryParse(value, NumberStyles.Number, CultureInfo.InvariantCulture, out var parsed) || parsed < min || parsed > max)
                throw new ArgumentOutOfRangeException(nameof(args), $"--{name}: valor deve estar entre {min} e {max}.");
            return parsed;
        }

        var labels = Get("labels");
        var exportCalibration = Get("export-calibration");
        var syntheticEvaluate = Get("synthetic-evaluate-root");
        var syntheticTemporal = Get("synthetic-temporal-root");
        var selectedModes = new[] { labels, exportCalibration, syntheticEvaluate, syntheticTemporal }
            .Count(static value => value is not null);
        if (selectedModes != 1)
        {
            throw new ArgumentException(
                "Informe exatamente um modo: --labels, --export-calibration, --synthetic-evaluate-root ou --synthetic-temporal-root.");
        }

        Guid? modelId = null;
        var modelIdRaw = Get("model-id");
        if (modelIdRaw is not null)
        {
            if (!Guid.TryParse(modelIdRaw, out var parsedModelId))
                throw new ArgumentException("--model-id deve ser um UUID válido.");
            modelId = parsedModelId;
        }

        Guid? syntheticRunGroupId = null;
        var syntheticRunGroupRaw = Get("synthetic-run-group-id");
        if (syntheticRunGroupRaw is not null)
        {
            if (!Guid.TryParse(syntheticRunGroupRaw, out var parsedRunGroupId)
                || parsedRunGroupId == Guid.Empty)
                throw new ArgumentException("--synthetic-run-group-id deve ser um UUID não vazio.");
            syntheticRunGroupId = parsedRunGroupId;
        }
        if (syntheticRunGroupId is not null && syntheticEvaluate is null)
            throw new ArgumentException("--synthetic-run-group-id só é aceito com --synthetic-evaluate-root.");

        IReadOnlyList<ulong>? syntheticExpectedSeeds = null;
        var expectedSeedsRaw = Get("synthetic-expected-seeds");
        if (expectedSeedsRaw is not null)
        {
            var parsedSeeds = new SortedSet<ulong>();
            foreach (var token in expectedSeedsRaw.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
            {
                if (!ulong.TryParse(token, NumberStyles.Integer, CultureInfo.InvariantCulture, out var seed))
                    throw new ArgumentException("--synthetic-expected-seeds deve conter uint64 separados por vírgula.");
                parsedSeeds.Add(seed);
            }
            if (parsedSeeds.Count == 0)
                throw new ArgumentException("--synthetic-expected-seeds não pode ser vazio.");
            syntheticExpectedSeeds = parsedSeeds.ToArray();
        }
        if (syntheticExpectedSeeds is not null && syntheticEvaluate is null)
            throw new ArgumentException("--synthetic-expected-seeds só é aceito com --synthetic-evaluate-root.");

        if ((syntheticEvaluate is not null || syntheticTemporal is not null) && modelId is null)
            throw new ArgumentException("--synthetic-evaluate-root exige --model-id do RASCUNHO.");
        if (modelId is not null && exportCalibration is null && syntheticEvaluate is null && syntheticTemporal is null)
            throw new ArgumentException("--model-id só é aceito com --export-calibration ou --synthetic-evaluate-root.");

        var output = Get("output")
            ?? (syntheticTemporal is not null ? "synthetic-temporal-evaluation.json"
                : syntheticEvaluate is null ? "linkage-evaluation-report.json" : "synthetic-evaluation.json");
        return new EvaluationOptions(
            labels,
            output,
            exportCalibration,
            syntheticEvaluate,
            syntheticTemporal,
            syntheticRunGroupId,
            syntheticExpectedSeeds,
            modelId,
            Get("connection-string"),
            Int("birth-window-days", 7, 1, 31),
            Int("max-cpf-anchored-pairs", 50_000, 100, 1_000_000),
            Int("sample-pool-size", 500_000, 1_000, 5_000_000),
            Decimal("smoothing-alpha", 0.5m, 0.0001m, 100m),
            Int("max-candidate-pairs", 10_000_000, 1_000, 50_000_000),
            Int("command-timeout-seconds", 900, 1, 3600),
            false);
    }

    public static string Usage =>
        """
        Jornada.Linkage.Evaluation — avaliação técnica sem publicação de identidade

        Conferência Splink IBGE via os MESMOS pares determinísticos (somente Development):
          --export-splink-ibge-replay <saida.json> --seed <int> --pairs <1..100000> --first-name-sex <TODOS|FEMININO>
                requer ConnectionStrings__Jornada para banco isolado JornadaSyntheticDev
          --check-splink-ibge-replay <entrada.json> <resposta.json> <relatorio.json>
                offline, valida cada estado e fonte; sem conexão SQL

        Modos Splink externos sem SQL (fixture literal compilada, somente diagnostico):
          --export-splink-synthetic <arquivo.json>                      gera fixture sintética V1 + SHA256
          --check-splink-estimates <entrada.json> <estimativas.json> <relatorio.json>
                                                                      verifica contrato, origem e TVD/LLR

        Modos operacionais mutuamente exclusivos:
          --labels <arquivo.csv>              avaliação rotulada; colunas pessoa_observacao_id,pessoa_uuid_verdade
          --export-calibration <arquivo.json> exporta calibração/modelo somente leitura e exige round-trip C# conforme
          --synthetic-evaluate-root <dir>     pós-RASCUNHO: lê corpus/ + ingestion/ e gera evidência sintética agregada
          --synthetic-temporal-root <dir>     pós-RASCUNHO: valida snapshots SQL e truth versionada das ondas
          --model-id <uuid>                   opcional no export; obrigatório nas avaliações sintéticas
          --synthetic-run-group-id <uuid>      sintético: grupo da execução; opcional em execução unitária
          --synthetic-expected-seeds <a,b,c>    sintético: conjunto explícito de seeds esperadas no grupo

        Opções:
          --output <relatorio.json>           padrão linkage-evaluation-report.json (modo --labels)
          --connection-string <sql>           opcional; ou ConnectionStrings__Jornada
          --birth-window-days <1..31>         V2 candidato, padrão ±7 dias
          --max-cpf-anchored-pairs <N>        padrão 50000
          --sample-pool-size <N>              padrão 500000
          --smoothing-alpha <decimal>          padrão 0.5; mesmo default do Parameters Worker
          --max-candidate-pairs <N>            sintético: teto exato da união candidata; padrão 10000000
          --command-timeout-seconds <1..3600> padrão 900

        Avaliação rotulada e export de calibração fazem apenas leitura operacional.
        SYNTHETIC_EVALUATE aceita somente RASCUNHO em Development, lê truth apenas depois da calibração,
        persiste somente evidência agregada append-only e nunca executa VALIDATE/ACTIVATE.
        Antes de gravar o JSON, o exportador reimporta o documento em memória e compara modelo, parâmetros, estatísticas, blocking e proveniência campo a campo.
        V2 é evidência experimental e nunca é publicado.
        """;
}

internal sealed record EvaluationLabel(long ObservationId, Guid TruthPersonUuid);

internal static class LabelCsv
{
    public static IReadOnlyList<EvaluationLabel> Read(string path)
    {
        var full = Path.GetFullPath(path);
        if (!File.Exists(full)) throw new FileNotFoundException("Arquivo de rótulos não encontrado.", full);
        var result = new List<EvaluationLabel>();
        var seen = new HashSet<long>();
        var lineNumber = 0;
        foreach (var raw in File.ReadLines(full))
        {
            lineNumber++;
            if (string.IsNullOrWhiteSpace(raw)) continue;
            var parts = ParseCsvLine(raw);
            if (lineNumber == 1 && parts.Count >= 2 && parts[0].Equals("pessoa_observacao_id", StringComparison.OrdinalIgnoreCase))
                continue;
            if (parts.Count < 2 || !long.TryParse(parts[0], NumberStyles.Integer, CultureInfo.InvariantCulture, out var id) || !Guid.TryParse(parts[1], out var uuid))
                throw new InvalidDataException($"CSV inválido na linha {lineNumber}. Esperado pessoa_observacao_id,pessoa_uuid_verdade.");
            if (!seen.Add(id)) throw new InvalidDataException($"pessoa_observacao_id duplicado no CSV: {id}.");
            result.Add(new EvaluationLabel(id, uuid));
        }
        return result;
    }

    private static List<string> ParseCsvLine(string line)
    {
        var result = new List<string>();
        var current = new System.Text.StringBuilder();
        var quoted = false;
        for (var i = 0; i < line.Length; i++)
        {
            var c = line[i];
            if (c == '"')
            {
                if (quoted && i + 1 < line.Length && line[i + 1] == '"') { current.Append('"'); i++; }
                else quoted = !quoted;
            }
            else if (c == ',' && !quoted) { result.Add(current.ToString().Trim()); current.Clear(); }
            else current.Append(c);
        }
        if (quoted) throw new InvalidDataException("CSV contém aspas não fechadas.");
        result.Add(current.ToString().Trim());
        return result;
    }
}

internal sealed record IdentityPair(
    long? ObservationId,
    Guid? TruthPersonUuid,
    string LeftName,
    DateOnly LeftBirthDate,
    string? LeftMotherName,
    string RightName,
    DateOnly RightBirthDate,
    string? RightMotherName);

internal sealed class LinkageEvaluation(SqlConnection connection, int commandTimeoutSeconds)
{
    public async Task<IReadOnlyList<IdentityPair>> LoadLabeledNoCpfPairsAsync(IReadOnlyList<EvaluationLabel> labels)
    {
        var result = new List<IdentityPair>(labels.Count);
        foreach (var label in labels)
        {
            await using var command = new SqlCommand(
                """
                SELECT po.pessoa_observacao_id,po.nome_completo,po.data_nascimento,po.nome_mae,
                       gp.pessoa_uuid,gp.nome_completo,gp.data_nascimento,gp.nome_mae
                FROM silver.pessoa_observacao po
                JOIN gold.pessoa gp ON gp.pessoa_uuid=@truth_uuid
                WHERE po.pessoa_observacao_id=@observation_id
                  AND po.cpf IS NULL
                  AND gp.estado_identidade=N'REFERENCIA'
                  AND po.nome_completo IS NOT NULL
                  AND po.data_nascimento IS NOT NULL
                  AND gp.nome_completo IS NOT NULL
                  AND gp.data_nascimento IS NOT NULL;
                """, connection) { CommandTimeout = commandTimeoutSeconds };
            command.Parameters.Add("@observation_id", SqlDbType.BigInt).Value = label.ObservationId;
            command.Parameters.Add("@truth_uuid", SqlDbType.UniqueIdentifier).Value = label.TruthPersonUuid;
            await using var reader = await command.ExecuteReaderAsync();
            if (!await reader.ReadAsync()) continue;
            result.Add(new IdentityPair(
                reader.GetInt64(0),
                reader.GetGuid(4),
                reader.GetString(1), DateOnly.FromDateTime(reader.GetDateTime(2)), reader.IsDBNull(3) ? null : reader.GetString(3),
                reader.GetString(5), DateOnly.FromDateTime(reader.GetDateTime(6)), reader.IsDBNull(7) ? null : reader.GetString(7)));
        }
        return result;
    }

    public async Task<IReadOnlyList<IdentityPair>> LoadIndependentCpfAnchoredPairsAsync(int sampleSize, int samplePoolSize)
    {
        await using var command = new SqlCommand(
            """
            WITH gold_sample AS (
                SELECT TOP (@pool_size) pessoa_uuid
                FROM gold.pessoa
                WHERE estado_identidade=N'REFERENCIA'
                ORDER BY pessoa_uuid
            ), obs_por_gestor AS (
                SELECT vf.pessoa_uuid,po.gestor_id,po.pessoa_observacao_id,
                       po.nome_completo,po.data_nascimento,po.nome_mae,
                       ROW_NUMBER() OVER(PARTITION BY vf.pessoa_uuid,po.gestor_id
                                         ORDER BY po.source_as_of DESC,po.pessoa_observacao_id DESC) rn_gestor
                FROM gold_sample gs
                JOIN identidade.vinculo_fonte vf ON vf.pessoa_uuid=gs.pessoa_uuid
                     AND vf.ativo=1 AND vf.status='RESOLVIDO' AND vf.metodo_resolucao='CPF_DETERMINISTICO'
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
            ), fontes_independentes AS (
                SELECT opg.*,
                       ROW_NUMBER() OVER(PARTITION BY opg.pessoa_uuid
                                         ORDER BY HASHBYTES('SHA2_256',CONCAT(CONVERT(nvarchar(36),opg.pessoa_uuid),':',CONVERT(nvarchar(20),opg.gestor_id))),
                                                  opg.gestor_id,opg.pessoa_observacao_id) rn_fonte,
                       COUNT_BIG(*) OVER(PARTITION BY opg.pessoa_uuid) qtd_fontes
                FROM obs_por_gestor opg
                WHERE opg.rn_gestor=1
            )
            SELECT TOP (@sample_size)
                   a.nome_completo,a.data_nascimento,a.nome_mae,
                   b.nome_completo,b.data_nascimento,b.nome_mae
            FROM fontes_independentes a
            JOIN fontes_independentes b ON b.pessoa_uuid=a.pessoa_uuid AND a.rn_fonte=1 AND b.rn_fonte=2
            WHERE a.qtd_fontes>=2 AND a.gestor_id<>b.gestor_id
            ORDER BY HASHBYTES('SHA2_256',CONVERT(nvarchar(36),a.pessoa_uuid)),a.pessoa_uuid;
            """, connection) { CommandTimeout = commandTimeoutSeconds };
        command.Parameters.Add("@sample_size", SqlDbType.Int).Value = sampleSize;
        command.Parameters.Add("@pool_size", SqlDbType.Int).Value = samplePoolSize;
        var result = new List<IdentityPair>();
        await using var reader = await command.ExecuteReaderAsync();
        while (await reader.ReadAsync())
        {
            result.Add(new IdentityPair(
                null, null,
                reader.GetString(0), DateOnly.FromDateTime(reader.GetDateTime(1)), reader.IsDBNull(2) ? null : reader.GetString(2),
                reader.GetString(3), DateOnly.FromDateTime(reader.GetDateTime(4)), reader.IsDBNull(5) ? null : reader.GetString(5)));
        }
        return result;
    }

    public async Task<object> EvaluateBlockingAsync(IReadOnlyList<IdentityPair> pairs, int windowDays)
    {
        var rows = new List<BlockingRow>(pairs.Count);
        foreach (var pair in pairs)
        {
            await using var command = new SqlCommand(
                """
                SELECT
                    (SELECT COUNT_BIG(*) FROM gold.pessoa
                      WHERE estado_identidade=N'REFERENCIA' AND data_nascimento=@birth_date) exact_candidates,
                    (SELECT COUNT_BIG(*) FROM gold.pessoa
                      WHERE estado_identidade=N'REFERENCIA'
                        AND data_nascimento BETWEEN DATEADD(DAY,-@window,@birth_date) AND DATEADD(DAY,@window,@birth_date)) window_candidates;
                """, connection) { CommandTimeout = commandTimeoutSeconds };
            command.Parameters.Add("@birth_date", SqlDbType.Date).Value = pair.LeftBirthDate.ToDateTime(TimeOnly.MinValue);
            command.Parameters.Add("@window", SqlDbType.Int).Value = windowDays;
            await using var reader = await command.ExecuteReaderAsync();
            await reader.ReadAsync();
            var exactCandidates = reader.GetInt64(0);
            var windowCandidates = reader.GetInt64(1);
            var birthDistance = Math.Abs(pair.LeftBirthDate.DayNumber - pair.RightBirthDate.DayNumber);
            rows.Add(new BlockingRow(birthDistance == 0, birthDistance <= windowDays, exactCandidates, windowCandidates));
        }

        return new
        {
            v1 = SummarizeBlocking(rows, r => r.V1Hit, r => r.V1Candidates),
            v2Candidate = SummarizeBlocking(rows, r => r.V2Hit, r => r.V2Candidates),
            deltaRecall = Rate(rows.Count(r => r.V2Hit), rows.Count) - Rate(rows.Count(r => r.V1Hit), rows.Count),
            warning = "V2 é somente candidato experimental. Maior recall deve ser analisado junto com expansão de candidatos/custo e falsos positivos."
        };
    }

    private static object SummarizeBlocking(IReadOnlyList<BlockingRow> rows, Func<BlockingRow, bool> hit, Func<BlockingRow, long> candidates)
    {
        var counts = rows.Select(candidates).OrderBy(x => x).ToArray();
        return new
        {
            sampleSize = rows.Count,
            trueUuidInsideBlock = rows.Count(hit),
            recall = Rate(rows.Count(hit), rows.Count),
            meanCandidates = counts.Length == 0 ? 0m : counts.Average(x => (decimal)x),
            medianCandidates = Percentile(counts, 0.50),
            p95Candidates = Percentile(counts, 0.95),
            maxCandidates = counts.Length == 0 ? 0L : counts[^1]
        };
    }

    private static decimal Rate(int numerator, int denominator) => denominator == 0 ? 0m : (decimal)numerator / denominator;
    private static long Percentile(long[] sorted, double p)
    {
        if (sorted.Length == 0) return 0;
        var index = (int)Math.Ceiling(p * sorted.Length) - 1;
        return sorted[Math.Clamp(index, 0, sorted.Length - 1)];
    }

    private sealed record BlockingRow(bool V1Hit, bool V2Hit, long V1Candidates, long V2Candidates);
}

internal static class TransportabilityMetrics
{
    public static object Compare(IReadOnlyList<IdentityPair> cpfAnchored, IReadOnlyList<IdentityPair> noCpfLabeled, decimal smoothingAlpha)
    {
        var cpfName = Distribution(cpfAnchored.Select(p => IdentityComparison.CompareName(p.LeftName, p.RightName)), smoothingAlpha);
        var noCpfName = Distribution(noCpfLabeled.Select(p => IdentityComparison.CompareName(p.LeftName, p.RightName)), smoothingAlpha);
        var cpfMotherPairs = cpfAnchored
            .Where(p => !string.IsNullOrWhiteSpace(p.LeftMotherName) && !string.IsNullOrWhiteSpace(p.RightMotherName))
            .ToArray();
        var noCpfMotherPairs = noCpfLabeled
            .Where(p => !string.IsNullOrWhiteSpace(p.LeftMotherName) && !string.IsNullOrWhiteSpace(p.RightMotherName))
            .ToArray();
        var cpfMother = Distribution(
            cpfMotherPairs.Select(p => IdentityComparison.CompareName(p.LeftMotherName, p.RightMotherName)),
            smoothingAlpha);
        var noCpfMother = Distribution(
            noCpfMotherPairs.Select(p => IdentityComparison.CompareName(p.LeftMotherName, p.RightMotherName)),
            smoothingAlpha);
        var cpfBirthExact = ExactBirthRate(cpfAnchored, smoothingAlpha);
        var noCpfBirthExact = ExactBirthRate(noCpfLabeled, smoothingAlpha);
        return new
        {
            estimator = new { family = "match-conditional m", smoothing = "Dirichlet/Laplace", smoothingAlpha },
            cpfAnchored = new { sampleSize = cpfAnchored.Count, nomeMaeSampleSize = cpfMotherPairs.Length, nome = cpfName, nomeMae = cpfMother, dataNascimentoExact = cpfBirthExact },
            noCpfLabeled = new { sampleSize = noCpfLabeled.Count, nomeMaeSampleSize = noCpfMotherPairs.Length, nome = noCpfName, nomeMae = noCpfMother, dataNascimentoExact = noCpfBirthExact },
            distance = new
            {
                nomeTotalVariation = TotalVariation(cpfName, noCpfName),
                nomeMaeTotalVariation = TotalVariation(cpfMother, noCpfMother),
                dataNascimentoExactAbsoluteDelta = Math.Abs(cpfBirthExact - noCpfBirthExact)
            }
        };
    }

    private static IReadOnlyDictionary<string, decimal> Distribution(IEnumerable<NameComparisonState> states, decimal alpha)
    {
        var values = states.ToArray();
        var allStates = Enum.GetValues<NameComparisonState>();
        var denominator = values.Length + alpha * allStates.Length;
        return allStates.ToDictionary(
            x => x.ToString(),
            x => ((decimal)values.Count(v => v == x) + alpha) / denominator,
            StringComparer.Ordinal);
    }

    private static decimal ExactBirthRate(IReadOnlyList<IdentityPair> pairs, decimal alpha) =>
        ((decimal)pairs.Count(p => p.LeftBirthDate == p.RightBirthDate) + alpha) / (pairs.Count + 2m * alpha);

    private static decimal TotalVariation(IReadOnlyDictionary<string, decimal> left, IReadOnlyDictionary<string, decimal> right) =>
        0.5m * left.Keys.Sum(k => Math.Abs(left[k] - right[k]));
}
