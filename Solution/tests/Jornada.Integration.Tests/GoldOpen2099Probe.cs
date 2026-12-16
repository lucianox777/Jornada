#if INCREMENTAL_RANK_PROBE
using System.Security.Cryptography;
using System.Data;
using System.Diagnostics;
using Jornada.Operational.Sql;
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Runner;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

// Exports only fixed public engineering queries; no scientific model or SQL session.
internal static class GoldOpen2099Probe
{
    private static readonly JsonSerializerOptions JsonOptions = new() { WriteIndented = true };
    internal static async Task ProfileReaderAsync(string[] args)
    {
        const string control = "eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09";
        if (args.Length != 2 || Environment.GetEnvironmentVariable("GITHUB_ACTIONS") is not null
            || !Guid.TryParse(Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT"),out var attempt))
            throw new InvalidOperationException("GOLD2099_LOCAL_ENGINEERING_ONLY");
        var bytes=await File.ReadAllBytesAsync(args[1]);
        if(Convert.ToHexStringLower(SHA256.HashData(bytes))!=control)
            throw new InvalidDataException("GOLD2099_PUBLIC_CONTROL_REQUIRED");
        var runtime=V9FittedSnapshotExecutionRuntime.Load(bytes,control);
        await using var db=new SqlConnection(Environment.GetEnvironmentVariable("JORNADA_TEST_SQL_CONNECTION"));
        await db.OpenAsync();await V9DisposableAttemptDatabase.VerifyAsync(db,attempt,default);
        await using var tx=(SqlTransaction)await db.BeginTransactionAsync(IsolationLevel.Snapshot);
        var observations=new[]{"ANA PAULA SILVA","JOAO COSTA","NOME INEDITO ENGENHARIA"}
            .Concat(Enumerable.Range(0,37).Select(i=>"A"+i.ToString("D3",System.Globalization.CultureInfo.InvariantCulture)+" ENGINEERING"))
            .Select(name=>new IdentityObservation(null,"SEM_CPF",name,new DateOnly(1990,1,1),"MARIA SILVA")).ToArray();
        const string stateSql="""
            SELECT CONVERT(varchar(64),HASHBYTES('SHA2_256',CONCAT(
             (SELECT * FROM gold.pessoa ORDER BY pessoa_uuid FOR JSON PATH,INCLUDE_NULL_VALUES),N'|',
             (SELECT * FROM identidade.blocking_chave_v9 ORDER BY blocking_chave_id FOR JSON PATH,INCLUDE_NULL_VALUES),N'|',
             (SELECT * FROM identidade.blocking_chave_v9_cobertura ORDER BY normalizacao_versao,projection_schema_version,projection_fingerprint_sha256 FOR JSON PATH,INCLUDE_NULL_VALUES))),2);
            """;
        async Task<string> State()
        {
            await using var command=new SqlCommand(stateSql,db,tx){CommandTimeout=120};
            return (string)(await command.ExecuteScalarAsync())!;
        }
        await using var optionsCommand=new SqlCommand("SELECT CONVERT(int,SESSIONPROPERTY('ARITHABORT'));",db,tx);
        var arithmeticAbort=Convert.ToInt32(await optionsCommand.ExecuteScalarAsync(),System.Globalization.CultureInfo.InvariantCulture);
        var before=await State();var records=new List<object>();
        List<V9OperationalCandidateBatch.Frame>? reference=null;
        foreach(var forceOrder in new[]{false,true,false,true,false})
        {
            var phases=new Dictionary<string,int>(StringComparer.Ordinal);
            var started=Stopwatch.StartNew();var frames=new List<V9OperationalCandidateBatch.Frame>();
            var durations=new Dictionary<string,double>(StringComparer.Ordinal);
            var previousPhase="unobserved";var previousTime=0d;
            void Phase(string next)
            {
                var now=started.Elapsed.TotalSeconds;
                durations[previousPhase]=durations.GetValueOrDefault(previousPhase)+now-previousTime;
                previousTime=now;previousPhase=next;
                phases[next]=phases.GetValueOrDefault(next)+1;
            }
            await foreach(var frame in V9OperationalCandidateBatch.ReadAsync(db,tx,runtime,
                observations,100000,true,Phase,default,forceOrder:forceOrder))frames.Add(frame);
            Phase("complete");
            var elapsed=previousTime;
            if(reference is null)reference=frames;
            if(frames.Count!=observations.Length || frames.Count!=reference.Count || await State()!=before)
                throw new InvalidDataException("GOLD2099_CANONICAL_DIFFERENCE_STOP");
            for(var i=0;i<frames.Count;i++)
                if(frames[i].Evidence.CandidateCount!=reference[i].Evidence.CandidateCount
                    || frames[i].Evidence.CanonicalUuidsSha256!=reference[i].Evidence.CanonicalUuidsSha256
                    || !frames[i].Evidence.CandidateUuids.SequenceEqual(reference[i].Evidence.CandidateUuids)
                    || !frames[i].Candidates.SequenceEqual(reference[i].Candidates))
                    throw new InvalidDataException("GOLD2099_CANONICAL_DIFFERENCE_STOP");
            records.Add(new{forceOrder,seconds=elapsed,observations=frames.Count,
                candidateIncidences=frames.Sum(f=>f.Evidence.CandidateCount),phases,phaseSeconds=durations,canonicalUnchanged=true});
        }
        await tx.RollbackAsync();
        Console.WriteLine(JsonSerializer.Serialize(new{scope="ENGINEERING_B_REAL_READER_PUBLIC_CONTROL",stateSha256=before,arithmeticAbort,records},JsonOptions));
    }

    internal static async Task ExportAsync(string[] args)
    {
        const string control = "eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09";
        if (args.Length != 3 || Environment.GetEnvironmentVariable("GITHUB_ACTIONS") is not null)
            throw new InvalidOperationException("GOLD2099_LOCAL_ENGINEERING_ONLY");
        var bytes = await File.ReadAllBytesAsync(args[1]);
        if (Convert.ToHexStringLower(SHA256.HashData(bytes)) != control)
            throw new InvalidDataException("GOLD2099_PUBLIC_CONTROL_REQUIRED");
        var runtime = V9FittedSnapshotExecutionRuntime.Load(bytes, control);
        var cases = new List<object>();
        foreach (var name in new[] { "ANA PAULA SILVA", "JOAO COSTA", "NOME INEDITO ENGENHARIA" })
        {
            var observation = new IdentityObservation(null, "SEM_CPF", name,
                new DateOnly(1990, 1, 1), "MARIA SILVA");
            using var connection = new SqlConnection();
            var batch = V9OperationalCandidateBatch.Build(connection, null, runtime, [observation], 0, true);
            using var command = batch.Command;
            cases.Add(new
            {
                name, union = batch.Queries.Single(), sql = V9OperationalCandidateBatch.BuildReadSql(batch.Queries),
                parameters = command.Parameters.Cast<SqlParameter>().Select(p => new
                    { name = p.ParameterName, type = p.SqlDbType.ToString(), size = p.Size, value = p.Value }).ToArray()
            });
        }
        await File.WriteAllTextAsync(args[2], JsonSerializer.Serialize(new
        {
            scope = "ENGINEERING_B_PUBLIC_CONTROL_SQL_ONLY", winner = control,
            runtime.ProjectionSchemaVersion, runtime.ProjectionFingerprintSha256, cases
        }, JsonOptions));
        Console.WriteLine("GOLD2099_PUBLIC_QUERY_EXPORT_PASS");
    }
}
#endif
