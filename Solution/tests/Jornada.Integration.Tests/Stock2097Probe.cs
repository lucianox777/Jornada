#if INCREMENTAL_RANK_PROBE
using System.Data;
using System.Security.Cryptography;
using System.Text.Json;
using Jornada.Linkage.Runner;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Configuration;

namespace Jornada.Tests.Integration;

/// <summary>Custody preparation only. Does not issue, consume, activate or publish.</summary>
internal static class Stock2097Probe
{
    internal static bool Accepted2099Custody =>
        Environment.GetEnvironmentVariable("JORNADA_E2E_ACCEPTED_2099") == "true"
        && Environment.GetEnvironmentVariable("GITHUB_ACTIONS") == "true"
        && Environment.GetEnvironmentVariable("RUNNER_ENVIRONMENT") == "github-hosted"
        && Environment.GetEnvironmentVariable("GITHUB_REPOSITORY") == "lucianox777/Jornada"
        && Environment.GetEnvironmentVariable("GITHUB_EVENT_NAME") == "workflow_dispatch"
        && Environment.GetEnvironmentVariable("GITHUB_REF") == "refs/heads/master"
        && Environment.GetEnvironmentVariable("GITHUB_REF_PROTECTED") == "true"
        && (Environment.GetEnvironmentVariable("JORNADA_P3_TARGET_ORDER"),
            Environment.GetEnvironmentVariable("JORNADA_E2E_ACCEPTED_PROFILE_MODE")) is ("none", "F1" or "V10") or ("accepted-40k", "SCALE40K");

    internal static bool Accepted40kCustody => Accepted2099Custody
        && Environment.GetEnvironmentVariable("JORNADA_P3_TARGET_ORDER") == "accepted-40k";

    internal static int MaximumCut => !Accepted40kCustody ? 16 :
        Environment.GetEnvironmentVariable("JORNADA_SCALE_CUTS") == "80" ? 80 : 32;

    internal static async Task DeriveEngineeringControl(string[] args)
    {
        // Test assembly only, never an operational loader/publication route.
        // This command admits exactly the already documented PUBLIC fixture.
        const string control = "eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09";
        if (!OperatingSystem.IsLinux() || args.Length is not (3 or 4) || args.Length == 4 && args[3] is not ("parent-first" or "child-only")
            || Environment.GetEnvironmentVariable("GITHUB_ACTIONS") is not null
            || Directory.Exists(args[2])) throw new InvalidDataException("STOCK2097_PUBLIC_CONTROL_ONLY");
        var parent = await V9ValidatedOperationalModelFile.ReadPinnedAsync(args[1]);
        if (parent.ContentSha256 != control) throw new InvalidDataException("STOCK2097_PUBLIC_CONTROL_ONLY");
        var child = V9Stock2097Snapshot.Derive(parent, control);
        Directory.CreateDirectory(args[2]);
        File.SetUnixFileMode(args[2], UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
        await File.WriteAllBytesAsync(Path.Combine(args[2], V9ValidatedOperationalModelFile.FileName(child.ContentSha256)), child.SerializeUtf8());
        await File.WriteAllBytesAsync(Path.Combine(args[2], "control-derivation.json"), JsonSerializer.SerializeToUtf8Bytes(new {
            scope = "PUBLIC_ENGINEERING_CONTROL_NOT_38", parent = control, child = child.ContentSha256,
            model = V9OperationalSqlModelConverter.ModelIdFromWinnerSha(child.ContentSha256), refitted = false, scientificValidation = false
        }));
        if (args.Length == 4)
        {
            var config = Host.CreateApplicationBuilder(Array.Empty<string>()).Configuration;
            if (!Guid.TryParse(Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT"), out var attempt))
                throw new InvalidDataException("STOCK2097_ATTEMPT_REQUIRED");
            await using var db = new SqlConnection(config.GetConnectionString("Jornada"));
            await db.OpenAsync();
            await V9ControlledDevSelection.VerifyDisposableAttemptDatabaseAsync(db, attempt, default);
            await V9DevDeliveryQueue.InstallAsync(db, attempt, default);
            var first = args[3] == "parent-first" ? parent : child;
            var second = args[3] == "parent-first" ? child : parent;
            await V9OperationalSqlModelConverter.MaterializeOnceAsync(db, first);
            try
            {
                await V9OperationalSqlModelConverter.MaterializeOnceAsync(db, second);
                throw new InvalidDataException("STOCK2097_SECOND_WINNER_WAS_NOT_REJECTED");
            }
            catch (InvalidDataException e) when (e.Message == "TEST SQL já tem modelo operacional; segundo vencedor proibido.") { }
            using var verify = new SqlCommand("""
                SELECT COUNT_BIG(*) FROM identidade.modelo_linkage_v9_operacional
                WHERE winner_snapshot_sha256=@sha AND status='TEST_ONLY'
                  AND (SELECT COUNT_BIG(*) FROM identidade.modelo_linkage_v9_operacional)=1
                  AND EXISTS(SELECT 1 FROM ingestao.v9_fila_cursor WHERE admitido=0 AND concluido=0)
                  AND NOT EXISTS(SELECT 1 FROM identidade.linkage_run)
                  AND NOT EXISTS(SELECT 1 FROM gold.pessoa);
                """, db);
            verify.Parameters.AddWithValue("@sha", first.ContentSha256);
            if ((long)(await verify.ExecuteScalarAsync())! != 1)
                throw new InvalidDataException("STOCK2097_BOOTSTRAP_CONTROL_FAILED");
            Console.WriteLine("STOCK2097_SINGLE_WINNER_QUEUE_CONTROL_PASS " + args[3]);
        }
        Console.WriteLine("STOCK2097_PUBLIC_CONTROL_DERIVED_NOT_AUTHORIZED");
    }

    internal static async Task Execute(string[] args)
    {
        var root = Environment.GetEnvironmentVariable("JORNADA_V9_E2E_PRIVATE_ROOT");
        if (!OperatingSystem.IsLinux() || args.Length != 2 || args[0] is not ("stock2097-derive" or "stock2097-install")
            || Environment.GetEnvironmentVariable("GITHUB_ACTIONS") != "true"
            || Environment.GetEnvironmentVariable("RUNNER_ENVIRONMENT") != "github-hosted"
            || (Environment.GetEnvironmentVariable("JORNADA_STOCK2097") != "true"
                && Environment.GetEnvironmentVariable("JORNADA_STOCK2099") != "true" && !Accepted2099Custody)
            || (Environment.GetEnvironmentVariable("JORNADA_P3_TARGET_ORDER") != "lower38-20k" && !Accepted2099Custody)
            || root is null || !Path.IsPathFullyQualified(root) || !Directory.Exists(root)
            || new DirectoryInfo(root).LinkTarget is not null)
            throw new InvalidDataException("STOCK2097_CUSTODY_ONLY");
        var directory = Path.GetFullPath(args[1]);
        if (directory != Path.Combine(root, "stock2097")) throw new InvalidDataException("STOCK2097_PRIVATE_PATH");
        var parent = await V9ValidatedOperationalModelFile.ReadPinnedAsync(Path.Combine(root, "selection",
            V9ValidatedOperationalModelFile.FileName(V9DevRunnerSetup.Campaign38Winner)));
        if (parent.ContentSha256 != V9DevRunnerSetup.Campaign38Winner) throw new InvalidDataException("STOCK2097_PARENT_NOT_38");
        if (args[0] == "stock2097-derive")
        {
            if (Directory.Exists(directory)) throw new InvalidDataException("STOCK2097_DERIVATION_ALREADY_EXISTS");
            Directory.CreateDirectory(directory);
            File.SetUnixFileMode(directory, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
            var child = V9Stock2097Snapshot.Derive(parent, parent.ContentSha256);
            var parameterReceipt = await File.ReadAllBytesAsync("docs/evidence/V9_Limiar_Inferior_38/calibrator-thresholds-v1.json");
            var configuration = V9Stock2097Configuration.Create(parent, child, parameterReceipt);
            await File.WriteAllBytesAsync(Path.Combine(directory, V9ValidatedOperationalModelFile.FileName(child.ContentSha256)), child.SerializeUtf8());
            await File.WriteAllBytesAsync(Path.Combine(directory, "stock2097-configuration.json"), configuration);
            await File.WriteAllBytesAsync(Path.Combine(directory, "derivation-receipt.json"), JsonSerializer.SerializeToUtf8Bytes(new {
                schema = V9Stock2097Snapshot.Policy, parentSha256 = parent.ContentSha256,
                winnerSha256 = child.ContentSha256, configurationSha256 = Convert.ToHexStringLower(SHA256.HashData(configuration)),
                parentPolicy = parent.Payload.UnpublishedTermPolicy.ToString(), derivedPolicy = child.Payload.UnpublishedTermPolicy.ToString(),
                child.Payload.ContextPopulation, child.Payload.UnpublishedOccurrenceCount,
                child.Payload.CandidateGrouping, fieldsChanged = new[] { "UnpublishedTermPolicy" },
                refitted = false, testOpened = false, activated = false, scientificVerification = "NAO_AVALIADO"
            }));
            Console.WriteLine("STOCK2097_POLICY_ONLY_DERIVATION_SEALED");
            return;
        }
        using var receipt = JsonDocument.Parse(await File.ReadAllBytesAsync(Path.Combine(directory, "derivation-receipt.json")));
        var derived = await V9ValidatedOperationalModelFile.ReadPinnedAsync(Path.Combine(directory,
            V9ValidatedOperationalModelFile.FileName(receipt.RootElement.GetProperty("winnerSha256").GetString()!)));
        V9Stock2097Snapshot.Verify(parent, derived);
        var config = Host.CreateApplicationBuilder(Array.Empty<string>()).Configuration;
        if (!Guid.TryParse(Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT"), out var attempt))
            throw new InvalidDataException("STOCK2097_ATTEMPT_REQUIRED");
        await using var db = new SqlConnection(config.GetConnectionString("Jornada"));
        await db.OpenAsync();
        await V9ControlledDevSelection.VerifyDisposableAttemptDatabaseAsync(db, attempt, default);
        // Administrative setup only. Reuse the canonical queue installer without
        // first materializing the parent: the converter still permits ONE winner.
        await InstallModel(db,parent,derived,attempt,config.GetValue("ProbabilisticLinkage:CommandTimeoutSeconds",900));
        Console.WriteLine("STOCK2097_DISPOSABLE_MODEL_REGISTERED_NOT_AUTHORIZED");
    }
    private static async Task InstallModel(SqlConnection db,V9FittedSnapshot parent,
        V9FittedSnapshot derived,Guid attempt,int timeout)
    {
        await V9DevDeliveryQueue.InstallAsync(db, attempt, default);
        var stored = await V9OperationalSqlModelConverter.MaterializeOnceAsync(db, derived);
        await V9DevRunnerSetup.InsertStock2097AnchorAsync(db, parent, derived);
        using var register = new SqlCommand("EXEC runner_dev.register_stock2097_model @attempt,@parent,@child,@model", db)
            { CommandTimeout = timeout };
        register.Parameters.AddWithValue("@attempt", attempt);
        register.Parameters.Add("@parent", SqlDbType.VarBinary, -1).Value = parent.SerializeUtf8();
        register.Parameters.Add("@child", SqlDbType.VarBinary, -1).Value = derived.SerializeUtf8();
        register.Parameters.AddWithValue("@model", stored.ModelId);
        await register.ExecuteNonQueryAsync();
    }

    internal static async Task Control2099(string[] args)
    {
        const string control="eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09";
        const string receipt="93bb45f3a68f47f05665ee03ba9158da59c7ae97ccd9db8baf0815bf0d241e3e";
        if(Environment.GetEnvironmentVariable("GITHUB_ACTIONS") is not null || args.Length!=2)
            throw new InvalidDataException("CPF2099_PUBLIC_ENGINEERING_ONLY");
        var root=Path.GetFullPath(args[1]);
        var parent=await V9ValidatedOperationalModelFile.ReadPinnedAsync(Path.Combine(root,control+".operational.json"));
        if(parent.ContentSha256!=control)throw new InvalidDataException("CPF2099_PUBLIC_ENGINEERING_ONLY");
        var child=V9Stock2097Snapshot.Derive(parent,control);
        // The SHIPPING runtime rejects this public control here. Only the
        // separately compiled, exact control-bound engineering tree can pass.
        V9Stock2097Configuration.VerifySnapshots(parent,child);
        var bytes=await File.ReadAllBytesAsync(Path.Combine(root,"engineering-threshold-receipt.json"));
        if(Convert.ToHexStringLower(SHA256.HashData(bytes))!=receipt)
            throw new InvalidDataException("CPF2099_ENGINEERING_RECEIPT");
        var configuration=V9Stock2097Configuration.Create(parent,child,bytes);
        if(args[0]=="stock2099-control-derive")
        {
            var target=Path.Combine(root,child.ContentSha256+".operational.json");
            if(File.Exists(target))throw new InvalidDataException("CPF2099_CONTROL_ALREADY_DERIVED");
            await File.WriteAllBytesAsync(target,child.SerializeUtf8());
            await File.WriteAllBytesAsync(Path.Combine(root,"stock2097-configuration.json"),configuration);
            await File.WriteAllBytesAsync(Path.Combine(root,"derivation-receipt.json"),JsonSerializer.SerializeToUtf8Bytes(new{
                scope="PUBLIC_CONTROL_NOT_38",parentSha256=control,winnerSha256=child.ContentSha256,
                configurationSha256=Convert.ToHexStringLower(SHA256.HashData(configuration)),
                fieldsChanged=new[]{"UnpublishedTermPolicy"},refitted=false,testOpened=false,scientificVerification="NAO_AVALIADO",
                child.Payload.CandidateGrouping}));
            Console.WriteLine("CPF2099_PUBLIC_CONTROL_DERIVED_NOT_CERTIFIED");return;
        }
        if(args[0]!="stock2099-control-install" || Directory.GetDirectories("/sys/class/net").Length!=1
            || Environment.GetEnvironmentVariable("JORNADA_RUNTIME_MODE")!="DEV"
            || Environment.GetEnvironmentVariable("DOTNET_ENVIRONMENT")!="Development")
            throw new InvalidDataException("CPF2099_PUBLIC_ENGINEERING_ONLY");
        var config=Host.CreateApplicationBuilder(Array.Empty<string>()).Configuration;
        var attempt=Guid.Parse(Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT")!);
        await using var db=new SqlConnection(config.GetConnectionString("Jornada"));await db.OpenAsync();
        await V9ControlledDevSelection.VerifyDisposableAttemptDatabaseAsync(db,attempt,default);
        try { await InstallModel(db,parent,child,attempt,900); }
        catch(SqlException error) when(error.Number==52970)
        {
            await using var diagnostic=new SqlCommand("""
                DECLARE @p varchar(max)=CONVERT(varchar(max),@parent) COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                        @d varchar(max)=CONVERT(varchar(max),@child) COLLATE Latin1_General_100_CI_AS_SC_UTF8;
                SELECT CASE WHEN HASHBYTES('SHA2_256',@parent)=@expected THEN 1 ELSE 0 END,
                  CASE WHEN OBJECT_DEFINITION(OBJECT_ID('runner_dev.register_stock2097_model')) LIKE '%eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09%' THEN 1 ELSE 0 END,
                  ISJSON(@p),ISJSON(@d),TRY_CONVERT(int,JSON_VALUE(@p,'$.UnpublishedTermPolicy')),
                  TRY_CONVERT(int,JSON_VALUE(@d,'$.UnpublishedTermPolicy')),
                  (SELECT COUNT(*) FROM OPENJSON(@p) a FULL JOIN OPENJSON(@d) b ON a.[key] COLLATE Latin1_General_100_BIN2=b.[key] COLLATE Latin1_General_100_BIN2
                   WHERE COALESCE(a.[key],b.[key])<>'UnpublishedTermPolicy' AND(a.[key] IS NULL OR b.[key] IS NULL OR a.type<>b.type OR COALESCE(a.value,N'') COLLATE Latin1_General_100_BIN2<>COALESCE(b.value,N'') COLLATE Latin1_General_100_BIN2)),
                  (SELECT COUNT(*) FROM identidade.modelo_linkage m JOIN identidade.modelo_linkage_v9_operacional o ON o.modelo_id=m.modelo_id
                   WHERE m.modelo_id=@model AND m.status='RASCUNHO' AND m.versao=9 AND m.snapshot_referencia=LOWER(CONVERT(char(64),HASHBYTES('SHA2_256',@child),2))
                    AND HASHBYTES('SHA2_256',o.payload_fitted)=HASHBYTES('SHA2_256',@child));
                """,db);
            diagnostic.Parameters.AddWithValue("@parent",parent.SerializeUtf8());diagnostic.Parameters.AddWithValue("@child",child.SerializeUtf8());
            diagnostic.Parameters.AddWithValue("@expected",Convert.FromHexString(control));
            diagnostic.Parameters.AddWithValue("@model",V9OperationalSqlModelConverter.ModelIdFromWinnerSha(child.ContentSha256));
            await using var row=await diagnostic.ExecuteReaderAsync();await row.ReadAsync();
            Console.WriteLine("CPF2099_CONTROL_REGISTER_DIAGNOSTIC "+JsonSerializer.Serialize(new{
                parentHash=row.GetInt32(0),procedurePinsControl=row.GetInt32(1),parentJson=row.GetInt32(2),childJson=row.GetInt32(3),
                parentPolicy=row.IsDBNull(4)?(int?)null:row.GetInt32(4),childPolicy=row.IsDBNull(5)?(int?)null:row.GetInt32(5),
                otherFieldDifferences=row.GetInt32(6),modelBinding=row.GetInt32(7)}));
            throw;
        }
        Console.WriteLine("CPF2099_PUBLIC_CONTROL_INSTALLED_NOT_AUTHORIZED");
    }

    internal static async Task Prepare2099Index()
    {
        if(Environment.GetEnvironmentVariable("JORNADA_RUNTIME_MODE")!="DEV"
            || Environment.GetEnvironmentVariable("DOTNET_ENVIRONMENT")!="Development"
            || !(Environment.GetEnvironmentVariable("JORNADA_STOCK2099")=="true" || Accepted2099Custody
                 || Environment.GetEnvironmentVariable("GITHUB_ACTIONS") is null
                    && Environment.GetEnvironmentVariable("JORNADA_ENGINEERING_STOCK2099")=="true"))
            throw new InvalidDataException("CPF2099_INDEX_ADMISSION");
        var config=Host.CreateApplicationBuilder(Array.Empty<string>()).Configuration;
        var attempt=Guid.Parse(Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT")!);
        var sql=new Jornada.Operational.Sql.OperationalSqlAdapter(config.GetConnectionString("Jornada")!);
        var boundary=await V9ControlledDevSelection.VerifyAsync(config,sql,attempt,default);
        if(boundary.Grant?.Stock2097!=true || !config.GetValue<bool>(V9BlockingMaintenanceGate.EnabledSetting))
            throw new InvalidDataException("CPF2099_INDEX_ADMISSION");
        var planner=V9FittedSnapshotExecutionRuntime.Load(boundary.Runtime.FrozenWinner.SerializeUtf8(),boundary.Runtime.WinnerSha256);
        await using var db=await sql.OpenAsync(default);
        await using var tx=(SqlTransaction)await db.BeginTransactionAsync(IsolationLevel.Snapshot);
        await Jornada.Operational.Sql.BlockingProjectionPersistence.InitializeOrVerifyPinnedV9Async(db,tx,
            "Development",true,attempt,planner.MaximumPrefixLength??throw new InvalidDataException("CPF2099_INDEX_PIN"),
            planner.ProjectionFingerprintSha256,default);
        await tx.CommitAsync();Console.WriteLine("CPF2099_INDEX_PREPARED");
    }

    internal static async Task Export2099(string[] args)
    {
        if(args.Length!=3 || !Guid.TryParse(args[1],out var delivery) || !int.TryParse(args[2],out var cut) || cut < 1 || cut > MaximumCut
            || !(Environment.GetEnvironmentVariable("JORNADA_STOCK2099")=="true" || Accepted2099Custody
                 || Environment.GetEnvironmentVariable("GITHUB_ACTIONS") is null && Environment.GetEnvironmentVariable("JORNADA_ENGINEERING_STOCK2099")=="true"))
            throw new InvalidDataException("CPF2099_EXPORT_SCOPE");
        var config=Host.CreateApplicationBuilder(Array.Empty<string>()).Configuration;
        var attempt=Guid.Parse(Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT")!);
        await using var db=new SqlConnection(config.GetConnectionString("Jornada"));await db.OpenAsync();
        await V9ControlledDevSelection.VerifyDisposableAttemptDatabaseAsync(db,attempt,default);
        var capture = args[0]=="fusion1931-cpf";
        if (capture && !Fusion1931Probe.Enabled) throw new InvalidDataException("FUSION1931_SCOPE");
        var selected = new Dictionary<long,(Guid,JsonElement)>();
        var frames = new List<(long Id,JsonElement Data,Guid? Target)>();
        var decisions=new List<object>();var origins=new List<object>();
        await using var command=new SqlCommand("""
            SELECT e.pessoa_observacao_id,g.codigo,s.codigo_pessoa_origem,s.versao_interna,
              e.proposed_uuid,a.pessoa_uuid,CONVERT(varchar(64),e.winner,2),CONVERT(varchar(64),e.configuration,2),
              e.raw_evidence,e.elapsed_ms
            FROM runner_dev.cpf2099_decision e JOIN silver.pessoa_observacao s ON s.pessoa_observacao_id=e.pessoa_observacao_id
            JOIN ref.gestor g ON g.gestor_id=s.gestor_id JOIN ingestao.lote l ON l.lote_id=s.lote_id
            LEFT JOIN identidade.cpf_ancora a ON a.cpf=s.cpf COLLATE Latin1_General_100_BIN2
            WHERE e.attempt=@attempt AND l.entrega_id=@delivery ORDER BY e.decision_id;
            SELECT DISTINCT s.pessoa_origem_id,g.codigo,s.codigo_pessoa_origem
            FROM silver.pessoa_observacao s JOIN ref.gestor g ON g.gestor_id=s.gestor_id
            WHERE s.pessoa_origem_id IS NOT NULL ORDER BY s.pessoa_origem_id;
            """,db){CommandTimeout=120};
        command.Parameters.AddWithValue("@attempt",attempt);command.Parameters.AddWithValue("@delivery",delivery);
        await using var reader=await command.ExecuteReaderAsync();
        while(await reader.ReadAsync())
        {
            using var evidence=JsonDocument.Parse(reader.GetString(8));
            if (capture && Decision1931.Enabled)
                frames.Add((reader.GetInt64(0),evidence.RootElement.Clone(),reader.IsDBNull(4)?null:reader.GetGuid(4)));
            if (capture && !reader.IsDBNull(4))
                selected.Add(reader.GetInt64(0),(reader.GetGuid(4),evidence.RootElement.Clone()));
            decisions.Add(new{observation=reader.GetInt64(0),manager=reader.GetString(1),source=reader.GetString(2),
                version=reader.GetInt32(3),proposed=reader.IsDBNull(4)?(Guid?)null:reader.GetGuid(4),
                anchor=reader.IsDBNull(5)?(Guid?)null:reader.GetGuid(5),winner=reader.GetString(6).ToLowerInvariant(),
                configuration=reader.GetString(7).ToLowerInvariant(),evidence=evidence.RootElement.Clone(),elapsedMs=reader.GetDouble(9)});
        }
        if(!await reader.NextResultAsync())throw new InvalidDataException("CPF2099_EXPORT_ORIGINS_MISSING");
        while(await reader.ReadAsync())origins.Add(new{id=reader.GetInt64(0),manager=reader.GetString(1),source=reader.GetString(2)});
        await reader.DisposeAsync();
        if (capture)
        {
            var selection = JsonSerializer.Deserialize<V9ConfiguredArtifactLoader.Selection>(
                File.ReadAllBytes(config["Linkage:V9SelectionFile"]!),JsonSerializerOptions.Web)!;
            var hash = selection.WinnerSha256;
            var model = V9FittedSnapshot.Load(await File.ReadAllBytesAsync(
                Path.Combine("/private/selection",hash+".operational.json")),hash);
            var probe = new Fusion1931Probe(model);
            Decision1931? anatomy = Decision1931.Enabled ? new(model) : null;
            if (anatomy!=null)
                foreach (var row in frames) anatomy.Cpf(row.Id,attempt,row.Data,row.Target);
            probe.Cpf(db,selected);
            await using var side = new FileStream($"/private/round-2/fusion-cpf-{cut}.json",FileMode.CreateNew);
            await JsonSerializer.SerializeAsync(side,new {attempt,delivery,cut,rows=probe.PrivateRows,anatomy=anatomy?.Rows});
            return;
        }
        command.CommandText="SELECT (SELECT COUNT_BIG(*) FROM ingestao.lote WHERE entrega_id=@delivery),(SELECT COUNT_BIG(*) FROM silver.pessoa_observacao s JOIN ingestao.lote l ON l.lote_id=s.lote_id WHERE l.entrega_id=@delivery AND s.cpf IS NOT NULL);";
        long lots,cpfVersions;
        await using(var counts=await command.ExecuteReaderAsync())
        {await counts.ReadAsync();lots=counts.GetInt64(0);cpfVersions=counts.GetInt64(1);}
        await using var file=new FileStream($"/private/round-2/cpf2099-{cut}.json",FileMode.CreateNew,FileAccess.Write);
        await JsonSerializer.SerializeAsync(file,new{schema="CPF2099_PRIVATE_CUT_V1",attempt,delivery,cut,lots,cpfVersions,decisions,origins});
        Console.WriteLine($"CPF2099_EXPORT_PASS rows={decisions.Count}");
    }

}
#endif
