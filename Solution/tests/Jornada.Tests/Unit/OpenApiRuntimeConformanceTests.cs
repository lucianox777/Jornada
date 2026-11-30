using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;
using Jornada.Api;

namespace Jornada.Tests.Unit;

[TestFixture]
[Category("Unit")]
[Category("OpenApiRuntime")]
public sealed class OpenApiRuntimeConformanceTests : IDisposable
{
    private WebApplicationFactory<ApiEntryPointMarker>? factory;
    private HttpClient? client;
    private string? tempRoot;
    private JsonDocument? contract;
    private bool externalBlackBox;

    [OneTimeSetUp]
    public void SetUp()
    {
        var externalBaseUrl = Environment.GetEnvironmentVariable("JORNADA_ACCEPTANCE_BASE_URL");
        externalBlackBox = !string.IsNullOrWhiteSpace(externalBaseUrl);

        if (externalBlackBox)
        {
            client = new HttpClient
            {
                BaseAddress = new Uri(externalBaseUrl!, UriKind.Absolute),
                Timeout = TimeSpan.FromSeconds(30)
            };
            TestContext.Progress.WriteLine($"OpenAPI black-box acceptance target: {client.BaseAddress}");
        }
        else
        {
            tempRoot = Path.Combine(Path.GetTempPath(), "jornada-openapi-runtime-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(tempRoot);
            var bronze = Path.Combine(tempRoot, "bronze");
            var staging = Path.Combine(tempRoot, "staging");
            var contractRoot = TestContext.CurrentContext.TestDirectory;

            factory = new WebApplicationFactory<ApiEntryPointMarker>().WithWebHostBuilder(builder =>
            {
                builder.UseEnvironment("Production");
                builder.UseSetting("Contracts:RepositoryRoot", contractRoot);
                builder.UseSetting("BronzeStorage:RootPath", bronze);
                builder.UseSetting("IngestionStaging:RootPath", staging);
                // Contrato runtime interno é teste de superfície: auditoria e readiness SQL usam doubles em memória.
                builder.ConfigureTestServices(services =>
                {
                    services.AddSingleton<IApiAuditSink, InMemoryApiAuditSink>();
                    services.AddSingleton<ISqlReadinessProbe>(new InMemorySqlReadinessProbe(ready: false));
                });
            });
            client = factory.CreateClient(new WebApplicationFactoryClientOptions { AllowAutoRedirect = false });
        }

        var openApiPath = Path.Combine(TestContext.CurrentContext.TestDirectory, "openapi", "jornada-v1.openapi.json");
        Assert.That(File.Exists(openApiPath), Is.True, $"Contrato OpenAPI não copiado para o output de testes: {openApiPath}");
        contract = JsonDocument.Parse(File.ReadAllText(openApiPath));
    }

    [OneTimeTearDown]
    public void TearDown()
    {
        Dispose();
        if (tempRoot is not null)
        {
            try { if (Directory.Exists(tempRoot)) Directory.Delete(tempRoot, recursive: true); }
            catch (Exception ex) { TestContext.Progress.WriteLine($"Cleanup OpenAPI runtime best-effort: {ex.GetType().Name}"); }
        }
    }

    public void Dispose()
    {
        client?.Dispose();
        client = null;
        factory?.Dispose();
        factory = null;
        contract?.Dispose();
        contract = null;
    }

    private static readonly RuntimeProbe[] ProbeCatalog =
    [
        new(HttpMethod.Get, "/health", "/health", "get", null),
        new(HttpMethod.Get, "/health/live", "/health/live", "get", null),
        new(HttpMethod.Get, "/health/ready", "/health/ready", "get", null),
        new(HttpMethod.Get, "/monitor", "/monitor", "get", null),
        new(HttpMethod.Get, "/api/v1/monitor/status", "/api/v1/monitor/status", "get", null),
        new(HttpMethod.Post, "/api/v1/identidade/resolver", "/api/v1/identidade/resolver", "post", Json("{\"cpf\":\"52998224725\"}")),
        new(HttpMethod.Post, "/api/v1/identidade/candidatos", "/api/v1/identidade/candidatos", "post", Json("{\"nome_completo\":\"Pessoa Teste\"}")),
        new(HttpMethod.Post, "/api/v1/ingestao/entregas", "/api/v1/ingestao/entregas", "post", ZipProbe()),
        new(HttpMethod.Get, "/api/v1/ingestao/entregas/por-arquivo/fixture.zip", "/api/v1/ingestao/entregas/por-arquivo/{nomeArquivo}", "get", null),
        new(HttpMethod.Get, "/api/v1/ingestao/entregas/11111111-1111-1111-1111-111111111111", "/api/v1/ingestao/entregas/{entregaId}", "get", null),
        new(HttpMethod.Post, "/api/v1/identidade/conflitos/detalhe", "/api/v1/identidade/conflitos/detalhe", "post", Json("{\"cpf\":\"52998224725\"}")),
        new(HttpMethod.Post, "/api/v1/identidade/correcoes", "/api/v1/identidade/correcoes", "post", Json("{\"cpf\":\"52998224725\",\"grupoTitularCpf\":\"A\",\"grupos\":[],\"atoReferencia\":\"TESTE\",\"justificativa\":\"TESTE\",\"evidencia\":{\"tipo\":\"DOCUMENTO_VERIFICADO\",\"documentoTipoCodigo\":\"RG\"}}")),
        new(HttpMethod.Post, "/api/v1/identidade/casos", "/api/v1/identidade/casos", "post", Json("{\"motivo\":\"TESTE\",\"pessoaObservacaoIds\":[1],\"atoReferencia\":\"TESTE\",\"justificativa\":\"TESTE\"}")),
        new(HttpMethod.Post, "/api/v1/identidade/casos/11111111-1111-1111-1111-111111111111/aplicar", "/api/v1/identidade/casos/{casoId}/aplicar", "post", Json("{\"grupos\":[],\"evidencia\":{\"tipo\":\"CONFIRMACAO_INSTITUCIONAL_SEM_DOCUMENTO\"}}")),
        new(HttpMethod.Get, "/api/v1/divergencias", "/api/v1/divergencias", "get", null),
        new(HttpMethod.Post, "/api/v1/divergencias/1/desfecho", "/api/v1/divergencias/{divergenciaId}/desfecho", "post", Json("{\"status\":\"RESOLVIDA\",\"desfecho\":\"TESTE\",\"evidencia\":{\"tipo\":\"CONFIRMACAO_INSTITUCIONAL_SEM_DOCUMENTO\"}}")),
        new(HttpMethod.Get, "/api/v1/pessoas/11111111-1111-1111-1111-111111111111", "/api/v1/pessoas/{pessoaUuid}", "get", null),
        new(HttpMethod.Post, "/api/v1/pessoas/consulta", "/api/v1/pessoas/consulta", "post", Json("{\"pessoaUuids\":[\"11111111-1111-1111-1111-111111111111\"]}")),
        new(HttpMethod.Get, "/api/v1/pessoas/11111111-1111-1111-1111-111111111111/registros", "/api/v1/pessoas/{pessoaUuid}/registros", "get", null),
        new(HttpMethod.Get, "/api/v1/pessoas/11111111-1111-1111-1111-111111111111/beneficios-concedidos", "/api/v1/pessoas/{pessoaUuid}/beneficios-concedidos", "get", null),
        new(HttpMethod.Get, "/api/v1/pessoas/11111111-1111-1111-1111-111111111111/servicos-prestados", "/api/v1/pessoas/{pessoaUuid}/servicos-prestados", "get", null),
        new(HttpMethod.Get, "/api/v1/pessoas/11111111-1111-1111-1111-111111111111/possibilidades", "/api/v1/pessoas/{pessoaUuid}/possibilidades", "get", null),
        new(HttpMethod.Post, "/api/v1/identidade/origens/consulta", "/api/v1/identidade/origens/consulta", "post", Json("{\"codigoSistemaOrigem\":\"ASSISTENCIA\",\"codigoPessoaOrigem\":\"origem-1\"}"))
    ];

    public static IEnumerable<TestCaseData> Operations() =>
        ProbeCatalog.Select(probe => new TestCaseData(probe)
            .SetName($"OpenAPI_runtime_{probe.ContractMethod}_{probe.ContractPath.Replace('/', '_').Replace('{', '_').Replace('}', '_')}"));

    [TestCaseSource(nameof(Operations))]
    public async Task Runtime_response_matches_declared_status_media_and_json_shape(RuntimeProbe probe)
    {
        Assert.That(client, Is.Not.Null);
        Assert.That(contract, Is.Not.Null);
        using var request = new HttpRequestMessage(probe.Method, probe.RuntimePath);
        if (probe.ContentFactory is not null) request.Content = probe.ContentFactory();

        using var response = await client!.SendAsync(request);
        var operation = contract!.RootElement.GetProperty("paths").GetProperty(probe.ContractPath).GetProperty(probe.ContractMethod);
        var status = ((int)response.StatusCode).ToString(System.Globalization.CultureInfo.InvariantCulture);
        var responses = operation.GetProperty("responses");
        Assert.That(responses.TryGetProperty(status, out var responseContract), Is.True,
            $"Runtime retornou {status} não declarado em {probe.ContractMethod.ToUpperInvariant()} {probe.ContractPath}");

        var bytes = await response.Content.ReadAsByteArrayAsync();
        if (bytes.Length == 0) return;

        var mediaType = response.Content.Headers.ContentType?.MediaType;
        Assert.That(mediaType, Is.Not.Null.And.Not.Empty, "Resposta com corpo deve declarar Content-Type em runtime.");

        if (responseContract.TryGetProperty("content", out var content) && content.ValueKind == JsonValueKind.Object)
        {
            Assert.That(content.EnumerateObject().Any(p => MediaTypeMatches(p.Name, mediaType!)), Is.True,
                $"Content-Type runtime {mediaType} não está declarado para response {status}.");
        }
        else
        {
            Assert.That(IsJsonMediaType(mediaType!), Is.True,
                $"Corpo não-JSON precisa ser declarado explicitamente no contrato; recebido {mediaType}.");
        }

        if (IsJsonMediaType(mediaType!))
            Assert.DoesNotThrow((Action)(() => JsonDocument.Parse(bytes).Dispose()), "Corpo application/json deve ser JSON bem-formado.");
    }

    [Test]
    public void Runtime_probe_catalog_covers_every_openapi_operation_once()
    {
        Assert.That(contract, Is.Not.Null);
        var expected = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var path in contract!.RootElement.GetProperty("paths").EnumerateObject())
        {
            foreach (var method in path.Value.EnumerateObject())
            {
                if (method.Name is "get" or "post" or "put" or "patch" or "delete")
                    expected.Add(method.Name.ToUpperInvariant() + " " + path.Name);
            }
        }
        var actual = ProbeCatalog.Select(x => x.ContractMethod.ToUpperInvariant() + " " + x.ContractPath).ToHashSet(StringComparer.OrdinalIgnoreCase);
        Assert.That(actual, Is.EquivalentTo(expected));
    }

    [Test]
    public async Task Synthetic_monitor_is_absent_without_resident_development_marker()
    {
        if (externalBlackBox)
            Assert.Ignore("A prova de ausência server-gated pertence ao host interno de antirregressão.");

        Assert.That(client, Is.Not.Null);
        using var page = await client!.GetAsync("/monitor/synthetic");
        using var api = await client.GetAsync("/api/v1/monitor/synthetic");
        using var normal = await client.GetAsync("/monitor");
        var normalHtml = await normal.Content.ReadAsStringAsync();

        Assert.Multiple((Action)(() =>
        {
            Assert.That(page.StatusCode, Is.EqualTo(System.Net.HttpStatusCode.NotFound));
            Assert.That(api.StatusCode, Is.EqualTo(System.Net.HttpStatusCode.NotFound));
            Assert.That(normalHtml, Does.Not.Contain("synthetic-monitor-dev"));
            Assert.That(normalHtml, Does.Not.Contain("SINTÉTICO — NÃO PROMOVÍVEL"));
        }));
    }

    [Test]
    public void Acceptance_mode_is_explicitly_black_box_when_external_base_url_is_set()
    {
        var configured = !string.IsNullOrWhiteSpace(Environment.GetEnvironmentVariable("JORNADA_ACCEPTANCE_BASE_URL"));
        Assert.That(externalBlackBox, Is.EqualTo(configured));
        if (externalBlackBox)
        {
            Assert.That(factory, Is.Null, "Aceite externo não pode subir Jornada.Api via WebApplicationFactory.");
            Assert.That(client?.BaseAddress, Is.Not.Null);
        }
    }

    private static Func<HttpContent> Json(string value) => () => new StringContent(value, Encoding.UTF8, "application/json");
    private static Func<HttpContent> ZipProbe() => () =>
    {
        var content = new ByteArrayContent([0x50, 0x4b, 0x05, 0x06, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
        content.Headers.ContentType = new MediaTypeHeaderValue("application/zip");
        return content;
    };
    private static bool IsJsonMediaType(string mediaType) =>
        mediaType.Equals("application/json", StringComparison.OrdinalIgnoreCase) || mediaType.EndsWith("+json", StringComparison.OrdinalIgnoreCase);
    private static bool MediaTypeMatches(string declared, string actual) =>
        declared.Equals(actual, StringComparison.OrdinalIgnoreCase) || (declared.Equals("application/json", StringComparison.OrdinalIgnoreCase) && actual.EndsWith("+json", StringComparison.OrdinalIgnoreCase));

    public sealed record RuntimeProbe(HttpMethod Method, string RuntimePath, string ContractPath, string ContractMethod, Func<HttpContent>? ContentFactory);
}
