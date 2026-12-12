#if INCREMENTAL_RANK_PROBE
using System.Data;
using Jornada.Contracts;
using Jornada.Linkage.Runner;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

// Engineering reference check. Unreachable from the production Runner and
// forbidden for the real #38 path. No SQL text or individual values are emitted.
internal static class CandidateBatchAudit
{
    internal static async Task VerifyAsync(string connectionString, Guid attempt,
        V9ControlledDevOperationalCandidateSource.VerifiedRunCandidates state,
        IReadOnlyList<V9FrozenRunObservation> frozen)
    {
        const string control = "eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09";
        var path = Path.Combine("/private/selection", control + ".operational.json");
        var planner = V9FittedSnapshotExecutionRuntime.Load(await File.ReadAllBytesAsync(path), control);
        await using var db = new SqlConnection(connectionString);
        await db.OpenAsync();
        await V9DisposableAttemptDatabase.VerifyAsync(db, attempt, default);
        await using var tx = (SqlTransaction)await db.BeginTransactionAsync(IsolationLevel.Snapshot);
        var reference = new List<(V9OperationalCandidateRead.Receipt Evidence,
            IReadOnlyList<V9ControlledDevOperationalCandidateSource.GoldCandidate> Gold)>();
        foreach (var observation in frozen)
        {
            // The preserved single-observation reader independently executes
            // stream and COUNT_BIG. Hydration is the exact pre-batch SQL shape.
            var receipt = await V9OperationalCandidateRead.ReadAsync(db, tx, planner,
                observation.Observation, default, useIsolatedProjection: true);
            await using var query = new SqlCommand { Connection = db, Transaction = tx, CommandTimeout = 120 };
            var candidates = planner.BuildIsolatedCandidateUuidQuery(query, observation.Observation);
            query.CommandText = "SELECT c.pessoa_uuid,g.nome_completo,g.data_nascimento,g.nome_mae,g.estado_identidade FROM ("
                + candidates + ") c LEFT JOIN gold.pessoa g ON g.pessoa_uuid=c.pessoa_uuid ORDER BY c.pessoa_uuid;";
            var rows = new List<V9ControlledDevOperationalCandidateSource.GoldCandidate>();
            await using var reader = await query.ExecuteReaderAsync();
            while (await reader.ReadAsync())
                rows.Add(V9ControlledDevOperationalCandidateSource.PreserveReferenceEvidence(
                    reader.GetGuid(0), reader.IsDBNull(4) ? null : reader.GetString(4),
                    reader.IsDBNull(1) ? null : reader.GetString(1),
                    reader.IsDBNull(2) ? null : DateOnly.FromDateTime(reader.GetDateTime(2)),
                    reader.IsDBNull(3) ? null : reader.GetString(3)));
            V9ControlledDevOperationalCandidateSource.VerifyCanonicalCandidateMembership(receipt.CandidateUuids, rows);
            reference.Add((receipt, rows));
        }
        var index = 0;
        await foreach (var actual in V9OperationalCandidateBatch.ReadAsync(db, tx, planner,
            frozen.Select(row => row.Observation).ToArray(), int.MaxValue, true, default))
        {
            var expected = reference[index];
            var source = state.CandidatesByObservation[frozen[index].PessoaObservacaoId];
            if (actual.Evidence.CandidateCount != expected.Evidence.CandidateCount
                || actual.Evidence.CanonicalUuidsSha256 != expected.Evidence.CanonicalUuidsSha256
                || !actual.Evidence.CandidateUuids.SequenceEqual(expected.Evidence.CandidateUuids)
                || !actual.Candidates.SequenceEqual(expected.Gold)
                || !source.SequenceEqual(expected.Gold))
                throw new InvalidDataException("ENGINEERING_CANDIDATE_BATCH_DIFFERENCE");
            index++;
        }
        if (index != frozen.Count) throw new InvalidDataException("ENGINEERING_CANDIDATE_BATCH_COVERAGE");
        await tx.RollbackAsync();
    }
}
#endif
