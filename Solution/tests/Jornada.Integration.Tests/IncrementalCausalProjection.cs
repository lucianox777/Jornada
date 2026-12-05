#if INCREMENTAL_RANK_PROBE
using System.IO.Compression;
using System.Text.Json;
using Jornada.Contracts;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

internal static class IncrementalCausalProjection
{
    // Called only after publication in the test entry point. Actual blocking rows are
    // reconciled separately. Both variants use their own frozen projection library.
    internal static async Task CaptureAsync(SqlConnection connection, DirectoryInfo root, int cut)
    {
        using var snapshot = connection.BeginTransaction(System.Data.IsolationLevel.Snapshot);
        using var query = connection.CreateCommand();
        query.Transaction = snapshot;
        query.CommandTimeout = 120;
        query.CommandText = """
            SELECT DISTINCT normalizacao_versao, projection_schema_version, projection_fingerprint_sha256
            FROM identidade.blocking_chave_v9;
            SELECT pessoa_observacao_id,nome_completo,nome_mae FROM silver.pessoa_observacao;
            SELECT pessoa_uuid,nome_completo,nome_mae,data_nascimento FROM gold.pessoa WHERE estado_identidade=N'REFERENCIA';
            """;
        using var data = await query.ExecuteReaderAsync();
        if (!await data.ReadAsync() || data.GetString(0) != IdentityComparison.NormalizationVersion
            || data.GetString(1) != V9CalibrationBlockingProjection.SchemaVersion)
            throw new InvalidDataException("CAUSAL_INDEX_SCHEMA");
        string fingerprint = data.GetString(2);
        int prefix = V9CalibrationBlockingProjection.ResolveFrozenPrefixLength(data.GetString(1),fingerprint);
        if (await data.ReadAsync() || !await data.NextResultAsync())
            throw new InvalidDataException("CAUSAL_INDEX_SCHEMA");
        using var file = new FileStream(Path.Combine(root.FullName,$"projection-{cut}.json.gz"),
            FileMode.CreateNew,FileAccess.Write,FileShare.None);
        using var gzip = new GZipStream(file,CompressionLevel.Fastest);
        using var output = new Utf8JsonWriter(gzip);
        output.WriteStartObject();
        output.WriteString("normalization",IdentityComparison.NormalizationVersion);
        output.WriteString("fingerprint",fingerprint);
        foreach (bool gold in new[] { false, true })
        {
            if (gold && !await data.NextResultAsync()) throw new InvalidDataException("CAUSAL_INDEX_DATASET");
            output.WriteStartArray(gold ? "gold" : "sources");
            while (await data.ReadAsync())
            {
                string? StringOrNull(int ordinal) => data.IsDBNull(ordinal) ? null : data.GetString(ordinal);
                DateOnly? birth = gold && !data.IsDBNull(3) ? DateOnly.FromDateTime(data.GetDateTime(3)) : null;
                output.WriteStartArray();
                if (gold) output.WriteStringValue(data.GetGuid(0)); else output.WriteNumberValue(data.GetInt64(0));
                foreach (var key in V9CalibrationBlockingProjection.Project(StringOrNull(1),StringOrNull(2),birth,prefix))
                {
                    bool alias = key.Feature.StartsWith("name_prefix_",StringComparison.Ordinal)
                        || key.Feature.StartsWith("mother_name_prefix_",StringComparison.Ordinal)
                        || BlockingFeatureTemporalCatalog.Get(key.Feature) == BlockingFeatureTemporalSemantics.VersionedAlias;
                    if (!gold && !alias) continue;
                    output.WriteStartArray();
                    output.WriteStringValue(key.Feature);
                    output.WriteStringValue(key.Value);
                    output.WriteBooleanValue(alias);
                    output.WriteEndArray();
                }
                output.WriteEndArray();
                if (output.BytesPending > 65536) await output.FlushAsync();
            }
            output.WriteEndArray();
        }
        output.WriteEndObject();
        await output.FlushAsync();
        await data.CloseAsync();
        snapshot.Commit();
    }
}
#endif
