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
#if INCREMENTAL_RANK_PROBE
    [Test, NonParallelizable]
    public Task Frozen_winner_moves_only_the_selected_origin_to_a_third_person() => ExerciseQueueAsync(null, thirdDestination: true);
#endif

    // Predeclared truth. X and EXTERNAL are the same synthetic person as THIRD.
    // WRONG was associated to X in the initial state. The only new evidence
    // in the final delivery is the corrected CPF on CORRECTED, from WRONG to NEW.
    private static async Task VerifyThirdDestinationAsync(SqlConnection db, string cs, Guid attempt, string root)
    {
        var selection = Environment.GetEnvironmentVariable("JORNADA_CPF_THIRD_SELECTION")
            ?? throw new InvalidOperationException("CPF_D3_SELECTION_REQUIRED");
        var settings = new Dictionary<string, string>
        {
            ["JORNADA_RUNTIME_MODE"] = "DEV",
            ["DOTNET_ENVIRONMENT"] = "Development",
            ["Linkage__V9DevDeliveryQueue"] = "true",
            ["JORNADA_V9_DEV_ATTEMPT"] = attempt.ToString("D"),
            ["Linkage__V9BlockingMaintenance__DevAttempt"] = attempt.ToString("D"),
            ["Linkage__V9BlockingMaintenance__Enabled"] = "true",
            ["Linkage__SelectedModelVersion"] = "9",
            ["Linkage__V9SelectionFile"] = selection,
            ["JORNADA_V9_E2E_PRIVATE_ROOT"] = root,
            ["ConnectionStrings__Jornada"] = cs
        };
        var previous = settings.Keys.ToDictionary(k => k, Environment.GetEnvironmentVariable);
        using var budget = new CancellationTokenSource(TimeSpan.FromMinutes(5));
        var ct = budget.Token;
        try
        {
            foreach (var (k, v) in settings) Environment.SetEnvironmentVariable(k, v);
            await V9DevQueueCommand.RunQueueAsync("install", ct);
            var store = new FileSystemBronzeObjectStore(root);
            var receiver = new SqlIngestionService(new OperationalSqlAdapter(cs), store);
            var options = new ProcessorOptions();
            var worker = new IngestionProcessor(new SqlProcessorRepositoryAdapter(CreateRepository(cs)),
                new IngestionPackageParser(AppContext.BaseDirectory, options), store,
                new SqlProcessorPipelineCoordinatorAdapter(new SqlPipelineCoordinator(cs)),
                new ProcessorRuntimeIdentity("CPF-D3"), options, NullLogger<IngestionProcessor>.Instance);

            const string wrong = "11144477735", next = "52998224725", third = "12345678909";
            JsonObject Person(string id, string? cpf, string name, string birth, string mother) => new()
            {
                ["idPessoaEntrega"] = id,
                ["codigoPessoaOrigem"] = id,
                ["cpf"] = cpf,
                ["cpfAusenteMotivo"] = cpf is null ? "NAO_INFORMADO_ORIGEM" : null,
                ["nomeCompleto"] = name,
                ["dataNascimento"] = birth,
                ["nomeMae"] = mother
            };
            JsonObject Correct(string id, string? cpf) => Person(id, cpf, "Helena Beatriz Figueiredo Pimentel",
                "1984-02-23", "Cecilia Antonia Figueiredo Pimentel");
            JsonObject Old(string id, string cpf) => Person(id, cpf, "Mauro Cabral Monteiro", "1961-07-14", "Irene Costa Monteiro");
            JsonObject New(string id) => Person(id, next, "Paulo Garcia Barbosa", "1972-12-08", "Edna Garcia Barbosa");

            async Task<Guid> Admit(int ordinal, string fixture, string manager, JsonObject[] people, string factPerson)
            {
                var folder = Path.Combine(AppContext.BaseDirectory, "fixtures", "ingestao", fixture);
                var manifest = JsonNode.Parse(await File.ReadAllTextAsync(Path.Combine(folder, "manifest.json"), ct))!.AsObject();
                var date = $"2026-09-0{ordinal}T00:00:00-03:00";
                manifest["dataReferencia"] = date;
                foreach (var person in people)
                {
                    person["dataReferenciaCadastral"] = date;
                    person["sourceTransactionId"] = $"CPF-D3-{ordinal}-{person["idPessoaEntrega"]}";
                }
                var fact = JsonNode.Parse(await File.ReadAllTextAsync(Path.Combine(folder, "registros.jsonl"), ct))!.AsObject();
                fact["idPessoaEntrega"] = factPerson;
                fact["codigoRegistroOrigem"] = $"D3-FATO-{ordinal}";
                using var zip = new MemoryStream();
                using (var archive = new ZipArchive(zip, ZipArchiveMode.Create, true))
                {
                    void Write(string filename, string contents)
                    {
                        using var writer = new StreamWriter(archive.CreateEntry(filename).Open());
                        writer.Write(contents);
                    }
                    Write("manifest.json", manifest.ToJsonString());
                    Write("pessoas.jsonl", string.Join('\n', people.Select(p => p.ToJsonString())) + "\n");
                    Write("registros.jsonl", fact.ToJsonString() + "\n");
                }
                var bytes = zip.ToArray();
                var sha = IngestionPackageInspector.ComputeSha256(bytes);
                var package = IngestionPackageInspector.ParseAndValidate(bytes);
                var context = new AccessContext(Guid.NewGuid(), AccessCredentialType.GESTOR, manager, manager, null, ["jornada.ingestao.write"], []);
                zip.Position = 0;
                var receipt = await receiver.ReceivePackageAsync(context, $"D3-{ordinal}", package,
                    IngestionPackageInspector.GetCanonicalFileName(package, context, sha), zip, zip.Length, sha, ct);
                Assert.That(await worker.ProcessNextAsync(receipt.EntregaId, ct), Is.True);
                return receipt.EntregaId;
            }

            async Task Establish(string code, string cpf)
            {
                using var cmd = db.CreateCommand();
                cmd.CommandText = """
                    BEGIN TRANSACTION;
                    DECLARE @origin bigint=(SELECT pessoa_origem_id FROM silver.pessoa_origem WHERE codigo_pessoa_origem=@code),
                        @uuid uniqueidentifier=(SELECT pessoa_uuid FROM identidade.cpf_ancora WHERE cpf=@cpf),@v bigint;
                    EXEC identidade.sp_publicar_referencia_progressiva_deterministica @origin,@uuid,
                        N'ESTADO_INICIAL_SINTETICO',N'FIXTURE_ANTES_DO_EVENTO',@v OUTPUT;
                    COMMIT;
                    """;
                cmd.Parameters.AddWithValue("@code", code);
                cmd.Parameters.AddWithValue("@cpf", cpf);
                await cmd.ExecuteNonQueryAsync(ct);
            }
            await Admit(1, "CRA1_v2", "SMADS", [Correct("THIRD", third), Correct("EXTERNAL", null)], "EXTERNAL");
            await Establish("EXTERNAL", third);
            await V9DevQueueCommand.RunQueueAsync("drain", ct);
            await Admit(2, "AA01_v2", "SEHAB", [Old("KEEP", wrong), Old("CORRECTED", wrong), New("NEXT"), Correct("X", null)], "X");
            await Establish("X", wrong);
            await V9DevQueueCommand.RunQueueAsync("drain", ct);
            async Task Expect(int n, string sql, string reason) =>
                Assert.That(await ScalarCountAsync(cs, sql), Is.EqualTo(n), reason);
            await Expect(1, """
                SELECT COUNT(*) FROM serving.registro_integrado f JOIN identidade.cpf_ancora a ON a.pessoa_uuid=f.pessoa_uuid
                JOIN silver.registro_observacao ro ON ro.registro_observacao_id=f.registro_observacao_id
                WHERE ro.codigo_registro_origem='D3-FATO-2' AND a.cpf='11144477735';
                """, "Wrong initial association was physically visible");

            var delivery = await Admit(3, "AA01_v2", "SEHAB", [New("CORRECTED")], "CORRECTED");
            await Expect(1, "SELECT COUNT(*) FROM identidade.reavaliacao_origem_apos_cpf", "Selection limited to one origin");
            await V9DevQueueCommand.RunQueueAsync("drain", ct);
            using var outcome = db.CreateCommand();
            outcome.CommandText = """
                SELECT r.status,r.motivo,IIF(r.melhor_candidato_uuid=a.pessoa_uuid,1,0),
                       IIF(r.pessoa_uuid_publicado=a.pessoa_uuid,1,0), r.score_melhor,r.margem
                FROM identidade.reavaliacao_cpf_run t JOIN identidade.linkage_run l ON l.linkage_run_id=t.linkage_run_id
                JOIN identidade.linkage_resultado r ON r.linkage_run_id=l.linkage_run_id AND r.pessoa_observacao_id=t.observacao_vigente
                JOIN silver.pessoa_origem o ON o.pessoa_origem_id=t.pessoa_origem_id
                JOIN identidade.cpf_ancora a ON a.cpf='12345678909'
                JOIN ingestao.v9_fila_entrega q ON q.run_id=l.linkage_run_id AND LEN(q.indice_sha256)=64
                WHERE l.correlation_id=@delivery AND l.status='PUBLICADO' AND o.codigo_pessoa_origem='X';
                """;
            outcome.Parameters.AddWithValue("@delivery", delivery);
            await using (var row = await outcome.ExecuteReaderAsync(ct))
            {
                Assert.That(await row.ReadAsync(ct), Is.True, "CPF_D3_NO_PUBLISHED_DECISION");
                TestContext.Out.WriteLine($"CPF_D3_REAL status={row.GetString(0)} reason={row.GetValue(1)} thirdLeader={row.GetInt32(2)} thirdPublished={row.GetInt32(3)} posterior={row.GetValue(4)} margin={row.GetValue(5)}");
                Assert.That(row.GetString(0), Is.EqualTo("RESOLVIDO"));
                Assert.That(row.GetInt32(2), Is.EqualTo(1));
                Assert.That(row.GetInt32(3), Is.EqualTo(1));
                Assert.That(await row.ReadAsync(ct), Is.False);
            }
            await Expect(6, """
                SELECT COUNT(*) FROM identidade.pessoa_origem_progressiva p JOIN silver.pessoa_origem o ON o.pessoa_origem_id=p.pessoa_origem_id
                JOIN identidade.cpf_ancora a ON a.pessoa_uuid=p.canonical_uuid JOIN (VALUES
                    ('KEEP','11144477735'),('NEXT','52998224725'),('CORRECTED','52998224725'),
                    ('THIRD','12345678909'),('EXTERNAL','12345678909'),('X','12345678909')) truth(code,cpf)
                    ON truth.code=o.codigo_pessoa_origem AND truth.cpf=a.cpf;
                """, "Each external source and each anchor retains its individual destination");
            await Expect(1, "SELECT COUNT(*) FROM identidade.reavaliacao_cpf_run", "No cascade");
            await Expect(1, "SELECT COUNT(*) FROM identidade.v_desfecho_reavaliacao_cpf WHERE terceiro_vencedor=1 AND desfecho='TRANSFERENCIA'", "One real third winner and one transfer");
            await Expect(1, """
                SELECT COUNT(*) FROM silver.registro_observacao r JOIN gold.beneficio_concedido b ON b.registro_observacao_id=r.registro_observacao_id
                JOIN serving.registro_integrado f ON f.registro_observacao_id=r.registro_observacao_id AND f.pessoa_uuid=b.pessoa_uuid
                JOIN identidade.cpf_ancora a ON a.pessoa_uuid=f.pessoa_uuid
                WHERE r.codigo_registro_origem='D3-FATO-2' AND a.cpf='12345678909';
                """, "The transferred fact is visible under the correct CPF in Gold and Serving");
            await Expect(3, """
                SELECT COUNT(*) FROM identidade.cpf_ancora a JOIN gold.pessoa g ON g.pessoa_uuid=a.pessoa_uuid
                WHERE a.cpf IN ('11144477735','52998224725','12345678909') AND g.estado_identidade='REFERENCIA'
                  AND EXISTS (SELECT 1 FROM identidade.blocking_chave_v9 i
                              WHERE i.pessoa_uuid=a.pessoa_uuid AND i.vigencia_fim IS NULL);
                """, "All three anchored people remain active in Gold and the current index");
            await Execute(db, "EXEC identidade.sp_conferir_vinculo_vigente;");
        }
        finally { foreach (var (k, v) in previous) Environment.SetEnvironmentVariable(k, v); }
    }
}
