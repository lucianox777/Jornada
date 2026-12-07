#if INCREMENTAL_RANK_PROBE
using System.Security.Cryptography;
using System.Text.Json;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Configuration;

namespace Jornada.Tests.Integration;

internal static class IncrementalLocalRehearsal
{
    // The unpseudonymized input fingerprint is independent of the per-attempt transport key.
    private const string SourceFingerprint = "7F1800AEECD7FB4F8305749B1D8E89B88FCF218EFC039C060DE233F0586CB80C";

    internal static async Task VerifyAsync(IConfiguration config, Guid attempt, Guid delivery, int cut,
        bool measureBound, DirectoryInfo root)
    {
        string? Env(string key) => Environment.GetEnvironmentVariable(key);
        var paired = Env("JORNADA_PAIRED_PROCESSOR") == "true";
        var order = Env("JORNADA_INCREMENTAL_ORDER");
        var round = order switch { "A" => "1", "B" => "2", "C" => "3", _ => null };
        var manager = order switch { "A" => "SEHAB", "B" => "SMS", "C" => "SMADS", _ => null };
        var repeat = Env("JORNADA_LOCAL_REPEAT_1K") == "true";
        var factual = paired || repeat;
        var volume = factual ? 1000 : 10000;
        var expectedVersions = factual ? 2364 : 23367;
        if (Env("JORNADA_LOCAL_REHEARSAL_SEED") != "31709" || Env("JORNADA_HTTP_COHORT_SEED") != "31709"
            || Env("GITHUB_ACTIONS") != null || Env("GITHUB_REF") != null || Env("RUNNER_ENVIRONMENT") != null
            || round is null || Env("INCREMENTAL_ROUND") != round || factual && order != "A"
            || repeat && (paired || Env("JORNADA_P3_TARGET_ORDER") != "cpf-vigente" || Env("JORNADA_P3_CAUSAL") != "false")
            || order != "A" && (Env("JORNADA_P3_TARGET_ORDER") != order || Env("JORNADA_P3_CAUSAL") != "true")
            || Env("JORNADA_PAIRED_2011") != (paired ? "true" : "false") || Env("JORNADA_RANK_DIAGNOSTIC") != "false"
            || Env("JORNADA_ORDER_A_DIAGNOSTIC") != "false" || Env("JORNADA_E2E_HTTP_VOLUME_COUNT") != (factual ? "1000" : "10000")
            || Env("JORNADA_HTTP_COHORT_PROFILE") != "clean" || cut != 1 || measureBound
            || root.FullName != $"/private/round-{round}" || !root.Exists || root.LinkTarget != null || root.Parent!.LinkTarget != null
            || !OperatingSystem.IsLinux() || !Directory.GetDirectories("/sys/class/net").SequenceEqual(["/sys/class/net/lo"]))
            throw new InvalidOperationException("INCREMENTAL_LOCAL_REHEARSAL_SCOPE");

        var connection = new SqlConnectionStringBuilder(config.GetConnectionString("Jornada"));
        var database = "JornadaV9Dev_" + attempt.ToString("N");
        if (connection.DataSource != "127.0.0.1,1433" || connection.InitialCatalog != database
            || connection.FailoverPartner.Length != 0 || connection.AttachDBFilename.Length != 0
            || connection.TrustServerCertificate || connection.Encrypt != SqlConnectionEncryptOption.Mandatory
            || connection.ServerCertificate != $"/private/round-{round}/sql-server.pem")
            throw new InvalidOperationException("INCREMENTAL_LOCAL_REHEARSAL_DATABASE");

        const string fixture = "/private/fixture";
        using var preflight = JsonDocument.Parse(await File.ReadAllBytesAsync(Path.Combine(fixture, "delivery-preflight-receipt.json")));
        var input = preflight.RootElement;
        if (input.GetProperty("seed").GetInt32() != 31709 || input.GetProperty("sourceFingerprint").GetString() != SourceFingerprint
            || input.GetProperty("campaign38PopulationUsed").GetBoolean() || !input.GetProperty("independentGeneration").GetBoolean()
            || input.GetProperty("baseIdentities").GetInt32() != volume || input.GetProperty("sourceVersions").GetInt32() != expectedVersions)
            throw new InvalidDataException("INCREMENTAL_LOCAL_REHEARSAL_CORPUS");
        var wave = input.GetProperty("packagesByWave").EnumerateArray().Single(w => w.GetProperty("wave").GetInt32() == 1);
        var package = wave.GetProperty("packages").EnumerateArray().Single(p => p.GetProperty("manager").GetString() == manager);
        var filename = package.GetProperty("fileName").GetString();
        if (string.IsNullOrEmpty(filename) || Path.GetFileName(filename) != filename)
            throw new InvalidDataException("INCREMENTAL_LOCAL_REHEARSAL_PACKAGE");
        using var stream = File.OpenRead(Path.Combine(fixture, "ingestion", "wave-01", "delivery", filename));
        var sha = Convert.ToHexString(await SHA256.HashDataAsync(stream));
        if (!sha.Equals(package.GetProperty("zipSha256").GetString(), StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException("INCREMENTAL_LOCAL_REHEARSAL_PACKAGE");

        await using var db = new SqlConnection(connection.ConnectionString);
        await db.OpenAsync();
        await using var cmd = db.CreateCommand();
        cmd.CommandText = """
            SELECT COUNT_BIG(*) FROM ingestao.v9_fila_cursor c
            JOIN ingestao.v9_fila_entrega q ON q.ordinal=1
            JOIN ingestao.entrega e ON e.entrega_id=q.entrega_id
            JOIN ref.gestor g ON g.gestor_id=e.gestor_id
            WHERE DB_NAME()=@database AND c.admitido=1 AND c.concluido=0 AND q.entrega_id=@delivery
              AND e.status='PROCESSADA' AND g.codigo=@manager AND UPPER(e.payload_sha256) COLLATE Latin1_General_100_BIN2=@sha
              AND EXISTS (SELECT 1 FROM sys.extended_properties WHERE class=0 AND name='Jornada.V9.DevAttempt'
                  AND TRY_CONVERT(uniqueidentifier,CONVERT(nvarchar(40),value))=@attempt)
              AND EXISTS (SELECT 1 FROM sys.extended_properties WHERE class=0 AND name='Jornada.EnvironmentProfile'
                  AND CONVERT(nvarchar(40),value)='Development')
            """;
        cmd.Parameters.AddWithValue("@manager", manager!);
        cmd.Parameters.AddWithValue("@database", database);
        cmd.Parameters.AddWithValue("@delivery", delivery);
        cmd.Parameters.AddWithValue("@attempt", attempt);
        cmd.Parameters.AddWithValue("@sha", sha);
        if (!Equals(await cmd.ExecuteScalarAsync(), 1L))
            throw new InvalidDataException("INCREMENTAL_LOCAL_REHEARSAL_HEAD");
    }
}
#endif
