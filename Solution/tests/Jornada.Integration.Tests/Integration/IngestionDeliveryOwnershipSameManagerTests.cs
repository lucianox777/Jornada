using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Text.Json;
using Jornada.Api;
using Jornada.Bronze.Storage;
using Jornada.Contracts;
using Jornada.Ingestion;
using Jornada.Resultado.Api;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.DependencyInjection;

namespace Jornada.Tests.Integration;

public sealed partial class IngestionDeliveryOwnershipSqlTests
{
    private sealed record Resource(string Code, string Nature, Guid CredentialId, string Key)
    {
        public string Header => Nature == "BENEFICIO" ? "X-Jornada-Beneficio" : "X-Jornada-Servico";
    }

    private sealed record Delivery(Resource Owner, byte[] Zip, string Name, string Key, Guid Id);

    [Test]
    public async Task Distinct_active_credentials_of_smads_can_only_submit_replay_and_read_their_own_deliveries()
    {
        // The seed grants and audit events belong exclusively to this database.
        var server = new SqlConnectionStringBuilder(RequireDisposableConnection()) { InitialCatalog = "master", Pooling = false };
        var name = $"JornadaOwnership_Test_{Guid.NewGuid():N}";
        await using var admin = new SqlConnection(server.ConnectionString);
        await admin.OpenAsync();
        await using var ddl = admin.CreateCommand();
        ddl.CommandText = $"CREATE DATABASE [{name}]";
        await ddl.ExecuteNonQueryAsync();
        try
        {
            server.InitialCatalog = name;
            await VerifySameManagerAsync(server.ConnectionString);
        }
        finally
        {
            ddl.CommandText = $"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [{name}];";
            await ddl.ExecuteNonQueryAsync();
        }
    }

    private static async Task VerifySameManagerAsync(string connectionString)
    {
        var root = Directory.CreateTempSubdirectory("jornada-smads-");
        try
        {
            await using var sql = new SqlConnection(connectionString);
            await sql.OpenAsync();
            var database = Path.Combine(AppContext.BaseDirectory, "database");
            await SqlBatchRunner.ExecuteCanonicalSchemaAsync(sql, database);
            await SqlBatchRunner.ExecuteFileAsync(sql, Path.Combine(database, "Jornada_Seed_Dev.sql"));
            var resources = await GrantSmadsResourcesAsync(sql);
            var keysFile = Path.Combine(root.FullName, "keys.json");
            await File.WriteAllTextAsync(keysFile, JsonSerializer.Serialize(new
            {
                environment = "Development", generatedAt = DateTimeOffset.UtcNow,
                credentials = resources.Values.Select(r => new
                {
                    credentialId = r.CredentialId, type = r.Nature, publicCode = r.Code, gestorCodigo = "SMADS",
                    tipoCodigo = r.Code, accessKey = r.Key, scopes = new[] { "jornada.ingestao.write", "jornada.ingestao.status" },
                    authorizedResourceCodes = new[] { r.Code }
                })
            }));
            using var apiFactory = new WebApplicationFactory<ApiEntryPointMarker>();
            using var api = apiFactory.WithWebHostBuilder(b =>
            {
                b.UseEnvironment("Development");
                b.UseSetting(WebHostDefaults.StaticWebAssetsKey, Path.Combine(root.FullName, "absent.staticwebassets.json"));
                b.UseSetting("ConnectionStrings:Jornada", connectionString);
                b.UseSetting("Contracts:RepositoryRoot", Path.TrimEndingDirectorySeparator(AppContext.BaseDirectory));
                b.UseSetting("DevelopmentSecurity:KeysFile", keysFile);
                b.UseSetting("BronzeStorage:RootPath", Path.Combine(root.FullName, "bronze"));
                b.UseSetting("IngestionStaging:RootPath", Path.Combine(root.FullName, "staging"));
            });
            using var client = api.CreateClient();
            using var resultFactory = new WebApplicationFactory<ResultadoApiEntryPointMarker>();
            using var result = resultFactory.WithWebHostBuilder(b =>
            {
                b.UseEnvironment("Development");
                b.UseSetting(WebHostDefaults.StaticWebAssetsKey, Path.Combine(root.FullName, "absent.staticwebassets.json"));
                b.UseSetting("ConnectionStrings:Jornada", connectionString);
                b.UseSetting("JornadaApiBaseUrl", "http://localhost/");
                b.ConfigureTestServices(services => services.AddHttpClient("JornadaAuthority")
                    .ConfigurePrimaryHttpMessageHandler(() => api.Server.CreateHandler()));
            });
            using var results = result.CreateClient();

            var deliveries = new Dictionary<string, Delivery>();
            foreach (var resource in resources.Values)
            {
                var delivery = NewDelivery(resource);
                var digest = IngestionPackageInspector.ComputeSha256(delivery.Zip);
                var file = delivery.Name;
                using var accepted = await Submit(client, resource, delivery, delivery.Key);
                Assert.That(accepted.StatusCode, Is.EqualTo(HttpStatusCode.Accepted), resource.Code);
                var receipt = (await accepted.Content.ReadFromJsonAsync<IngestionReceipt>())!;
                Assert.That(receipt.PayloadSha256, Is.EqualTo(digest).IgnoreCase);
                deliveries.Add(resource.Code, delivery with { Id = receipt.EntregaId });
                using var replay = await Submit(client, resource, delivery, delivery.Key);
                Assert.That(replay.StatusCode, Is.EqualTo(HttpStatusCode.Accepted));
                Assert.That(await replay.Content.ReadFromJsonAsync<IngestionReceipt>(), Is.EqualTo(receipt));
                using var ownStatus = await Read(client, resource, "/api/v1/ingestao/entregas/" + receipt.EntregaId);
                Assert.That(ownStatus.StatusCode, Is.EqualTo(HttpStatusCode.OK));
                using var ownResult = await Read(results, resource, "/api/v1/ingestao/resultados/" + file);
                Assert.That(ownResult.StatusCode, Is.EqualTo(HttpStatusCode.OK));
                using var detail = JsonDocument.Parse(await ownResult.Content.ReadAsByteArrayAsync());
                Assert.That(detail.RootElement.GetProperty("entrega").GetProperty("entregaId").GetGuid(), Is.EqualTo(receipt.EntregaId));
            }
            var before = await Counts(sql);
            var bronze = Path.Combine(root.FullName, "bronze");
            var inventory = BronzeInventory(bronze);
            foreach (var caller in deliveries.Values)
            foreach (var foreign in deliveries.Values.Where(d => d.Owner != caller.Owner))
                await VerifyCrossed(client, results, sql, bronze, caller, foreign);
            Assert.That(BronzeInventory(bronze), Is.EqualTo(inventory));
            Assert.That(await Counts(sql), Is.EqualTo(before));
        }
        finally { root.Delete(recursive: true); }
    }

    private static Delivery NewDelivery(Resource resource)
    {
        var zip = FixtureZip(resource.Nature == "SERVICO" ? "CRA1_v2" : "AA01_v2", "ASSISTENCIA", resource.Code);
        var context = new AccessContext(resource.CredentialId, Enum.Parse<AccessCredentialType>(resource.Nature),
            resource.Code, "SMADS", resource.Code, ["jornada.ingestao.write", "jornada.ingestao.status"], [resource.Code]);
        var name = IngestionPackageInspector.GetCanonicalFileName(IngestionPackageInspector.ParseAndValidate(zip),
            context, IngestionPackageInspector.ComputeSha256(zip));
        return new Delivery(resource, zip, name, Guid.NewGuid().ToString("N"), Guid.Empty);
    }

    private static (string Path, string Digest)[] BronzeInventory(string root) =>
        Directory.EnumerateFiles(root, "*", SearchOption.AllDirectories).Order(StringComparer.Ordinal)
            .Select(path => (Path.GetRelativePath(root, path), IngestionPackageInspector.ComputeSha256(File.ReadAllBytes(path))))
            .ToArray();

    private static async Task VerifyCrossed(HttpClient api, HttpClient results, SqlConnection sql, string bronze,
        Delivery caller, Delivery foreign)
    {
        var fresh = NewDelivery(foreign.Owner);
        var objectKey = new FileSystemBronzeObjectStore(bronze).BuildObjectKey(IngestionPackageInspector.ComputeSha256(fresh.Zip));
        var objectPath = Path.Combine(bronze, objectKey);
        Assert.That(File.Exists(objectPath), Is.False);
        using var submit = await Submit(api, caller.Owner, fresh, fresh.Key);
        Assert.That(submit.StatusCode, Is.EqualTo(HttpStatusCode.Forbidden));
        Assert.That(await submit.Content.ReadAsByteArrayAsync(), Is.Empty);
        Assert.That(File.Exists(objectPath), Is.False);
        await AssertAudited(sql, caller.Owner, submit);
        using var replay = await Submit(api, caller.Owner, caller, foreign.Key);
        Assert.That(replay.StatusCode, Is.EqualTo(HttpStatusCode.NotFound));
        Assert.That(await replay.Content.ReadAsByteArrayAsync(), Is.Empty);
        await AssertAudited(sql, caller.Owner, replay);
        foreach (var (host, prefix, existing, missing) in new[]
        {
            (api, "/api/v1/ingestao/entregas/", foreign.Id.ToString(), Guid.NewGuid().ToString()),
            (results, "/api/v1/ingestao/resultados/", foreign.Name, "inexistente.zip")
        })
        {
            using var denied = await Read(host, caller.Owner, prefix + existing);
            using var absent = await Read(host, caller.Owner, prefix + missing);
            Assert.That(absent.StatusCode, Is.EqualTo(HttpStatusCode.NotFound));
            Assert.That(denied.StatusCode, Is.EqualTo(absent.StatusCode));
            Assert.That(await denied.Content.ReadAsByteArrayAsync(), Is.Empty);
            Assert.That(await absent.Content.ReadAsByteArrayAsync(), Is.Empty);
            Assert.That(denied.Headers.Location, Is.Null);
            await AssertAudited(sql, caller.Owner, denied);
            await AssertAudited(sql, caller.Owner, absent);
        }
    }

    private static async Task AssertAudited(SqlConnection sql, Resource caller, HttpResponseMessage response)
    {
        var correlation = Guid.Parse(response.Headers.GetValues("X-Correlation-Id").Single());
        await using var cmd = sql.CreateCommand();
        cmd.CommandText = """
            SELECT COUNT(*) FROM controle.api_evento
            WHERE correlation_id=@correlation AND credencial_id=@id AND metodo=@method AND status_http=@status;
            """;
        cmd.Parameters.AddWithValue("@correlation", correlation);
        cmd.Parameters.AddWithValue("@id", caller.CredentialId);
        cmd.Parameters.AddWithValue("@method", response.RequestMessage!.Method.Method);
        cmd.Parameters.AddWithValue("@status", (int)response.StatusCode);
        Assert.That(await cmd.ExecuteScalarAsync(), Is.EqualTo(1), "Auditoria persistente da negativa");
    }

    private static async Task<HttpResponseMessage> Read(HttpClient client, Resource caller, string path)
    {
        using var request = new HttpRequestMessage(HttpMethod.Get, path);
        request.Headers.Add(caller.Header, caller.Code);
        request.Headers.Add("X-Jornada-Access-Key", caller.Key);
        return await client.SendAsync(request);
    }

    private static async Task<HttpResponseMessage> Submit(HttpClient client, Resource caller, Delivery payload, string key)
    {
        using var request = new HttpRequestMessage(HttpMethod.Post, "/api/v1/ingestao/entregas");
        request.Headers.Add(caller.Header, caller.Code);
        request.Headers.Add("X-Jornada-Access-Key", caller.Key);
        request.Headers.Add("Idempotency-Key", key);
        request.Content = new ByteArrayContent(payload.Zip);
        request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/zip");
        request.Content.Headers.ContentDisposition = new ContentDispositionHeaderValue("attachment") { FileName = payload.Name };
        return await client.SendAsync(request);
    }

    private static async Task<long[]> Counts(SqlConnection sql)
    {
        await using var cmd = sql.CreateCommand();
        cmd.CommandText = """
            SELECT (SELECT COUNT_BIG(*) FROM ingestao.entrega), (SELECT COUNT_BIG(*) FROM ingestao.lote),
                   (SELECT COUNT_BIG(*) FROM ingestao.entrega_chave_reenvio), (SELECT COUNT_BIG(*) FROM bronze.entrega_arquivo);
            """;
        await using var row = await cmd.ExecuteReaderAsync();
        await row.ReadAsync();
        return [row.GetInt64(0), row.GetInt64(1), row.GetInt64(2), row.GetInt64(3)];
    }

    private static async Task<Dictionary<string, Resource>> GrantSmadsResourcesAsync(SqlConnection sql)
    {
        await using var cmd = sql.CreateCommand();
        cmd.CommandText = """
            SET NOCOUNT ON;
            DECLARE @gestor bigint=(SELECT gestor_id FROM ref.gestor WHERE codigo='SMADS' AND ativo=1);
            INSERT ref.tipo_registro(gestor_id,natureza,codigo,nome) VALUES(@gestor,'BENEFICIO','SB02','Beneficio sintetico de teste');
            DECLARE @tipo bigint=SCOPE_IDENTITY();
            INSERT ref.tipo_registro_versao(tipo_registro_id,versao,vigencia_inicio,regras_texto,schema_pessoa_ref,
              schema_pessoa_sha256,schema_registro_ref,schema_registro_sha256,tipo_medida,regime_vigencia,
              data_inicio_permitida_concessao,data_fim_permitida_concessao,status)
            SELECT @tipo,v.versao,v.vigencia_inicio,v.regras_texto,v.schema_pessoa_ref,v.schema_pessoa_sha256,
              v.schema_registro_ref,v.schema_registro_sha256,v.tipo_medida,v.regime_vigencia,
              v.data_inicio_permitida_concessao,v.data_fim_permitida_concessao,v.status
            FROM ref.tipo_registro_versao v JOIN ref.tipo_registro t ON t.tipo_registro_id=v.tipo_registro_id
            WHERE t.codigo='AR01' AND t.gestor_id=@gestor AND v.versao=1 AND v.status='ATIVA';
            INSERT controle.credencial_api(credencial_id,tipo_credencial,gestor_id,tipo_registro_id,codigo_publico,secret_ref,scopes)
              VALUES(NEWID(),'BENEFICIO',@gestor,@tipo,'SB02','test:SB02','jornada.ingestao.write jornada.ingestao.status');
            UPDATE controle.credencial_api SET scopes='jornada.ingestao.write jornada.ingestao.status'
            WHERE gestor_id=@gestor AND codigo_publico IN ('AR01','CRA1');
            SELECT c.codigo_publico,c.tipo_credencial,c.credencial_id FROM controle.credencial_api c
            JOIN ref.tipo_registro t ON t.tipo_registro_id=c.tipo_registro_id AND t.gestor_id=c.gestor_id
              AND t.natureza=c.tipo_credencial AND t.codigo=c.codigo_publico AND t.ativo=1
            WHERE c.gestor_id=@gestor AND c.codigo_publico IN ('AR01','CRA1','SB02') AND c.ativo=1;
            """;
        var resources = new Dictionary<string, Resource>();
        await using var row = await cmd.ExecuteReaderAsync();
        while (await row.ReadAsync())
        {
            var code = row.GetString(0);
            resources.Add(code, new Resource(code, row.GetString(1), row.GetGuid(2), Convert.ToHexString(RandomNumberGenerator.GetBytes(32))));
        }
        Assert.That(resources.Keys, Is.EquivalentTo(new[] { "AR01", "CRA1", "SB02" }));
        Assert.That(resources.Values.Select(r => r.CredentialId).Distinct().Count(), Is.EqualTo(3));
        return resources;
    }
}
