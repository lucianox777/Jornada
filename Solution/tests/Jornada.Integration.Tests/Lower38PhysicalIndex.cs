#if LOWER38_PHYSICAL_FIXTURE
using System.Data;
using Jornada.Contracts;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

internal static class Lower38PhysicalIndex
{
    // Called only inside the offline SQL fixture. The launcher supplies its reviewed
    // publication batch on stdin. Do not accept a connection string or a server name.
    public static async Task Main(string[] args)
    {
        if (args is not [var attemptText, "promoted" or "unchanged" or "receipt-reader"] ||
            !Guid.TryParseExact(attemptText, "D", out var attempt))
            throw new ArgumentException("LOWER38_FIXTURE_ARGUMENTS");
        var expectNew = args[1] == "promoted";
        if (attempt == Guid.Empty || !Directory.Exists("/sys/class/net/lo") ||
            Directory.GetDirectories("/sys/class/net").Length != 1 ||
            Environment.GetEnvironmentVariable("LOWER38_FIXTURE") != attempt.ToString("D"))
            throw new InvalidOperationException("LOWER38_INDEX_ISOLATION");
        var options = new SqlConnectionStringBuilder
        {
            DataSource = "tcp:127.0.0.1,1433", InitialCatalog = $"JornadaV9Dev_{attempt:N}",
            Encrypt = SqlConnectionEncryptOption.Mandatory, ServerCertificate = "/tmp/lower38.pem",
            Pooling = false, UserID = "sa",
            Password = Environment.GetEnvironmentVariable("MSSQL_SA_PASSWORD")
        };
        using var db = new SqlConnection(options.ConnectionString);
        await db.OpenAsync();
        await V9DisposableAttemptDatabase.VerifyAsync(db, attempt, default);
        if (args[1] == "receipt-reader")
        {
            using var select = new SqlCommand("""
                SELECT CAST(1 AS bigint),CAST(1 AS bigint),NEWID(),N'ASSOCIACAO_EXISTENTE',
                       NEWID(),reason,N'RESOLVIDO',NEWID(),CAST(0.99 AS decimal(9,8)),
                       CAST(NULL AS uniqueidentifier),CAST(NULL AS decimal(9,8)),CAST(NULL AS decimal(18,8)),0
                FROM (VALUES (1,CAST(NULL AS nvarchar(120))), (2,N'CONTROLE')) t(ordinal,reason)
                ORDER BY ordinal
                """, db);
            using var rows = await select.ExecuteReaderAsync();
            foreach (var expected in new string?[] { null, "CONTROLE" })
            {
                if (!await rows.ReadAsync() || Lower38NativeProof.ReadOutcome(rows).Reason != expected)
                    throw new InvalidDataException("LOWER38_READER_REGRESSION");
            }
            if (await rows.ReadAsync()) throw new InvalidDataException("LOWER38_READER_CENSUS");
            Console.WriteLine("LOWER38_RECEIPT_READER_VERIFIED");
            return;
        }
        const int prefix = V9CalibrationBlockingProjection.DefaultMaximumPrefixLength;
        var fingerprint = V9CalibrationBlockingProjection.ComputeSchemaFingerprint(prefix);
        using var tx = (SqlTransaction)await db.BeginTransactionAsync(IsolationLevel.Serializable);
        await BlockingProjectionPersistence.InitializeOrVerifyPinnedV9Async(
            db, tx, "Development", true, attempt, prefix, fingerprint, default);
        using var publication = new SqlCommand(await Console.In.ReadToEndAsync(), db, tx);
        publication.CommandTimeout = 90;
        if (await publication.ExecuteScalarAsync() is not string input || input.Length != 64)
            throw new InvalidDataException("LOWER38_INDEX_INPUT");
        await BlockingProjectionPersistence.RefreshPinnedV9Async(
            db, tx, "Development", true, attempt, prefix, fingerprint, default);
        const string CountRows = """
            SELECT COUNT_BIG(*) FROM identidade.blocking_chave_v9 b
            JOIN identidade.pessoa_origem_progressiva p ON p.initial_uuid=b.pessoa_uuid
            JOIN silver.pessoa_origem o ON o.pessoa_origem_id=p.pessoa_origem_id
            WHERE o.codigo_pessoa_origem=N'LOWER38-PROBE' AND b.projection_fingerprint_sha256=@fingerprint;
            """;
        using var count = new SqlCommand(CountRows, db, tx);
        count.Parameters.Add("@fingerprint",SqlDbType.Char,64).Value=fingerprint;
        if (((long)(await count.ExecuteScalarAsync())! > 0) != expectNew)
            throw new InvalidDataException("LOWER38_INDEX_PUBLICATION");
        await tx.RollbackAsync();
        using var rollback = new SqlCommand("""
            SELECT (SELECT COUNT_BIG(*) FROM identidade.linkage_run WHERE solicitado_por='LOWER38')
                 + (SELECT COUNT_BIG(*) FROM identidade.blocking_chave_v9)
                 + (SELECT COUNT_BIG(*) FROM identidade.blocking_chave_v9_cobertura)
                 + (SELECT COUNT_BIG(*) FROM identidade.pessoa_origem_progressiva_evento
                    WHERE linkage_run_id='38990000-0000-4000-8000-000000000001');
            """, db);
        if ((long)(await rollback.ExecuteScalarAsync())! != 0)
            throw new InvalidDataException("LOWER38_INDEX_ROLLBACK");
        Console.WriteLine("LOWER38_OK " + input);
    }
}
#endif
