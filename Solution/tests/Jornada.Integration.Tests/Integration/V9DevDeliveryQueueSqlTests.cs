using System.Diagnostics;
using System.IO.Compression;
using System.Text.Json.Nodes;
using Jornada.Api;
using Jornada.Bronze.Storage;
using Jornada.Contracts;
using Jornada.Ingestion;
using Jornada.Linkage.Runner;
using Jornada.Operational.Sql;
using Jornada.Pipeline.Coordination;
using Jornada.Processor.Worker;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Logging.Abstractions;

namespace Jornada.Tests.Integration;

public sealed partial class BronzeReplayInvariantTests
{
    [Test]
    [NonParallelizable]
    public async Task Durable_head_survives_reopen_and_two_processors_cannot_reserve_next_delivery()
    {
        var attempt = Guid.NewGuid();
        var source = new SqlConnectionStringBuilder(RequireIntegrationConnection()) { InitialCatalog = "master", Pooling = false };
        await using var master = new SqlConnection(source.ConnectionString);
        await master.OpenAsync();
        source.InitialCatalog = "JornadaV9Dev_" + attempt.ToString("N");
        var name = source.InitialCatalog;
        var root = Directory.CreateTempSubdirectory("queue-proof-");
        await Execute(master, $"CREATE DATABASE [{name}]");
        try
        {
            await Execute(master, $"ALTER DATABASE [{name}] SET ALLOW_SNAPSHOT_ISOLATION ON");
            await using var db = new SqlConnection(source.ConnectionString);
            await db.OpenAsync();
            var schema = Path.Combine(AppContext.BaseDirectory, "database");
            await SqlBatchRunner.ExecuteCanonicalSchemaAsync(db, schema);
            foreach (var file in new[] { "20261113_V9_Operational_Frozen_Model_Conversion.sql", "20261124_V9_Blocking_Chave_Isolada.sql" })
                await SqlBatchRunner.ExecuteFileAsync(db, Path.Combine(schema, "migrations", file));
            Assert.ThrowsAsync<InvalidOperationException>((Func<Task>)(() => V9DevDeliveryQueue.InstallAsync(db, attempt, default)));
            await Execute(db, $"EXEC sys.sp_addextendedproperty N'Jornada.EnvironmentProfile',N'Development'; EXEC sys.sp_addextendedproperty N'Jornada.V9.DevAttempt',N'{attempt:D}'");
            var catalog = Path.Combine(root.FullName, "catalog.sql");
            var start = new ProcessStartInfo("python3") { UseShellExecute = false };
            foreach (var arg in new[] { Path.Combine(AppContext.BaseDirectory, "scripts/v9-e2e-1k-catalog-seed.py"), "--seed", Path.Combine(schema, "Jornada_Seed_Dev.sql"), "--output", catalog })
                start.ArgumentList.Add(arg);
            using (var prepare = Process.Start(start)!)
            {
                await prepare.WaitForExitAsync();
                Assert.That(prepare.ExitCode, Is.Zero);
            }
            await using (var apply = new SqlCommand(await File.ReadAllTextAsync(catalog), db))
            {
                apply.Parameters.AddWithValue("@attempt", attempt);
                await apply.ExecuteNonQueryAsync();
            }

            await V9DevDeliveryQueue.InstallAsync(db, attempt, default);
            await using var peer = new SqlConnection(source.ConnectionString);
            await peer.OpenAsync();
            var store = new FileSystemBronzeObjectStore(root.FullName);
            var receiver = new SqlIngestionService(new OperationalSqlAdapter(source.ConnectionString), store);
            var context = new AccessContext(Guid.NewGuid(), AccessCredentialType.GESTOR, "SEHAB", "SEHAB", null, ["jornada.ingestao.write"], []);
            async Task<Guid> Admit(string origin)
            {
                using var zip = new MemoryStream();
                using (var archive = new ZipArchive(zip, ZipArchiveMode.Create, true))
                {
                    var fixture = Path.Combine(AppContext.BaseDirectory, "fixtures/ingestao/AA01_SEM_FATOS_v2");
                    foreach (var file in Directory.GetFiles(fixture).Where(f => Path.GetExtension(f) is ".json" or ".jsonl"))
                    {
                        using var target = archive.CreateEntry(Path.GetFileName(file)).Open();
                        if (Path.GetFileName(file) == "pessoas.jsonl")
                        {
                            var person = JsonNode.Parse(await File.ReadAllTextAsync(file))!.AsObject();
                            person.Remove("atributosTransversais");
                            person["sourceTransactionId"] = origin + "-A";
                            person["codigoPessoaOrigem"] = origin + "-A";
                            person["cpf"] = origin == "QUEUE-001" ? "11144477735" : "70819234532";
                            using var writer = new StreamWriter(target);
                            writer.WriteLine(person.ToJsonString());
                            person["sourceTransactionId"] = origin + "-B";
                            person["idPessoaEntrega"] = origin + "-B";
                            person["codigoPessoaOrigem"] = origin;
                            person["cpf"] = null;
                            person["cpfAusenteMotivo"] = "NAO_INFORMADO_ORIGEM";
                            writer.WriteLine(person.ToJsonString());
                        }
                        else
                        {
                            using var input = File.OpenRead(file);
                            await input.CopyToAsync(target);
                        }
                    }
                }
                var bytes = zip.ToArray();
                var sha = IngestionPackageInspector.ComputeSha256(bytes);
                var manifest = IngestionPackageInspector.ParseAndValidate(bytes);
                zip.Position = 0;
                var receipt = await receiver.ReceivePackageAsync(context, origin, manifest,
                    IngestionPackageInspector.GetCanonicalFileName(manifest, context, sha), zip, zip.Length, sha, default);
                return receipt.EntregaId;
            }
            var first = await Admit("QUEUE-001");
            var second = await Admit("QUEUE-002");
            var options = new ProcessorOptions();
            IngestionProcessor Worker() => new(new SqlProcessorRepositoryAdapter(CreateRepository(source.ConnectionString)),
                new IngestionPackageParser(AppContext.BaseDirectory, options), store,
                new SqlProcessorPipelineCoordinatorAdapter(new SqlPipelineCoordinator(source.ConnectionString)),
                new ProcessorRuntimeIdentity(Guid.NewGuid().ToString("N")), options, NullLogger<IngestionProcessor>.Instance);
            Assert.That(await Worker().ProcessNextAsync(second, default), Is.False);
            var results = await Task.WhenAll(Worker().ProcessNextAsync(default), Worker().ProcessNextAsync(default));
            Assert.That(results.Count(x => x), Is.EqualTo(1));
            Assert.That(await V9DevDeliveryQueue.HeadAsync(db, true, default), Is.EqualTo(first));
            await V9DevDeliveryQueue.InstallAsync(peer, attempt, default);
            Assert.That(await V9DevDeliveryQueue.HeadAsync(peer, false, default), Is.EqualTo(first));
            Assert.That(await Worker().ProcessNextAsync(second, default), Is.False);
            Assert.That(await ScalarCountAsync(source.ConnectionString, "SELECT COUNT(*) FROM ingestao.v9_fila_entrega WHERE run_id IS NOT NULL"), Is.Zero);

            // The ordinary SQL job exercises reservation without model custody. With a verified
            // private selection, run the separate publication, rollback and restart proof as well.
            if (Environment.GetEnvironmentVariable("JORNADA_TEST_QUEUE_SELECTION") is string selection)
                await VerifyQueuePublicationAsync(source.ConnectionString, db, attempt, selection, root.FullName, second, Worker());
        }
        finally
        {
            await Execute(master, $"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [{name}]");
            root.Delete(true);
        }
    }

    private static async Task Execute(SqlConnection db, string sql)
    {
        await using var cmd = new SqlCommand(sql, db);
        await cmd.ExecuteNonQueryAsync();
    }

    private static async Task VerifyQueuePublicationAsync(string sql, SqlConnection db, Guid attempt, string selection,
        string root, Guid second, IngestionProcessor worker)
    {
        var settings = new Dictionary<string, string> {
            ["JORNADA_RUNTIME_MODE"]="DEV", ["DOTNET_ENVIRONMENT"]="Development",
            ["Linkage__V9DevDeliveryQueue"]="true", ["JORNADA_V9_DEV_ATTEMPT"]=attempt.ToString("D"),
            ["Linkage__V9BlockingMaintenance__DevAttempt"]=attempt.ToString("D"),
            ["Linkage__V9BlockingMaintenance__Enabled"]="true", ["Linkage__SelectedModelVersion"]="9",
            ["Linkage__V9SelectionFile"]=selection, ["JORNADA_V9_E2E_PRIVATE_ROOT"]=root,
            ["ConnectionStrings__Jornada"]=sql };
        var previous = settings.Keys.ToDictionary(k => k, Environment.GetEnvironmentVariable);
        using var budget = new CancellationTokenSource(TimeSpan.FromMinutes(3));
        try
        {
            foreach (var (key,value) in settings) Environment.SetEnvironmentVariable(key,value);
            await V9DevQueueCommand.RunQueueAsync("install", budget.Token);
            await Execute(db, """
                CREATE TRIGGER ingestao.tr_test_receipt_failure ON ingestao.v9_fila_cursor AFTER UPDATE AS
                IF UPDATE(concluido) THROW 52967,'TEST_QUEUE_RECEIPT_FAILURE',1;
                """);
            var fault = Assert.ThrowsAsync<SqlException>((Func<Task>)(() => V9DevQueueCommand.RunQueueAsync("drain", budget.Token)));
            Assert.That(fault!.Number, Is.EqualTo(52967));
            Assert.That(await ScalarCountAsync(sql,"SELECT COUNT(*) FROM identidade.linkage_run WHERE status='PUBLICADO'"), Is.Zero);
            Assert.That(await worker.ProcessNextAsync(second, budget.Token), Is.False);
            await Execute(db, "DROP TRIGGER ingestao.tr_test_receipt_failure");
            await V9DevQueueCommand.RunQueueAsync("install", budget.Token);
            // Model a runner lost after run creation but before its terminal update. Retain
            // the failed attempt above and give the abandoned attempt its own ledger row.
            await Execute(db, """
                INSERT identidade.linkage_run(linkage_run_id,modelo_id,modelo_versao,tipo_run,status,
                    escopo_json,batch_size,max_parallelism,pessoa_observacao_id_high_watermark,registros_elegiveis,
                    avaliados,resolvidos,nao_resolvidos,conflitos,sem_candidato_no_bloco,
                    solicitado_por,motivo,correlation_id,iniciado_em)
                SELECT NEWID(),modelo_id,modelo_versao,tipo_run,'EXECUTANDO',
                    escopo_json,batch_size,max_parallelism,pessoa_observacao_id_high_watermark,registros_elegiveis,
                    0,0,0,0,0,solicitado_por,motivo,correlation_id,SYSDATETIMEOFFSET()
                FROM identidade.linkage_run WHERE status='FALHOU';
                """);
            var drain = Task.WhenAll(V9DevQueueCommand.RunQueueAsync("drain", budget.Token),
                                     V9DevQueueCommand.RunQueueAsync("drain", budget.Token));
            while (!await worker.ProcessNextAsync(second, budget.Token))
            {
                if (drain.IsFaulted) await drain;
                await Task.Delay(100, budget.Token);
            }
            await drain;
            Assert.That(await ScalarCountAsync(sql, """
                SELECT COUNT(*) FROM ingestao.v9_fila_entrega q
                JOIN identidade.linkage_run r ON r.linkage_run_id=q.run_id AND r.correlation_id=q.entrega_id
                WHERE r.status='PUBLICADO' AND r.tipo_run='INCREMENTAL' AND r.avaliados>=1
                  AND q.pacote_sha256=(SELECT payload_sha256 FROM ingestao.entrega WHERE entrega_id=q.entrega_id)
                  AND LEN(q.indice_sha256)=64 AND q.publicado_em=r.publicado_em
                """),Is.EqualTo(2));
            Assert.That(await ScalarCountAsync(sql,"SELECT COUNT(*) FROM identidade.linkage_run WHERE status='PUBLICADO'"), Is.EqualTo(2));
            Assert.That(await ScalarCountAsync(sql,"SELECT COUNT(*) FROM identidade.linkage_run WHERE status='FALHOU' AND erro_resumo='V9_QUEUE_PREVIOUS_EXECUTOR_DISCONNECTED'"), Is.EqualTo(1));
            Assert.That(await ScalarCountAsync(sql,"SELECT COUNT(DISTINCT indice_sha256) FROM ingestao.v9_fila_entrega"), Is.EqualTo(2));
            Assert.That(await V9DevDeliveryQueue.HeadAsync(db,false,budget.Token), Is.Null);
            TestContext.Out.WriteLine("V9_DEV_QUEUE_PINNED_PUBLICATION_RESTART_PASS");
        }
        finally
        {
            foreach (var (key,value) in previous) Environment.SetEnvironmentVariable(key,value);
        }
    }
}
