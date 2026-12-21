#if INCREMENTAL_RANK_PROBE
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Parameters.Worker;
using Jornada.Linkage.Runner;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

// Side channel confined to the disposable probe. Never receives the oracle.
internal sealed class Fusion1931Probe(V9FittedSnapshot model)
{
    internal static bool Enabled => Environment.GetEnvironmentVariable("JORNADA_FUSION_1931") == "1"
        && (Stock2097Probe.Accepted40kCustody || Environment.GetEnvironmentVariable("GITHUB_ACTIONS") is null
            && Environment.GetEnvironmentVariable("JORNADA_ENGINEERING_STOCK2099") == "true");

    private readonly V9FittedSnapshotExecutionRuntime planner =
        V9FittedSnapshotExecutionRuntime.Load(model.SerializeUtf8(), model.ContentSha256);
    private readonly Dictionary<long, IdentityObservation> sources = [];
    private readonly Dictionary<long, (Guid Person, decimal Odds, string[] Bands)> winners = [];
    private readonly Dictionary<Guid, HashSet<(string Feature, string Value)>> keys = [];
    internal List<object> PrivateRows { get; } = [];

    internal void Source(long id, IdentityObservation source) => sources.Add(id, source);
    internal void Best(long id, Guid person, decimal odds, V9SnapshotCandidate record) =>
        winners.Add(id, (person, odds, Bands(record.FullName)));

    private string[] Bands(string? name) => new[] { NominalFrequencyUnitV9.FirstName,
        NominalFrequencyUnitV9.LastContentSurname }.Select(unit =>
    {
        var token = V9NominalTfTermCoverage.UnitToken(name, unit);
        if (token is null) return "MISSING";
        var tf = model.Payload.UnitTfCalibrations?.SingleOrDefault(x =>
            x.Side == CompositeNominalTfSideV9.Person && x.Unit == unit)?.Calibration;
        if (tf is null) return "INACTIVE";
        if (!tf.Frequencies.TryGetValue(token, out var f)) return "UNPUBLISHED";
        return f switch { < .0001m => "LT_1E4", < .001m => "LT_1E3", < .01m => "LT_1E2", _ => "GE_1E2" };
    }).ToArray();

    private int[] Passes(IdentityObservation source, Func<string,string,bool> contains) =>
        planner.Plan(source).Where(p => p.Clauses.All(c => c.Values.Any(v => contains(c.Feature, v))))
            .Select(p => model.Payload.BlockingPasses.Select(x => x.PassId).ToList().IndexOf(p.PassId)+1)
            .Order().ToArray();

    private int[] Gold(long id, Guid person) => Passes(sources[id],
        (feature,value) => keys.TryGetValue(person,out var set) && set.Contains((feature,value)));

    // Same projection, validity and conjunction semantics as BlockingProjectionCandidateQueryBuilder.
    internal void ReadKeys(SqlConnection db, IEnumerable<Guid> people)
    {
        var ids = people.Distinct().ToArray();
        if (ids.Length == 0) return;
        using var cmd = new SqlCommand("""
            SELECT b.pessoa_uuid,b.atributo,b.valor_normalizado,b.vigencia_fim
            FROM OPENJSON(@ids) WITH (person uniqueidentifier '$') d
            JOIN identidade.blocking_chave_v9 b ON b.pessoa_uuid=d.person
            WHERE b.normalizacao_versao=@norm AND b.projection_schema_version=@schema
              AND b.projection_fingerprint_sha256=@fingerprint
            """,db) {CommandTimeout=120};
        cmd.Parameters.AddWithValue("@ids",JsonSerializer.Serialize(ids));
        cmd.Parameters.AddWithValue("@norm",IdentityComparison.NormalizationVersion);
        cmd.Parameters.AddWithValue("@schema",planner.ProjectionSchemaVersion);
        cmd.Parameters.AddWithValue("@fingerprint",planner.ProjectionFingerprintSha256.ToLowerInvariant());
        using var reader = cmd.ExecuteReader();
        while (reader.Read())
        {
            var person = reader.GetGuid(0);
            var feature = reader.GetString(1);
            if (!reader.IsDBNull(3) && planner.TemporalSemantics(feature)==BlockingFeatureTemporalSemantics.StableIdentityDatum)
                continue;
            if (!keys.TryGetValue(person,out var set)) keys.Add(person,set=[]);
            set.Add((feature,reader.GetString(2)));
        }
    }

    internal void Observe(SqlConnection db, IReadOnlyList<long> ids, IReadOnlyList<V9DevDirectionalScore> edges,
        IReadOnlyList<RunnerThresholdGrant.StockWitness> proposals)
    {
        ReadKeys(db,winners.Values.Select(w => w.Person));
        var joint = proposals.Where(p=>p.kind=="ESTOQUE_2097_GRUPO_COESO").ToDictionary(p=>p.id,p=>p.group);
        var directions = edges.ToLookup(e => ids[e.Source-1]);
        foreach (var (id, source) in sources)
        {
            var found = winners.TryGetValue(id, out var best);
            var silver = directions[id].Where(e => joint.TryGetValue(id,out var group)
                && joint.TryGetValue(ids[e.Target-1],out var other) && group==other).Select(e =>
            {
                var target = ids[e.Target-1];
                var projected = planner.Plan(sources[target]).SelectMany(p => p.Clauses)
                    .SelectMany(c => c.Values.Select(v => (c.Feature,v))).ToHashSet();
                return new { target, odds=e.LogOdds, passes=Passes(source,(f,v)=>projected.Contains((f,v))),
                    bands=Bands(sources[target].NomeCompleto) };
            }).ToArray();
            PrivateRows.Add(new { id, bands=Bands(source.NomeCompleto), silver, neighbors=directions[id].Count(),
                odds=found?(decimal?)best.Odds:null, targetBands=best.Bands,
                passes=found?Gold(id,best.Person):Array.Empty<int>() });
        }
    }

    // After Processor commit, before Runner maintenance. Read only approved CPF observations
    // and their incumbent roster, never a CPF value. The projection is the package's audited one.
    internal void Cpf(SqlConnection db, IReadOnlyDictionary<long,(Guid Person,JsonElement Evidence)> decisions)
    {
        ReadKeys(db,decisions.Values.Select(w => w.Person));
        var roster = decisions.ToDictionary(d=>d.Key,d=>d.Value.Evidence.GetProperty("currentRoster")
            .EnumerateArray().Where(v=>v.GetProperty("Person").GetGuid()==d.Value.Person
                && v.GetProperty("State").GetString()=="VIGENTE" && v.GetProperty("Observation").ValueKind==JsonValueKind.Number)
            .Select(v=>v.GetProperty("Observation").GetInt64()).Distinct().ToArray());
        using var cmd = new SqlCommand("""
            SELECT p.pessoa_observacao_id,p.nome_completo,p.data_nascimento,p.nome_mae
            FROM OPENJSON(@ids) WITH (id bigint '$') i
            JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=i.id
            """, db);
        cmd.Parameters.AddWithValue("@ids",JsonSerializer.Serialize(decisions.Keys.Concat(roster.Values.SelectMany(x=>x)).Distinct()));
        using var reader = cmd.ExecuteReader();
        while(reader.Read())
            Source(reader.GetInt64(0),new IdentityObservation(null,"SEM_CPF",
                reader.IsDBNull(1)?null:reader.GetString(1),
                reader.IsDBNull(2)?null:DateOnly.FromDateTime(reader.GetDateTime(2)),
                reader.IsDBNull(3)?null:reader.GetString(3)));
        foreach (var (id, decision) in decisions)
            PrivateRows.Add(new { id, bands=Bands(sources[id].NomeCompleto), passes=Gold(id,decision.Person),
                rosterBands=roster[id].Select(k=>Bands(sources[k].NomeCompleto)).ToArray() });
    }
}
#endif
