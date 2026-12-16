using System.Data;
using System.Data.Common;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Jornada.Contracts;
using Microsoft.Data.SqlClient;

namespace Jornada.Linkage.Runner;

/// <summary>
/// Snapshot-scoped candidate reads. Stream and independent COUNT_BIG/window
/// membership proof re-execute the unmodified planner union. Hydration reuses
/// only proven UUIDs, with exact set/state checks and immutable attributes.
/// </summary>
internal static class V9OperationalCandidateBatch
{
    internal sealed record Frame(V9OperationalCandidateRead.Receipt Evidence,
        IReadOnlyList<V9ControlledDevOperationalCandidateSource.GoldCandidate> Candidates);
    internal sealed record Batch(SqlCommand Command, string[] Queries);

    // Keep each sp_executesql parameter signature independent of neighboring
    // observations. Heterogeneous concatenated batches caused repeated SQL
    // compilations. Input reuse remains scoped to this single SNAPSHOT.
    internal const int MaximumRequestsPerCommand = 1;

    private sealed record RequestKey(IdentityObservation Scalar, string Attributes);

    internal static (IdentityObservation[] Unique, int[] Slots) DistinctRequests(
        IReadOnlyList<IdentityObservation> observations, CancellationToken ct)
    {
        var keys = new Dictionary<RequestKey,int>();
        var unique = new List<IdentityObservation>();
        var slots = new int[observations.Count];
        static void Part(StringBuilder key, string? value)
        {
            if (value is null) key.Append("N;");
            else key.Append(value.Length.ToString(System.Globalization.CultureInfo.InvariantCulture))
                    .Append(':').Append(value);
        }
        for (var i = 0; i < observations.Count; i++)
        {
            ct.ThrowIfCancellationRequested();
            var observation = observations[i];
            var attributes = observation.ResolutionAttributes?.ToArray();
            var frozen = observation with { ResolutionAttributes = attributes };
            var signature = new StringBuilder(attributes is null ? "N" : "A");
            if (attributes is not null)
                foreach (var attribute in attributes)
                {
                    signature.Append(attribute is null ? 'N' : 'A');
                    if (attribute is not null) { Part(signature,attribute.AttributeCode); Part(signature,attribute.Value); }
                }
            var key = new RequestKey(frozen with { ResolutionAttributes = null },signature.ToString());
            if (!keys.TryGetValue(key,out var slot))
            {
                slot = unique.Count;
                keys.Add(key,slot);
                unique.Add(frozen);
            }
            slots[i] = slot;
        }
        return (unique.ToArray(),slots);
    }

    // Candidate lookup equivalence is narrower than SQL semantic equivalence:
    // identical original SQL and every typed string binding in this snapshot.
    // Unknown CLR parameter kinds deliberately disable reuse.
    internal static string? LookupKey(string query,SqlCommand command)
    {
        var key=new StringBuilder();
        static void Part(StringBuilder target,string value) => target
            .Append(value.Length.ToString(System.Globalization.CultureInfo.InvariantCulture)).Append(':').Append(value);
        Part(key,query);
        key.Append(command.Parameters.Count.ToString(System.Globalization.CultureInfo.InvariantCulture)).Append(';');
        foreach (SqlParameter p in command.Parameters)
        {
            if (p.SqlDbType is not (SqlDbType.NVarChar or SqlDbType.VarChar or SqlDbType.NChar or SqlDbType.Char)
                || p.Direction!=ParameterDirection.Input || p.Offset!=0 || p.ForceColumnEncryption)
                return null;
            Part(key,p.ParameterName);
            Part(key,FormattableString.Invariant($"{(int)p.SqlDbType};{p.Size};{p.Precision};{p.Scale};{(int)p.Direction};{p.IsNullable};{p.LocaleId};{(int)p.CompareInfo}"));
            Part(key,p.TypeName);Part(key,p.UdtTypeName);
            if (p.Value is string text) { key.Append('S');Part(key,text); }
            else if (p.Value is null) key.Append('N');
            else if (p.Value is DBNull) key.Append('D');
            else return null;
        }
        return key.ToString();
    }

    internal static (IdentityObservation[] Unique,int[] Slots) DistinctLookupRequests(
        V9FittedSnapshotExecutionRuntime runtime,IReadOnlyList<IdentityObservation> observations,
        bool isolated,CancellationToken ct)
    {
        var keys=new Dictionary<string,int>(StringComparer.Ordinal);
        var unique=new List<IdentityObservation>();var slots=new int[observations.Count];
        for (var i=0;i<observations.Count;i++)
        {
            ct.ThrowIfCancellationRequested();using var command=new SqlCommand();
            var query=isolated?runtime.BuildIsolatedCandidateUuidQuery(command,observations[i]):
                runtime.BuildCandidateUuidQuery(command,observations[i],runtime.ProjectionSchemaVersion,
                    runtime.ProjectionFingerprintSha256);
            var key=LookupKey(query,command);
            if (key is not null && keys.TryGetValue(key,out var previous)) slots[i]=previous;
            else
            {
                slots[i]=unique.Count;if (key is not null) keys.Add(key,unique.Count);
                unique.Add(observations[i]);
            }
        }
        return (unique.ToArray(),slots);
    }

    // Reuse a verified frame only for identical typed lookup queries in this
    // read-only SNAPSHOT and pinned runtime. Raw observations are never replaced
    // in scoring/classification or their census. Every distinct lookup
    // still performs stream, independent COUNT_BIG and complete LEFT JOIN.
    // The reusable cache is discarded at return; observations and their original
    // membership receipts remain distinct entries in the caller's run census.
    internal static IAsyncEnumerable<Frame> ReadAsync(SqlConnection connection, SqlTransaction snapshot,
        V9FittedSnapshotExecutionRuntime runtime, IReadOnlyList<IdentityObservation> observations,
        int maximumCandidates, bool isolated, CancellationToken ct) =>
        ReadAsync(connection,snapshot,runtime,observations,maximumCandidates,isolated,null,ct);

    internal static IAsyncEnumerable<Frame> ReadAsync(SqlConnection connection, SqlTransaction snapshot,
        V9FittedSnapshotExecutionRuntime runtime, IReadOnlyList<IdentityObservation> observations,
        int maximumCandidates, bool isolated, Action<string>? diagnosticPhase, CancellationToken ct,
        bool forceOrder = false)
        => ReadCoreAsync(connection, snapshot, runtime, observations, maximumCandidates, isolated,
            diagnosticPhase, forceOrder, revalidateCpf2099: false, ct);

    // Only the first-CPF proposal can recheck its frozen SNAPSHOT read set
    // while holding the caller's canonical SERIALIZABLE publication transaction.
    // This is the SAME reader and independent verifier, never a weaker read mode.
    internal static IAsyncEnumerable<Frame> RevalidateCpf2099Async(SqlConnection connection, SqlTransaction transaction,
        V9FittedSnapshotExecutionRuntime runtime, IReadOnlyList<IdentityObservation> observations,
        int maximumCandidates, bool forceOrder, CancellationToken ct, Action<string>? diagnosticPhase = null) =>
        ReadCoreAsync(connection, transaction, runtime, observations, maximumCandidates, true, diagnosticPhase, forceOrder, revalidateCpf2099: true, ct);

    private static async IAsyncEnumerable<Frame> ReadCoreAsync(SqlConnection connection, SqlTransaction snapshot,
        V9FittedSnapshotExecutionRuntime runtime, IReadOnlyList<IdentityObservation> observations,
        int maximumCandidates, bool isolated, Action<string>? diagnosticPhase,
        bool forceOrder, bool revalidateCpf2099, [EnumeratorCancellation] CancellationToken ct)
    {
        if (connection.State != ConnectionState.Open || !ReferenceEquals(snapshot.Connection, connection)
            || snapshot.IsolationLevel != (revalidateCpf2099 ? IsolationLevel.Serializable : IsolationLevel.Snapshot))
            throw new InvalidOperationException("RUNNER_V9_OPERATIONAL_SNAPSHOT_REQUIRED");
        diagnosticPhase?.Invoke("read-gold-plan");
        var requests = DistinctRequests(observations,ct);
        var lookups=DistinctLookupRequests(runtime,requests.Unique,isolated,ct);
        var receipts = new List<V9OperationalCandidateRead.Receipt>(lookups.Unique.Length);
        await foreach (var receipt in ReadDistinctAsync(connection,snapshot,runtime,lookups.Unique,maximumCandidates,isolated,diagnosticPhase,forceOrder,revalidateCpf2099,ct))
            receipts.Add(receipt);
        if (receipts.Count != lookups.Unique.Length)
            throw new InvalidDataException("RUNNER_V9_CANDIDATE_RESULT_SET_MISMATCH");
        // The independent query has already checked the complete per-request
        // UUID set and server count. Hydrate each authenticated person once;
        // never derive the independent proof from this shared dictionary.
        diagnosticPhase?.Invoke("read-gold-hydrate");
        var people = await HydrateAsync(connection,snapshot,
            receipts.SelectMany(receipt => receipt.CandidateUuids).ToHashSet(),diagnosticPhase,ct);
        diagnosticPhase?.Invoke("read-gold-remount");
        var frames = receipts.Select(receipt => {
            var candidates = receipt.CandidateUuids.Select(id => people[id]).ToArray();
            V9ControlledDevOperationalCandidateSource.VerifyCanonicalCandidateMembership(receipt.CandidateUuids,candidates);
            return new Frame(receipt,Array.AsReadOnly(candidates));
        }).ToArray();
        foreach (var slot in requests.Slots)
        {
            ct.ThrowIfCancellationRequested();
            yield return frames[lookups.Slots[slot]];
        }
    }

    internal static Batch Build(SqlConnection connection, SqlTransaction? snapshot,
        V9FittedSnapshotExecutionRuntime runtime, IReadOnlyList<IdentityObservation> observations,
        int offset, bool isolated)
    {
        var command = new SqlCommand { Connection = connection, Transaction = snapshot, CommandTimeout = 0 };
        try
        {
            var queries = new List<string>();
            for (var i = offset; i < observations.Count && queries.Count < MaximumRequestsPerCommand; i++)
            {
                using var source = new SqlCommand();
                var query = isolated ? runtime.BuildIsolatedCandidateUuidQuery(source, observations[i])
                    : runtime.BuildCandidateUuidQuery(source, observations[i],
                        runtime.ProjectionSchemaVersion, runtime.ProjectionFingerprintSha256);
                // Split transport before the SQL Server parameter limit, never
                // truncate a candidate union or impose a new graph limit.
                if (queries.Count > 0 && command.Parameters.Count + source.Parameters.Count > 1800)
                    break;
                var names = source.Parameters.Cast<SqlParameter>().ToDictionary(p => p.ParameterName,
                    p => "@o" + queries.Count + "_" + p.ParameterName[1..], StringComparer.Ordinal);
                query = Regex.Replace(query, @"(?<![\w@])@[A-Za-z_][A-Za-z0-9_]*", token =>
                    names.TryGetValue(token.Value, out var name) ? name
                    : throw new InvalidDataException("RUNNER_V9_CANDIDATE_BATCH_PARAMETER"));
                while (source.Parameters.Count > 0)
                {
                    var parameter = source.Parameters[0];
                    source.Parameters.RemoveAt(0);
                    parameter.ParameterName = names[parameter.ParameterName];
                    command.Parameters.Add(parameter);
                }
                queries.Add(query);
            }
            return new Batch(command, queries.ToArray());
        }
        catch { command.Dispose(); throw; }
    }

    private static async IAsyncEnumerable<V9OperationalCandidateRead.Receipt> ReadDistinctAsync(SqlConnection connection, SqlTransaction snapshot,
        V9FittedSnapshotExecutionRuntime runtime, IReadOnlyList<IdentityObservation> observations,
        int maximumCandidates, bool isolated, Action<string>? diagnosticPhase, bool forceOrder, bool revalidateCpf2099,
        [EnumeratorCancellation] CancellationToken ct)
    {
        if (connection.State != ConnectionState.Open || !ReferenceEquals(snapshot.Connection, connection)
            || snapshot.IsolationLevel != (revalidateCpf2099 ? IsolationLevel.Serializable : IsolationLevel.Snapshot))
            throw new InvalidOperationException("RUNNER_V9_OPERATIONAL_SNAPSHOT_REQUIRED");
        for (var offset = 0; offset < observations.Count;)
        {
            ct.ThrowIfCancellationRequested();
            var batch = Build(connection, snapshot, runtime, observations, offset, isolated);
            await using var command = batch.Command;
            var evidence = new V9OperationalCandidateRead.Receipt[batch.Queries.Length];
            // Two independent SELECT statements in one RPC. The verifier still
            // re-executes the original union; no producer IDs or counts feed it.
            // One-request parameter signatures remain stable across neighbors.
            command.CommandText = BuildReadSql(batch.Queries, forceOrder);
            diagnosticPhase?.Invoke("read-gold-open");
            await using (var reader = await command.ExecuteReaderAsync(ct))
            {
                for (var i = 0; i < evidence.Length; i++)
                {
                    diagnosticPhase?.Invoke("read-gold-stream");
                    var ids = new List<Guid>();
                    var unique = new HashSet<Guid>();
                    using var sha = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
                    while (await reader.ReadAsync(ct))
                    {
                        ct.ThrowIfCancellationRequested();
                        if (reader.IsDBNull(0)) throw new InvalidDataException("RUNNER_V9_CANDIDATE_NULL_UUID");
                        var id = reader.GetGuid(0);
                        if (!unique.Add(id)) throw new InvalidDataException("RUNNER_V9_CANDIDATE_DUPLICATE");
                        if (ids.Count >= maximumCandidates)
                            throw new InvalidDataException("RUNNER_V9_DEV_CANDIDATE_GRAPH_TRUNCATED");
                        ids.Add(id);
                        sha.AppendData(Encoding.UTF8.GetBytes(id.ToString("D") + "\n"));
                    }
                    evidence[i] = new(ids.Count, Convert.ToHexStringLower(sha.GetHashAndReset()), ids.AsReadOnly());
                    diagnosticPhase?.Invoke("read-gold-independent");
                    await NextResult(reader,true,ct);
                    await VerifyIndependentAsync(reader,evidence[i],ct);
                    await NextResult(reader,i + 1 < evidence.Length,ct);
                }
            }
            foreach (var receipt in evidence) yield return receipt;
            offset += evidence.Length;
        }
    }

    internal static string BuildReadSql(IReadOnlyList<string> queries, bool forceOrder = false) =>
        string.Join("\n",queries.Select(query =>
            "SELECT g.pessoa_uuid FROM ("+query+") c INNER JOIN gold.pessoa g"+
            " ON g.pessoa_uuid=c.pessoa_uuid WHERE g.estado_identidade=N'REFERENCIA'"+
            " ORDER BY g.pessoa_uuid"+(forceOrder ? " OPTION(FORCE ORDER)" : "")+";\n"+"""
            SELECT verified.pessoa_uuid,
              COUNT_BIG(CASE WHEN verified.estado_identidade=N'REFERENCIA'
                             THEN verified.pessoa_uuid END) OVER(),verified.estado_identidade
            FROM (VALUES(1)) seed(n)
            LEFT JOIN (
              SELECT c.pessoa_uuid,g.estado_identidade FROM (
            """+query+"""
              ) c LEFT JOIN gold.pessoa g ON g.pessoa_uuid=c.pessoa_uuid
            ) verified ON 1=1 ORDER BY verified.pessoa_uuid
            """+(forceOrder ? " OPTION(FORCE ORDER)" : "")+";"));

    internal static async Task VerifyIndependentAsync(DbDataReader reader,
        V9OperationalCandidateRead.Receipt expected, CancellationToken ct)
    {
        if (expected.CandidateUuids.Count != expected.CandidateCount)
            throw new InvalidDataException("RUNNER_V9_CANDIDATE_COUNT_MISMATCH");
        var index = 0;
        var emptySentinel = false;
        while (await reader.ReadAsync(ct))
        {
            ct.ThrowIfCancellationRequested();
            if (reader.IsDBNull(1) || reader.GetInt64(1) != expected.CandidateCount)
                throw new InvalidDataException("RUNNER_V9_CANDIDATE_COUNT_MISMATCH");
            if (reader.IsDBNull(0))
            {
                if (expected.CandidateCount != 0 || emptySentinel || index != 0 || !reader.IsDBNull(2))
                    throw new InvalidDataException("RUNNER_V9_DEV_CANDIDATE_SET_MISMATCH");
                emptySentinel = true;
                continue;
            }
            if (reader.IsDBNull(2))
                throw new InvalidDataException("RUNNER_V9_DEV_GOLD_REFERENCE_MISSING");
            if (reader.GetString(2) != "REFERENCIA")
                throw new InvalidDataException("RUNNER_V9_DEV_GOLD_REFERENCE_STALE");
            var id = reader.GetGuid(0);
            if (id == Guid.Empty)
                throw new InvalidDataException("RUNNER_V9_DEV_GOLD_CANDIDATE_DUPLICATE");
            if (emptySentinel || index >= expected.CandidateCount || id != expected.CandidateUuids[index++])
                throw new InvalidDataException("RUNNER_V9_DEV_CANDIDATE_SET_MISMATCH");
        }
        if (index != expected.CandidateCount || (index == 0 && !emptySentinel))
            throw new InvalidDataException("RUNNER_V9_DEV_CANDIDATE_SET_MISMATCH");
    }

    private static async Task<IReadOnlyDictionary<Guid,V9ControlledDevOperationalCandidateSource.GoldCandidate>> HydrateAsync(
        SqlConnection connection, SqlTransaction snapshot, HashSet<Guid> ids, Action<string>? diagnosticPhase, CancellationToken ct)
    {
        var result = new Dictionary<Guid,V9ControlledDevOperationalCandidateSource.GoldCandidate>(ids.Count);
        if (ids.Count == 0) return result;
        await using var command = new SqlCommand("""
            SELECT requested.pessoa_uuid,g.nome_completo,g.data_nascimento,g.nome_mae,g.estado_identidade
            FROM OPENJSON(@ids) WITH(pessoa_uuid uniqueidentifier '$') requested
            LEFT JOIN gold.pessoa g ON g.pessoa_uuid=requested.pessoa_uuid
            ORDER BY requested.pessoa_uuid;
            """,connection,snapshot) { CommandTimeout=120 };
        command.Parameters.Add("@ids",SqlDbType.NVarChar,-1).Value=JsonSerializer.Serialize(ids);
        await using var reader = await command.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct))
        {
            if (reader.IsDBNull(0) || reader.IsDBNull(4))
                throw new InvalidDataException("RUNNER_V9_DEV_GOLD_REFERENCE_MISSING");
            var id=reader.GetGuid(0);
            if (id==Guid.Empty || !ids.Contains(id) || result.ContainsKey(id))
                throw new InvalidDataException("RUNNER_V9_DEV_GOLD_CANDIDATE_DUPLICATE");
            result.Add(id,V9ControlledDevOperationalCandidateSource.PreserveReferenceEvidence(id,reader.GetString(4),
                reader.IsDBNull(1)?null:reader.GetString(1),
                reader.IsDBNull(2)?null:DateOnly.FromDateTime(reader.GetDateTime(2)),
                reader.IsDBNull(3)?null:reader.GetString(3)));
        }
        diagnosticPhase?.Invoke("read-gold-membership-guard");
        if (result.Count!=ids.Count || await reader.NextResultAsync(ct))
            throw new InvalidDataException("RUNNER_V9_DEV_CANDIDATE_SET_MISMATCH");
        return result;
    }

    private static async Task NextResult(SqlDataReader reader, bool expected, CancellationToken ct)
    {
        if (await reader.NextResultAsync(ct) != expected)
            throw new InvalidDataException("RUNNER_V9_CANDIDATE_RESULT_SET_MISMATCH");
    }
}
