using Jornada.Contracts;
using System.Data.Common;
using System.Diagnostics;
using System.Globalization;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.Extensions.Configuration;

namespace Jornada.Ensaio;

/// <summary>
/// Harness DEV de recuperação de parâmetros: gera corpus sintético por processo separado,
/// envia os pacotes pela API real, aguarda o Processor e executa o Parameters.Worker real.
/// Nunca lê a truth linha a linha e nunca valida/ativa o modelo criado.
/// </summary>
public sealed partial class SyntheticCalibrationDevRunner(
    IConfiguration configuration,
    EnsaioRuntimeOptions options,
    Func<DbConnection> openConnection)
{
    public const string Mode = "SYNTHETIC_CALIBRATION_DEV";
    private const string EnvironmentProperty = "Jornada.EnvironmentProfile";
    private const string RequiredEnvironment = "Development";
    private const string RequiredSolutionSchema = "3.70";
    private const string DefaultKeyEnvironment = "JORNADA_SYNTH_PSEUDONYMIZATION_KEY";

    private static readonly JsonSerializerOptions JsonReadOptions = new()
    {
        PropertyNameCaseInsensitive = true
    };

    private static readonly JsonSerializerOptions JsonWriteOptions = new()
    {
        WriteIndented = true
    };

    private static readonly string[] ForwardedParameterSettings =
    [
        "AlgorithmVersion",
        "NormalizationVersion",
        "TrainingSampleSize",
        "TrainingSamplePoolSize",
        "SmoothingAlpha",
        "ReadCommandTimeoutSeconds",
        "MinimumIndependentMatchedPairs",
        "DecisionCalibrationMaxFpValidationBasisPoints",
        "DecisionCalibrationMaxFpTestBasisPoints"
    ];

    public async Task<int> RunAsync(CancellationToken cancellationToken)
    {
        var solutionRoot = FindSolutionRoot();
        var settings = SyntheticCalibrationSettings.FromConfiguration(configuration, options, solutionRoot);
        await AssertDevelopmentEnvironmentAsync(settings, cancellationToken);
        await AssertNoExternalProcessorAsync(cancellationToken);

        var baseline = await ReadBaselineAsync(cancellationToken);
        if (baseline.SyntheticOrigins != 0 || baseline.SyntheticObservations != 0)
        {
            throw new InvalidOperationException(
                $"SYNTHETIC_CALIBRATION_DEV exige zero origem/observação SYNTH-* prévia; " +
                $"origens={baseline.SyntheticOrigins}, observações={baseline.SyntheticObservations}. " +
                "Use um banco DEV limpo para não misturar execuções.");
        }

        if (baseline.ScaleOrigins != 0)
        {
            throw new InvalidOperationException(
                $"SYNTHETIC_CALIBRATION_DEV recusa o corpus SCALE canônico; origens SCALE-*={baseline.ScaleOrigins}. " +
                "Recrie o banco local com local-db reset --no-synthetic-corpus antes do ensaio.");
        }

        if (baseline.DraftModels != 0)
            throw new InvalidOperationException(
                $"SYNTHETIC_CALIBRATION_DEV exige zero modelo RASCUNHO prévio; encontrados={baseline.DraftModels}.");

        Directory.CreateDirectory(settings.RunDirectory);
        Directory.CreateDirectory(settings.RuntimeBronzeDirectory);
        Directory.CreateDirectory(settings.RuntimeStagingDirectory);

        await RestoreAndBuildAsync(settings, cancellationToken);
        // Referência externa precisa existir ANTES da primeira Entrega, não
        // ser produzida como efeito colateral de GENERATE_DRAFT ou do boot.
        await EnsureNameFrequencySnapshotAsync(settings, cancellationToken);
        await GeneratePackagesAsync(settings, cancellationToken);

        var bridgeManifestPath = Path.Combine(
            settings.GeneratedDirectory,
            "ingestion",
            "bridge-manifest.json");
        var manifest = await ReadBridgeManifestAsync(bridgeManifestPath, cancellationToken);
        ValidateBridgeManifest(manifest, settings);

        var credentials = await ReadDevelopmentCredentialsAsync(
            settings.DevelopmentKeysPath,
            manifest.Packages.Select(x => x.GestorCodigo).Distinct(StringComparer.Ordinal),
            cancellationToken);
        await ValidatePackageHashesAsync(settings, manifest, cancellationToken);
        // Repete após a geração (potencialmente demorada), antes de iniciar a API.
        await AssertNoExternalProcessorAsync(cancellationToken);

        using var http = new HttpClient
        {
            Timeout = TimeSpan.FromMinutes(5)
        };

        await using var api = StartRuntimeProcess(
            settings,
            "Jornada.Api",
            Path.Combine(settings.SolutionRoot, "src", "Jornada.Api", "Jornada.Api.csproj"),
            isApi: true);
        await using var processor = StartRuntimeProcess(
            settings,
            "Jornada.Processor.Worker",
            Path.Combine(settings.SolutionRoot, "src", "Jornada.Processor.Worker", "Jornada.Processor.Worker.csproj"),
            isApi: false);

        await WaitForApiReadyAsync(http, settings, api, processor, cancellationToken);

        var deliveries = new List<SyntheticDeliveryEvidence>();
        foreach (var package in manifest.Packages.OrderBy(x => x.GestorCodigo, StringComparer.Ordinal))
        {
            api.ThrowIfExited();
            processor.ThrowIfExited();

            var credential = credentials[package.GestorCodigo];
            var packagePath = PackagePath(settings, package.FileName);
            var deliveryId = await PostPackageAsync(
                http,
                settings,
                package,
                packagePath,
                credential,
                cancellationToken);
            var status = await WaitForDeliveryAsync(
                http,
                settings,
                package.GestorCodigo,
                credential,
                deliveryId,
                processor,
                cancellationToken);
            deliveries.Add(new SyntheticDeliveryEvidence(
                package.GestorCodigo,
                package.CodigoSistemaOrigem,
                package.FileName,
                package.Sha256,
                package.PeopleCount,
                deliveryId,
                status));
        }

        var materialized = await ReadMaterializedCountsAsync(cancellationToken);
        if (materialized.SyntheticOrigins != manifest.MaterializedObservationCount
            || materialized.SyntheticObservations != manifest.MaterializedObservationCount)
        {
            throw new InvalidOperationException(
                "Contagem materializada diverge do bridge-manifest: " +
                $"manifest={manifest.MaterializedObservationCount}, " +
                $"origens={materialized.SyntheticOrigins}, observações={materialized.SyntheticObservations}.");
        }

        var versionBefore = await ReadMaxModelVersionAsync(cancellationToken);
        await RunGenerateDraftAsync(settings, cancellationToken);
        var model = await ReadSingleNewDraftAsync(versionBefore, cancellationToken);
        var modelValidation = await RunModelValidationAsync(
            settings,
            model,
            manifest.MaterializedObservationCount,
            cancellationToken);
        var syntheticEvaluation = await RunSyntheticEvaluationAsync(
            settings,
            model.ModelId,
            cancellationToken);

        var report = new SyntheticCalibrationDevEvidence(
            "SYNTHETIC_CALIBRATION_DEV_V3",
            RequiredEnvironment,
            DateTimeOffset.UtcNow,
            settings.Seed,
            settings.People,
            settings.ProcessorMaxPeoplePerDelivery,
            settings.ErrorProfile,
            manifest.BridgeVersion,
            manifest.GeneratorVersion,
            manifest.RulesetVersion,
            manifest.RngVersion,
            manifest.CorpusInputFingerprintSha256,
            manifest.PseudonymizationKeySha256,
            manifest.SourceObservationCount,
            manifest.MaterializedObservationCount,
            manifest.ExcludedObservationCount,
            baseline,
            materialized,
            deliveries,
            model,
            modelValidation,
            syntheticEvaluation,
            SyntheticTruthConsumed: false,
            PostDraftEvaluationTruthConsumed: true,
            ModelPromotionAttempted: false);

        var reportPath = Path.Combine(settings.RunDirectory, "synthetic-calibration-dev.json");
        var json = JsonSerializer.Serialize(report, JsonWriteOptions) + Environment.NewLine;
        await File.WriteAllTextAsync(reportPath, json, new UTF8Encoding(false), cancellationToken);
        var reportHash = Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(json))).ToLowerInvariant();
        await File.WriteAllTextAsync(
            reportPath + ".sha256",
            reportHash + "  " + Path.GetFileName(reportPath) + Environment.NewLine,
            new UTF8Encoding(false),
            cancellationToken);

        Console.WriteLine($"SYNTHETIC CALIBRATION DEV: OK report={reportPath}");
        Console.WriteLine(
            $"modelo=v{model.Version} status={model.Status}; modelValidation={modelValidation.Status}; " +
            $"materializadas={manifest.MaterializedObservationCount}; excluídas={manifest.ExcludedObservationCount}; " +
            $"calibrationTruthConsumed=false; " +
            $"postDraftTruthConsumed=true; promotionAttempted=false");
        return 0;
    }

    private async Task AssertDevelopmentEnvironmentAsync(
        SyntheticCalibrationSettings settings,
        CancellationToken cancellationToken)
    {
        if (!settings.IngestionEndpoint.IsLoopback)
            throw new InvalidOperationException(
                $"SYNTHETIC_CALIBRATION_DEV aceita somente endpoint loopback; atual={settings.IngestionEndpoint}.");

        await using var connection = openConnection();
        await connection.OpenAsync(cancellationToken);

        var profile = await ScalarStringAsync(
            connection,
            $"SELECT CONVERT(nvarchar(32),(SELECT value FROM sys.extended_properties WHERE class=0 AND name=N'{EnvironmentProperty}'));",
            cancellationToken);
        if (!string.Equals(profile, RequiredEnvironment, StringComparison.Ordinal))
        {
            throw new InvalidOperationException(
                $"SYNTHETIC_CALIBRATION_DEV exige marcador residente {EnvironmentProperty}={RequiredEnvironment}; " +
                $"atual={profile ?? "(ausente)"}.");
        }

        var solutionSchema = await ScalarStringAsync(
            connection,
            "SELECT CONVERT(nvarchar(32),(SELECT value FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.SolutionSchema'));",
            cancellationToken);
        if (!string.Equals(solutionSchema, RequiredSolutionSchema, StringComparison.Ordinal))
        {
            throw new InvalidOperationException(
                $"SYNTHETIC_CALIBRATION_DEV exige Jornada.SolutionSchema={RequiredSolutionSchema}; " +
                $"atual={solutionSchema ?? "(ausente)"}.");
        }
    }

    private async Task<SyntheticCalibrationBaseline> ReadBaselineAsync(CancellationToken cancellationToken)
    {
        await using var connection = openConnection();
        await connection.OpenAsync(cancellationToken);

        var totalObservations = await ScalarInt64Async(
            connection,
            "SELECT COUNT_BIG(*) FROM silver.pessoa_observacao;",
            cancellationToken);
        var syntheticOrigins = await ScalarInt64Async(
            connection,
            "SELECT COUNT_BIG(*) FROM silver.pessoa_origem WHERE codigo_pessoa_origem LIKE N'SYNTH-%';",
            cancellationToken);
        var syntheticObservations = await ScalarInt64Async(
            connection,
            """
            SELECT COUNT_BIG(*)
            FROM silver.pessoa_observacao o
            JOIN silver.pessoa_origem p ON p.pessoa_origem_id=o.pessoa_origem_id
            WHERE p.codigo_pessoa_origem LIKE N'SYNTH-%';
            """,
            cancellationToken);
        var scaleOrigins = await ScalarInt64Async(
            connection,
            "SELECT COUNT_BIG(*) FROM silver.pessoa_origem WHERE codigo_pessoa_origem LIKE N'SCALE-%';",
            cancellationToken);
        var draftModels = await ScalarInt64Async(
            connection,
            "SELECT COUNT_BIG(*) FROM identidade.modelo_linkage WHERE status=N'RASCUNHO';",
            cancellationToken);

        return new SyntheticCalibrationBaseline(
            totalObservations,
            syntheticOrigins,
            syntheticObservations,
            scaleOrigins,
            draftModels);
    }

    private async Task<SyntheticMaterializedCounts> ReadMaterializedCountsAsync(CancellationToken cancellationToken)
    {
        await using var connection = openConnection();
        await connection.OpenAsync(cancellationToken);

        var origins = await ScalarInt64Async(
            connection,
            "SELECT COUNT_BIG(*) FROM silver.pessoa_origem WHERE codigo_pessoa_origem LIKE N'SYNTH-%';",
            cancellationToken);
        var observations = await ScalarInt64Async(
            connection,
            """
            SELECT COUNT_BIG(*)
            FROM silver.pessoa_observacao o
            JOIN silver.pessoa_origem p ON p.pessoa_origem_id=o.pessoa_origem_id
            WHERE p.codigo_pessoa_origem LIKE N'SYNTH-%';
            """,
            cancellationToken);

        return new SyntheticMaterializedCounts(origins, observations);
    }

    private static async Task RestoreAndBuildAsync(
        SyntheticCalibrationSettings settings,
        CancellationToken cancellationToken)
    {
        await RunProcessAsync(
            settings.SolutionRoot,
            "dotnet",
            ["restore", "Jornada.sln", "--locked-mode"],
            environment: null,
            cancellationToken);

        var projects = new[]
        {
            Path.Combine(
                settings.SolutionRoot,
                "src",
                "Jornada.Linkage.SyntheticCorpus",
                "Jornada.Linkage.SyntheticCorpus.csproj"),
            Path.Combine(
                settings.SolutionRoot,
                "src",
                "Jornada.Api",
                "Jornada.Api.csproj"),
            Path.Combine(
                settings.SolutionRoot,
                "src",
                "Jornada.Processor.Worker",
                "Jornada.Processor.Worker.csproj"),
            Path.Combine(
                settings.SolutionRoot,
                "src",
                "Jornada.Linkage.Parameters.Worker",
                "Jornada.Linkage.Parameters.Worker.csproj"),
            Path.Combine(
                settings.SolutionRoot,
                "src",
                "Jornada.Linkage.Evaluation",
                "Jornada.Linkage.Evaluation.csproj"),
            Path.Combine(
                settings.SolutionRoot,
                "src",
                "Jornada.Linkage.Runner",
                "Jornada.Linkage.Runner.csproj")
        };

        foreach (var project in projects)
        {
            await RunProcessAsync(
                settings.SolutionRoot,
                "dotnet",
                ["build", project, "--configuration", "Release", "--no-restore"],
                environment: null,
                cancellationToken);
        }
    }

    private static async Task GeneratePackagesAsync(
        SyntheticCalibrationSettings settings,
        CancellationToken cancellationToken)
    {
        var key = Environment.GetEnvironmentVariable(settings.PseudonymizationKeyEnvironment);
        if (string.IsNullOrWhiteSpace(key) || Encoding.UTF8.GetByteCount(key) < 16)
        {
            throw new InvalidOperationException(
                $"Defina {settings.PseudonymizationKeyEnvironment} com ao menos 16 bytes UTF-8 antes do ensaio.");
        }

        var project = Path.Combine(
            settings.SolutionRoot,
            "src",
            "Jornada.Linkage.SyntheticCorpus",
            "Jornada.Linkage.SyntheticCorpus.csproj");
        await RunProcessAsync(
            settings.SolutionRoot,
            "dotnet",
            [
                "run",
                "--project", project,
                "--configuration", "Release",
                "--no-build",
                "--",
                "generate-ingestion",
                "--reference-root", settings.ReferenceRoot,
                "--out", settings.GeneratedDirectory,
                "--people", settings.People.ToString(CultureInfo.InvariantCulture),
                "--seed", settings.Seed.ToString(CultureInfo.InvariantCulture),
                "--error-profile", settings.ErrorProfile,
                "--gestores", "4",
                "--pessoa-schema-versao", ContractVersions.CurrentPersonSchemaVersion.ToString(CultureInfo.InvariantCulture),
                "--data-referencia", settings.DataReferencia.ToString("O", CultureInfo.InvariantCulture),
                "--pseudonymization-key-env", settings.PseudonymizationKeyEnvironment
            ],
            environment: null,
            cancellationToken);
    }

    private static async Task<SyntheticBridgeManifest> ReadBridgeManifestAsync(
        string path,
        CancellationToken cancellationToken)
    {
        if (!File.Exists(path))
            throw new FileNotFoundException("bridge-manifest.json não foi materializado.", path);

        await using var stream = File.OpenRead(path);
        return await JsonSerializer.DeserializeAsync<SyntheticBridgeManifest>(
                   stream,
                   JsonReadOptions,
                   cancellationToken)
               ?? throw new InvalidDataException("bridge-manifest.json inválido.");
    }

    private static void ValidateBridgeManifest(
        SyntheticBridgeManifest manifest,
        SyntheticCalibrationSettings settings)
    {
        if (string.IsNullOrWhiteSpace(manifest.BridgeVersion)
            || string.IsNullOrWhiteSpace(manifest.GeneratorVersion)
            || string.IsNullOrWhiteSpace(manifest.RulesetVersion)
            || string.IsNullOrWhiteSpace(manifest.RngVersion)
            || !IsSha256(manifest.CorpusInputFingerprintSha256)
            || !IsSha256(manifest.PseudonymizationKeySha256))
        {
            throw new InvalidDataException("Proveniência incompleta no bridge-manifest.");
        }

        if (manifest.PessoaSchemaVersao != ContractVersions.CurrentPersonSchemaVersion)
            throw new InvalidDataException(
                $"bridge-manifest deve materializar o contrato Pessoa corrente; atual={manifest.PessoaSchemaVersao}.");
        if (manifest.DataReferencia != settings.DataReferencia)
            throw new InvalidDataException(
                $"dataReferencia do bridge diverge da configuração: manifest={manifest.DataReferencia:O}, " +
                $"config={settings.DataReferencia:O}.");

        if (manifest.MaterializedObservationCount <= 0
            || manifest.SourceObservationCount < manifest.MaterializedObservationCount
            || manifest.ExcludedObservationCount
                != manifest.SourceObservationCount - manifest.MaterializedObservationCount)
        {
            throw new InvalidDataException("Contagens inconsistentes no bridge-manifest.");
        }

        if (manifest.Packages is null || manifest.Packages.Length != 4)
            throw new InvalidDataException(
                $"O ensaio DEV exige exatamente quatro pacotes/rotas; encontrados={manifest.Packages?.Length ?? 0}.");

        var expectedRoutes = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            ["SEHAB"] = "SEHAB",
            ["SMADS"] = "ASSISTENCIA",
            ["SMDET"] = "TRABALHO",
            ["SMS"] = "SAUDE"
        };
        foreach (var package in manifest.Packages)
        {
            if (!expectedRoutes.TryGetValue(package.GestorCodigo, out var expectedSystem)
                || !string.Equals(package.CodigoSistemaOrigem, expectedSystem, StringComparison.Ordinal))
            {
                throw new InvalidDataException(
                    $"Rota inesperada no bridge-manifest: {package.GestorCodigo}/{package.CodigoSistemaOrigem}.");
            }

            if (package.PeopleCount <= 0 || !IsSha256(package.Sha256))
                throw new InvalidDataException($"Pacote inválido no bridge-manifest: {package.FileName}.");
            if (package.PeopleCount > settings.ProcessorMaxPeoplePerDelivery)
            {
                throw new InvalidDataException(
                    $"Pacote {package.FileName} contém {package.PeopleCount} Pessoas, acima do limite DEV " +
                    $"Processor:MaxPessoasPorEntrega={settings.ProcessorMaxPeoplePerDelivery}.");
            }
        }

        if (manifest.Packages.Select(x => x.GestorCodigo).Distinct(StringComparer.Ordinal).Count() != 4)
            throw new InvalidDataException("bridge-manifest contém Gestor duplicado.");

        var packagePeople = manifest.Packages.Sum(x => x.PeopleCount);
        if (packagePeople != manifest.MaterializedObservationCount)
        {
            throw new InvalidDataException(
                $"Soma PeopleCount dos pacotes ({packagePeople}) diverge de " +
                $"materializedObservationCount ({manifest.MaterializedObservationCount}).");
        }
    }

    private static bool IsSha256(string? value)
    {
        if (value is null || value.Length != 64)
            return false;

        foreach (var character in value)
        {
            var hex = character is >= '0' and <= '9'
                or >= 'a' and <= 'f'
                or >= 'A' and <= 'F';
            if (!hex)
                return false;
        }

        return true;
    }

    private static async Task<IReadOnlyDictionary<string, string>> ReadDevelopmentCredentialsAsync(
        string path,
        IEnumerable<string> gestores,
        CancellationToken cancellationToken)
    {
        await using var stream = File.OpenRead(path);
        var file = await JsonSerializer.DeserializeAsync<DevelopmentKeyFile>(
                       stream,
                       JsonReadOptions,
                       cancellationToken)
                   ?? throw new InvalidDataException("Arquivo de chaves DEV inválido.");

        if (!string.Equals(file.Environment, RequiredEnvironment, StringComparison.Ordinal))
            throw new InvalidDataException(
                $"Arquivo de chaves deve declarar environment={RequiredEnvironment}.");

        var result = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (var gestor in gestores)
        {
            var matches = file.Credentials
                .Where(x => string.Equals(x.Type, "GESTOR", StringComparison.Ordinal)
                            && string.Equals(x.GestorCodigo, gestor, StringComparison.Ordinal))
                .ToArray();
            if (matches.Length != 1)
                throw new InvalidDataException($"Esperada exatamente uma credencial GESTOR DEV para {gestor}.");

            var credential = matches[0];
            var scopes = credential.Scopes.ToHashSet(StringComparer.Ordinal);
            if (!scopes.Contains("jornada.ingestao.write")
                || !scopes.Contains("jornada.ingestao.status"))
            {
                throw new InvalidDataException(
                    $"Credencial GESTOR DEV de {gestor} não possui scopes de ingestão/status.");
            }

            if (string.IsNullOrWhiteSpace(credential.AccessKey))
                throw new InvalidDataException($"Credencial GESTOR DEV de {gestor} não possui chave.");
            result[gestor] = credential.AccessKey;
        }

        return result;
    }

    private static async Task ValidatePackageHashesAsync(
        SyntheticCalibrationSettings settings,
        SyntheticBridgeManifest manifest,
        CancellationToken cancellationToken)
    {
        foreach (var package in manifest.Packages)
        {
            var path = PackagePath(settings, package.FileName);
            await using var stream = File.OpenRead(path);
            var actual = Convert.ToHexString(await SHA256.HashDataAsync(stream, cancellationToken))
                .ToLowerInvariant();
            if (!string.Equals(actual, package.Sha256, StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException($"SHA-256 do pacote diverge do manifesto: {package.FileName}.");
        }
    }

    private static string PackagePath(SyntheticCalibrationSettings settings, string fileName)
    {
        if (!string.Equals(fileName, Path.GetFileName(fileName), StringComparison.Ordinal))
            throw new InvalidDataException($"Nome de pacote inseguro no manifesto: {fileName}.");

        var path = Path.Combine(settings.GeneratedDirectory, "ingestion", fileName);
        if (!File.Exists(path))
            throw new FileNotFoundException($"Pacote declarado no manifesto não existe: {fileName}.", path);
        return path;
    }

    // Só o Processor iniciado pelo próprio Ensaio pode consumir os ZIPs gerados
    // em RuntimeBronzeDirectory. Processors de NODE1/NODE2 no mesmo SQL podem
    // reservar a entrega sem acesso a esses arquivos e produzir QUARENTENA.
    // Este preflight é proteção adicional; a execução robusta usa banco DEV isolado.
    private async Task AssertNoExternalProcessorAsync(CancellationToken cancellationToken)
    {
        await using var connection = openConnection();
        await connection.OpenAsync(cancellationToken);
        await using var command = connection.CreateCommand();
        command.CommandTimeout = 10;
        command.CommandText = """
            SELECT TOP(10) node_id,machine_name
            FROM controle.runtime_componente
            WHERE componente=N'Processor'
              AND status=N'RUNNING'
              AND heartbeat_em>=DATEADD(SECOND,-35,SYSUTCDATETIME())
            ORDER BY node_id;
            """;
        var external = new List<string>();
        await using var reader = await command.ExecuteReaderAsync(cancellationToken);
        while (await reader.ReadAsync(cancellationToken))
            external.Add($"{reader.GetString(0)} ({reader.GetString(1)})");

        if (external.Count > 0)
        {
            throw new InvalidOperationException(
                "Ensaio sintético DEV interrompido: Processors externos compartilham este banco: " +
                string.Join(", ", external) +
                ". Seus nós podem reservar ZIPs Bronze que só existem na pasta local do ensaio. " +
                "Use um banco DEV isolado ou pare os Processors externos antes de limpar o banco.");
        }
    }

    private static ChildProcess StartRuntimeProcess(
        SyntheticCalibrationSettings settings,
        string label,
        string project,
        bool isApi)
    {
        string[] arguments = isApi
            ?
            [
                "run",
                "--project", project,
                "--configuration", "Release",
                "--no-build",
                "--no-launch-profile"
            ]
            :
            [
                "run",
                "--project", project,
                "--configuration", "Release",
                "--no-build"
            ];
        var startInfo = NewProcessStartInfo(
            settings.SolutionRoot,
            "dotnet",
            arguments,
            RuntimeEnvironment(settings));

        if (isApi)
            startInfo.Environment["ASPNETCORE_URLS"] = settings.ApiAuthority;

        return ChildProcess.Start(label, startInfo);
    }

    private static Dictionary<string, string> RuntimeEnvironment(SyntheticCalibrationSettings settings)
        => new(StringComparer.Ordinal)
        {
            ["ConnectionStrings__Jornada"] = settings.ConnectionString,
            ["Database__Provider"] = "SqlServer",
            ["DOTNET_ENVIRONMENT"] = RequiredEnvironment,
            ["ASPNETCORE_ENVIRONMENT"] = RequiredEnvironment,
            ["BronzeStorage__Provider"] = "FileSystem",
            ["BronzeStorage__RootPath"] = settings.RuntimeBronzeDirectory,
            ["IngestionStaging__RootPath"] = settings.RuntimeStagingDirectory,
            ["Processor__PollingMilliseconds"] = "100",
            ["Processor__MaxPessoasPorEntrega"] =
                settings.ProcessorMaxPeoplePerDelivery.ToString(CultureInfo.InvariantCulture)
        };

    private static async Task WaitForApiReadyAsync(
        HttpClient http,
        SyntheticCalibrationSettings settings,
        ChildProcess api,
        ChildProcess processor,
        CancellationToken cancellationToken)
    {
        var ready = new Uri(new Uri(settings.ApiAuthority, UriKind.Absolute), "/health/ready");
        var deadline = DateTimeOffset.UtcNow + settings.ApiStartupTimeout;
        while (DateTimeOffset.UtcNow < deadline)
        {
            api.ThrowIfExited();
            processor.ThrowIfExited();
            try
            {
                using var response = await http.GetAsync(ready, cancellationToken);
                if (response.IsSuccessStatusCode)
                    return;
            }
            catch (HttpRequestException)
            {
                // Processo ainda subindo.
            }

            await Task.Delay(TimeSpan.FromSeconds(1), cancellationToken);
        }

        throw new TimeoutException($"API não ficou ready em {settings.ApiStartupTimeout}.");
    }

    private static async Task<Guid> PostPackageAsync(
        HttpClient http,
        SyntheticCalibrationSettings settings,
        SyntheticBridgePackage package,
        string path,
        string accessKey,
        CancellationToken cancellationToken)
    {
        var snapshot = await File.ReadAllBytesAsync(path, cancellationToken);
        HttpRequestMessage CreateRequest()
        {
            var content = new ByteArrayContent(snapshot);
            content.Headers.ContentType = new MediaTypeHeaderValue("application/zip");
            content.Headers.ContentDisposition = new ContentDispositionHeaderValue("attachment")
            {
                FileName = package.FileName
            };

            var request = new HttpRequestMessage(HttpMethod.Post, settings.IngestionEndpoint)
            {
                Content = content
            };
            request.Headers.Add("X-Jornada-Gestor", package.GestorCodigo);
            request.Headers.Add("X-Jornada-Access-Key", accessKey);
            request.Headers.Add(
                "Idempotency-Key",
                $"synthetic-{package.GestorCodigo.ToLowerInvariant()}-{package.Sha256[..16].ToLowerInvariant()}");
            return request;
        }
        using var response = await SendWithQuotaAsync(http, CreateRequest, cancellationToken);
        var body = await response.Content.ReadAsStringAsync(cancellationToken);
        if ((int)response.StatusCode != 202)
            throw new InvalidOperationException(
                $"Ingestão de {package.GestorCodigo}/{package.FileName} retornou HTTP {(int)response.StatusCode}: {body}");

        return ReadGuidProperty(body, "entregaId");
    }

    private static async Task<string> WaitForDeliveryAsync(
        HttpClient http,
        SyntheticCalibrationSettings settings,
        string gestor,
        string accessKey,
        Guid deliveryId,
        ChildProcess processor,
        CancellationToken cancellationToken)
    {
        var endpoint = new Uri(settings.IngestionEndpoint.ToString().TrimEnd('/') + "/" + deliveryId.ToString("D"));
        var deadline = DateTimeOffset.UtcNow + settings.DrainTimeout;
        var interval = settings.StatusPollInterval;
        HttpRequestMessage CreateRequest()
        {
            var request = new HttpRequestMessage(HttpMethod.Get, endpoint);
            request.Headers.Add("X-Jornada-Gestor", gestor);
            request.Headers.Add("X-Jornada-Access-Key", accessKey);
            return request;
        }

        while (DateTimeOffset.UtcNow < deadline)
        {
            processor.ThrowIfExited();
            using var response = await SendWithQuotaAsync(http, CreateRequest, cancellationToken, deadline);
            var body = await response.Content.ReadAsStringAsync(cancellationToken);
            if (!response.IsSuccessStatusCode)
                throw new InvalidOperationException(
                    $"Status da Entrega {deliveryId:D} retornou HTTP {(int)response.StatusCode}: {body}");

            var status = ReadStringProperty(body, "status");
            if (string.Equals(status, "PROCESSADA", StringComparison.Ordinal))
                return status;
            if (string.Equals(status, "REJEITADA", StringComparison.Ordinal)
                || string.Equals(status, "QUARENTENA", StringComparison.Ordinal))
            {
                // A API já devolve o erro_codigo do Lote. Preservá-lo na mensagem
                // evita repetir uma geração sintética cara só para descobrir o
                // motivo de uma entrega terminal (sem incluir credenciais ou payload).
                var errorCode = ReadOptionalStringProperty(body, "erro") ?? "NAO_INFORMADO";
                throw new InvalidOperationException(
                    $"Entrega {deliveryId:D} ({gestor}) terminou em {status}; erro_codigo={errorCode}.");
            }

            var remaining = deadline - DateTimeOffset.UtcNow;
            if (remaining <= TimeSpan.Zero) break;
            await Task.Delay(interval < remaining ? interval : remaining, cancellationToken);
            interval = TimeSpan.FromSeconds(Math.Min(30, interval.TotalSeconds * 2));
        }

        throw new TimeoutException($"Timeout aguardando Entrega {deliveryId:D}.");
    }

    private static async Task<HttpResponseMessage> SendWithQuotaAsync(
        HttpClient client, Func<HttpRequestMessage> createRequest, CancellationToken ct, DateTimeOffset? deadline = null)
    {
        var budget = TimeSpan.FromMinutes(3);
        for (var attempt = 1; ; attempt++)
        {
            using var request = createRequest();
            var response = await client.SendAsync(request, ct);
            if ((int)response.StatusCode != 429) return response;
            using (response)
            {
                var retry = response.Headers.RetryAfter;
                var delay = retry?.Delta ?? (retry?.Date - DateTimeOffset.UtcNow) ?? TimeSpan.FromMinutes(1);
                if (delay < TimeSpan.Zero) delay = TimeSpan.Zero;
                if (delay > budget || attempt >= 4)
                    throw new TimeoutException("Entrega ou consulta adiada por cota.");
                delay += TimeSpan.FromMilliseconds(Random.Shared.Next(1, 1000));
                if (delay > budget || (deadline.HasValue && delay >= deadline.Value - DateTimeOffset.UtcNow))
                    throw new TimeoutException("Entrega ou consulta adiada por cota.");
                budget -= delay;
                await Task.Delay(delay, ct);
            }
        }
    }

    private async Task EnsureNameFrequencySnapshotAsync(
        SyntheticCalibrationSettings settings,
        CancellationToken cancellationToken)
    {
        await using var connection = openConnection();
        await connection.OpenAsync(cancellationToken);
        var activeRows = await ScalarInt64Async(
            connection,
            """
            SELECT COUNT_BIG(*)
            FROM ref.frequencia_nome_versao v
            WHERE v.status=N'ATIVA'
              AND v.conteudo_sha256 IS NOT NULL
              AND EXISTS(
                  SELECT 1
                  FROM ref.frequencia_nome f
                  WHERE f.frequencia_nome_versao_id=v.frequencia_nome_versao_id);
            """,
            cancellationToken);

        if (activeRows > 0)
            Console.WriteLine("Referência nominal IBGE ATIVA preservada; recarga omitida.");
        else
            await RunNameFrequencySnapshotLoaderAsync(settings, cancellationToken);

        // O derivado de u nominal e materializado em ref e compartilhado entre
        // as ondas/modelos antes da primeira Entrega. Cache hit nao recalcula MC.
        await RunIbgeNominalUReferenceEnsureAsync(settings, cancellationToken);
    }

    private async Task RunIbgeNominalUReferenceEnsureAsync(
        SyntheticCalibrationSettings settings,
        CancellationToken cancellationToken)
    {
        var env = ParameterWorkerEnvironment(settings);
        env["LinkageParameters__Operation"] = "ENSURE_IBGE_NOMINAL_U_REFERENCE";
        env["LinkageParameters__RunOnce"] = "true";
        foreach (var key in new[] { "Seed", "PairCount" })
        {
            var value = configuration[$"LinkageParameters:IbgeNominalU:{key}"];
            if (!string.IsNullOrWhiteSpace(value))
                env[$"LinkageParameters__IbgeNominalU__{key}"] = value;
        }
        await RunParametersWorkerAsync(settings, env, cancellationToken);
    }

    private static async Task RunNameFrequencySnapshotLoaderAsync(
        SyntheticCalibrationSettings settings,
        CancellationToken cancellationToken)
    {
        var env = ParameterWorkerEnvironment(settings);
        env["LinkageParameters__Operation"] = "LOAD_NAME_FREQUENCY_SNAPSHOT";
        env["LinkageParameters__RunOnce"] = "true";
        env["NameFrequencySnapshot__ManifestPath"] = Path.Combine(
            settings.ReferenceRoot,
            "manifest.json");

        await RunParametersWorkerAsync(settings, env, cancellationToken);
    }

    private async Task RunGenerateDraftAsync(
        SyntheticCalibrationSettings settings,
        CancellationToken cancellationToken)
    {
        var env = ParameterWorkerEnvironment(settings);
        env["LinkageParameters__Operation"] = "GENERATE_DRAFT";
        env["LinkageParameters__RunOnce"] = "true";

        foreach (var key in ForwardedParameterSettings)
        {
            var value = configuration[$"LinkageParameters:{key}"];
            if (!string.IsNullOrWhiteSpace(value))
                env[$"LinkageParameters__{key}"] = value;
        }

        foreach (var key in new[] { "Seed", "ValidationBasisPoints", "TestBasisPoints" })
        {
            var value = configuration[$"LinkageParameters:DecisionCalibration:{key}"];
            if (!string.IsNullOrWhiteSpace(value))
                env[$"LinkageParameters__DecisionCalibration__{key}"] = value;
        }

        foreach (var key in new[] { "MinimumConditionedPairs", "MinimumConditionedPairsPerPass" })
        {
            var value = configuration[$"LinkageParameters:NominalUConvergence:{key}"];
            if (!string.IsNullOrWhiteSpace(value))
                env[$"LinkageParameters__NominalUConvergence__{key}"] = value;
        }

        await RunParametersWorkerAsync(settings, env, cancellationToken);
    }

    private async Task<SyntheticModelValidationEvidence> RunModelValidationAsync(
        SyntheticCalibrationSettings settings,
        SyntheticDraftModelEvidence model,
        int materializedObservationCount,
        CancellationToken cancellationToken)
    {
        var project = Path.Combine(
            settings.SolutionRoot,
            "src",
            "Jornada.Linkage.Runner",
            "Jornada.Linkage.Runner.csproj");
        var correlationId = Guid.NewGuid();
        var environment = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            ["ConnectionStrings__Jornada"] = settings.ConnectionString,
            ["Database__Provider"] = "SqlServer",
            ["DOTNET_ENVIRONMENT"] = RequiredEnvironment
        };

        await RunProcessAsync(
            settings.SolutionRoot,
            "dotnet",
            [
                "run",
                "--project", project,
                "--configuration", "Release",
                "--no-build",
                "--",
                "--mode", "MODEL_VALIDATION",
                "--model-version", model.Version.ToString(CultureInfo.InvariantCulture),
                "--max-records", Math.Max(1, materializedObservationCount).ToString(CultureInfo.InvariantCulture),
                "--batch-size", "10000",
                "--max-parallelism", "1",
                "--publish", "false",
                "--requested-by", "SYNTHETIC_CALIBRATION_DEV",
                "--reason", "issue-416-final-model-validation",
                "--correlation-id", correlationId.ToString("D")
            ],
            environment,
            cancellationToken);

        await using var connection = openConnection();
        await connection.OpenAsync(cancellationToken);
        await using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT linkage_run_id,modelo_id,modelo_versao,tipo_run,status,
                   registros_elegiveis,avaliados,resolvidos,nao_resolvidos,
                   conflitos,sem_candidato_no_bloco,publicado_em
            FROM identidade.linkage_run
            WHERE correlation_id=@correlation_id;
            """;
        AddParameter(command, "@correlation_id", correlationId);

        SyntheticModelValidationEvidence evidence;
        await using (var reader = await command.ExecuteReaderAsync(cancellationToken))
        {
            if (!await reader.ReadAsync(cancellationToken))
                throw new InvalidOperationException(
                    $"MODEL_VALIDATION não registrou linkage_run para correlationId={correlationId:D}.");

            evidence = new SyntheticModelValidationEvidence(
                reader.GetGuid(0),
                correlationId,
                reader.GetGuid(1),
                reader.GetInt32(2),
                reader.GetString(3),
                reader.GetString(4),
                reader.GetInt64(5),
                reader.GetInt64(6),
                reader.GetInt64(7),
                reader.GetInt64(8),
                reader.GetInt64(9),
                reader.GetInt64(10),
                !reader.IsDBNull(11));

            if (await reader.ReadAsync(cancellationToken))
                throw new InvalidOperationException(
                    $"MODEL_VALIDATION registrou mais de um linkage_run para correlationId={correlationId:D}.");
        }

        if (evidence.ModelId != model.ModelId || evidence.ModelVersion != model.Version)
            throw new InvalidOperationException("MODEL_VALIDATION não usou o RASCUNHO recém-calibrado.");
        if (!string.Equals(evidence.RunType, "MODEL_VALIDATION", StringComparison.Ordinal)
            || !string.Equals(evidence.Status, "CONCLUIDO_SEM_PUBLICACAO", StringComparison.Ordinal)
            || evidence.Published)
        {
            throw new InvalidOperationException(
                $"MODEL_VALIDATION deve concluir sem publicação; tipo={evidence.RunType}; " +
                $"status={evidence.Status}; published={evidence.Published}.");
        }

        await using var state = connection.CreateCommand();
        state.CommandText = "SELECT status FROM identidade.modelo_linkage WHERE modelo_id=@modelo_id;";
        AddParameter(state, "@modelo_id", model.ModelId);
        var modelStatus = Convert.ToString(
            await state.ExecuteScalarAsync(cancellationToken),
            CultureInfo.InvariantCulture);
        if (!string.Equals(modelStatus, "RASCUNHO", StringComparison.Ordinal))
            throw new InvalidOperationException(
                $"MODEL_VALIDATION alterou o estado do modelo; esperado=RASCUNHO atual={modelStatus ?? "(ausente)"}.");

        return evidence;
    }

    private static async Task<SyntheticEvaluationEvidence> RunSyntheticEvaluationAsync(
        SyntheticCalibrationSettings settings,
        Guid modelId,
        CancellationToken cancellationToken)
    {
        var project = Path.Combine(
            settings.SolutionRoot,
            "src",
            "Jornada.Linkage.Evaluation",
            "Jornada.Linkage.Evaluation.csproj");
        var output = Path.Combine(settings.RunDirectory, "synthetic-evaluation.json");
        var runGroupId = settings.RunGroupId ?? Guid.NewGuid();
        var environment = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            ["ConnectionStrings__Jornada"] = settings.ConnectionString,
            ["Database__Provider"] = "SqlServer",
            ["DOTNET_ENVIRONMENT"] = RequiredEnvironment
        };

        await RunProcessAsync(
            settings.SolutionRoot,
            "dotnet",
            [
                "run",
                "--project", project,
                "--configuration", "Release",
                "--no-build",
                "--",
                "--synthetic-evaluate-root", settings.GeneratedDirectory,
                "--model-id", modelId.ToString("D"),
                "--synthetic-run-group-id", runGroupId.ToString("D"),
                "--synthetic-expected-seeds", string.Join(
                    ",",
                    settings.ExpectedSeeds.Select(seed => seed.ToString(CultureInfo.InvariantCulture))),
                "--output", output,
                "--max-candidate-pairs", settings.MaxCandidatePairs.ToString(CultureInfo.InvariantCulture),
                "--command-timeout-seconds", settings.EvaluationCommandTimeoutSeconds.ToString(CultureInfo.InvariantCulture)
            ],
            environment,
            cancellationToken);

        var hashPath = output + ".sha256";
        if (!File.Exists(output) || !File.Exists(hashPath))
            throw new InvalidOperationException("SYNTHETIC_EVALUATE não materializou relatório + SHA-256.");

        var hashLine = (await File.ReadAllTextAsync(hashPath, cancellationToken)).Trim();
        var hash = hashLine.Split(' ', StringSplitOptions.RemoveEmptyEntries).FirstOrDefault();
        if (hash is null || !IsSha256(hash))
            throw new InvalidDataException("SHA-256 da avaliação sintética inválido.");

        return new SyntheticEvaluationEvidence(
            Path.GetFullPath(output),
            hash.ToLowerInvariant(),
            runGroupId,
            AppendOnlyPersisted: true,
            settings.MaxCandidatePairs,
            settings.EvaluationCommandTimeoutSeconds);
    }

    private static Dictionary<string, string> ParameterWorkerEnvironment(SyntheticCalibrationSettings settings)
        => new(StringComparer.Ordinal)
        {
            ["ConnectionStrings__Jornada"] = settings.ConnectionString,
            ["Database__Provider"] = "SqlServer",
            ["DOTNET_ENVIRONMENT"] = RequiredEnvironment
        };

    private static async Task RunParametersWorkerAsync(
        SyntheticCalibrationSettings settings,
        IReadOnlyDictionary<string, string> environment,
        CancellationToken cancellationToken)
    {
        var project = Path.Combine(
            settings.SolutionRoot,
            "src",
            "Jornada.Linkage.Parameters.Worker",
            "Jornada.Linkage.Parameters.Worker.csproj");
        await RunProcessAsync(
            settings.SolutionRoot,
            "dotnet",
            [
                "run",
                "--project", project,
                "--configuration", "Release",
                "--no-build"
            ],
            environment,
            cancellationToken);
    }

    private async Task<int> ReadMaxModelVersionAsync(CancellationToken cancellationToken)
    {
        await using var connection = openConnection();
        await connection.OpenAsync(cancellationToken);
        return checked((int)await ScalarInt64Async(
            connection,
            "SELECT ISNULL(MAX(CONVERT(bigint,versao)),0) FROM identidade.modelo_linkage;",
            cancellationToken));
    }

    private async Task<SyntheticDraftModelEvidence> ReadSingleNewDraftAsync(
        int versionBefore,
        CancellationToken cancellationToken)
    {
        await using var connection = openConnection();
        await connection.OpenAsync(cancellationToken);
        await using var command = connection.CreateCommand();
        command.CommandText = """
            SELECT modelo_id,versao,status,algoritmo_versao,normalizacao_versao,base_referencia,
                   amostra_metodo,ISNULL(amostra_pool_tamanho,0),ISNULL(amostra_m_tamanho,0),
                   ISNULL(amostra_u_tamanho,0),registros_lidos,pessoas_unicas
            FROM identidade.modelo_linkage
            WHERE versao>@before
            ORDER BY versao;
            """;
        AddParameter(command, "@before", versionBefore);

        var rows = new List<SyntheticDraftModelEvidence>();
        await using var reader = await command.ExecuteReaderAsync(cancellationToken);
        while (await reader.ReadAsync(cancellationToken))
        {
            rows.Add(new SyntheticDraftModelEvidence(
                reader.GetGuid(0),
                reader.GetInt32(1),
                reader.GetString(2),
                reader.GetString(3),
                reader.GetString(4),
                reader.GetString(5),
                reader.IsDBNull(6) ? null : reader.GetString(6),
                reader.GetInt32(7),
                reader.GetInt32(8),
                reader.GetInt32(9),
                reader.IsDBNull(10) ? null : reader.GetInt64(10),
                reader.IsDBNull(11) ? null : reader.GetInt64(11)));
        }

        if (rows.Count != 1)
            throw new InvalidOperationException(
                $"SYNTHETIC_CALIBRATION_DEV exige exatamente um modelo novo; encontrados={rows.Count}.");
        if (!string.Equals(rows[0].Status, "RASCUNHO", StringComparison.Ordinal))
            throw new InvalidOperationException(
                $"Modelo do ensaio deve permanecer RASCUNHO; atual={rows[0].Status}.");

        return rows[0];
    }

    private static async Task RunProcessAsync(
        string workingDirectory,
        string fileName,
        IReadOnlyList<string> arguments,
        IReadOnlyDictionary<string, string>? environment,
        CancellationToken cancellationToken)
    {
        var startInfo = NewProcessStartInfo(
            workingDirectory,
            fileName,
            arguments,
            environment);
        using var process = new Process { StartInfo = startInfo };
        if (!process.Start())
            throw new InvalidOperationException($"Não foi possível iniciar {fileName}.");

        try
        {
            await process.WaitForExitAsync(cancellationToken);
        }
        catch (OperationCanceledException)
        {
            if (!process.HasExited)
                process.Kill(entireProcessTree: true);
            throw;
        }

        if (process.ExitCode != 0)
            throw new InvalidOperationException(
                $"{fileName} terminou com exit code {process.ExitCode}: {string.Join(" ", arguments)}");
    }

    private static ProcessStartInfo NewProcessStartInfo(
        string workingDirectory,
        string fileName,
        IReadOnlyList<string> arguments,
        IReadOnlyDictionary<string, string>? environment)
    {
        var startInfo = new ProcessStartInfo
        {
            FileName = fileName,
            WorkingDirectory = workingDirectory,
            UseShellExecute = false
        };
        foreach (var argument in arguments)
            startInfo.ArgumentList.Add(argument);

        if (environment is not null)
        {
            foreach (var (key, value) in environment)
                startInfo.Environment[key] = value;
        }

        return startInfo;
    }

    private static Guid ReadGuidProperty(string json, string property)
    {
        var value = ReadStringProperty(json, property);
        return Guid.TryParse(value, out var parsed)
            ? parsed
            : throw new InvalidDataException($"Campo {property} não contém GUID válido.");
    }

    private static string ReadStringProperty(string json, string property)
    {
        using var document = JsonDocument.Parse(json);
        foreach (var item in document.RootElement.EnumerateObject())
        {
            if (string.Equals(item.Name, property, StringComparison.OrdinalIgnoreCase))
                return item.Value.GetString()
                       ?? throw new InvalidDataException($"Campo {property} nulo.");
        }

        throw new InvalidDataException($"Campo {property} ausente.");
    }

    private static string? ReadOptionalStringProperty(string json, string property)
    {
        using var document = JsonDocument.Parse(json);
        foreach (var item in document.RootElement.EnumerateObject())
        {
            if (!string.Equals(item.Name, property, StringComparison.OrdinalIgnoreCase))
                continue;
            return item.Value.ValueKind == JsonValueKind.String
                ? item.Value.GetString()
                : null;
        }

        return null;
    }

    private static async Task<string?> ScalarStringAsync(
        DbConnection connection,
        string sql,
        CancellationToken cancellationToken)
    {
        await using var command = connection.CreateCommand();
        command.CommandText = sql;
        var value = await command.ExecuteScalarAsync(cancellationToken);
        return value is null or DBNull
            ? null
            : Convert.ToString(value, CultureInfo.InvariantCulture);
    }

    private static async Task<long> ScalarInt64Async(
        DbConnection connection,
        string sql,
        CancellationToken cancellationToken)
    {
        await using var command = connection.CreateCommand();
        command.CommandText = sql;
        var value = await command.ExecuteScalarAsync(cancellationToken);
        return Convert.ToInt64(value, CultureInfo.InvariantCulture);
    }

    private static void AddParameter(DbCommand command, string name, object value)
    {
        var parameter = command.CreateParameter();
        parameter.ParameterName = name;
        parameter.Value = value;
        command.Parameters.Add(parameter);
    }

    private static string FindSolutionRoot()
    {
        foreach (var start in new[] { Environment.CurrentDirectory, AppContext.BaseDirectory })
        {
            var current = new DirectoryInfo(Path.GetFullPath(start));
            while (current is not null)
            {
                if (File.Exists(Path.Combine(current.FullName, "Jornada.sln")))
                    return current.FullName;
                current = current.Parent;
            }
        }

        throw new DirectoryNotFoundException(
            "SYNTHETIC_CALIBRATION_DEV exige execução a partir de uma árvore fonte contendo Jornada.sln.");
    }

    private sealed record SyntheticCalibrationSettings(
        string SolutionRoot,
        string ConnectionString,
        Uri IngestionEndpoint,
        string ApiAuthority,
        string RunDirectory,
        string GeneratedDirectory,
        string RuntimeBronzeDirectory,
        string RuntimeStagingDirectory,
        string ReferenceRoot,
        string DevelopmentKeysPath,
        string PseudonymizationKeyEnvironment,
        int People,
        int ProcessorMaxPeoplePerDelivery,
        int MaxCandidatePairs,
        int EvaluationCommandTimeoutSeconds,
        ulong Seed,
        IReadOnlyList<ulong> ExpectedSeeds,
        Guid? RunGroupId,
        string ErrorProfile,
        DateTimeOffset DataReferencia,
        TimeSpan ApiStartupTimeout,
        TimeSpan DrainTimeout,
        TimeSpan StatusPollInterval)
    {
        public static SyntheticCalibrationSettings FromConfiguration(
            IConfiguration configuration,
            EnsaioRuntimeOptions options,
            string solutionRoot)
        {
            var endpoint = new Uri(options.IngestionEndpoint, UriKind.Absolute);
            var runRoot = Path.GetFullPath(
                configuration["Ensaio:SyntheticCalibration:OutputRoot"]
                ?? Path.Combine(options.OutputDirectory, "synthetic-calibration"));
            var people = configuration.GetValue("Ensaio:SyntheticCalibration:People", 200_000);
            if (people < 100)
                throw new InvalidOperationException("Ensaio:SyntheticCalibration:People deve ser >= 100.");

            var processorMaxPeople = configuration.GetValue(
                "Ensaio:SyntheticCalibration:ProcessorMaxPeoplePerDelivery",
                100_000);
            if (processorMaxPeople < 10_000)
            {
                throw new InvalidOperationException(
                    "Ensaio:SyntheticCalibration:ProcessorMaxPeoplePerDelivery deve ser >= 10000.");
            }

            var maxCandidatePairs = configuration.GetValue(
                "Ensaio:SyntheticCalibration:MaxCandidatePairs",
                10_000_000);
            if (maxCandidatePairs < 1_000 || maxCandidatePairs > 50_000_000)
            {
                throw new InvalidOperationException(
                    "Ensaio:SyntheticCalibration:MaxCandidatePairs deve estar entre 1000 e 50000000.");
            }

            var evaluationCommandTimeoutSeconds = configuration.GetValue(
                "Ensaio:SyntheticCalibration:EvaluationCommandTimeoutSeconds",
                900);
            if (evaluationCommandTimeoutSeconds < 1 || evaluationCommandTimeoutSeconds > 3600)
            {
                throw new InvalidOperationException(
                    "Ensaio:SyntheticCalibration:EvaluationCommandTimeoutSeconds deve estar entre 1 e 3600.");
            }

            var seed = configuration.GetValue<ulong>("Ensaio:SyntheticCalibration:Seed", 42UL);
            var expectedSeedsRaw = configuration["Ensaio:SyntheticCalibration:ExpectedSeeds"]?.Trim();
            var expectedSeeds = string.IsNullOrWhiteSpace(expectedSeedsRaw)
                ? new[] { seed }
                : expectedSeedsRaw
                    .Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
                    .Select(token => ulong.TryParse(token, NumberStyles.Integer, CultureInfo.InvariantCulture, out var parsed)
                        ? parsed
                        : throw new InvalidOperationException(
                            $"Ensaio:SyntheticCalibration:ExpectedSeeds contém seed inválida: {token}."))
                    .Distinct()
                    .Order()
                    .ToArray();
            if (!expectedSeeds.Contains(seed))
                throw new InvalidOperationException(
                    $"A seed corrente {seed} deve pertencer a Ensaio:SyntheticCalibration:ExpectedSeeds.");

            Guid? runGroupId = null;
            var runGroupRaw = configuration["Ensaio:SyntheticCalibration:RunGroupId"]?.Trim();
            if (!string.IsNullOrWhiteSpace(runGroupRaw))
            {
                if (!Guid.TryParse(runGroupRaw, out var parsedGroup) || parsedGroup == Guid.Empty)
                    throw new InvalidOperationException(
                        "Ensaio:SyntheticCalibration:RunGroupId deve ser UUID não vazio.");
                runGroupId = parsedGroup;
            }
            if (expectedSeeds.Length > 1 && runGroupId is null)
                throw new InvalidOperationException(
                    "Execução multi-seed exige RunGroupId explícito e estável entre as avaliações independentes.");

            var errorProfile = configuration["Ensaio:SyntheticCalibration:ErrorProfile"]?.Trim()
                               ?? "clean";
            if (errorProfile is not ("clean" or "independent" or "correlated" or "field"))
            {
                throw new InvalidOperationException(
                    $"Ensaio:SyntheticCalibration:ErrorProfile inválido: {errorProfile}.");
            }

            var dataReferenciaRaw = configuration["Ensaio:SyntheticCalibration:DataReferencia"]?.Trim();
            if (!HasExplicitOffset(dataReferenciaRaw)
                || !DateTimeOffset.TryParse(
                    dataReferenciaRaw,
                    CultureInfo.InvariantCulture,
                    DateTimeStyles.None,
                    out var dataReferencia))
            {
                throw new InvalidOperationException(
                    "Ensaio:SyntheticCalibration:DataReferencia deve ser ISO-8601 explícita com offset.");
            }

            var stamp = DateTimeOffset.UtcNow.ToString("yyyyMMddTHHmmssfff'Z'", CultureInfo.InvariantCulture);
            var runDirectory = Path.Combine(runRoot, $"{stamp}-seed-{seed}");
            var generated = Path.Combine(runDirectory, "generated");
            var runtime = Path.Combine(runDirectory, "runtime");
            var authority = endpoint.GetLeftPart(UriPartial.Authority);

            return new SyntheticCalibrationSettings(
                solutionRoot,
                options.ConnectionString,
                endpoint,
                authority,
                runDirectory,
                generated,
                Path.Combine(runtime, "bronze"),
                Path.Combine(runtime, "staging"),
                Path.GetFullPath(
                    configuration["Ensaio:SyntheticCalibration:ReferenceRoot"]
                    ?? Path.Combine(solutionRoot, "data", "reference", "ibge-nomes-2022")),
                Path.GetFullPath(
                    configuration["Ensaio:SyntheticCalibration:DevelopmentKeysPath"]
                    ?? Path.Combine(solutionRoot, "config", "security", "test-access-keys.json")),
                configuration["Ensaio:SyntheticCalibration:PseudonymizationKeyEnvironment"]?.Trim()
                    ?? DefaultKeyEnvironment,
                people,
                processorMaxPeople,
                maxCandidatePairs,
                evaluationCommandTimeoutSeconds,
                seed,
                expectedSeeds,
                runGroupId,
                errorProfile,
                dataReferencia,
                TimeSpan.FromSeconds(Math.Max(
                    5,
                    configuration.GetValue("Ensaio:SyntheticCalibration:ApiStartupTimeoutSeconds", 120))),
                TimeSpan.FromMinutes(Math.Max(
                    1,
                    configuration.GetValue("Ensaio:SyntheticCalibration:DrainTimeoutMinutes", 60))),
                TimeSpan.FromSeconds(Math.Max(
                    4,
                    configuration.GetValue("Ensaio:SyntheticCalibration:StatusPollSeconds", 4))));
        }

        private static bool HasExplicitOffset(string? value)
        {
            if (string.IsNullOrWhiteSpace(value))
                return false;
            if (value.EndsWith("Z", StringComparison.OrdinalIgnoreCase))
                return true;

            var separator = value.LastIndexOf('T');
            if (separator < 0)
                return false;

            return value.LastIndexOf('+') > separator || value.LastIndexOf('-') > separator;
        }
    }

    private sealed record SyntheticBridgeManifest(
        string BridgeVersion,
        string GeneratorVersion,
        string RulesetVersion,
        string RngVersion,
        int SourceObservationCount,
        int MaterializedObservationCount,
        int ExcludedObservationCount,
        int PessoaSchemaVersao,
        DateTimeOffset DataReferencia,
        string CorpusInputFingerprintSha256,
        string PseudonymizationKeySha256,
        SyntheticBridgePackage[] Packages);

    private sealed record SyntheticBridgePackage(
        string GestorCodigo,
        string CodigoSistemaOrigem,
        string FileName,
        string Sha256,
        int PeopleCount);

    private sealed record DevelopmentKeyFile(
        string Environment,
        DevelopmentCredential[] Credentials);

    private sealed record DevelopmentCredential(
        string Type,
        string GestorCodigo,
        string AccessKey,
        string[] Scopes);

    private sealed record SyntheticDeliveryEvidence(
        string GestorCodigo,
        string CodigoSistemaOrigem,
        string FileName,
        string Sha256,
        int PeopleCount,
        Guid EntregaId,
        string Status);

    private sealed record SyntheticCalibrationBaseline(
        long TotalObservations,
        long SyntheticOrigins,
        long SyntheticObservations,
        long ScaleOrigins,
        long DraftModels);

    private sealed record SyntheticMaterializedCounts(
        long SyntheticOrigins,
        long SyntheticObservations);

    private sealed record SyntheticDraftModelEvidence(
        Guid ModelId,
        int Version,
        string Status,
        string AlgorithmVersion,
        string NormalizationVersion,
        string BaseReference,
        string? SampleMethod,
        int SamplePoolSize,
        int MatchedSampleSize,
        int USampleSize,
        long? RecordsRead,
        long? UniquePeople);

    private sealed record SyntheticModelValidationEvidence(
        Guid RunId,
        Guid CorrelationId,
        Guid ModelId,
        int ModelVersion,
        string RunType,
        string Status,
        long Eligible,
        long Evaluated,
        long Resolved,
        long Unresolved,
        long Conflicts,
        long NoCandidateInBlock,
        bool Published);

    private sealed record SyntheticEvaluationEvidence(
        string Path,
        string Sha256,
        Guid RunGroupId,
        bool AppendOnlyPersisted,
        int MaxCandidatePairs,
        int CommandTimeoutSeconds);

    private sealed record SyntheticCalibrationDevEvidence(
        string ReportVersion,
        string EnvironmentProfile,
        DateTimeOffset GeneratedAtUtc,
        ulong Seed,
        int People,
        int ProcessorMaxPeoplePerDelivery,
        string ErrorProfile,
        string BridgeVersion,
        string GeneratorVersion,
        string RulesetVersion,
        string RngVersion,
        string CorpusInputFingerprintSha256,
        string PseudonymizationKeySha256,
        int SourceObservationCount,
        int MaterializedObservationCount,
        int ExcludedObservationCount,
        SyntheticCalibrationBaseline Baseline,
        SyntheticMaterializedCounts Materialized,
        IReadOnlyList<SyntheticDeliveryEvidence> Deliveries,
        SyntheticDraftModelEvidence Model,
        SyntheticModelValidationEvidence ModelValidation,
        SyntheticEvaluationEvidence SyntheticEvaluation,
        bool SyntheticTruthConsumed,
        bool PostDraftEvaluationTruthConsumed,
        bool ModelPromotionAttempted);

    private sealed class ChildProcess : IAsyncDisposable
    {
        private readonly string label;
        private readonly Process process;

        private ChildProcess(string label, Process process)
        {
            this.label = label;
            this.process = process;
        }

        public static ChildProcess Start(string label, ProcessStartInfo startInfo)
        {
            var process = new Process { StartInfo = startInfo };
            try
            {
                if (!process.Start())
                    throw new InvalidOperationException($"Não foi possível iniciar {label}.");
                return new ChildProcess(label, process);
            }
            catch
            {
                process.Dispose();
                throw;
            }
        }

        public void ThrowIfExited()
        {
            if (process.HasExited)
                throw new InvalidOperationException($"{label} encerrou prematuramente com exit code {process.ExitCode}.");
        }

        public async ValueTask DisposeAsync()
        {
            try
            {
                if (!process.HasExited)
                {
                    process.Kill(entireProcessTree: true);
                    await process.WaitForExitAsync();
                }
            }
            finally
            {
                process.Dispose();
            }
        }
    }
}
