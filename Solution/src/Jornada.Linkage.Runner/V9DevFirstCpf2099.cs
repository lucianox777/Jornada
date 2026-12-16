using System.Data;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;
using Microsoft.Extensions.Configuration;

namespace Jornada.Linkage.Runner;

/// <summary>
/// OFF by default, disposable-DEV first-anchor experiment (#2099). Owns no
/// publication, anchor writer, alternate blocking query or alternate scorer.
/// The Processor retains its canonical SERIALIZABLE transaction and CPF writer.
/// </summary>
public sealed class V9DevFirstCpf2099 : IDisposable
{
    public void Dispose() => selectionLock.Dispose();

    public const string EnabledSetting = "Linkage:V9Cpf2099:Enabled";
    private readonly IOperationalSqlAdapter sql;
    private readonly string selectionFile;
    private readonly Guid attempt;
    private readonly bool forceOrder;
    private readonly SemaphoreSlim selectionLock = new(1, 1);
    private string? selectionDigest;
    private string? attemptPins;
    private V9ConfiguredArtifactLoader.Loaded? cachedSelection;
    private V9FittedSnapshotExecutionRuntime? cachedRuntime;

    private V9DevFirstCpf2099(IOperationalSqlAdapter sql, string file, Guid attempt, bool forceOrder)
        => (this.sql, selectionFile, this.attempt, this.forceOrder) = (sql, file, attempt, forceOrder);

    public static V9DevFirstCpf2099? Create(IConfiguration configuration,
        IOperationalSqlAdapter sql, string? environment)
    {
        if (!configuration.GetValue<bool>(EnabledSetting)) return null;
        if (environment != "Development" || Environment.GetEnvironmentVariable("JORNADA_RUNTIME_MODE") != "DEV"
            || !Guid.TryParseExact(Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT"), "D", out var attempt)
            || attempt == Guid.Empty || configuration.GetValue<int?>("Linkage:SelectedModelVersion") != 9
            || !configuration.GetValue<bool>("Linkage:V9DevDeliveryQueue")
            || configuration[V9BlockingMaintenanceGate.AttemptSetting] != attempt.ToString("D")
            || !configuration.GetValue<bool>(V9Stock2097Configuration.EnabledSetting)
            || !configuration.GetValue<bool>(V9BlockingMaintenanceGate.EnabledSetting)
            || string.IsNullOrWhiteSpace(configuration["Linkage:V9SelectionFile"]))
            throw new InvalidOperationException("CPF2099_EXPLICIT_DISPOSABLE_DEV_REQUIRED");
        return new(sql, Path.GetFullPath(configuration["Linkage:V9SelectionFile"]!), attempt,
            configuration.GetValue<bool>(V9ControlledDevCohortScorer.GoldPlan2099Setting));
    }

    // The issued Runner grant is READ only here, never issued, revoked or
    // consumed. Its configuration digest remains the authority. This object
    // has a separate read-only role, not runner_threshold_consumer privileges.
    private async Task<byte[]> ReadGrant(SqlConnection db, SqlTransaction? tx,
        Guid grant, string winner, CancellationToken ct)
    {
        await using var cmd = new SqlCommand("EXEC runner_dev.check_cpf2099_grant @grant,@attempt,@winner;", db, tx);
        cmd.Parameters.AddWithValue("@grant", grant);
        cmd.Parameters.AddWithValue("@attempt", attempt);
        cmd.Parameters.Add("@winner", SqlDbType.Binary, 32).Value = Convert.FromHexString(winner);
        return await cmd.ExecuteScalarAsync(ct) as byte[]
            ?? throw new InvalidOperationException("CPF2099_GRANT_UNAVAILABLE");
    }

    private async Task<V9ConfiguredArtifactLoader.Loaded> Load(SqlConnection db, CancellationToken ct)
    {
        await selectionLock.WaitAsync(ct);
        try
        {
            var info = new FileInfo(selectionFile);
            if (!info.Exists || info.LinkTarget is not null || info.Length is <= 0 or > 65536)
                throw new InvalidDataException("CPF2099_SELECTION_INVALID");
            var digest = Convert.ToHexStringLower(SHA256.HashData(await File.ReadAllBytesAsync(selectionFile, ct)));
            if (cachedSelection is null || selectionDigest != digest)
            {
                var loaded = await V9ConfiguredArtifactLoader.LoadControlledAsync(selectionFile, null, attempt, ct,
                    (id, winner, token) => ReadGrant(db, null, id, winner, token));
                if (loaded.Grant?.Stock2097 != true
                    || digest != Convert.ToHexStringLower(SHA256.HashData(await File.ReadAllBytesAsync(selectionFile, ct))))
                    throw new InvalidDataException("CPF2099_SELECTION_CHANGED");
                var pins = loaded.WinnerSha256 + ":" + loaded.Grant.Configuration;
                if (attemptPins is not null && attemptPins != pins)
                    throw new InvalidDataException("CPF2099_ATTEMPT_MODEL_CONFIGURATION_CHANGED");
                cachedRuntime ??= V9FittedSnapshotExecutionRuntime.Load(loaded.Snapshot.SerializeUtf8(), loaded.WinnerSha256);
                attemptPins = pins; cachedSelection = loaded; selectionDigest = digest;
            }
            return cachedSelection;
        }
        finally { selectionLock.Release(); }
    }

    internal sealed record Current(Guid Person, long Origin, string State, long? Observation,
        DateTimeOffset? ReferenceDate = null, long? Confirmation = null);
    internal sealed record Frozen(V9OperationalCandidateBatch.Frame Frame,
        IReadOnlyDictionary<Guid, IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>> Origins,
        IReadOnlyList<Current> Current, IReadOnlyList<Guid> Anchored);
    internal sealed record CurrentScore(Guid Person, long Origin, long Observation, decimal? Posterior, decimal? LogOdds);
    internal sealed record Assessment(Guid? Person, string Outcome, ProbabilisticLinkageDecision Raw,
        V9ControlledDevSecureEvidenceScore.Receipt Census, long CurrentComparisons)
    {
        internal IReadOnlyList<CurrentScore> CurrentScores { get; init; } = [];
    }

    // Same b1 record scorer/resolver as linkage. The additional all-current-
    // origins check is specific to first-anchor constitution, not a b1 change.
    internal static Assessment Assess(V9FittedSnapshot winner, IdentityObservation source, Frozen frozen)
    {
        // Missing/duplicated roster rows are a read-contract failure, not a
        // legitimate refusal that may silently fall back to a new identity.
        ValidateCurrentCensus(frozen);
        var ids = frozen.Frame.Evidence.CandidateUuids;
        if (frozen.Frame.Evidence.CandidateCount != ids.Count)
            throw new InvalidDataException("CPF2099_CANDIDATE_CENSUS_MISMATCH");
        V9ControlledDevOperationalCandidateSource.VerifyCanonicalCandidateMembership(ids, frozen.Frame.Candidates);
        var scored = V9ControlledDevSecureEvidenceScore.ScoreFromOrigins(winner,
            V9OperationalSqlModelConverter.ModelIdFromWinnerSha(winner.ContentSha256), source, ids, frozen.Origins);
        IReadOnlyList<CurrentScore> currentScores = [];
        Assessment Denied(string reason, long pairs = 0) => new(null, reason, scored.Decision, scored.EvidenceReceipt, pairs)
            { CurrentScores = currentScores };
        if (scored.Decision.Status != ResolutionStatus.RESOLVIDO
            || scored.Decision.PessoaUuidResolvido is not Guid person)
            return Denied("REGRA_LINKAGE_NAO_APROVADA");
        if (frozen.Anchored.Contains(person)) return Denied("CANDIDATA_COM_ANCORA");
        var gold = frozen.Frame.Candidates.Single(x => x.PessoaUuid == person);
        if (CpfIdentityConsistency.Evaluate(new(gold.NomeCompleto, gold.DataNascimento, gold.NomeMae),
                new(source.NomeCompleto, source.DataNascimento, source.NomeMae)).IsConflict)
            return Denied("CONSISTENCIA_CPF_NAO_APROVADA");
        var selectedOrigins = frozen.Origins[person];
        var current = frozen.Current.Where(x => x.Person == person).ToArray();
        if (current.Length == 0 || current.Length != selectedOrigins.Count
            || current.Select(x => x.Origin).Distinct().Count() != current.Length
            || current.Any(x => x.State != "VIGENTE" || !x.Observation.HasValue)
            || !current.Select(x => x.Origin).Order().SequenceEqual(selectedOrigins.Select(x => x.OriginId).Order()))
            return Denied("ORIGEM_VIGENTE_NAO_COMPROVADA");
        // Freeze every current representative BEFORE scoring. No Gold summary,
        // per-result reselection, silent omission or shortened denominator.
        var records = new List<V9SnapshotCandidate>();
        var membership = new Dictionary<Guid, long>();
        foreach (var row in frozen.Current.OrderBy(x => x.Person).ThenBy(x => x.Origin))
        {
            if (row.State != "VIGENTE" || row.Observation is not long observation) continue;
            var evidence = frozen.Origins[row.Person].Single(x => x.OriginId == row.Origin)
                .Observations.SingleOrDefault(x => x.ObservationId == observation)
                ?? throw new InvalidDataException("CPF2099_CURRENT_EVIDENCE_MISSING");
            var key = ObservationKey(observation);
            if (!membership.TryAdd(key, observation)) throw new InvalidDataException("CPF2099_CURRENT_EVIDENCE_DUPLICATE");
            records.Add(evidence.Candidate with { PersonUuid = key });
        }
        var ranks = winner.RankPreview(source, records);
        var scores = ranks.ToDictionary(x => membership[x.PessoaUuid]);
        currentScores = frozen.Current.Where(row => row.State == "VIGENTE" && row.Observation.HasValue).Select(row => {
            scores.TryGetValue(row.Observation!.Value, out var score);
            return new CurrentScore(row.Person, row.Origin, row.Observation.Value, score?.Score, score?.LogOdds);
        }).ToArray();
        if (currentScores.Where(row => row.Person == person).Any(row => !row.Posterior.HasValue || row.Posterior.Value < winner.Payload.Threshold))
            return Denied("VERSAO_VIGENTE_NAO_APROVADA", records.Count);
        foreach (var row in current)
        {
            var candidate = selectedOrigins.Single(x => x.OriginId == row.Origin).Observations
                .Single(x => x.ObservationId == row.Observation).Candidate;
            if (CpfIdentityConsistency.Evaluate(new(candidate.FullName, candidate.BirthDate, candidate.MotherName),
                    new(source.NomeCompleto, source.DataNascimento, source.NomeMae)).IsConflict)
                return Denied("CONSISTENCIA_CPF_NAO_APROVADA", records.Count);
        }
        return new(person, "CPF_PRIMEIRA_ANCORA_GOLD_2099", scored.Decision, scored.EvidenceReceipt, records.Count)
            { CurrentScores = currentScores };
    }

    internal static void ValidateCurrentCensus(Frozen data)
    {
        var expected = data.Origins.SelectMany(p => p.Value.Select(o => (p.Key, o.OriginId))).ToArray();
        var actual = data.Current.Select(c => (c.Person, c.Origin)).ToArray();
        if (expected.Distinct().Count() != expected.Length || actual.Distinct().Count() != actual.Length
            || expected.Length != actual.Length || !expected.ToHashSet().SetEquals(actual))
            throw new InvalidDataException("CPF2099_CURRENT_CENSUS_MISMATCH");
    }

    private static Guid ObservationKey(long id) => new(unchecked((int)id), unchecked((short)(id >> 32)),
        unchecked((short)(id >> 48)), 0, 0, 0, 0, 0, 0, 0, 1);

    internal static string Fingerprint(Frozen data) => Convert.ToHexStringLower(SHA256.HashData(
        JsonSerializer.SerializeToUtf8Bytes(new {
            data.Frame, Origins = data.Origins.OrderBy(x => x.Key).Select(x => new { x.Key,
                Items = x.Value.OrderBy(o => o.OriginId).Select(o => new {
                    o.PersonUuid, o.OriginId, o.InitialUuid, o.CanonicalUuid, o.State, o.Version,
                    o.HasCpf, o.HasGovernedCorrection, o.HasUuidFeedback, o.HasConflictingProtectedLink,
                    o.HasPriorProbabilisticAssociation, o.HasPublishedFounderProof,
                    o.HasPublishedLowerCreation, o.PublishedExperimentalCreationKind, o.HasPublishedStockCreationFoundation,
                    Observations = o.Observations.OrderBy(e => e.ObservationId).ToArray() }) }),
            Current = data.Current.OrderBy(x => x.Person).ThenBy(x => x.Origin), Anchored = data.Anchored.Order()
        })));

    internal static void VerifyReadSet(Frozen frozen, Frozen current)
    {
        if (Fingerprint(current) != Fingerprint(frozen))
        {
            var error = new InvalidDataException("CPF2099_FROZEN_STATE_DRIFT_STOP");
            error.Data["ValidationRule"] = "CPF2099_FROZEN_STATE_DRIFT_STOP";
            throw error;
        }
    }

    private async Task<Frozen> Read(SqlConnection db, SqlTransaction tx,
        V9ConfiguredArtifactLoader.Loaded loaded, IdentityObservation source, long? ownObservation, bool revalidate,
        CancellationToken ct)
    {
        var runtime = cachedRuntime ?? throw new InvalidOperationException("CPF2099_RUNTIME_NOT_PINNED");
        var frames = revalidate
            ? V9OperationalCandidateBatch.RevalidateCpf2099Async(db, tx, runtime, [source], 100000, forceOrder, ct)
            : V9OperationalCandidateBatch.ReadAsync(db, tx, runtime, [source], 100000, true, null, ct, forceOrder);
        V9OperationalCandidateBatch.Frame? frame = null;
        await foreach (var row in frames) { if (frame is not null) throw new InvalidDataException("CPF2099_FRAME_DUPLICATE"); frame = row; }
        if (frame is null) throw new InvalidDataException("CPF2099_FRAME_MISSING");
        var people = frame.Evidence.CandidateUuids;
        var origins = revalidate
            ? await V9ControlledDevSecureOriginReader.RevalidateCpf2099Async(db, tx, people, loaded.WinnerSha256, ct)
            : await V9ControlledDevSecureOriginReader.ReadAsync(db, tx, people, ct, true, loaded.WinnerSha256);
        // Only the caller's newly inserted, not-yet-linked observation is absent
        // in the pre-publication SNAPSHOT. It must never become its own evidence.
        if (ownObservation.HasValue)
            origins = origins.ToDictionary(x => x.Key, x => (IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>)
                x.Value.Select(o => o with { Observations = o.Observations.Where(e => e.ObservationId != ownObservation).ToArray() }).ToArray());
        var current = new List<Current>(); var anchored = new List<Guid>();
        await using var cmd = new SqlCommand("""
            SELECT p.pessoa_uuid,CASE WHEN EXISTS(SELECT 1 FROM identidade.cpf_ancora a
                WHERE a.pessoa_uuid=p.pessoa_uuid) THEN 1 ELSE 0 END
            FROM OPENJSON(@people) WITH(pessoa_uuid uniqueidentifier '$') p ORDER BY p.pessoa_uuid;
            SELECT o.pessoa_uuid,o.pessoa_origem_id,v.estado,v.pessoa_observacao_id,v.data_referencia,v.confirmacao_id
            FROM OPENJSON(@origins) WITH(pessoa_uuid uniqueidentifier '$.person',pessoa_origem_id bigint '$.origin') o
            CROSS APPLY silver.fn_vigencia_pessoa_cadastral(o.pessoa_origem_id,NULL) v
            ORDER BY o.pessoa_uuid,o.pessoa_origem_id;
            """, db, tx) { CommandTimeout = 120 };
        cmd.Parameters.Add("@people", SqlDbType.NVarChar, -1).Value = JsonSerializer.Serialize(people);
        cmd.Parameters.Add("@origins", SqlDbType.NVarChar, -1).Value = JsonSerializer.Serialize(origins.OrderBy(x => x.Key)
            .SelectMany(x => x.Value.OrderBy(o => o.OriginId).Select(o => new { person = x.Key, origin = o.OriginId })));
        await using var reader = await cmd.ExecuteReaderAsync(ct);
        while (await reader.ReadAsync(ct)) if (reader.GetInt32(1) == 1) anchored.Add(reader.GetGuid(0));
        if (!await reader.NextResultAsync(ct)) throw new InvalidDataException("CPF2099_CURRENT_CENSUS_MISSING");
        while (await reader.ReadAsync(ct)) current.Add(new(reader.GetGuid(0), reader.GetInt64(1), reader.GetString(2),
            reader.IsDBNull(3) ? null : reader.GetInt64(3),
            reader.IsDBNull(4) ? null : reader.GetDateTimeOffset(4), reader.IsDBNull(5) ? null : reader.GetInt64(5)));
        if (await reader.NextResultAsync(ct) || current.Count != origins.Values.Sum(x => x.Count))
            throw new InvalidDataException("CPF2099_CURRENT_CENSUS_MISMATCH");
        var result = new Frozen(frame, origins, current, anchored);
        ValidateCurrentCensus(result);
        return result;
    }

    public async Task<Guid?> TryResolveAsync(SqlConnection publication, SqlTransaction transaction,
        string cpf, IdentityCore core, long? observationId, CancellationToken ct)
    {
        if (transaction.IsolationLevel != IsolationLevel.Serializable || transaction.Connection != publication)
            throw new InvalidOperationException("CPF2099_SERIALIZABLE_PUBLICATION_REQUIRED");
        await V9DisposableAttemptDatabase.VerifyAsync(publication, attempt, ct, transaction);
        if (CpfRules.NormalizeAndValidate(cpf) != cpf)
            throw new InvalidDataException("CPF2099_SOURCE_CPF_INVALID");
        if (observationId.HasValue)
        {
            await using var own = new SqlCommand("""
                SELECT po.nome_completo,po.data_nascimento,po.nome_mae
                FROM silver.pessoa_observacao po WHERE po.pessoa_observacao_id=@observation AND po.cpf=@cpf
                 AND NOT EXISTS(SELECT 1 FROM identidade.vinculo_fonte v WHERE v.pessoa_observacao_id=po.pessoa_observacao_id)
                 AND NOT EXISTS(SELECT 1 FROM identidade.linkage_resultado r WHERE r.pessoa_observacao_id=po.pessoa_observacao_id);
                """,publication,transaction);
            own.Parameters.AddWithValue("@observation",observationId.Value);
            own.Parameters.Add("@cpf",SqlDbType.Char,11).Value=cpf;
            await using var row=await own.ExecuteReaderAsync(ct);
            if (!await row.ReadAsync(ct) || !Equals(core,new IdentityCore(
                    row.IsDBNull(0)?null:row.GetString(0),row.IsDBNull(1)?null:DateOnly.FromDateTime(row.GetDateTime(1)),
                    row.IsDBNull(2)?null:row.GetString(2))) || await row.ReadAsync(ct))
                throw new InvalidDataException("CPF2099_OWN_UNPUBLISHED_SOURCE_NOT_AUTHENTICATED");
        }
        var clock = Stopwatch.StartNew();
        await using var db = await sql.OpenAsync(ct);
        await V9DisposableAttemptDatabase.VerifyAsync(db, attempt, ct);
        var loaded = await Load(db, ct);
        var grant = loaded.Grant ?? throw new InvalidDataException("CPF2099_GRANT_MISSING");
        var source = new IdentityObservation(null, "SEM_CPF", core.NomeCompleto, core.DataNascimento, core.NomeMae);
        var loadMs = clock.Elapsed.TotalMilliseconds;
        await using (var snapshot = (SqlTransaction)await db.BeginTransactionAsync(IsolationLevel.Snapshot, ct))
        {
            if (Convert.ToHexStringLower(await ReadGrant(db, snapshot, grant.Id, loaded.WinnerSha256, ct)) != grant.Configuration)
                throw new InvalidDataException("CPF2099_CONFIGURATION_DRIFT");
            // This validates existing index integrity AND coverage. Installation/
            // synchronization is performed before admission, never hidden here.
            var pin = cachedRuntime ?? throw new InvalidOperationException("CPF2099_RUNTIME_NOT_PINNED");
            await BlockingProjectionPersistence.VerifyPinnedV9ProjectionAsync(db, snapshot, attempt,
                pin.MaximumPrefixLength ?? throw new InvalidDataException("CPF2099_PROJECTION_PIN"), pin.ProjectionFingerprintSha256, ct);
            await snapshot.CommitAsync(ct);
        }
        // The Processor's canonical transaction may already have attached a
        // different origin by deterministic CPF earlier in this same package.
        // A separate committed SNAPSHOT cannot see that legitimate own write.
        // Freeze and recheck the authoritative read set in the SAME existing
        // SERIALIZABLE transaction, through the shared reader's strict CPF
        // revalidation entry point. Keep the independent SNAPSHOT index audit
        // above and every census, grant, anchor and read-set guard unchanged.
        var frozen = await Read(publication, transaction, loaded, source, observationId, true, ct);
        var readMs = clock.Elapsed.TotalMilliseconds;
        var proposal = Assess(loaded.Snapshot, source, frozen);
        var scoreMs = clock.Elapsed.TotalMilliseconds;
        if (Convert.ToHexStringLower(await ReadGrant(publication, transaction, grant.Id, loaded.WinnerSha256, ct)) != grant.Configuration)
            throw new InvalidDataException("CPF2099_CONFIGURATION_DRIFT");
        var checkedState = await Read(publication, transaction, loaded, source, observationId, true, ct);
        VerifyReadSet(frozen, checkedState);
        var measuredMs = clock.Elapsed.TotalMilliseconds;
        // Transactional engineering evidence; never a linkage_resultado row or
        // an artificial probabilistic decision for a CPF-deterministic writer.
        await using var audit = new SqlCommand("""
            INSERT runner_dev.cpf2099_decision(attempt,pessoa_observacao_id,grant_id,winner,configuration,
                proposed_uuid,outcome,read_set_sha256,raw_evidence,elapsed_ms)
            VALUES(@attempt,@observation,@grant,@winner,@configuration,@proposed,@outcome,@readset,@raw,@elapsed);
            """, publication, transaction);
        audit.Parameters.AddWithValue("@attempt", attempt);
        audit.Parameters.AddWithValue("@observation", (object?)observationId ?? DBNull.Value);
        audit.Parameters.AddWithValue("@grant", grant.Id);
        audit.Parameters.Add("@winner", SqlDbType.Binary, 32).Value = Convert.FromHexString(loaded.WinnerSha256);
        audit.Parameters.Add("@configuration", SqlDbType.Binary, 32).Value = Convert.FromHexString(grant.Configuration);
        audit.Parameters.AddWithValue("@proposed", (object?)proposal.Person ?? DBNull.Value);
        audit.Parameters.AddWithValue("@outcome", proposal.Outcome);
        audit.Parameters.Add("@readset", SqlDbType.Binary, 32).Value = Convert.FromHexString(Fingerprint(frozen));
        audit.Parameters.Add("@raw", SqlDbType.NVarChar, -1).Value = JsonSerializer.Serialize(new {
            schema = "CPF2099_DECISION_V1", currentRoster = frozen.Current,
            assessment = new { proposal.Person, proposal.Outcome, proposal.Raw,
                proposal.Census, proposal.CurrentComparisons, proposal.CurrentScores },
            destinationOrigins = proposal.Person is Guid target
                ? frozen.Origins[target].Select(o => o.OriginId).Order().ToArray() : [],
            timing = new { loadMs, snapshotReadMs = readMs-loadMs, scoringMs = scoreMs-readMs,
                revalidationMs = measuredMs-scoreMs,
                readScope = "SNAPSHOT_INDEX_AUDIT_AND_SERIALIZABLE_AUTHORITATIVE_READ",
                scope = "SUBSET_OF_PROCESSOR_WINDOW_NOT_ADDITIVE_EXCLUDES_AUDIT_AND_ANCHOR_WRITER" }
        });
        audit.Parameters.AddWithValue("@elapsed", measuredMs);
        await audit.ExecuteNonQueryAsync(ct);
        return proposal.Person;
    }
}
