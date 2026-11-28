using System.IO.Compression;
using System.Net;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using Jornada.Access.Security;
using Jornada.Api;
using Jornada.Bronze.Storage;
using Jornada.Contracts;
using Jornada.Ingestion;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;
using Microsoft.Extensions.Hosting;

namespace Jornada.Tests.Unit;

[TestFixture]
[Category("Unit")]
public sealed class IngestionDeliveryDisclosureHttpTests
{
    // Real HTTP pipeline and policies, synthetic verifier/business-service doubles. No SQL.
    [TestCase("Development", "AA01_v2", "SEHAB", "AA01", AccessCredentialType.GESTOR, false, 202, 1)]
    [TestCase("Development", "CRA1_v2", "SMADS", "CRA1", AccessCredentialType.GESTOR, false, 202, 1)]
    [TestCase("Development", "AA01_v2", "SEHAB", "AA01", AccessCredentialType.GESTOR, true, 403, 1)]
    [TestCase("Development", "CRA1_v2", "SMADS", "CRA1", AccessCredentialType.GESTOR, true, 403, 1)]
    [TestCase("Development", "AA01_v2", "SEHAB", "AA01", AccessCredentialType.BENEFICIO, false, 403, 0)]
    [TestCase("Development", "CRA1_v2", "SMADS", "CRA1", AccessCredentialType.SERVICO, false, 403, 0)]
    [TestCase("Production", "AA01_v2", "SEHAB", "AA01", AccessCredentialType.GESTOR, false, 403, 0)]
    [TestCase("Production", "CRA1_v2", "SMADS", "CRA1", AccessCredentialType.GESTOR, false, 403, 0)]
    public async Task Receipt_denial_is_sanitized_and_type_permissions_remain_closed(
        string environment, string fixture, string gestor, string code, AccessCredentialType type,
        bool serviceDenies, int expectedStatus, int expectedCalls)
    {
        var root = Path.Combine(Path.GetTempPath(), "jornada-m1-disclosure-" + Guid.NewGuid().ToString("N"));
        var staging = Path.Combine(root, "staging");
        var bronze = Path.Combine(root, "bronze");
        var context = new AccessContext(Guid.NewGuid(), type,
            type == AccessCredentialType.GESTOR ? gestor : code, gestor,
            type == AccessCredentialType.GESTOR ? null : code,
            ["jornada.ingestao.write", "jornada.ingestao.status"], [code]);
        var service = new ReceiptService(serviceDenies);
        var payload = FixtureZip(fixture);
        var hash = Convert.ToHexString(SHA256.HashData(payload)).ToLowerInvariant();
        var manifest = IngestionPackageInspector.ParseAndValidate(payload);
        var fileName = $"ENTREGA_{gestor}_{manifest.CodigoSistemaOrigem}_v{manifest.FormatoVersao}_{hash}.zip";
        IngestionPackageInspector.ValidateCanonicalFileName(fileName, manifest, context, hash);
        try
        {
            await using var factory = new WebApplicationFactory<ApiEntryPointMarker>().WithWebHostBuilder(builder =>
            {
                // Keep the real environment-specific policy registration.
                builder.UseEnvironment(environment);
                builder.ConfigureAppConfiguration((_, config) => config.AddInMemoryCollection(
                    new Dictionary<string, string?>
                    {
                        ["BronzeStorage:RootPath"] = bronze,
                        ["IngestionStaging:RootPath"] = staging
                    }));
                builder.ConfigureTestServices(services =>
                {
                    // This TestServer exercises request handling only. The real cleanup worker
                    // starts a SQL heartbeat; remove only that hosted worker in the test container.
                    var cleanup = services.Where(d => d.ServiceType == typeof(IHostedService)
                        && d.ImplementationType == typeof(IngestionStagingCleanupWorker)).ToArray();
                    Assert.That(cleanup, Has.Length.EqualTo(1), "Expected the real cleanup worker registration.");
                    foreach (var registration in cleanup) services.Remove(registration);
                    services.RemoveAll<IJornadaAccessVerifier>();
                    services.AddSingleton<IJornadaAccessVerifier>(new SyntheticVerifier(context));
                    services.RemoveAll<IIngestionService>();
                    services.AddSingleton<IIngestionService>(service);
                    services.RemoveAll<IngestionStagingStore>();
                    services.AddSingleton(new IngestionStagingStore(staging));
                    services.RemoveAll<IBronzeObjectStore>();
                    services.AddSingleton<IBronzeObjectStore>(new FileSystemBronzeObjectStore(bronze));
                    services.AddSingleton<IApiAuditSink, InMemoryApiAuditSink>();
                    services.AddSingleton<ISqlReadinessProbe>(new InMemorySqlReadinessProbe(ready: false));
                });
            });
            using var client = factory.CreateClient(new WebApplicationFactoryClientOptions { AllowAutoRedirect = false });
            var policy = factory.Services.GetRequiredService<IPolicyEngine>();
            Assert.That(await policy.IsAllowedAsync(context, "jornada.ingestao.write", code,
                null, CancellationToken.None), Is.EqualTo(environment == "Development"),
                "DEV uses the real municipal policy; Production must remain deny-by-default.");
            using var request = new HttpRequestMessage(HttpMethod.Post, "/api/v1/ingestao/entregas")
            { Content = new ByteArrayContent(payload) };
            request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/zip");
            // Content-Disposition is a content header; HttpRequestHeaders rejects it.
            request.Content.Headers.ContentDisposition = new ContentDispositionHeaderValue("attachment")
                { FileName = fileName };
            Assert.That(request.Content.Headers.ContentDisposition.FileName, Is.EqualTo(fileName));
            request.Headers.TryAddWithoutValidation("Idempotency-Key", "m1-http-" + Guid.NewGuid().ToString("N"));
            request.Headers.TryAddWithoutValidation("X-Jornada-Access-Key", "synthetic-in-memory-only");
            request.Headers.TryAddWithoutValidation(type switch
            {
                AccessCredentialType.BENEFICIO => "X-Jornada-Beneficio",
                AccessCredentialType.SERVICO => "X-Jornada-Servico",
                _ => "X-Jornada-Gestor"
            }, context.PublicCode);
            using var response = await client.SendAsync(request);
            var body = await response.Content.ReadAsStringAsync();
            Assert.Multiple((Action)(() =>
            {
                Assert.That((int)response.StatusCode, Is.EqualTo(expectedStatus));
                Assert.That(service.Calls, Is.EqualTo(expectedCalls),
                    "Distinguish a service-level denial from rejection at the policy boundary.");
                Assert.That(!Directory.Exists(staging) || !Directory.EnumerateFiles(staging, "*", SearchOption.AllDirectories).Any(), Is.True);
                if (response.StatusCode == HttpStatusCode.Forbidden)
                {
                    Assert.That(body, Does.Not.Contain(ReceiptService.ReceiptId.ToString()));
                    Assert.That(body, Does.Not.Contain("payloadSha256"));
                    Assert.That(response.Headers.Location, Is.Null);
                }
                else
                    Assert.That(body, Does.Contain(ReceiptService.ReceiptId.ToString()));
            }));
        }
        finally
        {
            if (Directory.Exists(root)) Directory.Delete(root, recursive: true);
        }
    }

    private static byte[] FixtureZip(string fixture)
    {
        using var output = new MemoryStream();
        using (var zip = new ZipArchive(output, ZipArchiveMode.Create, leaveOpen: true))
            foreach (var name in new[] { "manifest.json", "pessoas.jsonl", "registros.jsonl" })
            {
                var entry = zip.CreateEntry(name, CompressionLevel.NoCompression);
                using var target = entry.Open();
                using var source = File.OpenRead(Path.Combine(TestContext.CurrentContext.TestDirectory,
                    "fixtures", "ingestao", fixture, name));
                source.CopyTo(target);
            }
        return output.ToArray();
    }

    private sealed class SyntheticVerifier(AccessContext context) : IJornadaAccessVerifier
    {
        public Task<JornadaAccessVerification> VerifyAsync(HttpContext http,
            PresentedAccessCredential credential, CancellationToken ct) =>
            Task.FromResult(JornadaAccessVerification.Accepted(context));
    }

    private sealed class ReceiptService(bool denies) : IIngestionService
    {
        internal static readonly Guid ReceiptId = Guid.Parse("30000000-0000-4000-8000-000000000099");
        public int Calls { get; private set; }
        public Task<IngestionReceipt> ReceivePackageAsync(AccessContext context, string idempotencyKey,
            IngestionPackageManifest manifest, string packageFileName, Stream packageStream,
            long packageBytes, string payloadSha256, CancellationToken ct)
        {
            Calls++;
            if (denies) throw new IngestionAccessDeniedException();
            return Task.FromResult(new IngestionReceipt(ReceiptId, "RECEBIDA", payloadSha256,
                packageBytes, DateTimeOffset.UtcNow));
        }
        public Task<IngestionStatusResponse?> GetStatusAsync(AccessContext context, Guid entregaId,
            CancellationToken ct) => Task.FromResult<IngestionStatusResponse?>(null);
    }
}
