using System.Data;
using System.Diagnostics;
using System.Globalization;
using System.Reflection;
using System.Text.Json;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Unit;

[TestFixture, Category("SQLSmoke")]
public sealed class BlockingProjectionDigestSqlEngineeringTests
{
    [Test]
    public async Task Original_SQL_digest_and_stream_match_at_progressive_synthetic_key_counts()
    {
        var source=Environment.GetEnvironmentVariable("JORNADA_V9_FULL_SCHEMA_NONPUBLISH_SQL");
        var database=Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT_DB");
        const string prefix="JornadaV9Dev_";
        if (string.IsNullOrWhiteSpace(source) || database is null || !database.StartsWith(prefix,StringComparison.Ordinal)
            || !Guid.TryParseExact(database[prefix.Length..],"N",out var attempt) || attempt==Guid.Empty)
            throw new InvalidOperationException("RUNNER_V9_DEV_SQL_MUST_BE_DISPOSABLE");
        var config=new SqlConnectionStringBuilder(source) { InitialCatalog=database };
        await using var db=new SqlConnection(config.ConnectionString);await db.OpenAsync();
        await V9DisposableAttemptDatabase.VerifyAsync(db,attempt,default);
        var hash=typeof(BlockingProjectionPersistence).GetMethod("HashSqlJsonUtf16Async",
            BindingFlags.NonPublic|BindingFlags.Static)!;
        const string payload="""
            SELECT blocking_chave_id,pessoa_uuid,normalizacao_versao,projection_schema_version,
              projection_fingerprint_sha256,atributo,valor_normalizado,semantica_temporal,
              vigencia_inicio,vigencia_fim,gerado_em
            FROM #digest_engineering ORDER BY blocking_chave_id FOR JSON PATH,INCLUDE_NULL_VALUES
            """;
        await using (var setup=new SqlCommand("""
            CREATE TABLE #digest_engineering(
              blocking_chave_id bigint NOT NULL PRIMARY KEY,pessoa_uuid uniqueidentifier NOT NULL,
              normalizacao_versao nvarchar(80) NOT NULL,projection_schema_version nvarchar(120) NOT NULL,
              projection_fingerprint_sha256 char(64) NOT NULL,atributo nvarchar(80) NOT NULL,
              valor_normalizado nvarchar(500) NOT NULL,semantica_temporal nvarchar(30) NOT NULL,
              vigencia_inicio datetimeoffset(7) NOT NULL,vigencia_fim datetimeoffset(7) NULL,
              gerado_em datetimeoffset(7) NOT NULL);
            """,db)) await setup.ExecuteNonQueryAsync();
        async Task<string> Original()
        {
            await using var command=new SqlCommand("SELECT CONVERT(char(64),HASHBYTES('SHA2_256',COALESCE(("+
                payload+"),N'[]')),2);",db) { CommandTimeout=120 };
            return (string)(await command.ExecuteScalarAsync())!;
        }
        async Task<string> Stream()
        {
            await using var command=new SqlCommand(payload,db) { CommandTimeout=120 };
            await using var reader=await command.ExecuteReaderAsync(CommandBehavior.SequentialAccess);
            return await (Task<string>)hash.Invoke(null,[reader,CancellationToken.None])!;
        }
        async Task<(long Reads,long CpuMs)> Session()
        {
            await using var command=new SqlCommand("SELECT logical_reads,cpu_time FROM sys.dm_exec_sessions WHERE session_id=@@SPID;",db);
            await using var row=await command.ExecuteReaderAsync();Assert.That(await row.ReadAsync(),Is.True);
            return (Convert.ToInt64(row.GetValue(0),CultureInfo.InvariantCulture),Convert.ToInt64(row.GetValue(1),CultureInfo.InvariantCulture));
        }
        var started=Stopwatch.StartNew();var results=new List<object>();
        // Synthetic KEY rows, not people, versions or a scientific population.
        // Same rows for both methods; fixed sizes and alternating timing order.
        foreach (var count in new[]{0,1000,4000,16000,64000,128000})
        {
            await using (var fill=new SqlCommand("""
                TRUNCATE TABLE #digest_engineering;
                WITH numbers AS (
                  SELECT TOP(@rows) CONVERT(bigint,ROW_NUMBER() OVER(ORDER BY a.object_id,b.object_id)) n
                  FROM sys.all_objects a CROSS JOIN sys.all_objects b)
                INSERT #digest_engineering
                SELECT n,CONVERT(uniqueidentifier,CONVERT(binary(16),HASHBYTES('SHA2_256',CONVERT(varbinary(8),n)))),
                  @normalization,@schema,REPLICATE('a',64),N'name_prefix_4',
                  CASE n%3 WHEN 0 THEN @unicode
                    WHEN 1 THEN N'ASPAS"BARRA\'+NCHAR(10) ELSE N'ALFA' END,
                  N'VERSIONED_ALIAS',
                  DATEADD(second,CONVERT(int,n%86400),CONVERT(datetimeoffset(7),'2026-12-01T00:00:00.1234567+03:00')),
                  CASE WHEN n%3=0 THEN CONVERT(datetimeoffset(7),'2026-12-02T00:00:00.7654321-03:00') END,
                  CONVERT(datetimeoffset(7),'2026-12-03T00:00:00.1234567+00:00') FROM numbers;
                """,db) { CommandTimeout=120 })
            {
                fill.Parameters.Add("@rows",SqlDbType.Int).Value=count;
                fill.Parameters.Add("@unicode",SqlDbType.NVarChar,500).Value="Á東京😀";
                fill.Parameters.Add("@normalization",SqlDbType.NVarChar,80).Value=Jornada.Contracts.IdentityComparison.NormalizationVersion;
                fill.Parameters.Add("@schema",SqlDbType.NVarChar,120).Value=Jornada.Contracts.V9CalibrationBlockingProjection.SchemaVersion;
                await fill.ExecuteNonQueryAsync();
            }
            long jsonBytes;
            await using (var size=new SqlCommand("SELECT DATALENGTH(COALESCE(("+payload+"),N'[]'));",db)
                { CommandTimeout=120 }) jsonBytes=Convert.ToInt64(await size.ExecuteScalarAsync(),CultureInfo.InvariantCulture);
            var expected=await Original();Assert.That(await Stream(),Is.EqualTo(expected)); // warm both
            var originalSeconds=new List<double>();var streamSeconds=new List<double>();
            var originalReads=new List<long>();var streamReads=new List<long>();
            var originalSqlCpuMs=new List<long>();var streamSqlCpuMs=new List<long>();
            var originalClientCpuSeconds=new List<double>();var streamClientCpuSeconds=new List<double>();
            for (var repetition=0;repetition<3;repetition++)
                foreach (var stream in repetition%2==0?new[]{false,true}:new[]{true,false})
                {
                    var before=await Session();using var process=Process.GetCurrentProcess();
                    var clientBefore=process.TotalProcessorTime;
                    var clock=Stopwatch.StartNew();var actual=stream?await Stream():await Original();
                    var elapsed=clock.Elapsed.TotalSeconds;var clientSeconds=(process.TotalProcessorTime-clientBefore).TotalSeconds;
                    var after=await Session();Assert.That(actual,Is.EqualTo(expected));
                    Assert.That(after.Reads,Is.GreaterThanOrEqualTo(before.Reads));
                    Assert.That(after.CpuMs,Is.GreaterThanOrEqualTo(before.CpuMs));
                    (stream?streamSeconds:originalSeconds).Add(elapsed);
                    (stream?streamReads:originalReads).Add(after.Reads-before.Reads);
                    (stream?streamSqlCpuMs:originalSqlCpuMs).Add(after.CpuMs-before.CpuMs);
                    (stream?streamClientCpuSeconds:originalClientCpuSeconds).Add(clientSeconds);
                }
            results.Add(new { keyRows=count,jsonBytes,sha256=expected,originalSeconds,streamSeconds,
                originalReads,streamReads,originalSqlCpuMs,streamSqlCpuMs,originalClientCpuSeconds,streamClientCpuSeconds });
        }
        // Store an unpaired UTF-16 code unit in SQL without allowing a client
        // encoder to replace it first. Compare actual FOR JSON/TDS behavior,
        // independently of the char[] unit double.
        await using (var invalid=new SqlCommand("""
            DELETE FROM #digest_engineering WHERE blocking_chave_id<>1;
            UPDATE #digest_engineering SET valor_normalizado=CONVERT(nvarchar(1),0x00D8);
            """,db)) await invalid.ExecuteNonQueryAsync();
        var unpairedSqlHash=await Original();
        Assert.That(await Stream(),Is.EqualTo(unpairedSqlHash));
        var report=new { scope="ENGINEERING_B_SQL_JSON_KEYS_NOT_POPULATION_OR_SCIENTIFIC_ACCEPTANCE",
            measurementAP5Seconds=0,elapsedSeconds=started.Elapsed.TotalSeconds,unpairedSqlHash,results };
        var output=Environment.GetEnvironmentVariable("JORNADA_V9_GOLD_PR1_OUTPUT");
        if (!string.IsNullOrWhiteSpace(output))
        {
            Directory.CreateDirectory(output);await File.WriteAllTextAsync(Path.Combine(output,"json-digest-engineering.json"),
                JsonSerializer.Serialize(report));
        }
        Console.WriteLine("V9_JSON_DIGEST_ENGINEERING_PASS "+JsonSerializer.Serialize(report));
    }
}
