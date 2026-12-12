using System.Data;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using Jornada.Contracts;
using Microsoft.Data.SqlClient;

namespace Jornada.Linkage.Runner;

/// <summary>
/// Batches transport only. UUID stream, independent COUNT_BIG and full LEFT JOIN
/// hydration still re-execute the unmodified planner query under one SNAPSHOT.
/// No candidate result, count or membership proof is shared between queries.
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

    // Reuse a fully verified immutable frame ONLY for bit-identical inputs in
    // this one read-only SNAPSHOT and pinned runtime. Every distinct request
    // still performs stream, independent COUNT_BIG and complete LEFT JOIN.
    // The reusable cache is discarded at return; observations and their original
    // membership receipts remain distinct entries in the caller's run census.
    internal static async IAsyncEnumerable<Frame> ReadAsync(SqlConnection connection, SqlTransaction snapshot,
        V9FittedSnapshotExecutionRuntime runtime, IReadOnlyList<IdentityObservation> observations,
        int maximumCandidates, bool isolated, [EnumeratorCancellation] CancellationToken ct)
    {
        if (connection.State != ConnectionState.Open || !ReferenceEquals(snapshot.Connection, connection)
            || snapshot.IsolationLevel != IsolationLevel.Snapshot)
            throw new InvalidOperationException("RUNNER_V9_OPERATIONAL_SNAPSHOT_REQUIRED");
        var requests = DistinctRequests(observations,ct);
        var frames = new List<Frame>(requests.Unique.Length);
        await foreach (var frame in ReadDistinctAsync(connection,snapshot,runtime,requests.Unique,maximumCandidates,isolated,ct))
            frames.Add(frame);
        if (frames.Count != requests.Unique.Length)
            throw new InvalidDataException("RUNNER_V9_CANDIDATE_RESULT_SET_MISMATCH");
        foreach (var slot in requests.Slots)
        {
            ct.ThrowIfCancellationRequested();
            yield return frames[slot];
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

    private static async IAsyncEnumerable<Frame> ReadDistinctAsync(SqlConnection connection, SqlTransaction snapshot,
        V9FittedSnapshotExecutionRuntime runtime, IReadOnlyList<IdentityObservation> observations,
        int maximumCandidates, bool isolated, [EnumeratorCancellation] CancellationToken ct)
    {
        if (connection.State != ConnectionState.Open || !ReferenceEquals(snapshot.Connection, connection)
            || snapshot.IsolationLevel != IsolationLevel.Snapshot)
            throw new InvalidOperationException("RUNNER_V9_OPERATIONAL_SNAPSHOT_REQUIRED");
        for (var offset = 0; offset < observations.Count;)
        {
            ct.ThrowIfCancellationRequested();
            var batch = Build(connection, snapshot, runtime, observations, offset, isolated);
            await using var command = batch.Command;
            var evidence = new V9OperationalCandidateRead.Receipt[batch.Queries.Length];
            string Reference(string query) => " FROM (" + query + ") c INNER JOIN gold.pessoa g" +
                " ON g.pessoa_uuid=c.pessoa_uuid WHERE g.estado_identidade=N'REFERENCIA'";
            command.CommandText = string.Join("\n", batch.Queries.Select(query =>
                "SELECT g.pessoa_uuid" + Reference(query) + " ORDER BY g.pessoa_uuid;"));
            await using (var reader = await command.ExecuteReaderAsync(ct))
            {
                for (var i = 0; i < evidence.Length; i++)
                {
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
                    await NextResult(reader, i + 1 < evidence.Length, ct);
                }
            }
            // Independent evaluation of every complete union, not a count of
            // the streamed list or a cached relation populated by that reader.
            command.CommandText = string.Join("\n", batch.Queries.Select(query =>
                "SELECT COUNT_BIG(*) FROM (SELECT g.pessoa_uuid" + Reference(query) + ") all_candidates;"));
            await using (var reader = await command.ExecuteReaderAsync(ct))
            {
                for (var i = 0; i < evidence.Length; i++)
                {
                    if (!await reader.ReadAsync(ct) || reader.IsDBNull(0)
                        || reader.GetInt64(0) != evidence[i].CandidateCount || await reader.ReadAsync(ct))
                        throw new InvalidDataException("RUNNER_V9_CANDIDATE_COUNT_MISMATCH");
                    if (evidence[i].CandidateCount > maximumCandidates)
                        throw new InvalidDataException("RUNNER_V9_DEV_CANDIDATE_GRAPH_TRUNCATED");
                    await NextResult(reader, i + 1 < evidence.Length, ct);
                }
            }
            command.CommandTimeout = 120;
            command.CommandText = string.Join("\n", batch.Queries.Select(query => """
                SELECT c.pessoa_uuid,g.nome_completo,g.data_nascimento,g.nome_mae,g.estado_identidade
                FROM (
                """ + query + """
                ) c LEFT JOIN gold.pessoa g ON g.pessoa_uuid=c.pessoa_uuid ORDER BY c.pessoa_uuid;
                """));
            var frames = new List<Frame>(evidence.Length);
            await using (var reader = await command.ExecuteReaderAsync(ct))
            {
                for (var i = 0; i < evidence.Length; i++)
                {
                    var candidates = new List<V9ControlledDevOperationalCandidateSource.GoldCandidate>();
                    var seen = new HashSet<Guid>();
                    while (await reader.ReadAsync(ct))
                    {
                        if (reader.IsDBNull(0) || reader.IsDBNull(4))
                            throw new InvalidDataException("RUNNER_V9_DEV_GOLD_REFERENCE_MISSING");
                        var id = reader.GetGuid(0);
                        if (id == Guid.Empty || !seen.Add(id))
                            throw new InvalidDataException("RUNNER_V9_DEV_GOLD_CANDIDATE_DUPLICATE");
                        if (candidates.Count >= maximumCandidates)
                            throw new InvalidDataException("RUNNER_V9_DEV_CANDIDATE_GRAPH_TRUNCATED");
                        candidates.Add(V9ControlledDevOperationalCandidateSource.PreserveReferenceEvidence(
                            id, reader.GetString(4), reader.IsDBNull(1) ? null : reader.GetString(1),
                            reader.IsDBNull(2) ? null : DateOnly.FromDateTime(reader.GetDateTime(2)),
                            reader.IsDBNull(3) ? null : reader.GetString(3)));
                    }
                    V9ControlledDevOperationalCandidateSource.VerifyCanonicalCandidateMembership(
                        evidence[i].CandidateUuids, candidates);
                    frames.Add(new(evidence[i], candidates.AsReadOnly()));
                    await NextResult(reader, i + 1 < evidence.Length, ct);
                }
            }
            foreach (var frame in frames) yield return frame;
            offset += evidence.Length;
        }
    }

    private static async Task NextResult(SqlDataReader reader, bool expected, CancellationToken ct)
    {
        if (await reader.NextResultAsync(ct) != expected)
            throw new InvalidDataException("RUNNER_V9_CANDIDATE_RESULT_SET_MISMATCH");
    }
}
