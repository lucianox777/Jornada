#if INCREMENTAL_RANK_PROBE
using System.Data;
using System.Security.Cryptography;
using System.Text.Json;
using Jornada.Linkage.Runner;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Configuration;

namespace Jornada.Tests.Integration;

/// <summary>Custody preparation only. Does not issue, consume, activate or publish.</summary>
internal static class Stock2097Probe
{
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
            || Environment.GetEnvironmentVariable("JORNADA_STOCK2097") != "true"
            || Environment.GetEnvironmentVariable("JORNADA_P3_TARGET_ORDER") != "lower38-20k"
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
        await V9DevDeliveryQueue.InstallAsync(db, attempt, default);
        var stored = await V9OperationalSqlModelConverter.MaterializeOnceAsync(db, derived);
        await V9DevRunnerSetup.InsertStock2097AnchorAsync(db, parent, derived);
        using var register = new SqlCommand("EXEC runner_dev.register_stock2097_model @attempt,@parent,@child,@model", db)
            { CommandTimeout = config.GetValue("ProbabilisticLinkage:CommandTimeoutSeconds", 900) };
        register.Parameters.AddWithValue("@attempt", attempt);
        register.Parameters.Add("@parent", SqlDbType.VarBinary, -1).Value = parent.SerializeUtf8();
        register.Parameters.Add("@child", SqlDbType.VarBinary, -1).Value = derived.SerializeUtf8();
        register.Parameters.AddWithValue("@model", stored.ModelId);
        await register.ExecuteNonQueryAsync();
        Console.WriteLine("STOCK2097_DISPOSABLE_MODEL_REGISTERED_NOT_AUTHORIZED");
    }
}
#endif
