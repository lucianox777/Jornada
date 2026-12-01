using Jornada.Api;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using System.Text.Json;
using System.Data.Common;
using System.Net;
using System.Net.Http.Json;
using Jornada.Access.Security;
using Jornada.Contracts;
using Jornada.Operational.Sql;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.DependencyInjection;

namespace Jornada.Tests.Unit;

[TestFixture]
[Category("Unit")]
public sealed class ResultadoDelegationTests
{
    [TestCase(HttpStatusCode.Unauthorized)]
    [TestCase(HttpStatusCode.Forbidden)]
    [TestCase(HttpStatusCode.NotFound)]
    [TestCase(HttpStatusCode.OK)]
    [TestCase(HttpStatusCode.OK, AccessCredentialType.BENEFICIO, "X-Jornada-Beneficio")]
    [TestCase(HttpStatusCode.NotFound, AccessCredentialType.SERVICO, "X-Jornada-Servico")]
    public async Task Delegated_decision_controls_access(HttpStatusCode decision, AccessCredentialType type = AccessCredentialType.GESTOR, string header = "X-Jornada-Gestor")
    {
        var delivery = Guid.NewGuid();
        var correlation = Guid.NewGuid();
        var services = new ServiceCollection();
        services.AddSingleton(new ResultadoOptions("https://authority.invalid/"));
        services.AddSingleton<IOperationalDatabaseAdapter, NoDatabase>();
        services.AddSingleton(new ResultadoDatabaseDialect(OperationalDatabaseProviders.SqlServer));
        services.AddSingleton<ResultadoRepository>();
        services.AddSingleton<IJornadaAccessVerifier, ResultadoAccessVerifier>();
        services.AddHttpClient();
        services.ConfigureHttpClientDefaults(client =>
            client.ConfigurePrimaryHttpMessageHandler(() => new Authority(decision, delivery, correlation, header)));

        using var provider = services.BuildServiceProvider();
        var request = new DefaultHttpContext();
        request.Request.Headers["X-Correlation-Id"] = correlation.ToString();
        request.Request.RouteValues["nomeArquivo"] = "fixture.zip";
        var credential = new PresentedAccessCredential(type, "TEST", Guid.NewGuid().ToString());
        var result = await provider.GetRequiredService<IJornadaAccessVerifier>()
            .VerifyAsync(request, credential, CancellationToken.None);

        Assert.That(request.Response.Headers["X-Correlation-Id"].ToString(), Is.EqualTo(correlation.ToString()));

        if (decision == HttpStatusCode.OK)
        {
            Assert.That(result.Context?.PublicCode, Is.EqualTo(credential.PublicCode));
            var candidate = (ResultadoCandidate)request.Items[ResultadoAccessVerifier.CandidateItem]!;
            Assert.That(candidate.EntregaId, Is.EqualTo(delivery));
            Assert.That(candidate.EntregasEncontradas, Is.EqualTo(2));
        }
        else
        {
            Assert.That(result.Context, Is.Null);
            Assert.That(result.RejectionStatus, Is.EqualTo((int)decision));
            Assert.That(request.Items.ContainsKey(ResultadoAccessVerifier.CandidateItem), Is.False);
        }
    }

    [Test]
    public async Task Authenticated_lookup_preserves_read_scope_and_correlation()
    {
        var root = Directory.CreateTempSubdirectory("codex-resultado-");
        var key = Guid.NewGuid().ToString("N");
        var store = new DeliveryFixture();
        var audit = new InMemoryApiAuditSink();
        try
        {
            var keys = Path.Combine(root.FullName, "keys.json");
            await File.WriteAllTextAsync(keys, JsonSerializer.Serialize(new
            {
                environment = "Development", generatedAt = DateTimeOffset.UtcNow,
                credentials = new[] { "TEST", "LIMITED" }.Select(code => new
                {
                    credentialId = Guid.NewGuid(), type = "GESTOR", publicCode = code, gestorCodigo = code,
                    accessKey = key, scopes = code == "TEST" ? new[] { "jornada.ingestao.status" } : Array.Empty<string>(),
                    authorizedResourceCodes = Array.Empty<string>()
                })
            }));
            using var original = new WebApplicationFactory<ApiEntryPointMarker>();
            using var host = original.WithWebHostBuilder(builder =>
            {
                builder.UseEnvironment("Development");
                builder.UseSetting("Contracts:RepositoryRoot", TestContext.CurrentContext.TestDirectory);
                builder.UseSetting("DevelopmentSecurity:KeysFile", keys);
                builder.UseSetting("BronzeStorage:RootPath", Path.Combine(root.FullName, "bronze"));
                builder.UseSetting("IngestionStaging:RootPath", Path.Combine(root.FullName, "staging"));
                builder.UseSetting("ConnectionStrings:Jornada",
                    "Server=127.0.0.1,1;Database=JornadaE2E;Integrated Security=true;Connect Timeout=1");
                builder.ConfigureTestServices(services =>
                {
                    services.AddSingleton<IIngestionService>(store);
                    services.AddSingleton<IDeliveryFileLookup>(store);
                    services.AddSingleton<IApiAuditSink>(audit);
                    services.AddSingleton<ISqlReadinessProbe>(new InMemorySqlReadinessProbe(ready: false));
                });
            });
            using var client = host.CreateClient();
            using var request = new HttpRequestMessage(HttpMethod.Get,
                "/api/v1/ingestao/entregas/por-arquivo/fixture.zip");
            request.Headers.Add("X-Jornada-Gestor", "TEST");
            request.Headers.Add("X-Jornada-Access-Key", key);
            using var response = await client.SendAsync(request);
            Assert.That(response.StatusCode, Is.EqualTo(HttpStatusCode.OK));
            Assert.That(await response.Content.ReadFromJsonAsync<ResultadoCandidate>(), Is.EqualTo(store.Delivery));
            Assert.That(store.StatusChecked, Is.True);
            Assert.That(audit.Events.Single().StatusCode, Is.EqualTo(200));
            foreach (var name in new[] { "missing.zip", "other.zip" })
            {
                using var lookup = new HttpRequestMessage(HttpMethod.Get, "/api/v1/ingestao/entregas/por-arquivo/" + name);
                var correlation = Guid.NewGuid();
                lookup.Headers.Add("X-Correlation-Id", correlation.ToString());
                lookup.Headers.Add("X-Jornada-Gestor", "TEST");
                lookup.Headers.Add("X-Jornada-Access-Key", key);
                using var denied = await client.SendAsync(lookup);
                Assert.That(denied.StatusCode, Is.EqualTo(HttpStatusCode.NotFound));
                Assert.That(await denied.Content.ReadAsByteArrayAsync(), Is.Empty);
                Assert.That(denied.Headers.GetValues("X-Correlation-Id").Single(), Is.EqualTo(correlation.ToString()));
                Assert.That(audit.Events.Any(e => e.CorrelationId == correlation && e.StatusCode == 404), Is.True);
            }
            using var limited = new HttpRequestMessage(HttpMethod.Get, request.RequestUri);
            limited.Headers.Add("X-Jornada-Gestor", "LIMITED");
            limited.Headers.Add("X-Jornada-Access-Key", key);
            using var forbidden = await client.SendAsync(limited);
            Assert.That(forbidden.StatusCode, Is.EqualTo(HttpStatusCode.Forbidden));
            Assert.That(audit.Events.Last().StatusCode, Is.EqualTo(403));
        }
        finally
        {
            root.Delete(recursive: true);
        }
    }

    private sealed class DeliveryFixture : IIngestionService, IDeliveryFileLookup
    {
        internal ResultadoCandidate Delivery { get; } = new(Guid.NewGuid(), 2L);
        internal bool StatusChecked { get; private set; }

        public Task<ResultadoCandidate?> FindDeliveryByFileAsync(AccessContext context, string name, CancellationToken ct)
        {
            Assert.That(context.GestorCodigo, Is.EqualTo("TEST"));
            var owner = name switch { "fixture.zip" => "TEST", "other.zip" => "OTHER", _ => null };
            return Task.FromResult(context.GestorCodigo == owner ? Delivery : null);
        }

        public Task<IngestionStatusResponse?> GetStatusAsync(AccessContext context, Guid id, CancellationToken ct)
        {
            Assert.That(context.GestorCodigo, Is.EqualTo("TEST"));
            Assert.That(id, Is.EqualTo(Delivery.EntregaId));
            StatusChecked = true;
            return Task.FromResult<IngestionStatusResponse?>(
                new(id, "PROCESSADA", DateTimeOffset.UnixEpoch, DateTimeOffset.UnixEpoch));
        }

        public Task<IngestionReceipt> ReceivePackageAsync(AccessContext context, string idempotencyKey,
            IngestionPackageManifest manifest, string packageFileName, Stream packageStream, long packageBytes,
            string payloadSha256, CancellationToken ct) => throw new NotSupportedException();
    }

    private sealed class Authority(HttpStatusCode decision, Guid delivery, Guid correlation, string header) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
        {
            Assert.That(request.Headers.GetValues(header).Single(), Is.EqualTo("TEST"));
            Assert.That(request.Headers.GetValues("X-Correlation-Id").Single(), Is.EqualTo(correlation.ToString()));
            var response = new HttpResponseMessage(decision);
            if (decision == HttpStatusCode.OK)
                response.Content = JsonContent.Create(new { entregaId = delivery, entregasEncontradas = 2L });
            return Task.FromResult(response);
        }
    }

    private sealed class NoDatabase : IOperationalDatabaseAdapter
    {
        public string Provider => OperationalDatabaseProviders.SqlServer;
        public DbConnection CreateConnection() => throw Unexpected();
        public DbConnection CreateDedicatedSessionConnection() => throw Unexpected();
        public Task<DbConnection> OpenAsync(CancellationToken cancellationToken) => throw Unexpected();
        public Task<DbConnection> OpenDedicatedSessionAsync(CancellationToken cancellationToken) => throw Unexpected();
        private static InvalidOperationException Unexpected() => new("Unexpected storage access during verification.");
    }
}
