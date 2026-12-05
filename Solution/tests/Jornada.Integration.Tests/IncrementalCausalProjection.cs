#if INCREMENTAL_RANK_PROBE
using System.IO.Compression;
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Runner;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

internal static class IncrementalCausalProjection
{
    // The queue head remains held while the scorer pauses before grouping.
    // Capture one consistent pre-decision image; never publish the raw witness.
    internal static void BeforeDecision(SqlConnection db, DirectoryInfo root, int cut,
        V9FittedSnapshotExecutionRuntime planner)
    {
        using var snapshot = db.BeginTransaction(System.Data.IsolationLevel.Snapshot);
        using var query = db.CreateCommand();
        query.Transaction = snapshot;
        query.CommandTimeout = 120;
        query.CommandText = """
            SELECT linkage_run_id FROM identidade.linkage_run WHERE status=N'EXECUTANDO';
            SELECT ri.pessoa_observacao_id,o.nome_completo,o.data_nascimento,o.nome_mae
            FROM identidade.linkage_run_item ri
            JOIN identidade.linkage_run r ON r.linkage_run_id=ri.linkage_run_id
            JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=ri.pessoa_observacao_id
            WHERE r.status=N'EXECUTANDO';
            SELECT b.pessoa_uuid,b.atributo,b.valor_normalizado,b.vigencia_fim
            FROM identidade.blocking_chave_v9 b
            JOIN gold.pessoa g ON g.pessoa_uuid=b.pessoa_uuid AND g.estado_identidade=N'REFERENCIA'
            WHERE b.projection_schema_version=@schema AND b.projection_fingerprint_sha256=@fingerprint
              AND b.normalizacao_versao=@normalization;
            SELECT e.pessoa_origem_id,e.versao,e.tipo,e.estado,e.resultado,e.canonical_uuid,e.target_uuid,e.completo,
                   CASE WHEN e.linkage_run_id IS NULL THEN 'INGESTAO' ELSE r.status END
            FROM identidade.pessoa_origem_progressiva_evento e
            LEFT JOIN identidade.linkage_run r ON r.linkage_run_id=e.linkage_run_id;
            SELECT o.pessoa_observacao_id,o.nome_completo,o.nome_mae,v.pessoa_uuid,v.metodo_resolucao
            FROM silver.pessoa_observacao o
            JOIN identidade.v_vinculo_corrente v ON v.pessoa_observacao_id=o.pessoa_observacao_id
            WHERE v.status=N'RESOLVIDO';
            SELECT pessoa_uuid,nome_completo,nome_mae,data_nascimento FROM gold.pessoa WHERE estado_identidade=N'REFERENCIA';

            """;
        query.Parameters.AddWithValue("@schema", planner.ProjectionSchemaVersion);
        query.Parameters.AddWithValue("@fingerprint", planner.ProjectionFingerprintSha256);
        query.Parameters.AddWithValue("@normalization", IdentityComparison.NormalizationVersion);
        using var rows = query.ExecuteReader();
        if (!rows.Read()) throw new InvalidDataException("CAUSAL_PRE_RUN");
        var run = rows.GetGuid(0);
        if (rows.Read() || !rows.NextResult()) throw new InvalidDataException("CAUSAL_PRE_RUN");
        using var file = new FileStream(Path.Combine(root.FullName,$"pre-decision-{cut}.json.gz"),
            FileMode.CreateNew,FileAccess.Write,FileShare.None);
        using var gzip = new GZipStream(file,CompressionLevel.Fastest);
        using var writer = new Utf8JsonWriter(gzip);
        writer.WriteStartObject();
        writer.WriteString("run",run);
        writer.WriteNumber("cut",cut);
        writer.WriteStartArray("sources");
        while (rows.Read())
        {
            DateOnly? birth = rows.IsDBNull(2) ? null : DateOnly.FromDateTime(rows.GetDateTime(2));
            var source = new IdentityObservation(null,null,rows.IsDBNull(1) ? null : rows.GetString(1),
                birth,rows.IsDBNull(3) ? null : rows.GetString(3));
            JsonSerializer.Serialize(writer,new { id=rows.GetInt64(0), passes=planner.Plan(source) });
        }
        writer.WriteEndArray();
        if (!rows.NextResult()) throw new InvalidDataException("CAUSAL_PRE_INDEX");
        writer.WriteStartArray("keys");
        var people = new HashSet<Guid>();
        while (rows.Read())
        {
            var person = rows.GetGuid(0);
            var feature = rows.GetString(1);
            if (!rows.IsDBNull(3) && planner.TemporalSemantics(feature) == BlockingFeatureTemporalSemantics.StableIdentityDatum)
                continue;
            people.Add(person);
            JsonSerializer.Serialize(writer,new { person, feature, value=rows.GetString(2) });
        }
        writer.WriteEndArray();
        if (!rows.NextResult()) throw new InvalidDataException("CAUSAL_PRE_EVENTS");
        writer.WriteStartArray("events");
        while (rows.Read())
        {
            var values = new object[rows.FieldCount];
            rows.GetValues(values);
            JsonSerializer.Serialize(writer,values.Select(v => v == DBNull.Value ? null : v));
        }
        writer.WriteEndArray();
        // Attribute an alias to the actual linked observations; keep current Gold
        // contributions separate even when they supply the very same key.
        int prefix = planner.MaximumPrefixLength ?? throw new InvalidDataException("CAUSAL_PRE_SCHEMA");
        foreach (var gold in new[] {false,true})
        {
            if (!rows.NextResult()) throw new InvalidDataException("CAUSAL_PRE_CONTRIBUTORS");
            writer.WriteStartArray(gold ? "goldKeys" : "aliasKeys");
            while (rows.Read())
            {
                var person = rows.GetGuid(gold ? 0 : 3);
                if (!people.Contains(person)) continue;
                DateOnly? birth = gold && !rows.IsDBNull(3) ? DateOnly.FromDateTime(rows.GetDateTime(3)) : null;
                var keys = V9CalibrationBlockingProjection.Project(rows.IsDBNull(1) ? null : rows.GetString(1),
                    rows.IsDBNull(2) ? null : rows.GetString(2),birth,prefix)
                    .Where(k => gold || planner.TemporalSemantics(k.Feature) == BlockingFeatureTemporalSemantics.VersionedAlias);
                JsonSerializer.Serialize(writer,new { person, observation=gold ? (long?)null : rows.GetInt64(0),
                    method=gold ? null : rows.GetString(4), keys });
            }
            writer.WriteEndArray();
        }
        rows.Close();
        var facts = V9ControlledDevSecureOriginReader.ReadAsync(db,snapshot,people,default).GetAwaiter().GetResult();
        writer.WritePropertyName("origins");
        JsonSerializer.Serialize(writer,facts);
        writer.WriteEndObject();
        writer.Flush();
        snapshot.Commit();
    }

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
