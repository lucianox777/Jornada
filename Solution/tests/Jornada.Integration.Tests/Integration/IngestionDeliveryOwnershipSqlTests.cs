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
public sealed class IngestionDeliveryOwnershipSqlTests
{
    // Service/SQL regression, not a credential-authentication or HTTP acceptance test.
    // Only the two preexisting factual fixtures are used. No Runner or Processor is started.
    [TestCase("AA01_v2", "SEHAB", "AA01", "CRA1", AccessCredentialType.BENEFICIO)]
    [TestCase("CRA1_v2", "SMADS", "CRA1", "AA01", AccessCredentialType.SERVICO)]
    public async Task Persisted_delivery_controls_status_replay_and_conflict_disclosure(
        string fixture, string gestor, string code, string otherCode, AccessCredentialType type)
    {
        var connectionString = RequireDisposableConnection();
        await using (var connection = new SqlConnection(connectionString))
        {
            await connection.OpenAsync();
            var databaseDir = Path.Combine(AppContext.BaseDirectory, "database");
            await SqlBatchRunner.ExecuteCanonicalSchemaAsync(connection, databaseDir);
            await SqlBatchRunner.ExecuteFileAsync(connection, Path.Combine(databaseDir, "Jornada_Seed_Dev.sql"));
        }

        var root = Path.Combine(Path.GetTempPath(), "jornada-m1-delivery-" + Guid.NewGuid().ToString("N"));
        var key = "m1-owner-" + Guid.NewGuid().ToString("N");
        var owner = new AccessContext(Guid.NewGuid(), type, code, gestor, code,
            ["jornada.ingestao.write", "jornada.ingestao.status"], [code]);
        var manager = owner with { CredentialType = AccessCredentialType.GESTOR, PublicCode = gestor, TipoCodigo = null };
        var bytes = FixtureZip(fixture);
        var manifest = IngestionPackageInspector.ParseAndValidate(bytes);
        var store = new FileSystemBronzeObjectStore(root);
        var service = new SqlIngestionService(new OperationalSqlAdapter(connectionString), store);

        async Task<IngestionReceipt> Receive(AccessContext context, byte[] payload)
        {
            var hash = Convert.ToHexString(SHA256.HashData(payload)).ToLowerInvariant();
            var name = $"ENTREGA_{gestor}_{manifest.CodigoSistemaOrigem}_v{manifest.FormatoVersao}_{hash}.zip";
            await using var stream = new MemoryStream(payload, writable: false);
            return await service.ReceivePackageAsync(context, key, manifest, name, stream,
                payload.LongLength, hash, CancellationToken.None);
        }

        try
        {
            var created = await Receive(manager, bytes);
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
            // Delete only this test's new delivery; preserve the canonical seed and all other rows.
            await using var connection = new SqlConnection(connectionString);
            await connection.OpenAsync();
            await using var command = connection.CreateCommand();
            command.CommandText = """
                BEGIN TRANSACTION;
                DECLARE @id uniqueidentifier=(
                    SELECT e.entrega_id FROM ingestao.entrega e
                    JOIN ref.gestor g ON g.gestor_id=e.gestor_id
                    WHERE e.idempotency_key=@key AND g.codigo=@gestor);
                DELETE FROM ingestao.lote WHERE entrega_id=@id;
                DELETE FROM bronze.entrega_arquivo WHERE entrega_id=@id;
                DELETE FROM ingestao.entrega WHERE entrega_id=@id;
                COMMIT;
                """;
            command.Parameters.AddWithValue("@key", key);
            command.Parameters.AddWithValue("@gestor", gestor);
            try { await command.ExecuteNonQueryAsync(); }
            finally { if (Directory.Exists(root)) Directory.Delete(root, recursive: true); }
        }
    }

    private static byte[] FixtureZip(string fixture)
    {
        using var output = new MemoryStream();
        using (var zip = new ZipArchive(output, ZipArchiveMode.Create, leaveOpen: true))
            foreach (var name in new[] { "manifest.json", "pessoas.jsonl", "registros.jsonl" })
            {
                using var target = zip.CreateEntry(name, CompressionLevel.NoCompression).Open();
                using var source = File.OpenRead(Path.Combine(AppContext.BaseDirectory, "fixtures", "ingestao", fixture, name));
                source.CopyTo(target);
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
