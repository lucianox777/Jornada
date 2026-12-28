#if INCREMENTAL_RANK_PROBE
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Core;
using Jornada.Linkage.Parameters.Worker;
using Jornada.Linkage.Runner;
using Jornada.Operational.Sql;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Hosting;

namespace Jornada.Tests.Integration;

internal static class ThresholdEngineeringCut
{
    private const string ControlWinner = "eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09";
    private const string CampaignWinner = "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee";
    private const string CampaignReport = "091f48097072fd396a9c66f1acce08a5554cfb3e53ab2fb8e9d9706ee7358cb0";
    internal static void Reconcile(string[] args)
    {
        var hosted = args[0] == "threshold-custody-receipts";
        if (args.Length != 3 || hosted != (Environment.GetEnvironmentVariable("GITHUB_ACTIONS") == "true"))
            throw new InvalidDataException("ENGINEERING_RECEIPT_SCOPE");
        var bytes = File.ReadAllBytes(args[2]);
        if (Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(bytes)) !=
            (hosted ? CampaignReport : "93bb45f3a68f47f05665ee03ba9158da59c7ae97ccd9db8baf0815bf0d241e3e"))
            throw new InvalidDataException("ENGINEERING_REPORT_DIGEST");
        using var report = JsonDocument.Parse(bytes);
        var parameters = report.RootElement.GetProperty("parameters")
            .Deserialize<V9CalibratorThresholds>(JsonSerializerOptions.Web)!;
        var runs = new HashSet<Guid>();
        var deliveries = new HashSet<Guid>();
        Guid? attempt = null;
        long count = 0, eligible = 0;
        var coverage = new HashSet<string>();
        bool sawConflict = false;
        for (var cut = 1; cut <= 16; cut++)
        {
            using var file = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(args[1], $"threshold-{cut}.json")));
            var root = file.RootElement;
            var result = root.GetProperty("result").Deserialize<ProbabilisticLinkageRunSummary>()!;
            var rows = root.GetProperty("observations").Deserialize<V9ControlledDevCohortScorer.ThresholdObservation[]>()!;
            attempt ??= root.GetProperty("attempt").GetGuid();
            if (attempt == Guid.Empty || attempt != root.GetProperty("attempt").GetGuid() ||
                root.GetProperty("cut").GetInt32() != cut || !runs.Add(result.RunId) ||
                !deliveries.Add(root.GetProperty("delivery").GetGuid()) ||
                root.GetProperty("grant").ValueKind != JsonValueKind.Null || result.Status != LinkageRunStatus.PUBLICADO ||
                result.ModeloId != V9OperationalSqlModelConverter.ModelIdFromWinnerSha(
                    hosted ? CampaignWinner : ControlWinner) ||
                result.Avaliados != result.Elegiveis || result.Avaliados != rows.Length ||
                rows.Select(r => r.ObservationId).Distinct().Count() != rows.Length)
                throw new InvalidDataException("ENGINEERING_RECEIPT_BINDING");
            foreach (var row in rows)
            {
                var c = row.Census;
                if (row.RunId != result.RunId || row.Raw.ModeloId != result.ModeloId || row.Translated.ModeloId != result.ModeloId ||
                    row.CompleteEvidence != c.CompleteForThreshold ||
                    parameters.Region(row.Translated, c.CandidatePeople, c.CompleteForThreshold, row.IdentifiedBlockingLoss) != row.Region)
                    throw new InvalidDataException("ENGINEERING_RECEIPT_PARITY");
                coverage.Add(row.Region);
                sawConflict |= row.Raw.Status == ResolutionStatus.CONFLITO;
                count++;
                if (row.Region == "ELEGIVEL_NOVA_IDENTIDADE") eligible++;
            }
        }
        if (count == 0 || eligible == 0) throw new InvalidDataException("ENGINEERING_LOWER_COVERAGE");
        if (hosted && (!sawConflict || !coverage.SetEquals(["ELEGIVEL_VINCULO","ELEGIVEL_NOVA_IDENTIDADE","INDEFINIDA","SEM_CANDIDATO"])))
            throw new InvalidDataException("CUSTODY_STAGE3_COVERAGE");
        Console.WriteLine($"ETAPA_3_PASS cuts={runs.Count} observations={count} eligibleLower={eligible}");
    }

    internal static async Task Execute(string[] args)
    {
        // Diagnostic admission never weakens ExecuteCore's full custody/fixture checks.
        using var journal = args.Length == 4 && args[1] is "3" or "4" or "rollback"
            && int.TryParse(args[3], out var cut) && cut >= 1 && cut <= Stock2097Probe.MaximumCut
            && int.TryParse(Environment.GetEnvironmentVariable("JORNADA_DIAGNOSTIC_SEQUENCE"), out var sequence) && sequence is >= 1 and <= 10000
            && !(args[0] == "threshold-engineering" && Environment.GetEnvironmentVariable("JORNADA_ENGINEERING_DIAGNOSTICS") == "0")
            ? new ThresholdCutDiagnostics($"/private/round-2/runner-diagnostic-{cut}-{sequence}.jsonl", args[1] == "3" ? 3 : 4, cut, sequence, Stock2097Probe.MaximumCut) : null;
        try { await ExecuteCore(args, journal); }
        catch (Exception error) { journal?.Failed(error); throw; }
    }

    private static async Task ExecuteCore(string[] args, ThresholdCutDiagnostics? journal)
    {
        var phaseClock = System.Diagnostics.Stopwatch.StartNew();
        var phases = new List<object>();
        void Phase(string phase)
        {
            // SQL messages may arrive together. Their server-relative clock is
            // a separate domain, never substituted for the client's stopwatch.
            if (phase.StartsWith("sql-trace|",StringComparison.Ordinal))
            {
                var parts=phase.Split('|');
                if (parts.Length==3 && parts[1].StartsWith("publish-",StringComparison.Ordinal)
                    && ThresholdCutDiagnostics.Operations.Contains(parts[1])
                    && long.TryParse(parts[2],System.Globalization.NumberStyles.AllowLeadingSign,
                        System.Globalization.CultureInfo.InvariantCulture,out var us))
                    journal?.SqlPhase(parts[1],us);
                return;
            }
            lock(phases)
            {
                phases.Add(new { phase, elapsedMs = phaseClock.ElapsedMilliseconds });
                journal?.Phase(phase);
            }
        }
        double independentReplayMs = 0;
        double candidateReadAuditMs = 0;
        var candidateReadAuditObservations = 0;
        var candidateAudit = Environment.GetEnvironmentVariable("JORNADA_ENGINEERING_SQL_AUDIT") == "1";
        if (candidateAudit && args[0] != "threshold-engineering")
            throw new InvalidDataException("ENGINEERING_CANDIDATE_AUDIT_SCOPE");
        long parityTicks = 0;
        double censusVerificationMs = 0;
        var hosted = args[0] == "threshold-custody";
        var diagnosticFault = Environment.GetEnvironmentVariable("JORNADA_ENGINEERING_DIAGNOSTIC_FAULT");
        if (diagnosticFault is not null && (hosted || diagnosticFault is not
            ("sql-timeout" or "sql-error" or "cancel" or "child-exit" or "after-commit-before-receipt")))
            throw new InvalidDataException("ENGINEERING_DIAGNOSTIC_FAULT_SCOPE");
        var traceEnabled = hosted || Environment.GetEnvironmentVariable("JORNADA_ENGINEERING_DIAGNOSTICS") != "0";
        var privateRanks = Environment.GetEnvironmentVariable("JORNADA_ENGINEERING_PRIVATE_RANKS") == "1";
        if (privateRanks && hosted) throw new InvalidDataException("ENGINEERING_PRIVATE_RANK_SCOPE");
        var rankWitnesses = new List<object>();
        var groupWitnesses = new Dictionary<long,Guid>();
        var auditDecisions = args[1] == "3" || hosted || Environment.GetEnvironmentVariable("JORNADA_THRESHOLD_PARITY_AUDIT") == "1";
        var fixture = hosted ? CampaignWinner : ControlWinner;
        var config = Host.CreateApplicationBuilder(Array.Empty<string>()).Configuration;
        var stock2097 = config.GetValue<bool>(V9Stock2097Configuration.EnabledSetting);
        var stockEvidence = new Dictionary<long,V9Stock2097EvidenceDiagnostic.Receipt>();
        if (stock2097)
        {
            var experiment2099 = hosted ? Environment.GetEnvironmentVariable("JORNADA_STOCK2099") == "true" || Stock2097Probe.Accepted40kCustody
                : Environment.GetEnvironmentVariable("GITHUB_ACTIONS") is null
                    && Environment.GetEnvironmentVariable("JORNADA_ENGINEERING_STOCK2099") == "true";
            if (args[1] != "4" || !(experiment2099 || hosted && Environment.GetEnvironmentVariable("JORNADA_STOCK2097") == "true"))
                throw new InvalidDataException("STOCK2097_EXPERIMENTAL_ARM_ONLY");
            var selected = JsonSerializer.Deserialize<V9ConfiguredArtifactLoader.Selection>(
                File.ReadAllBytes(config["Linkage:V9SelectionFile"]!), JsonSerializerOptions.Web)!;
            if (!selected.Stock2097) throw new InvalidDataException("STOCK2097_SELECTION_REQUIRED");
            fixture = selected.WinnerSha256;
        }
        var attempt = Guid.ParseExact(Environment.GetEnvironmentVariable("JORNADA_V9_DEV_ATTEMPT")!, "D");
        if (args.Length != 4 || args[1] is not ("3" or "4" or "rollback") || !Guid.TryParse(args[2], out var delivery)
            || !int.TryParse(args[3], out var cut) || cut < 1 || cut > Stock2097Probe.MaximumCut
            || hosted && (args[1] == "rollback" || V9DevRunnerSetup.Campaign38Winner != CampaignWinner)
            || !hosted && Environment.GetEnvironmentVariable("GITHUB_ACTIONS") != null
            || Directory.GetDirectories("/sys/class/net").Length != 1 || !Directory.Exists("/sys/class/net/lo")
            || !stock2097 && !V9DevQueueCommand.QueueEnabled(config, attempt, fixture))
            throw new InvalidDataException("ENGINEERING_SCOPE");
        var sql = new OperationalSqlAdapter(config.GetConnectionString("Jornada")!);
        Phase("model-load");
        var scorer = await V9ControlledDevCohortScorer.CreateAsync(config, sql, attempt, default, "Development");
        if (!V9DevQueueCommand.QueueEnabled(config, attempt, fixture, scorer.Grant))
            throw new InvalidDataException("ENGINEERING_SCOPE");
        if (stock2097)
        {
            if (scorer.Grant?.Stock2097 != true || scorer.Grant.WinnerSha256 != fixture)
                throw new InvalidDataException("STOCK2097_RUNNER_BINDING");
            scorer.OriginEvidenceDiagnosticObserver = (run, id, receipt) =>
            {
                if (!stockEvidence.TryAdd(id, receipt)) throw new InvalidDataException("STOCK2097_D7_DUPLICATE_SOURCE");
            };
        }
        Phase("runner-prepare");
        await using var db = await sql.OpenAsync(default);
        if (scorer.WinnerSha256 != fixture || (scorer.Grant != null) != (args[1] != "3")
            || await V9DevDeliveryQueue.HeadAsync(db, true, default) != delivery)
            throw new InvalidDataException("ENGINEERING_HEAD");
        var observations = new Dictionary<long,V9ControlledDevCohortScorer.ThresholdObservation>();
        Fusion1931Probe? fusion = null;
        Decision1931? anatomy = null;
        if (auditDecisions)
        {
            Phase("calibrator-model-load");
            var model = await V9FittedSnapshotArtifact.ReadPinnedAsync(
                Path.Combine("/private/selection", fixture + ".operational.json"), fixture);
            Phase("runner-prepare");
            if (Fusion1931Probe.Enabled) fusion = new(model);
            if (Decision1931.Enabled) anatomy = new(model);
            var expected = new Dictionary<long, (ProbabilisticLinkageDecision Raw, ProbabilisticLinkageDecision Translated)>();
            var emptyGold = new HashSet<long>();
            scorer.ThresholdInputObserver = (state, frozen) => {
                if (candidateAudit)
                {
                    Phase("candidate-reference-audit");
                    var auditClock = System.Diagnostics.Stopwatch.StartNew();
                    CandidateBatchAudit.VerifyAsync(config.GetConnectionString("Jornada")!, attempt, state, frozen)
                        .GetAwaiter().GetResult();
                    candidateReadAuditMs += auditClock.Elapsed.TotalMilliseconds;
                    candidateReadAuditObservations += frozen.Count;
                    Phase("runner-post-candidate-audit");
                }
                Phase("calibrator-replay");
                var replayClock = System.Diagnostics.Stopwatch.StartNew();
                var ids = frozen.Select(row => row.PessoaObservacaoId).ToArray();
                var review = state.CpfReviewObservations;
                var edges = state.SilverGraph!.Edges.Where(e => !review.Contains(ids[e.A-1]) && !review.Contains(ids[e.B-1])).ToArray();
                var panel = ids.Select((id, i) => {
                    var o = state.AuthenticatedSilverByObservation[id];
                    return new V9PhysicalCalibrationObservation(i+1, $"DEV_UNLABELED_{i+1}", "DEV",
                        state.ManagerByObservation[id], o.NomeCompleto, o.NomeMae, o.DataNascimento);
                }).ToArray();
                var directionsForReplay = new List<V9DevDirectionalScore>();
                var grouping = Decision1931.G4C
                    ? V9FrozenSourceResolveReplay.ReplayDev(model, panel, edges, directionsForReplay.AddRange)
                    : V9FrozenSourceResolveReplay.ReplayDev(model, panel, edges);
                var groups = grouping.IdentityByObservation.ToDictionary(pair => ids[pair.Key-1], pair => pair.Value);
                if (privateRanks) groupWitnesses = groups;
                var neighbors = edges.SelectMany(e => new[]{ids[e.A-1],ids[e.B-1]}).ToHashSet();
                // Independent projection from the original graph. Abstentions stay neighbors.
                var effective = state.CandidatesByObservation.ToDictionary();
                foreach (var group in directionsForReplay.GroupBy(r => r.Source))
                {
                    var id = ids[group.Key-1];
                    if (group.All(r => {
                        var t = panel[r.Target-1];
                        return r.Posterior.HasValue && Decision1931.Excluded(state.AuthenticatedSilverByObservation[id],
                            new V9SnapshotCandidate(V9FrozenSourceResolveReplay.ObservationGuid(r.Target),
                                t.PersonName,t.BirthDate,t.MotherName));
                    })) neighbors.Remove(id);
                }
                var raw = new Dictionary<long, ProbabilisticLinkageDecision>();
                foreach (var id in ids)
                {
                    var people = state.EvidenceByObservation[id].CandidateUuids;
                    var records = people.SelectMany(person => state.SecureOriginFactsByPerson![person])
                        .Where(V9ControlledDevSecureEvidenceScore.IsSecureOrigin).SelectMany(origin => origin.Observations)
                        .OrderBy(record => record.ObservationId).ToArray();
                    Guid Key(long record) => V9FrozenSourceResolveReplay.ObservationGuid(checked((int)record));
                    var owners = records.ToDictionary(record => Key(record.ObservationId), record => record.Candidate.PersonUuid);
                    var rankedRecords = model.RankPreview(state.AuthenticatedSilverByObservation[id],
                        records.Select(record => record.Candidate with { PersonUuid = Key(record.ObservationId) }).ToArray());
                    var vetoed = records.Where(r => Decision1931.Excluded(state.AuthenticatedSilverByObservation[id], r.Candidate))
                        .Select(r => Key(r.ObservationId)).ToHashSet();
                    var eligibleRecords = rankedRecords.Where(r => !vetoed.Contains(r.PessoaUuid)).ToArray();
                    var ranking = eligibleRecords.GroupBy(score => owners[score.PessoaUuid]).Select(g => g.First() with { PessoaUuid = g.Key })
                        .OrderByDescending(score => score.LogOdds).ThenBy(score => score.PessoaUuid).ToArray();
                    if (Decision1931.G4C && ranking.Length == 0 && vetoed.Count > 0
                        && vetoed.Count == records.Length && rankedRecords.Count == records.Length
                        && owners.Values.Distinct().Count() == people.Count)
                    {
                        effective[id] = [];
                        emptyGold.Add(id);
                    }
                    var decision = model.ResolveRankedPreview(V9OperationalSqlModelConverter.ModelIdFromWinnerSha(fixture),
                        ranking, effective[id].Count == 0 ? "SEM_CANDIDATO_NO_RULESET_BLOCKING" : V9ControlledDevSecureEvidenceScore.NoSecureEvidence);
                    decision = Decision1931.Floor(decision, records.Length, ranking.FirstOrDefault()?.LogOdds);
                    if (rankedRecords.Select(r=>owners[r.PessoaUuid]).Distinct().Count() < people.Count && decision.Status != ResolutionStatus.CONFLITO)
                        decision = decision with { Status = ResolutionStatus.NAO_RESOLVIDO, PessoaUuidResolvido = null,
                            Motivo = V9ControlledDevSecureEvidenceScore.NoSecureEvidence };
                    if (fusion is not null)
                    {
                        fusion.Source(id,state.AuthenticatedSilverByObservation[id]);
                        if (decision.MelhorCandidatoUuid is Guid best)
                        {
                            var match = eligibleRecords.First(x => owners[x.PessoaUuid] == best);
                            var record = records.First(x => Key(x.ObservationId)==match.PessoaUuid);
                            fusion.Best(id,best,match.LogOdds,record.Candidate);
                        }
                    }
                    anatomy?.Gold(id,state.AuthenticatedSilverByObservation[id],people,state.SecureOriginFactsByPerson!,decision);
                    raw.Add(id, decision);
                }
                var translated = V9ControlledDevGroupGoldR1.TranslateWithCpfReviews(groups, raw, effective,
                    state.ExistingResolvedGoldLinksByObservation!, neighbors, state.NoEligibleBlockingPassObservationIds!, review);
                if (anatomy != null)
                {
                    var variants = anatomy.Silver(ids,panel,edges,grouping);
                    foreach (var id in ids)
                        anatomy.Context.Add(new(id,
                            state.ExistingResolvedGoldLinksByObservation!.TryGetValue(id,out var prior) ? prior : null,
                            neighbors.Contains(id),state.NoEligibleBlockingPassObservationIds!.Contains(id),
                            review.Contains(id),variants.Select(v=>v[id]).ToArray()));
                    for (int j=0;j<6;j++)
                    {
                        var alternative = V9ControlledDevGroupGoldR1.TranslateWithCpfReviews(variants[j],
                            anatomy.Rows.ToDictionary(x=>x.Id,x=>x.Decisions[j]),effective,
                            state.ExistingResolvedGoldLinksByObservation!, neighbors,state.NoEligibleBlockingPassObservationIds!,review);
                        foreach (var row in anatomy.Rows)
                        {
                            if (j==0 && alternative[row.Id]!=translated[row.Id])
                                throw new InvalidDataException("DECISION1931_R1");
                            row.Links[j] = alternative[row.Id].PessoaUuidResolvido;
                        }
                    }
                }
                foreach (var id in ids) expected.Add(id, (raw[id], translated[id]));
                independentReplayMs += replayClock.Elapsed.TotalMilliseconds;
                Phase("runner-post-replay");
            };
            var reportPath = Path.Combine("/private/selection", stock2097 ? "stock2097-configuration.json"
                : hosted ? "calibrator-thresholds-v1.json" : "engineering-threshold-receipt.json");
            var reportBytes = File.ReadAllBytes(reportPath);
            var digest = stock2097 ? scorer.Grant!.Configuration : hosted ? CampaignReport : "93bb45f3a68f47f05665ee03ba9158da59c7ae97ccd9db8baf0815bf0d241e3e";
            if (Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(reportBytes)) != digest)
                throw new InvalidDataException("DIAGNOSTIC_CONFIG_DIGEST");
            using var reportDocument = JsonDocument.Parse(reportBytes);
            var parameters = reportDocument.RootElement.GetProperty("parameters").Deserialize<V9CalibratorThresholds>(JsonSerializerOptions.Web)!;
            void Observe(V9ControlledDevCohortScorer.ThresholdObservation row)
            {
                var parityStart = System.Diagnostics.Stopwatch.GetTimestamp();
                if (!expected.Remove(row.ObservationId, out var replay) || replay != (row.Raw, row.Translated) ||
                    parameters.Region(replay.Translated, emptyGold.Contains(row.ObservationId) ? 0 : row.Census.CandidatePeople, row.Census.CompleteForThreshold,
                        row.IdentifiedBlockingLoss, stock2097) != row.Region)
                    throw new InvalidDataException("CALIBRATOR_INDEPENDENT_PARITY");
                observations.Add(row.ObservationId, row);
                parityTicks += System.Diagnostics.Stopwatch.GetTimestamp()-parityStart;
            }
            if (args[1] == "3") scorer.ThresholdObserver = new(parameters, Observe);
            else scorer.GrantedDecisionObserver = Observe;
            scorer.DiagnosticObserver = (run, ids, _, _, directions, scores, candidates) =>
            {
                Phase("instrument-census");
                fusion?.Observe(db,ids,directions,scorer.StockWitnesses);
                var censusClock = System.Diagnostics.Stopwatch.StartNew();
                if (!observations.Keys.ToHashSet().SetEquals(ids) || ids.Count != observations.Count)
                    throw new InvalidDataException("ENGINEERING_COVERAGE");
                var records = scores.ToLookup(r => r.Source);
                if (privateRanks)
                {
                    var privateRecords = ids.ToDictionary(id => id, id => records[id].ToLookup(r => r.Person));
                    foreach (var id in ids)
                    foreach (var person in candidates[id])
                    {
                        var own = privateRecords[id][person.PessoaUuid].ToArray();
                        var scored = own.Where(r => r.Posterior is not null).ToArray();
                        if (scored.Any(r => r.LogOdds is null))
                            throw new InvalidDataException("ENGINEERING_PRIVATE_RANK_MISSING_LOGODDS");
                        var best = scored.OrderByDescending(r => r.LogOdds).ThenBy(r => r.Record).FirstOrDefault();
                        rankWitnesses.Add(new { Source = id, Person = person.PessoaUuid,
                            LogOdds = best?.LogOdds, Posterior = best?.Posterior, Records = own.Length,
                            ScoreableRecords = scored.Length });
                    }
                }
                foreach (var id in ids)
                {
                    var row = observations[id];
                    var census = row.Census;
                    var people = candidates[id].Select(c => c.PessoaUuid).ToHashSet();
                    var evidence = records[id].ToArray();
                    var scored = evidence.Where(r => r.Posterior.HasValue).ToArray();
                    if (row.RunId != run || census.CandidatePeople != people.Count
                        || evidence.Any(r => !people.Contains(r.Person) || r.Posterior.HasValue != r.LogOdds.HasValue)
                        || evidence.Select(r => r.Record).Distinct().Count() != evidence.Length
                        || census.SecureRecords != evidence.Length || census.ComparedRecords != evidence.Length
                        || census.ScoreableRecords != scored.Length || census.PeopleWithoutScoreableEvidence !=
                           people.Except(scored.Select(r => r.Person)).Count())
                        throw new InvalidDataException("ENGINEERING_CENSUS");
                }
                censusVerificationMs += censusClock.Elapsed.TotalMilliseconds;
                Phase("runner-post-census");
            };
        }
        var runner = V9DevRunnerSetup.CreateRunner(config, sql, scorer);
        runner.DevFailureObserver = journal is null ? null : journal.Failed;
        var preparationMs = phaseClock.Elapsed.TotalMilliseconds;
        scorer.DiagnosticPhaseObserver = traceEnabled ? Phase : null;
        scorer.DiagnosticPointObserver = journal is null ? null : journal.Point;
        scorer.DiagnosticFailureObserver = journal is null ? null : journal.Failed;
        runner.DevPhaseObserver = traceEnabled ? Phase : null;
        if (args[1] == "rollback")
        {
            if (cut != 1) throw new InvalidDataException("ENGINEERING_ROLLBACK_SCOPE");
            runner.DevPhaseObserver = phase =>
            {
                Phase(phase);
                if (phase == "publish-commit") throw new InvalidOperationException("ENGINEERING_INJECT_BEFORE_COMMIT");
            };
        }
        if (diagnosticFault is "sql-timeout" or "sql-error")
        {
            Phase("read-gold-open");
            using var fault = new Microsoft.Data.SqlClient.SqlCommand(diagnosticFault == "sql-timeout"
                ? "WAITFOR DELAY '00:00:03';" : "THROW 52982,'ENGINEERING_SYNTHETIC_PRIVATE_SENTINEL',1;",db)
                {CommandTimeout=1};
            await fault.ExecuteNonQueryAsync();
            throw new InvalidDataException("ENGINEERING_FAULT_NOT_REACHED");
        }
        if (diagnosticFault == "cancel") throw new OperationCanceledException("ENGINEERING_SYNTHETIC_PRIVATE_SENTINEL");
        if (diagnosticFault == "child-exit")
        {
            Phase("read-gold-open");
            Environment.Exit(47);
        }
        var result = await runner.RunV9ControlledDevAsync(new(LinkageRunType.INCREMENTAL, 9, null, null, null,
            100, 1, null, "V9_DEV_QUEUE", "PACKAGE_PROCESSED", delivery, true), attempt, default);
        if (result.Status != LinkageRunStatus.PUBLICADO || result.Elegiveis != result.Avaliados
            || auditDecisions && (result.Avaliados != observations.Count || observations.Values.Any(r => r.RunId != result.RunId)))
            throw new InvalidDataException("ENGINEERING_PUBLICATION");
        if (stock2097 && (!stockEvidence.Keys.ToHashSet().SetEquals(observations.Keys) || stockEvidence.Count != result.Avaliados))
            throw new InvalidDataException("STOCK2097_D7_RECEIPT_COVERAGE");
        journal?.PublicationReturned();
        if (diagnosticFault == "after-commit-before-receipt")
        {
            using var positive = new Microsoft.Data.SqlClient.SqlCommand("""
                SELECT COUNT_BIG(*) FROM identidade.linkage_resultado r JOIN identidade.linkage_run h
                ON h.linkage_run_id=r.linkage_run_id WHERE h.correlation_id=@delivery
                AND r.resultado_publicacao='NOVA_IDENTIDADE'
                AND r.motivo_publicacao='NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO';
                """,db);
            positive.Parameters.AddWithValue("@delivery",delivery);
            if (Convert.ToInt64(await positive.ExecuteScalarAsync(), System.Globalization.CultureInfo.InvariantCulture) < 1)
                throw new InvalidDataException("ENGINEERING_FAULT_NO_POSITIVE_CREATION");
            throw new InvalidDataException("ENGINEERING_AFTER_COMMIT_BEFORE_RECEIPT");
        }
        using var stream = new FileStream($"/private/round-2/threshold-{cut}.json", FileMode.CreateNew);
        await JsonSerializer.SerializeAsync(stream, new { attempt, delivery, cut, result, grant = scorer.Grant?.Id,
            observations = observations.Values.OrderBy(r => r.ObservationId), phases, elapsedMs = phaseClock.ElapsedMilliseconds,
            timingSchema = 2, candidateReadAuditObservations, rankWitnesses, groupWitnesses, fusionRows=fusion?.PrivateRows, anatomy,
            stock2097, stockEvidence, stockProposals = scorer.StockWitnesses, observerMilliseconds = new {
                preparationMs, independentReplayMs, censusVerificationMs, candidateReadAuditMs,
                classificationParityMs = parityTicks*1000d/System.Diagnostics.Stopwatch.Frequency,
                scope = "SUBSETS_OF_PHASE_INTERVALS_DO_NOT_ADD" } });
        journal?.Phase("receipt-written");
    }
}
#endif
