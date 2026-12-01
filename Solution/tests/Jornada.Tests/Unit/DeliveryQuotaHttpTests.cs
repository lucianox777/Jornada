using System.Net;
using Jornada.Api;
using Jornada.Contracts;
using Jornada.Resultado.Api;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace Jornada.Tests.Unit;

[TestFixture]
[Category("Unit")]
public sealed class DeliveryQuotaHttpTests
{
    private sealed class Resolver : IAccessContextResolver
    {
        private readonly Guid id = Guid.NewGuid();
        public Task<AccessContext?> ResolveAsync(PresentedAccessCredential credential, CancellationToken ct)
            => Task.FromResult<AccessContext?>(new AccessContext(id, AccessCredentialType.GESTOR, "TEST", "TEST", null, [], []));
    }

    [TestCase(1, 0), TestCase(1, 1), TestCase(1, 2)]
    [TestCase(10, 0), TestCase(10, 1), TestCase(10, 2)]
    public async Task Three_independent_quotas_and_result_header_over_loopback(int edgeMultiplier, int firstBucket)
    {
        var root = Directory.CreateTempSubdirectory("jornada-cotas-");
        try
        {
            using var authorityFactory = new WebApplicationFactory<ApiEntryPointMarker>();
            using var authority = authorityFactory.WithWebHostBuilder(builder =>
            {
                builder.UseEnvironment("Development");
                builder.UseSetting("ConnectionStrings:Jornada", $"Server=np:jacota_{Guid.NewGuid():N};Integrated Security=true;Connect Timeout=1");
                builder.UseSetting("Contracts:RepositoryRoot", TestContext.CurrentContext.TestDirectory);
                builder.UseSetting("BronzeStorage:RootPath", Path.Combine(root.FullName, "bronze"));
                builder.UseSetting("IngestionStaging:RootPath", Path.Combine(root.FullName, "stage"));
                builder.UseSetting("ApiRateLimiting:EdgeMultiplier", edgeMultiplier.ToString(System.Globalization.CultureInfo.InvariantCulture));
                foreach (var bucket in new[] { "Ingestion", "Status", "FileLookup" })
                    builder.UseSetting("ApiRateLimiting:" + bucket + "PermitLimit", "1");
                builder.ConfigureTestServices(services =>
                {
                    services.AddSingleton<IAccessContextResolver, Resolver>();
                    services.AddSingleton<IApiAuditSink, InMemoryApiAuditSink>();
                });
            });
            authority.UseKestrel(options => options.Listen(IPAddress.Loopback, 0));
            using var api = authority.CreateClient();
            using var resultFactory = new WebApplicationFactory<ResultadoApiEntryPointMarker>();
            using var result = resultFactory.WithWebHostBuilder(builder =>
            {
                builder.UseSetting("JornadaApiBaseUrl", api.BaseAddress!.AbsoluteUri);
                // Nenhum banco participa desta prova HTTP. O heartbeat só pode tentar um pipe privado inexistente.
                builder.UseSetting("ConnectionStrings:Jornada", $"Server=np:jacota_{Guid.NewGuid():N};Integrated Security=true;Connect Timeout=1");
            });
            result.UseKestrel(options => options.Listen(IPAddress.Loopback, 0));
            using var resultado = result.CreateClient();
            var key = Guid.NewGuid().ToString("N");
            foreach (var client in new[] { api, resultado })
            {
                client.DefaultRequestHeaders.Add("X-Jornada-Gestor", "TEST");
                client.DefaultRequestHeaders.Add("X-Jornada-Access-Key", key);
            }
            const string deliveries = "/api/v1/ingestao/entregas";
            async Task Check(HttpClient client, HttpMethod method, string path, HttpStatusCode expected)
            {
                using var request = new HttpRequestMessage(method, path);
                using var response = await client.SendAsync(request);
                Assert.That(response.StatusCode, Is.EqualTo(expected), path);
                if (expected == HttpStatusCode.TooManyRequests)
                    Assert.That(response.Headers.RetryAfter?.Delta?.TotalSeconds, Is.InRange(1d, 60d), path);
            }

            // Credencial sintética válida sem scopes: cada primeira operação chega à autorização (403).
            // Cada segunda operação é recusada pela cota independente (429).
            var routes = new[] {
                (HttpMethod.Post, deliveries), (HttpMethod.Get, deliveries + "/" + Guid.NewGuid()),
                (HttpMethod.Get, deliveries + "/por-arquivo/fixture.zip") };
            for (var i = 0; i < routes.Length; i++)
            {
                var (method, path) = routes[(firstBucket + i) % routes.Length];
                await Check(api, method, path, HttpStatusCode.Forbidden);
                await Check(api, method, path, HttpStatusCode.TooManyRequests);
            }
            await Check(resultado, HttpMethod.Get, "/api/v1/ingestao/resultados/fixture.zip", HttpStatusCode.TooManyRequests);
        }
        finally
        {
            root.Delete(true);
        }
    }
}
