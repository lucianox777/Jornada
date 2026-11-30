using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using Jornada.Api;
using Jornada.Contracts;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace Jornada.Tests.Unit;

[TestFixture]
[Category("Unit")]
public sealed class ServingReadPolicyTests
{
    [TestCase("")]
    [TestCase("consulta")]
    [TestCase("registros")]
    [TestCase("beneficios-concedidos")]
    [TestCase("servicos-prestados")]
    [TestCase("possibilidades")]
    public async Task Serving_reads_require_general_permission_before_resolution_and_specific_permission_before_projection(string operation)
    {
        var root = Directory.CreateTempSubdirectory("codex-serving-");
        var accessKey = Guid.NewGuid().ToString("N");
        var fixture = new ReadFixture();
        var audit = new InMemoryApiAuditSink();
        try
        {
            var keys = Path.Combine(root.FullName, "keys.json");
            await File.WriteAllTextAsync(keys, JsonSerializer.Serialize(new
            {
                environment = "Development", generatedAt = DateTimeOffset.UtcNow,
                credentials = new[] { new {
                    credentialId = Guid.NewGuid(), type = "GESTOR", publicCode = "TEST", gestorCodigo = "TEST",
                    accessKey, scopes = new[] { "jornada.pessoas.read", "jornada.registros.read", "jornada.possibilidades.read" },
                    authorizedResourceCodes = Array.Empty<string>()
                } }
            }));
            using var original = new WebApplicationFactory<ApiEntryPointMarker>();
            using var host = original.WithWebHostBuilder(builder =>
            {
                builder.UseEnvironment("Development");
                builder.UseSetting("Contracts:RepositoryRoot", root.FullName);
                builder.UseSetting("DevelopmentSecurity:KeysFile", keys);
                builder.UseSetting("BronzeStorage:RootPath", Path.Combine(root.FullName, "bronze"));
                builder.UseSetting("IngestionStaging:RootPath", Path.Combine(root.FullName, "staging"));
                builder.UseSetting("ConnectionStrings:Jornada",
                    "Server=127.0.0.1,1;Database=JornadaE2E;Integrated Security=true;Connect Timeout=1");
                builder.ConfigureTestServices(services =>
                {
                    services.AddSingleton<IApiAuditSink>(audit);
                    services.AddSingleton<IPolicyEngine>(fixture);
                    services.AddSingleton<IPersonCanonicalResolver>(fixture);
                    services.AddSingleton<IContractResolver>(fixture);
                    services.AddSingleton<IPersonProjectionService>(fixture);
                    services.AddSingleton<IRegistrosQueryService>(fixture);
                    services.AddSingleton<IPossibilidadesQueryService>(fixture);
                });
            });
            using var client = host.CreateClient();
            client.DefaultRequestHeaders.Add("X-Jornada-Gestor", "TEST");
            client.DefaultRequestHeaders.Add("X-Jornada-Access-Key", accessKey);
            var uuid = Guid.NewGuid();
            async Task<HttpStatusCode> Read()
            {
                using var response = operation == "consulta"
                    ? await client.PostAsJsonAsync("/api/v1/pessoas/consulta", new PersonBatchQueryRequest([uuid]))
                    : await client.GetAsync($"/api/v1/pessoas/{uuid}" + (operation.Length > 0 ? "/" + operation : ""));
                return response.StatusCode;
            }

            Assert.That(await Read(), Is.EqualTo(HttpStatusCode.Forbidden));
            Assert.That(fixture.Resolutions, Is.Zero);
            fixture.AllowGeneral = true;
            Assert.That(await Read(), Is.EqualTo(HttpStatusCode.NotFound));
            Assert.That(fixture.Projections, Is.Zero);
            fixture.AllowPerson = true;
            Assert.That(await Read(), Is.EqualTo(HttpStatusCode.OK));
            Assert.That(fixture.Resolutions, Is.EqualTo(2));
            Assert.That(fixture.Projections, Is.EqualTo(1));
            Assert.That(audit.Events.Select(e => e.StatusCode), Is.EqualTo(new[] { 403, 404, 200 }));
        }
        finally
        {
            root.Delete(recursive: true);
        }
    }

    private sealed class ReadFixture : IPolicyEngine, IPersonCanonicalResolver, IContractResolver, IPersonProjectionService,
        IRegistrosQueryService, IPossibilidadesQueryService
    {
        public bool AllowGeneral { get; set; }
        public bool AllowPerson { get; set; }
        public int Resolutions { get; private set; }
        public int Projections { get; private set; }

        public Task<bool> IsAllowedAsync(AccessContext context, string permission, string? code, Guid? id, CancellationToken ct)
            => Task.FromResult(id.HasValue ? AllowPerson : AllowGeneral);
        public Task<bool> ArePersonsAllowedAsync(AccessContext context, string permission, string? code,
            IReadOnlyCollection<Guid> ids, CancellationToken ct) => Task.FromResult(AllowPerson);

        public Task<Guid?> ResolveAsync(Guid id, CancellationToken ct)
        {
            Resolutions++;
            return Task.FromResult<Guid?>(id);
        }
        public Task<IReadOnlyDictionary<Guid, Guid>> ResolveManyAsync(IReadOnlyCollection<Guid> ids, CancellationToken ct)
        {
            Resolutions++;
            return Task.FromResult<IReadOnlyDictionary<Guid, Guid>>(ids.ToDictionary(id => id));
        }
        public Task<string> ResolvePersonSchemaAsync(AccessContext context, CancellationToken ct) => Task.FromResult("test");
        public Task<PersonProjectionResponse?> GetAsync(AccessContext context, Guid id, CancellationToken ct)
        {
            Projections++;
            return Task.FromResult<PersonProjectionResponse?>(new(id, JsonSerializer.SerializeToElement(new { }), "test",
                new PersonProjectionMetadata(1, "test", DateTimeOffset.UnixEpoch)));
        }
        private Task<IReadOnlyList<T>> ProjectEmpty<T>()
        {
            Projections++;
            return Task.FromResult<IReadOnlyList<T>>([]);
        }
        public Task<IReadOnlyList<PersonProjectionResponse>> GetManyAsync(AccessContext context, IReadOnlyList<Guid> ids, CancellationToken ct)
            => ProjectEmpty<PersonProjectionResponse>();
        public Task<IReadOnlyList<RegistroJornadaDto>> GetRegistrosAsync(AccessContext context, Guid id, string? natureza, string? codigo,
            DateOnly? desde, DateOnly? ate, CancellationToken ct) => ProjectEmpty<RegistroJornadaDto>();
        public Task<IReadOnlyList<BeneficioConcedidoPessoaDto>> GetBeneficiosConcedidosAsync(AccessContext context, Guid id, string? codigo,
            DateOnly? desde, DateOnly? ate, CancellationToken ct) => ProjectEmpty<BeneficioConcedidoPessoaDto>();
        public Task<IReadOnlyList<ServicoPrestadoPessoaDto>> GetServicosPrestadosAsync(AccessContext context, Guid id, string? codigo,
            DateOnly? desde, DateOnly? ate, CancellationToken ct) => ProjectEmpty<ServicoPrestadoPessoaDto>();
        public Task<IReadOnlyList<PossibilidadeCompativelDto>> GetCompativeisAsync(AccessContext context, Guid id, string? natureza,
            string? codigo, CancellationToken ct) => ProjectEmpty<PossibilidadeCompativelDto>();
    }
}
