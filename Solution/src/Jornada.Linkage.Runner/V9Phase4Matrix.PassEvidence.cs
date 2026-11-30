using System.Text.Json;
using Jornada.Contracts;

namespace Jornada.Linkage.Runner;

internal static partial class V9Phase4Matrix
{
    // After the first physical FULL. Only the private directory receives the
    // tokenized projections. Token numbers have no meaning across attempts.
    internal static async Task WritePassEvidenceAsync(string root, Guid attempt,
        Guid runId, V9FittedSnapshot winner)
    {
        Admit(allowScale: true);
        using var doc = Read(root, "matrix-frame-private.json");
        var frame = doc.RootElement.Deserialize<Frame>()!;
        Require(frame.Attempt == attempt, "PASS_EVIDENCE_FRAME");
        var passes = winner.Payload.BlockingPasses;
        var fields = passes.SelectMany(pass => pass.Fields).ToHashSet();
        var prefix = V9CalibrationBlockingProjection.ResolveFrozenPrefixLength(
            winner.Payload.ProjectionSchemaVersion, winner.Payload.ProjectionFingerprintSha256);
        var tokens = new Dictionary<BlockingProjectionKey, int>();
        Dictionary<string, int[]> Project(IdentityObservation observation) =>
            V9CalibrationBlockingProjection.Project(observation.NomeCompleto, observation.NomeMae,
                    observation.DataNascimento, prefix)
                .Where(key => fields.Contains(key.Feature)).GroupBy(key => key.Feature)
                .ToDictionary(group => group.Key, group => group.Select(key =>
                {
                    if (!tokens.TryGetValue(key, out var token))
                        tokens.Add(key, token = tokens.Count + 1);
                    return token;
                }).Distinct().Order().ToArray());
        var rows = frame.Rows.Select(row => new { row.Id, keys = Project(row.Observation) });
        var summaries = frame.InitialRefs.Select(reference =>
            new { reference.Person, keys = Project(Obs(reference)) });
        var aliases = fields.Where(field =>
            BlockingFeatureTemporalCatalog.Get(field) == BlockingFeatureTemporalSemantics.VersionedAlias);
        await WriteAsync(root, "candidate-passes-private.json",
            new { attempt, runId, passes, aliases, rows, summaries });
    }
}
