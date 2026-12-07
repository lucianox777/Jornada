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
    public Task Durable_head_survives_reopen_and_two_processors_cannot_reserve_next_delivery() => ExerciseQueueAsync(null);

    [TestCase("REJEITADA")]
    [TestCase("QUARENTENA")]
    [NonParallelizable]
    public Task Terminal_receipt_preserves_D8_and_late_arrival_from_same_source(string status) => ExerciseQueueAsync(status);

    [Test]
    [NonParallelizable]
    public Task Rejected_delivery_with_partial_index_effect_keeps_cursor() => ExerciseQueueAsync("REJEITADA", true);

    private static async Task ExerciseQueueAsync(string? terminal, bool partialIndex = false, bool thirdDestination = false)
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
            if (thirdDestination)
            {
                await VerifyThirdDestinationAsync(db, source.ConnectionString, attempt, root.FullName);
                return;
            }

            Assert.That(await ScalarCountAsync(source.ConnectionString, """
                SELECT COUNT(*) FROM sys.columns WHERE object_id=OBJECT_ID(N'ingestao.v9_fila_entrega')
                  AND name IN ('pacote_sha256','indice_sha256') AND collation_name='Latin1_General_100_BIN2'
                """), Is.EqualTo(2));
            await using var peer = new SqlConnection(source.ConnectionString);
            await peer.OpenAsync();
            var store = new FileSystemBronzeObjectStore(root.FullName);
            var receiver = new SqlIngestionService(new OperationalSqlAdapter(source.ConnectionString), store);
            var context = new AccessContext(Guid.NewGuid(), AccessCredentialType.GESTOR, "SEHAB", "SEHAB", null, ["jornada.ingestao.write"], []);
            var packets = new Dictionary<string, byte[]>();
            async Task<IngestionReceipt> Receive(string key, byte[] bytes)
            {
                var sha = IngestionPackageInspector.ComputeSha256(bytes);
                using var zip = new MemoryStream(bytes);
                var manifest = IngestionPackageInspector.ParseAndValidate(bytes);
                return await receiver.ReceivePackageAsync(context, key, manifest,
                    IngestionPackageInspector.GetCanonicalFileName(manifest, context, sha), zip, zip.Length, sha, default);
            }
            async Task<Guid> Admit(string origin)
            {
                var terminalStamp = origin == "QUEUE-002" ? "2026-09-02T00:00:00-03:00" : "2026-09-01T00:00:00-03:00";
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
                            if (terminal is not null) person["dataReferenciaCadastral"] = terminalStamp;
                            person["sourceTransactionId"] = origin + "-A";
                            person["codigoPessoaOrigem"] = terminal is null ? origin + "-A" : "SAME-SOURCE";
                            if (terminal is not null && origin == "QUEUE-002") person["nomeMae"] = "Maria da Silva";
                            person["cpf"] = terminal is not null || origin == "QUEUE-001" ? "11144477735" : "70819234532";
                            using var writer = new StreamWriter(target);
                            writer.WriteLine(person.ToJsonString());
                            person["sourceTransactionId"] = origin + "-B";
                            person["idPessoaEntrega"] = origin + "-B";
                            person["codigoPessoaOrigem"] = terminal == "REJEITADA" && origin == "QUEUE-001" ? "SAME-SOURCE" : origin;
                            person["cpf"] = null;
                            person["cpfAusenteMotivo"] = "NAO_INFORMADO_ORIGEM";
                            writer.WriteLine(person.ToJsonString());
                        }
                        else if (terminal is not null && Path.GetFileName(file) == "manifest.json")
                        {
                            var payload = JsonNode.Parse(await File.ReadAllTextAsync(file))!.AsObject();
                            payload["dataReferencia"] = terminalStamp;
                            using var writer = new StreamWriter(target);
                            writer.Write(payload.ToJsonString());
                        }
                        else
                        {
                            using var input = File.OpenRead(file);
                            await input.CopyToAsync(target);
                        }
                    }
                }
                packets[origin] = zip.ToArray();
                return (await Receive(origin, packets[origin])).EntregaId;
            }
            var first = await Admit("QUEUE-001");
            var second = await Admit("QUEUE-002");
            var options = new ProcessorOptions { MaxProcessingAttempts = terminal is null ? 5 : 1 };
            IngestionProcessor Worker() => new(new SqlProcessorRepositoryAdapter(CreateRepository(source.ConnectionString)),
                new IngestionPackageParser(AppContext.BaseDirectory, options), store,
                new SqlProcessorPipelineCoordinatorAdapter(new SqlPipelineCoordinator(source.ConnectionString)),
                new ProcessorRuntimeIdentity(Guid.NewGuid().ToString("N")), options, NullLogger<IngestionProcessor>.Instance);
            if (terminal is not null)
            {
                if (terminal == "QUARENTENA")
                    await Execute(db,"CREATE TRIGGER silver.tr_test_rollback ON silver.pessoa_observacao AFTER INSERT AS THROW 52996,'TEST_ROLLBACK',1;");
                Assert.That(await Worker().ProcessNextAsync(first, default), Is.True);
                if (terminal == "QUARENTENA") await Execute(db,"DROP TRIGGER silver.tr_test_rollback");
                if (partialIndex)
                {
                    await Execute(db,"""
                        INSERT identidade.blocking_chave_v9_cobertura(normalizacao_versao,projection_schema_version,
                            projection_fingerprint_sha256,conteudo_sha256)
                        VALUES('TEST','V9_CALIBRATION_BLOCKING_PROJECTION_V1',REPLICATE('a',64),REPLICATE('b',64));
                        """);
                    var partial = Assert.ThrowsAsync<SqlException>((Func<Task>)(() => V9DevQueueTerminal.CloseAsync(db,first,default)));
                    Assert.That(partial!.Number, Is.EqualTo(52968));
                    Assert.That(await V9DevDeliveryQueue.HeadAsync(db,false,default),Is.EqualTo(first));
                    Assert.That(await Worker().ProcessNextAsync(second,default),Is.False);
                    return;
                }
                await Task.WhenAll(V9DevQueueTerminal.CloseAsync(db,first,default),V9DevQueueTerminal.CloseAsync(peer,first,default));
                var replay = await Receive("QUEUE-001",packets["QUEUE-001"]);
                var alias = await Receive("QUEUE-001-ALIAS",packets["QUEUE-001"]);
                Assert.That(alias,Is.EqualTo(replay));
                Assert.That(replay.EntregaId,Is.EqualTo(first));
                Assert.That(replay.Status,Is.EqualTo(terminal));
                Assert.That(await ScalarCountAsync(source.ConnectionString,$"""
                    SELECT COUNT(*) FROM ingestao.v9_fila_entrega WHERE entrega_id='{first}' AND ordinal=1
                    AND estado_terminal='{terminal}' AND run_id IS NULL AND encerrado_em IS NOT NULL
                    AND ISJSON(lotes_terminais)=1 AND pacote_sha256='{IngestionPackageInspector.ComputeSha256(packets["QUEUE-001"])}'
                    """),Is.EqualTo(1));
                Assert.That(await ScalarCountAsync(source.ConnectionString,"SELECT CONVERT(int,MAX(admitido)) FROM ingestao.v9_fila_cursor"), Is.EqualTo(2));
                Guid late;
                if (terminal == "QUARENTENA")
                {
                    var sha = IngestionPackageInspector.ComputeSha256(packets["QUEUE-001"]);
                    var authorize = $"""
                        DECLARE @lot uniqueidentifier=(SELECT lote_id FROM ingestao.lote WHERE entrega_id='{first}');
                        EXEC ingestao.sp_autorizar_recuperacao_poison_dev '{first}',@lot,1,'{sha}',N'fixture corrigida';
                        """;
                    await Execute(db,authorize);
                    await Execute(db,authorize);
                    late = first;
                }
                else
                {
                    late = await Admit("QUEUE-003");
                    Assert.That(late,Is.Not.EqualTo(first));
                    Assert.ThrowsAsync<IngestionConflictException>((Func<Task>)(async () => await Receive("QUEUE-001",packets["QUEUE-003"])));
                }
                Assert.That(await ScalarCountAsync(source.ConnectionString,$"SELECT COUNT(*) FROM ingestao.v9_fila_entrega WHERE ordinal=3 AND entrega_id='{late}'"),Is.EqualTo(1));
                Assert.That(await V9DevDeliveryQueue.HeadAsync(db,false,default),Is.EqualTo(second));
                Assert.That(await Worker().ProcessNextAsync(late,default),Is.False);
                Assert.That(await Worker().ProcessNextAsync(second,default),Is.True);
                // Processed Silver can never be certified as a rejection or a clean terminal cut.
                var refusal = Assert.ThrowsAsync<SqlException>((Func<Task>)(() => V9DevQueueTerminal.CloseAsync(db,second,default)));
                Assert.That(refusal!.Number,Is.EqualTo(52968));
                Assert.That(await V9DevDeliveryQueue.HeadAsync(db,true,default),Is.EqualTo(second));
                if (Environment.GetEnvironmentVariable("JORNADA_TEST_QUEUE_SELECTION") is string pin)
                {
                    await VerifyQueuePublicationAsync(source.ConnectionString,db,attempt,pin,root.FullName,late,Worker());
                    Assert.That(await ScalarCountAsync(source.ConnectionString,"""
                        SELECT COUNT(*) FROM silver.pessoa_origem o
                        CROSS APPLY silver.fn_vigencia_pessoa_cadastral(o.pessoa_origem_id,NULL) c
                        JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=c.pessoa_observacao_id
                        JOIN identidade.pessoa_origem_progressiva i ON i.pessoa_origem_id=o.pessoa_origem_id
                        JOIN identidade.v_vinculo_corrente v ON v.pessoa_observacao_id=p.pessoa_observacao_id
                        WHERE o.codigo_pessoa_origem='SAME-SOURCE' AND c.estado='VIGENTE'
                          AND p.nome_mae='Maria da Silva' AND i.estado='REFERENCIA' AND i.canonical_uuid=v.pessoa_uuid
                        """),Is.EqualTo(1));
                }
                return;
            }
            Assert.That(await Worker().ProcessNextAsync(second, default), Is.False);
            var results = await Task.WhenAll(Worker().ProcessNextAsync(default), Worker().ProcessNextAsync(default));
            Assert.That(results.Count(x => x), Is.EqualTo(1));
            Assert.That(await V9DevDeliveryQueue.HeadAsync(db, true, default), Is.EqualTo(first));
            await V9DevDeliveryQueue.InstallAsync(peer, attempt, default);
            Assert.That(await V9DevDeliveryQueue.HeadAsync(peer, false, default), Is.EqualTo(first));
            Assert.That(await Worker().ProcessNextAsync(second, default), Is.False);
            Assert.That(await ScalarCountAsync(source.ConnectionString, "SELECT COUNT(*) FROM ingestao.v9_fila_entrega WHERE run_id IS NOT NULL"), Is.Zero);

            await Execute(db, """
                BEGIN TRANSACTION;
                DECLARE @base bigint=(SELECT admitido FROM ingestao.v9_fila_cursor WHERE singleton=1);
                DECLARE @time datetimeoffset(7)='2026-12-01T13:00:00+00:00';
                INSERT ingestao.entrega(entrega_id,gestor_id,sistema_origem_id,gestor_pessoa_versao_id,
                    idempotency_key,payload_sha256,bytes_recebidos,status,data_referencia,recebido_em)
                SELECT x.id,e.gestor_id,e.sistema_origem_id,e.gestor_pessoa_versao_id,x.chave,
                       REPLICATE(x.hash,64),1,'RECEBIDA',@time,@time
                FROM ingestao.entrega e CROSS JOIN (VALUES
                    (CAST('00000000-0000-0000-0000-000000000001' AS uniqueidentifier),'TIE-B','b'),
                    (CAST('ffffffff-ffff-ffff-ffff-ffffffffffff' AS uniqueidentifier),'TIE-A','a')
                ) x(id,chave,hash) WHERE e.idempotency_key='QUEUE-001';
                IF (SELECT COUNT(*) FROM ingestao.v9_fila_entrega q JOIN ingestao.entrega e
                    ON e.entrega_id=q.entrega_id WHERE (e.idempotency_key='TIE-A' AND q.ordinal=@base+1)
                    OR (e.idempotency_key='TIE-B' AND q.ordinal=@base+2))<>2
                    THROW 52969,'V9_QUEUE_SIMULTANEOUS_ADMISSION_ORDINAL',1;

                DECLARE @origin bigint=(SELECT pessoa_origem_id FROM silver.pessoa_origem WHERE codigo_pessoa_origem='QUEUE-001-A');
                INSERT ingestao.lote(lote_id,entrega_id,lote_seq,lote_total,qtd_pessoas,status)
                SELECT NEWID(),entrega_id,1,1,1,'PROCESSADO' FROM ingestao.entrega WHERE idempotency_key IN ('TIE-A','TIE-B');
                INSERT silver.pessoa_observacao(pessoa_origem_id,lote_id,id_pessoa_entrega,gestor_id,codigo_pessoa_origem,
                    versao_interna,conteudo_hash,cpf_ausente_motivo,nome_completo,source_as_of)
                SELECT @origin,l.lote_id,e.idempotency_key,e.gestor_id,'QUEUE-001-A',
                    CASE e.idempotency_key WHEN 'TIE-A' THEN 3 ELSE 2 END,e.payload_sha256,
                    'NAO_INFORMADO_ORIGEM',e.idempotency_key,@time
                FROM ingestao.lote l JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
                WHERE e.idempotency_key IN ('TIE-A','TIE-B');
                INSERT ingestao.item_processado(lote_id,classe_item,pessoa_origem_id,codigo_origem,resultado,versao_interna,
                    conteudo_hash,data_referencia,data_referencia_cadastral)
                SELECT p.lote_id,'PESSOA',p.pessoa_origem_id,p.id_pessoa_entrega,'VERSIONADO',p.versao_interna,
                    p.conteudo_hash,@time,@time FROM silver.pessoa_observacao p
                WHERE p.pessoa_origem_id=@origin AND p.id_pessoa_entrega IN ('TIE-A','TIE-B');
                INSERT silver.pessoa_confirmacao_cadastral(pessoa_origem_id,pessoa_observacao_id,lote_id,codigo_entrega,
                    conteudo_hash,data_referencia,recebido_em,ordinal_admissao,item_processado_id)
                SELECT p.pessoa_origem_id,p.pessoa_observacao_id,p.lote_id,p.id_pessoa_entrega,p.conteudo_hash,
                    p.source_as_of,a.recebido_em,a.ordinal_admissao,i.item_processado_id
                FROM silver.pessoa_observacao p JOIN ingestao.lote l ON l.lote_id=p.lote_id
                JOIN ingestao.item_processado i ON i.lote_id=p.lote_id AND i.classe_item='PESSOA' AND i.codigo_origem=p.id_pessoa_entrega
                JOIN ingestao.v_admissao_cadastral a ON a.entrega_id=l.entrega_id
                WHERE p.pessoa_origem_id=@origin AND p.id_pessoa_entrega IN ('TIE-A','TIE-B');
                IF @@ROWCOUNT<>2 OR NOT EXISTS (
                    SELECT 1 FROM silver.fn_vigencia_pessoa_cadastral(@origin,NULL) v
                    JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=v.pessoa_observacao_id
                    WHERE v.estado='VIGENTE' AND p.id_pessoa_entrega='TIE-B' AND p.versao_interna=2)
                    THROW 52969,'A7_VIGENCIA_REQUIRES_DURABLE_QUEUE_ORDINAL',1;
                ROLLBACK;
                """);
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
                  AND q.pacote_sha256=(SELECT payload_sha256 COLLATE Latin1_General_100_BIN2 FROM ingestao.entrega WHERE entrega_id=q.entrega_id)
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
