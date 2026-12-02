using System.IO.Compression;
using System.Security.Cryptography;
using Jornada.Api;
using Jornada.Bronze.Storage;
using Jornada.Contracts;
using Jornada.Ingestion;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

[TestFixture]
[Category("Integration")]
[NonParallelizable]
public sealed partial class IngestionDeliveryOwnershipSqlTests
{
    // Service/SQL regression, not a credential-authentication or HTTP acceptance test.
    // Only the two preexisting factual fixtures are used. No Runner or Processor is started.
    [TestCase("AA01_v2", "SEHAB", "AA01", "CRA1", AccessCredentialType.BENEFICIO)]
    [TestCase("CRA1_v2", "SMADS", "CRA1", "AA01", AccessCredentialType.SERVICO)]
    public async Task Persisted_delivery_controls_status_replay_and_conflict_disclosure(
        string fixture, string gestor, string code, string otherCode, AccessCredentialType type)
    {
        var connectionString = RequireDisposableConnection();
        Guid credentialId;
        string originalScopes;
        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            var databaseDir = Path.Combine(AppContext.BaseDirectory, "database");
            await SqlBatchRunner.ExecuteCanonicalSchemaAsync(connection, databaseDir);
            await SqlBatchRunner.ExecuteFileAsync(connection, Path.Combine(databaseDir, "Jornada_Seed_Dev.sql"));
            await using var grant = connection.CreateCommand();
            grant.CommandText = """
                SELECT credencial_id, scopes FROM controle.credencial_api WHERE tipo_credencial=@natureza AND codigo_publico=@codigo;
                """;
            grant.Parameters.AddWithValue("@natureza", type.ToString());
            grant.Parameters.AddWithValue("@codigo", code);
            await using var row = await grant.ExecuteReaderAsync();
            Assert.That(await row.ReadAsync(), Is.True);
            credentialId = row.GetGuid(0);
            originalScopes = row.GetString(1);
        }

        var root = Path.Combine(Path.GetTempPath(), "jornada-m1-delivery-" + Guid.NewGuid().ToString("N"));
        var key = "m1-owner-" + Guid.NewGuid().ToString("N");
        var secondSource = "M1" + Guid.NewGuid().ToString("N").ToUpperInvariant();
        var owner = new AccessContext(credentialId, type, code, gestor, code,
            ["jornada.ingestao.write", "jornada.ingestao.status"], [code]);
        var manager = owner with { CredentialType = AccessCredentialType.GESTOR, PublicCode = gestor, TipoCodigo = null };
        var bytes = FixtureZip(fixture);
        var manifest = IngestionPackageInspector.ParseAndValidate(bytes);
        var store = new FileSystemBronzeObjectStore(root);
        var service = new SqlIngestionService(new OperationalSqlAdapter(connectionString), store,
            Path.TrimEndingDirectorySeparator(AppContext.BaseDirectory));

        async Task<IngestionReceipt> Receive(AccessContext context, byte[] payload, string? requestKey = null)
        {
            var hash = Convert.ToHexString(SHA256.HashData(payload)).ToLowerInvariant();
            var name = $"ENTREGA_{gestor}_{manifest.CodigoSistemaOrigem}_v{manifest.FormatoVersao}_{hash}.zip";
            await using var stream = new MemoryStream(payload, writable: false);
            return await service.ReceivePackageAsync(context, requestKey ?? key, manifest, name, stream,
                payload.LongLength, hash, CancellationToken.None);
        }

        try
        {
            await using (var grantConnection = new SqlConnection(connectionString))
            {
                await grantConnection.OpenAsync();
                await using var grant = grantConnection.CreateCommand();
                grant.CommandText = "UPDATE controle.credencial_api SET scopes='jornada.ingestao.write jornada.ingestao.status' WHERE credencial_id=@id;";
                grant.Parameters.AddWithValue("@id", credentialId);
                Assert.That(await grant.ExecuteNonQueryAsync(), Is.EqualTo(1));
            }
            var invalidPayload = bytes.Concat(new byte[] { 42 }).ToArray();
            foreach (var invalid in new[] { manifest with { CodigoSistemaOrigem = "ORIGEM_INEXISTENTE" },
                                           manifest with { CodigoSistemaOrigem = gestor == "SEHAB" ? "ASSISTENCIA" : "SEHAB" },
                                           manifest with { TipoVersao = int.MaxValue } })
            {
                var hash = Convert.ToHexString(SHA256.HashData(invalidPayload)).ToLowerInvariant();
                await using var stream = new MemoryStream(invalidPayload);
                await Assert.ThatAsync(() => service.ReceivePackageAsync(owner, key, invalid, "fixture.zip",
                    stream, stream.Length, hash, CancellationToken.None), Throws.TypeOf<IngestionContractException>());
            }
            await Assert.ThatAsync(() => Receive(owner with { CredentialId = Guid.NewGuid() }, invalidPayload),
                Throws.TypeOf<IngestionAccessDeniedException>());
            Assert.That(Directory.Exists(root) && Directory.EnumerateFiles(root, "*", SearchOption.AllDirectories).Any(), Is.False);
            // Each denial must precede both the SQL delivery and the external Bronze object.
            await using (var catalog = new SqlConnection(connectionString))
            {
                await catalog.OpenAsync();
                foreach (var (disable, restore) in new[] {
                    ("UPDATE ref.sistema_origem SET ativo=0 WHERE codigo=@source AND gestor_id=(SELECT gestor_id FROM ref.gestor WHERE codigo=@gestor)",
                     "UPDATE ref.sistema_origem SET ativo=1 WHERE codigo=@source AND gestor_id=(SELECT gestor_id FROM ref.gestor WHERE codigo=@gestor)"),
                    ("UPDATE ref.tipo_registro SET ativo=0 WHERE codigo=@code AND natureza=@nature",
                     "UPDATE ref.tipo_registro SET ativo=1 WHERE codigo=@code AND natureza=@nature"),
                    ("UPDATE ref.tipo_registro_versao SET status='RASCUNHO' WHERE versao=1 AND tipo_registro_id=(SELECT tipo_registro_id FROM ref.tipo_registro WHERE codigo=@code AND natureza=@nature)",
                     "UPDATE ref.tipo_registro_versao SET status='ATIVA' WHERE versao=1 AND tipo_registro_id=(SELECT tipo_registro_id FROM ref.tipo_registro WHERE codigo=@code AND natureza=@nature)") })
                {
                    await using var change = catalog.CreateCommand();
                    change.Parameters.AddWithValue("@gestor", gestor);
                    change.Parameters.AddWithValue("@source", manifest.CodigoSistemaOrigem);
                    change.Parameters.AddWithValue("@code", code);
                    change.Parameters.AddWithValue("@nature", type.ToString());
                    change.CommandText = disable;
                    try
                    {
                        Assert.That(await change.ExecuteNonQueryAsync(), Is.GreaterThanOrEqualTo(1));
                        await Assert.ThatAsync(() => Receive(owner, invalidPayload), Throws.TypeOf<IngestionContractException>());
                        Assert.That(Directory.Exists(root) && Directory.EnumerateFiles(root, "*", SearchOption.AllDirectories).Any(), Is.False);
                    }
                    finally
                    {
                        change.CommandText = restore;
                        await change.ExecuteNonQueryAsync();
                    }
                }
                await using var ledger = catalog.CreateCommand();
                ledger.CommandText = "SELECT COUNT(*) FROM ingestao.entrega WHERE idempotency_key=@key;";
                ledger.Parameters.AddWithValue("@key", key);
                Assert.That(await ledger.ExecuteScalarAsync(), Is.EqualTo(0));
            }

            await using (var catalog = new SqlConnection(connectionString))
            {
                await catalog.OpenAsync();
                await using var addSource = catalog.CreateCommand();
                addSource.CommandText = """
                    INSERT ref.sistema_origem(gestor_id,codigo,nome,ativo)
                    SELECT gestor_id,@source,@source,1 FROM ref.gestor WHERE codigo=@gestor;
                    """;
                addSource.Parameters.AddWithValue("@gestor", gestor);
                addSource.Parameters.AddWithValue("@source", secondSource);
                Assert.That(await addSource.ExecuteNonQueryAsync(), Is.EqualTo(1));
            }
            var secondPackage = FixtureZip(fixture, secondSource);
            var secondManifest = IngestionPackageInspector.ParseAndValidate(secondPackage);
            var secondDigest = Convert.ToHexString(SHA256.HashData(secondPackage)).ToLowerInvariant();
            await using (var stream = new MemoryStream(secondPackage))
            {
                var submitted = await service.ReceivePackageAsync(owner, key + "-source", secondManifest,
                    $"ENTREGA_{gestor}_{secondSource}_v2_{secondDigest}.zip", stream, stream.Length, secondDigest, CancellationToken.None);
                Assert.That(await service.GetStatusAsync(owner, submitted.EntregaId, CancellationToken.None), Is.Not.Null);
            }
            var firstWave = await Task.WhenAll(Receive(manager, bytes), Receive(manager, bytes, key + "-first"));
            var created = firstWave[0];
            Assert.That(firstWave[1], Is.EqualTo(created), "Duas primeiras submissões concorrentes devem produzir um único recibo.");
            var secondKey = key + "-replay";
            var alternateReplay = await Receive(manager, bytes, secondKey);
            Assert.That(alternateReplay, Is.EqualTo(created), "D8: o mesmo gestor e ZIP retornam o recibo original.");
            var concurrentKeys = new[] { key + "-parallel-a", key + "-parallel-b" };
            var concurrentReplays = await Task.WhenAll(concurrentKeys.Select(k => Receive(manager, bytes, k)));
            Assert.That(concurrentReplays, Is.All.EqualTo(created));
            await Assert.ThatAsync(() => Receive(manager, bytes.Concat(new byte[] { 0 }).ToArray(), secondKey),
                Throws.TypeOf<IngestionConflictException>());
            var replay = await Receive(owner, bytes);
            var managerReplay = await Receive(manager, bytes);
            var ownStatus = await service.GetStatusAsync(owner, created.EntregaId, CancellationToken.None);
            Assert.Multiple((Action)(() =>
            {
                Assert.That(replay.EntregaId, Is.EqualTo(created.EntregaId));
                Assert.That(replay.PayloadSha256, Is.EqualTo(created.PayloadSha256));
                Assert.That(replay.BytesRecebidos, Is.EqualTo(created.BytesRecebidos));
                Assert.That(replay.Status, Is.EqualTo(created.Status));
                Assert.That(managerReplay, Is.EqualTo(replay));
                Assert.That(ownStatus, Is.Not.Null);
                Assert.That(ownStatus!.EntregaId, Is.EqualTo(created.EntregaId));
                Assert.That(ownStatus.Status, Is.EqualTo(created.Status));
            }));

            var deniedContexts = new[]
            {
                owner with { CredentialType = type == AccessCredentialType.BENEFICIO
                    ? AccessCredentialType.SERVICO : AccessCredentialType.BENEFICIO },
                owner with { PublicCode = otherCode, TipoCodigo = otherCode, AuthorizedResourceCodes = new[] { otherCode } },
                owner with { AuthorizedResourceCodes = Array.Empty<string>() }
            };
            foreach (var denied in deniedContexts)
            {
                Assert.That(await service.GetStatusAsync(denied, created.EntregaId, CancellationToken.None), Is.Null);
                Exception? failure = null;
                try { await Receive(denied, bytes); }
                catch (Exception error) { failure = error; }
                Assert.That(failure, Is.TypeOf<IngestionAccessDeniedException>(),
                    "A valid stored receipt must not escape to another resource domain.");
            }

            // A different payload remains a conflict for an owner, but must not become
            // an information-bearing conflict for a caller without ownership.
            var changed = bytes.Concat(new byte[] { 10 }).ToArray();
            foreach (var context in new[] { owner, manager, deniedContexts[0] })
            {
                Exception? failure = null;
                try { await Receive(context, changed); }
                catch (Exception error) { failure = error; }
                Assert.That(failure?.GetType(), Is.EqualTo(context == deniedContexts[0]
                    ? typeof(IngestionAccessDeniedException) : typeof(IngestionConflictException)));
            }

            var legacyId = Guid.NewGuid();
            await using (var legacy = new SqlConnection(connectionString))
            {
                await legacy.OpenAsync();
                await using var copy = legacy.CreateCommand();
                copy.CommandText = """
                    SET XACT_ABORT ON;
                    BEGIN TRANSACTION;
                    INSERT ingestao.entrega(entrega_id,gestor_id,sistema_origem_id,gestor_pessoa_versao_id,natureza,
                        tipo_registro_id,tipo_registro_versao_id,idempotency_key,payload_sha256,bytes_recebidos,status,
                        data_referencia,recebido_em,ultima_atualizacao)
                    SELECT @legacy,gestor_id,sistema_origem_id,gestor_pessoa_versao_id,natureza,tipo_registro_id,
                        tipo_registro_versao_id,@key,payload_sha256,bytes_recebidos,status,data_referencia,
                        DATEADD(second,1,recebido_em),DATEADD(second,1,ultima_atualizacao)
                    FROM ingestao.entrega WHERE entrega_id=@id;
                    INSERT bronze.entrega_arquivo(entrega_id,nome_arquivo,content_type,objeto_chave,payload_sha256,tamanho_bytes,recebido_em)
                    SELECT @legacy,nome_arquivo,content_type,objeto_chave,payload_sha256,tamanho_bytes,DATEADD(second,1,recebido_em)
                    FROM bronze.entrega_arquivo WHERE entrega_id=@id;
                    COMMIT;
                    """;
                copy.Parameters.AddWithValue("@legacy", legacyId);
                copy.Parameters.AddWithValue("@id", created.EntregaId);
                copy.Parameters.AddWithValue("@key", key + "-legacy");
                await copy.ExecuteNonQueryAsync();
            }
            var oldKeyReceipt = await Receive(manager, bytes, key + "-legacy");
            Assert.That(oldKeyReceipt.EntregaId, Is.EqualTo(legacyId));
            Assert.That(await Receive(manager, bytes, key + "-unused"), Is.EqualTo(created));
            var lookup = new SqlDeliveryFileLookup(new OperationalSqlAdapter(connectionString));
            var filename = $"ENTREGA_{gestor}_{manifest.CodigoSistemaOrigem}_v{manifest.FormatoVersao}_{created.PayloadSha256}.zip";
            Assert.That(await lookup.FindDeliveryByFileAsync(manager, filename, CancellationToken.None),
                Is.EqualTo(new ResultadoCandidate(legacyId, 2)));

            Assert.That(await lookup.FindDeliveryByFileAsync(owner, filename, CancellationToken.None),
                Is.EqualTo(new ResultadoCandidate(legacyId, 2)));
            Assert.That(await lookup.FindDeliveryByFileAsync(deniedContexts[1], filename, CancellationToken.None), Is.Null);

            // Revocation is authoritative even while the caller retains its original authenticated context.
            await using (var revoke = new SqlConnection(connectionString))
            {
                await revoke.OpenAsync();
                await using var toggle = revoke.CreateCommand();
                toggle.CommandText = "UPDATE controle.credencial_api SET ativo=0 WHERE credencial_id=@id;";
                toggle.Parameters.AddWithValue("@id", credentialId);
                await toggle.ExecuteNonQueryAsync();
                try
                {
                    Assert.That(await service.GetStatusAsync(owner, created.EntregaId, CancellationToken.None), Is.Null);
                    Assert.That(await lookup.FindDeliveryByFileAsync(owner, filename, CancellationToken.None), Is.Null);
                    await Assert.ThatAsync(() => Receive(owner, bytes), Throws.TypeOf<IngestionAccessDeniedException>());
                }
                finally
                {
                    toggle.CommandText = "UPDATE controle.credencial_api SET ativo=1 WHERE credencial_id=@id;";
                    await toggle.ExecuteNonQueryAsync();
                }
            }

            await using var check = new SqlConnection(connectionString);
            await check.OpenAsync();
            await using var command = check.CreateCommand();
            command.CommandText = """
                SELECT
                  (SELECT COUNT(*) FROM ingestao.entrega WHERE entrega_id=@id),
                  (SELECT COUNT(*) FROM ingestao.lote WHERE entrega_id=@id),
                  (SELECT COUNT(*) FROM bronze.entrega_arquivo WHERE entrega_id=@id);
                """;
            command.Parameters.AddWithValue("@id", created.EntregaId);
            await using var reader = await command.ExecuteReaderAsync();
            Assert.That(await reader.ReadAsync(), Is.True);
            Assert.That(new[] { reader.GetInt32(0), reader.GetInt32(1), reader.GetInt32(2) }, Is.EqualTo(new[] { 1, 1, 1 }));
        }
        finally
        {
            // Limit teardown to this fixture's unique keys, including the simulated historical row.
            await using var connection = new SqlConnection(connectionString);
            await connection.OpenAsync();
            await using var command = connection.CreateCommand();
            command.CommandText = """
                UPDATE controle.credencial_api SET scopes=@originalScopes WHERE credencial_id=@credential;
                BEGIN TRANSACTION;
                DECLARE @ids TABLE(id uniqueidentifier PRIMARY KEY);
                INSERT @ids SELECT e.entrega_id FROM ingestao.entrega e
                    JOIN ref.gestor g ON g.gestor_id=e.gestor_id
                    WHERE e.idempotency_key IN (@key, @key+'-first', @key+'-legacy', @key+'-source') AND g.codigo=@gestor;
                DELETE FROM ingestao.lote WHERE entrega_id IN (SELECT id FROM @ids);
                DELETE FROM bronze.entrega_arquivo WHERE entrega_id IN (SELECT id FROM @ids);
                DELETE FROM ingestao.entrega WHERE entrega_id IN (SELECT id FROM @ids);
                DELETE FROM ref.sistema_origem WHERE codigo=@secondSource AND gestor_id=(SELECT gestor_id FROM ref.gestor WHERE codigo=@gestor);
                COMMIT;
                """;
            command.Parameters.AddWithValue("@secondSource", secondSource);
            command.Parameters.AddWithValue("@originalScopes", originalScopes);
            command.Parameters.AddWithValue("@credential", credentialId);
            command.Parameters.AddWithValue("@key", key);
            command.Parameters.AddWithValue("@gestor", gestor);
            try { await command.ExecuteNonQueryAsync(); }
            finally { if (Directory.Exists(root)) Directory.Delete(root, recursive: true); }
        }
    }

    private static byte[] FixtureZip(string fixture, string? sourceCode = null, string? resourceCode = null)
    {
        using var output = new MemoryStream();
        using (var zip = new ZipArchive(output, ZipArchiveMode.Create, leaveOpen: true))
        {
            zip.Comment = Guid.NewGuid().ToString("N");
            foreach (var name in new[] { "manifest.json", "pessoas.jsonl", "registros.jsonl" })
            {
                using var target = zip.CreateEntry(name, CompressionLevel.NoCompression).Open();
                var inputFixture = resourceCode is not null && name == "pessoas.jsonl" ? "CRA1_v2" : fixture;
                using var source = File.OpenRead(Path.Combine(AppContext.BaseDirectory, "fixtures", "ingestao", inputFixture, name));
                if (name == "manifest.json" && (sourceCode is not null || resourceCode is not null))
                {
                    var json = System.Text.Json.Nodes.JsonNode.Parse(source)!.AsObject();
                    if (sourceCode is not null) json["codigoSistemaOrigem"] = sourceCode;
                    if (resourceCode is not null) json["codigoTipo"] = resourceCode;
                    System.Text.Json.JsonSerializer.Serialize(target, json);
                }
                else if (name == "registros.jsonl" && resourceCode is not null)
                {
                    // Each factual fixture has one person and one linked record.
                    using var reader = new StreamReader(source);
                    using var writer = new StreamWriter(target);
                    var record = System.Text.Json.Nodes.JsonNode.Parse(reader.ReadLine()!)!.AsObject();
                    Assert.That(reader.ReadLine(), Is.Null);
                    record["idPessoaEntrega"] = "PESSOA-CRAS001";
                    record["codigoRegistroOrigem"] = resourceCode + "-2026-001";
                    writer.WriteLine(record.ToJsonString());
                }
                else
                    source.CopyTo(target);
            }
        }
        return output.ToArray();
    }

    private static string RequireDisposableConnection()
    {
        var value = Environment.GetEnvironmentVariable("JORNADA_TEST_SQL_CONNECTION");
        if (string.IsNullOrWhiteSpace(value)) Assert.Ignore("SQL regression not executed: JORNADA_TEST_SQL_CONNECTION is required.");
        var db = new SqlConnectionStringBuilder(value!).InitialCatalog;
        if (!db.Contains("test", StringComparison.OrdinalIgnoreCase)
            && !string.Equals(db, "JornadaE2E", StringComparison.OrdinalIgnoreCase)
            && !db.StartsWith("codex-", StringComparison.OrdinalIgnoreCase))
            Assert.Fail("This regression requires a disposable Test/E2E/codex database; JornadaLocal is not permitted.");
        return value!;
    }
}
