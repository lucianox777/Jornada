#!/usr/bin/env python3
"""Measure a single registered order inside a job sharing the eight ZIPs across three clean databases."""
from collections import Counter, defaultdict
import hashlib
import json
import os
import math
import re
from pathlib import Path
import runpy
import subprocess
import sys
import uuid

from v9_corpus_parity import admission_receipt
import e2e_accepted2099 as accepted2099
from e2e_http_admission import admit
from e2e_http_cohort import INPUT_FINGERPRINT, VERSION_DIGEST
WINNER = accepted2099.operational_winner()
from e2e_http_resources import ResourceWindow
import incremental_source_baseline as baseline
import incremental_p3_baseline as p3
import incremental_source_gap as gap
import incremental_source_rulers as rulers
from incremental_order_census import ORDERS, metrics, pending_census, require

repeat = runpy.run_path(str(Path(__file__).with_name("v9-incremental-repeat.py")))
http = repeat["http"]
identity = runpy.run_path(str(Path(__file__).with_name("v9-e2e-1k-identity-census.py")))
protected = identity["PROTECTED"]


def emit(path, value):
    with path.open("x") as out:
        json.dump(value, out, sort_keys=True, allow_nan=False)


def verify_publication_timing(phases, drain_ms):
    require(isinstance(phases, dict) and set(phases) == {"beforePublicationMs", "publicationToReturnMs", "runnerMs"}
            and all(type(v) in (int, float) and math.isfinite(v) and v > 0 for v in phases.values())
            and type(drain_ms) in (int, float) and math.isfinite(drain_ms)
            and phases["runnerMs"] <= drain_ms + 1
            and math.isclose(phases["beforePublicationMs"] + phases["publicationToReturnMs"],
                             phases["runnerMs"], abs_tol=0.001), "PUBLICATION_PHASE_TIMING")


def read_truth(fixture):
    oracle = {}
    for wave in (1, 2):
        folder = fixture / "ingestion" / f"wave-{wave:02}" / "delivery"
        raw = (folder / "bridge-truth.jsonl").read_bytes()
        seal = http.get_json(folder / "bridge-manifest.json")["truthSidecar"]
        require(seal["allowedForScoring"] is False and hashlib.sha256(raw).hexdigest().upper()==seal["sha256"], "TRUTH_SEAL")
        for line in raw.splitlines():
            row = json.loads(line)
            k = (row["GestorCodigo"], row["OpaquePersonId"], wave)
            require(k not in oracle, "DUPLICATE_VERSION")
            oracle[k] = row["BasePersonId"]
    require(len(oracle)==23204 and len(set(oracle.values()))==10000, "TRUTH_POPULATION")
    return oracle


def measure(root, order, diagnostic=None):
    pre = http.get_json(root / "cohort-input.json")
    admit(os.environ, pre)
    fixture = root / "fixture"
    number = "ABC".index(order) + 1
    folder = root / f"round-{number}"
    attempt = uuid.UUID(os.environ["JORNADA_V9_DEV_ATTEMPT"])
    http.API = f"http://127.0.0.1:{5088+number}"
    require(os.environ["ASPNETCORE_URLS"] == http.API and os.environ["INCREMENTAL_ROUND"]==str(number), "LISTENER")
    oracle = read_truth(fixture)
    final_projection = {}
    admitted_files = {}
    packages = {(p["wave"],p["manager"]):p for p in pre["deliveries"]}
    order_by_wave = ORDERS[order]
    sequence = [(w,g) for w in (1,2) for g in order_by_wave[w-1]]
    require(set(sequence)==set(packages) and len(sequence)==8, "PLAN")
    require(http.sql_scalar("SELECT CONCAT(admitido,'|',concluido) FROM ingestao.v9_fila_cursor",attempt)=="0|0"
            and all(not rows for rows in repeat["snapshot"](attempt).values()), "INITIAL_STATE")
    plan = dict(order=order, sha=os.environ["GITHUB_SHA"], attempt=str(attempt), winner=WINNER,
                corpus=pre["inputFingerprint"], truth=pre["originalVersionsDigest"],
                packages=[dict(wave=w, manager=g, zipSha256=packages[w,g]["zipSha256"]) for w,g in sequence])
    plan["corpusParity"] = admission_receipt(fixture, [(w,g,packages[w,g]["zipSha256"]) for w,g in sequence])
    require(sum(p["versions"] for p in plan["corpusParity"]["packages"]) == 23204, "CORPUS_PARITY_VOLUME")
    emit(folder/"order-plan.json",plan)
    pending = set()
    established = {}
    previous_gold = {}
    population = set(oracle.values())
    clocks, names, latest_evaluation, latest_decision = {}, {}, {}, {}
    reference = p3.load_reference()
    first_eligible = {}
    cuts = []
    affected = []
    first_states = {}
    accepted = accepted2099.enabled()

    def prepublication_states():
        # Read the whole admitted origin set before each drain. First sighting
        # defines the initial state of that origin, as in the functional 1k.
        values = {}
        for row in http.sql_rows(
            "SELECT CONCAT(gestor_codigo,'|',codigo_pessoa_origem,'|',estado) "
            "FROM serving.v_identidade_origem_progressiva;", attempt
        ):
            manager, origin, state = row.split("|")
            key = (manager, origin)
            require(key not in values, "DUPLICATE_ORIGIN")
            values[key] = state
        for key, state in values.items():
            first_states.setdefault(key, state)

    def published(ordinal, wave, item, observed):
        manager = item["manager"]
        require(sequence[ordinal-1]==(wave,manager) and item["zipSha256"].lower()==packages[wave,manager]["zipSha256"], "ORDINAL")
        if accepted:
            prepublication_states()
        methods = ",".join("'" + value + "'" for value in sorted(protected))
        if diagnostic:
            diagnostic.mark(ordinal, "head")
        precheck = repeat["current_links_sql"]() + f"""
            SELECT CONCAT('eligible|',p.pessoa_observacao_id)
            FROM silver.pessoa_observacao p LEFT JOIN #current v ON v.pessoa_observacao_id=p.pessoa_observacao_id
            WHERE p.cpf IS NULL AND (v.pessoa_observacao_id IS NULL OR v.status IN ('NAO_RESOLVIDO','CONFLITO')
                  OR v.metodo_resolucao='PENDENTE_PROBABILISTICO')
            UNION ALL
            SELECT CONCAT('protected|',pessoa_observacao_id,'|',LOWER(CONVERT(char(36),pessoa_uuid)))
            FROM #current WHERE status='RESOLVIDO' AND metodo_resolucao IN ({methods});
            SELECT CONCAT('resident|',pessoa_observacao_id,'|',pessoa_uuid,'|',metodo_resolucao)
            FROM #current WHERE status='RESOLVIDO' AND pessoa_uuid IS NOT NULL; COMMIT;"""
        before = {}
        propagated_before = {}
        rows = http.sql_rows(precheck, attempt)
        expected_ids = set()
        anchors = {}
        for row in rows:
            tag, *fields = row.split("|")
            if tag == "eligible" and len(fields) == 1:
                expected_ids.add(int(fields[0]))
            elif tag == "resident" and len(fields) == 3:
                require(int(fields[0]) not in before, "DUPLICATE_RESIDENT")
                before[int(fields[0])] = str(uuid.UUID(fields[1]))
                if fields[2] == rulers.PROPAGATION:
                    propagated_before[int(fields[0])] = before[int(fields[0])]
            else:
                require(tag == "protected" and len(fields) == 2, "PRECHECK_ROW")
                observation, target = fields
                require(int(observation) not in anchors, "DUPLICATE_PROTECTED_VERSION")
                anchors[int(observation)] = str(uuid.UUID(target))
        for obs in expected_ids:
            first_eligible.setdefault(obs, ordinal)
        if diagnostic:
            diagnostic.mark(ordinal, "drain")
        try:
            with ResourceWindow(folder) as timing, (folder/f"drain-{ordinal}.log").open("xb") as log:
                subprocess.run(["dotnet","tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll",
                                item["deliveryId"],str(ordinal)],stdout=log,stderr=log,check=True,
                               env={**accepted2099.runner_env(),"JORNADA_V9_E2E_PRIVATE_ROOT":str(folder)},timeout=3600)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as failure:
            from incremental_runner_diagnostic import record_failure
            record_failure(folder/f"drain-{ordinal}.log",
                failure.returncode if isinstance(failure, subprocess.CalledProcessError) else 124,
                ordinal, isinstance(failure, subprocess.TimeoutExpired))
            raise
        finally:
            if diagnostic:
                diagnostic.read_probe(folder/f"phases-{ordinal}.log")
        if diagnostic:
            diagnostic.mark(ordinal, "publication_receipt")
        require(http.sql_scalar(repeat["receipt_query"](ordinal,item["deliveryId"],item["zipSha256"],WINNER),attempt)=="1", "PUBLICATION")
        if diagnostic:
            diagnostic.mark(ordinal, "snapshot")
        rows=repeat["snapshot"](attempt,order_census=True,individual=True,p3_proof=True)
        if os.environ.get("JORNADA_P3_TARGET_ORDER") in ("vinculo-vigente", "cpf-vigente") or accepted2099.selected():
            http.sql_rows("EXEC identidade.sp_conferir_vinculo_vigente;", attempt)
        proof = repeat["publication_proof"](rows)
        require(len(rows["versions"])==observed and len(rows["deliveries"])==ordinal and not rows["facts"], "CENSUS")
        gold={r["personUuid"]:r["goldState"] for r in rows["gold"]}
        require(all(r["goldState"]==r["servingState"] for r in rows["gold"]), "GOLD_SERVING")
        sql_run=http.sql_scalar(f"SELECT run_id FROM ingestao.v9_fila_entrega WHERE ordinal={ordinal}",attempt)
        if diagnostic:
            diagnostic.mark(ordinal, "witness")
        with (folder/f"rank-{ordinal}.json").open() as stream:
            witness=json.load(stream)
        require(uuid.UUID(witness["run"])==uuid.UUID(sql_run) and uuid.UUID(witness["delivery"])==uuid.UUID(item["deliveryId"]) and witness["cut"]==ordinal,"SCORE_RUN")
        def key(row):return (row["gestor"],row["origem"],row["versao"])
        admitted_files[ordinal] = item["fileName"]
        by_key={key(r):r for r in rows["versions"]}
        keys_by_id={r["probeId"]:key(r) for r in rows["versions"]}
        admissions={k:r["ordinal"] for k,r in by_key.items()}
        source_key=lambda k:(k[0],k[1],sequence[admissions[k]-1][0])
        bases={k:oracle[source_key(k)] for k in by_key}
        expected={k for k in oracle if (k[2],k[0]) in sequence[:ordinal]}
        require(len(keys_by_id)==len(by_key)==len(expected)==observed and {source_key(k) for k in by_key}==expected,"TRUTH_JOIN")
        destinations={}
        next_pending=set()
        for k,r in by_key.items():
            target=r["currentUuid"] if r["estado"]=="RESOLVIDO" else None
            require(target is None or gold.get(target)=="REFERENCIA","MISSING_GOLD")
            if k in established:require(target==established[k],"ESTABLISHED_REFERENCE_CHANGED")
            if target and r["metodo"] in protected:established[k]=target
            if not r["hasCpf"] and (target is None or r["metodo"]=="PENDENTE_PROBABILISTICO"):next_pending.add(k)
            destinations[k]=target
        require(all(i in keys_by_id and (destinations[keys_by_id[i]] or "").lower()==u for i,u in anchors.items()),
                "PROTECTED_REFERENCE_CHANGED_DURING_PUBLICATION")
        decisions={key(r):r for r in rows["decisions"] if r["ordinal"]==ordinal}
        groups={keys_by_id[r["source"]]:r["group"] for r in witness["sources"]}
        witness_ids = {r["source"] for r in witness["sources"]}
        require(expected_ids == witness_ids and len(groups) == len(witness["sources"]), "SCORED_COUNT")
        first = {keys_by_id[i]: cut for i, cut in first_eligible.items()}
        current = {keys_by_id[i] for i in expected_ids}
        proven = rulers.propagation_keys(by_key, destinations, rows["propagationEvents"])
        latest_decision.update(decisions)
        missing, early = rulers.unexplained_sources(by_key, destinations, propagated_before, set(first),
                                                    latest_decision, proven, protected)
        missing.update(current - decisions.keys())
        if missing:
            diagnostic_counts = gap.diagnose(ordinal, missing, by_key, bases, destinations, before, expected_ids,
                                             witness_ids, rows["propagationEvents"])
            emit(folder / "source-gap.json", gap.public_receipt(diagnostic_counts, ordinal))
            require(False, "ELIGIBLE_WITHOUT_DECISION")
        require(current == groups.keys() == decisions.keys() and len(decisions) ==
                sum(r["ordinal"] == ordinal for r in rows["decisions"]), "SCORED_COUNT")
        require(len(proven) == proof["propagatedObservations"] and
                proven == {k for k, r in by_key.items() if r["metodo"] == rulers.PROPAGATION},
                "PROPAGATION_PROVENANCE")
        phase_times=http.get_json(folder/f"timing-{ordinal}.json")
        require(set(phase_times)=={"readMs","snapshotMs","groupingMs","scoringMs","translationMs"} and
                all(type(v) in (float,int) and math.isfinite(v) and v>=0 for v in phase_times.values()),"PHASE_TIMING")
        origins={(r["gestor"],r["origem"]):r for r in rows["origins"]}
        require(len(origins)==len(rows["origins"]),"DUPLICATE_ORIGIN")
        for k,r in decisions.items():
            target=r["publishedUuid"]
            require(r["resultado_publicacao"] in ("INDEFINIDA","NOVA_IDENTIDADE","ASSOCIACAO_EXISTENTE") and
                    ((r["resultado_publicacao"]=="INDEFINIDA")==(target is None)),"PUBLICATION_STATE")
            if target is None:
                require(destinations[k] is None or by_key[k]["metodo"] in protected or k in proven,"UNPROTECTED_ABSTENTION")
            else:
                require(target==destinations[k] and origins[k[:2]]["canonicalUuid"]==target,"DESTINATION")
        for k, previous in latest_decision.items():
            if previous["publishedUuid"] is not None and previous["publishedUuid"] != destinations[k]:
                require(k in proven or by_key[k]["metodo"] in protected, "ACCEPTED_DESTINATION")
        if diagnostic:
            diagnostic.mark(ordinal, "population")
        quality,fused,split=metrics(bases,destinations)
        if accepted2099.enabled():accepted2099.verify_pair_safety(quality)
        trajectory=pending_census(ordinal,admissions,decisions,next_pending,groups,pending)
        revisited={k for k in decisions if admissions[k] < ordinal}
        pending.clear();pending.update(next_pending)
        workload={}
        for label, eligible in (("new",set(decisions)-revisited),("prior",revisited)):
            ids={i for i,k in keys_by_id.items() if k in eligible}
            workload[label]=dict(eligible=len(ids),candidateReferenceIncidences=sum(len(r["candidates"]) for r in witness["sources"] if r["source"] in ids),
                                 distinctGoldReferences=len({p for r in witness["sources"] if r["source"] in ids for p in r["candidates"]}),
                                 goldEvidenceRows=sum(r["source"] in ids for r in witness["gold"]),
                                 silverDirectionalRows=sum(r["source"] in ids for r in witness["silver"]))
        gold_state = {r["personUuid"]:(r["goldState"],r["clockUtc"]) for r in rows["gold"]}
        inserted = gold_state.keys() - previous_gold.keys()
        updated = {u for u in gold_state.keys() & previous_gold.keys() if gold_state[u] != previous_gold[u]}
        removed = previous_gold.keys() - gold_state.keys()
        touched = dict(resident=len(gold_state), inserted=len(inserted), updated=len(updated), removed=len(removed))
        previous_gold.clear()
        previous_gold.update(gold_state)
        if diagnostic:
            diagnostic.count(ordinal, priorPendingReevaluated=trajectory["priorPendingReevaluated"],
                             referencesConsulted=len({p for r in witness["sources"] for p in r["candidates"]}),
                             affectedIdentities=len(inserted)+len(updated)+len(removed))
            diagnostic.scorer[ordinal]=phase_times
            diagnostic.mark(ordinal,"index_count")
        index_rows = int(http.sql_scalar("SELECT COUNT_BIG(*) FROM identidade.blocking_chave_v9",attempt))
        require(index_rows > 0, "INDEX_COVERAGE")
        if diagnostic:
            diagnostic.mark(ordinal, "cut_receipt")
        affected.append(dict(fused=sorted(fused),split=sorted(split)))
        cuts.append(dict(ordinal=ordinal,wave=wave,manager=manager,zipSha256=item["zipSha256"],quality=quality,
                         pending=trajectory, protectedVerified=len(anchors), goldIdentities=touched, indexRows=index_rows, workload=workload, scorerTiming=phase_times, referencesConsulted=len({p for r in witness["sources"] for p in r["candidates"]}),
                         goldRecordScoreRows=len(witness["gold"]),silverDirectionalScoreRows=len(witness["silver"]),
                         newVersions=item["versions"],linkage=timing.receipt(len(decisions)),http=item["submit"],processor=item["processor"]))
        if os.environ.get("JORNADA_PROCESSOR_PHASES") == "true":
            require(item.get("processorInternal", {}).get("lots") == len(item["lotVersions"]), "PROCESSOR_TIMING_LOTS")
            cuts[-1]["processorInternal"] = item["processorInternal"]
        if diagnostic:
            diagnostic.mark(ordinal, "individual_comparison")
        stable = {k:(k[0], bases[k], source_key(k)[2]) for k in by_key}
        require(len(set(stable.values())) == len(by_key), "ORACLE_VERSION_KEYS")
        if ordinal == 8:
            public_rows = [
                dict(manager=k[0], opaque=k[1], package=admitted_files[r["ordinal"]], hasCpf=r["hasCpf"],
                     currentStatus=r["estado"], currentUuid=str(uuid.UUID(destinations[k])) if destinations[k] else None,
                     runResult=latest_decision.get(k, {}).get("resultado_publicacao"))
                for k, r in by_key.items()
            ]
            with ResourceWindow(folder) as serving:
                sample = http.public_identity_sample(fixture,public_rows)
            final_projection.update(sample=sample, metrics=serving.receipt(4))
        source, groups, misses, truth_members, operational = rulers.measure(
            ordinal, bases, destinations, first, current, latest_decision, proven, early,
            population, identity["source_fdr_groups"])
        operational["referencesWithPublishedRun"] = sum(e["withPublishedRun"] for e in rows["propagationEvents"])
        operational["referencesWithoutRun"] = len(proven) - operational["referencesWithPublishedRun"]
        evidence = baseline.evaluation_witness(bases, keys_by_id, witness, before, decisions, truth_members)
        latest_evaluation.update(evidence)
        causes = baseline.loss_counts(misses, truth_members, latest_evaluation, by_key, destinations, quality["fn"])
        # temporal_state consumes only this post-publication snapshot. No further runtime call reads it.
        repeat["temporal_state"](rows, clocks, ordinal)
        components = baseline.semantic_components(rows, stable, by_key, destinations, next_pending,
                                                 fused, split, names, propagation_scope=(early, first))
        baseline.fusion_history(folder/f"fusion-private-{ordinal}.jsonl", bases, by_key, destinations,
                                protected, evidence, truth_members, rows, before, keys_by_id)
        emit(folder/f"source-groups-{ordinal}.json",groups)
        with (folder/f"source-bound-{ordinal}.log").open("xb") as log:
            subprocess.run(["dotnet","tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll",
                            item["deliveryId"],str(ordinal),"source-fdr"],stdout=log,stderr=log,check=True,
                           env={**accepted2099.runner_env(),"JORNADA_V9_E2E_PRIVATE_ROOT":str(folder)},timeout=60)
        bound = http.get_json(folder/f"source-bound-{ordinal}.json")
        require(bound["TotalAccepted"] == source["accepted"] and bound["FalseAccepted"] == source["falseAccepted"]
                and bound["ComparedConfigurations"] == 24 and bound["PredeclaredMaximumAcceptedPerIdentity"] == 8
                and bound["IndependentGroups"] == len(population) and bound["OperationallyCertified"] is False,
                "SOURCE_BOUND_RECONCILIATION")
        cuts[-1]["individual"] = dict(componentSha256=components, source=source, operationalSources=operational,
                                      bound=bound, publicationProof=proof,
                                      falseNegativeCauses=causes,
                                      historicalPairParity=baseline.historical_pairs(order, ordinal, quality))
        if os.environ.get("JORNADA_P3_TARGET_ORDER") in ("vinculo-vigente", "cpf-vigente") or accepted2099.selected():
            from incremental_p3_pair_state import candidate_reference
            if os.environ["JORNADA_P3_TARGET_ORDER"] == "vinculo-vigente":
                require(components == candidate_reference()["orders"][order][ordinal - 1], "CURRENT_LINK_REFERENCE_DIGEST")
            phase_receipt = http.get_json(folder / f"runner-phase-{ordinal}.json")
            verify_publication_timing(phase_receipt, cuts[-1]["linkage"]["elapsedMs"])
            cuts[-1]["runnerTiming"] = phase_receipt
            cuts[-1]["currentLinkOracleVerified"] = True
        if os.environ.get("JORNADA_P3_TARGET_ORDER") == "cpf-vigente":
            import incremental_cpf_review as cpf_review
            cuts[-1]["cpfReview"] = cpf_review.read_cut(item["deliveryId"], ordinal, lambda sql: http.sql_scalar(sql, attempt))
        accepted2099.after_package(item["deliveryId"],ordinal,folder)
        cuts[-1]["p3Comparison"] = p3.compare_cut(reference[order, ordinal], cuts[-1])
        if accepted:
            from accepted2099_states import aggregate
            from stock2097_split_bases import split_bases
            admitted_oracle = defaultdict(dict)
            for row in rows["versions"]:
                key = (row["gestor"], row["origem"])
                admitted_oracle[key[0]][key[1]] = bases[(row["gestor"], row["origem"], row["versao"])]
            division = split_bases(
                [{"manager": manager, "origins": sources}
                 for manager, sources in admitted_oracle.items()], rows, rows["versions"])
            require(division["splitBases"] == quality["splitBases"], "STATE_SPLIT_CENSUS")
            cuts[-1]["splitCategories"] = {key: value for key, value in division.items() if key != "groups"}
            states = Counter(row["estado"] for row in origins.values())
            cuts[-1]["indefinidaOrigins"] = states["INDEFINIDA"]
            if ordinal == 8:
                cuts[-1]["progressiveStates"] = aggregate(
                    first_states, {key: row["estado"] for key, row in origins.items()})
        emit(folder/f"aggregate-cut-{ordinal}.json", cuts[-1])
        if diagnostic:
            diagnostic.completed=ordinal
            diagnostic.mark(ordinal, "cut_receipt")
    http.ingest(fixture,attempt,10000,cohort=True,manager_order={i:order_by_wave[i-1] for i in (1,2)},after_delivery=published,receipt_dir=folder,diagnostic=diagnostic)
    require(len(cuts)==8 and cuts[-1]["quality"]["people"]==10000 and cuts[-1]["quality"]["versions"]==23204,"FINAL_CENSUS")
    emit(folder/"affected-private.json",affected)
    result = dict(plan=plan, cuts=cuts, serving=final_projection)
    if accepted2099.enabled():result["acceptedDevProfile"]=accepted2099.receipt()
    if os.environ.get("JORNADA_P3_TARGET_ORDER") == "cpf-vigente":
        from incremental_cpf_review import reference_coverage, summarize
        from incremental_p3_pair_state import candidate_reference
        result["cpfReview"] = summarize(cuts)
        result["cpfReferenceDifferences"] = reference_coverage(cuts, candidate_reference()["orders"][order])
    if accepted:
        result["p1CategoryContrast"] = accepted2099.order_contrast(result, reference)
    emit(folder/"order.json", result)
    emit(Path(os.environ["RUNNER_TEMP"]) / f"v9-incremental-order-{order}.json",
         dict(schema="V9_DEV_INCREMENTAL_10K_ORDER_P3_V1", run=os.environ["GITHUB_RUN_ID"],
              attempt=os.environ["GITHUB_RUN_ATTEMPT"], **result))
    if accepted:
        accepted2099.verify_order_policy(result, reference)



def validate_order(round_, changed, reference):
    plan, cuts = round_["plan"], round_["cuts"]
    require((plan["corpus"],plan["truth"],plan["winner"])==(INPUT_FINGERPRINT,VERSION_DIGEST,accepted2099.CHILD if accepted2099.selected() else WINNER), "SCIENTIFIC_PINS")
    serving = round_.get("serving", {})
    sample, cost = serving.get("sample", {}), serving.get("metrics", {})
    require(sample.get("status") == "PASS" and sample.get("cpfResolveMatchesSql") is True
            and sample.get("associatedPersonRoutes") == 3 and cost.get("rows") == 4
            and all(type(cost.get(field)) is int and cost[field] > 0 for field in
                    ("samples","elapsedMs","rssBytes","diskBytes")), "COHORT_SERVING_SAMPLE")
    require(len(cuts)==len(changed)==len(plan["packages"])==8, "COMPLETE_CUTS")
    require(cuts[-1]["quality"]["people"]==10000 and cuts[-1]["quality"]["versions"]==23204, "FINAL_COVERAGE")
    expected=[(wave,g) for wave in (1,2) for g in ORDERS[plan["order"]][wave-1]]
    for ordinal,(cut,package,pair,people) in enumerate(zip(cuts,plan["packages"],expected,changed),1):
        require(cut["ordinal"]==ordinal and pair==(cut["wave"],cut["manager"])==(package["wave"],package["manager"]) and
                cut["zipSha256"].lower()==package["zipSha256"] and re.fullmatch(r"[0-9a-f]{64}",package["zipSha256"]), "CUT_BINDING")
        q=cut["quality"]
        require(q["tp"]+q["fp"]==q["predictedPairs"] and q["tp"]+q["fn"]==q["truePairs"] and
                min(q["tp"],q["fp"],q["fn"])>=0 and len(set(people["split"]))==q["splitBases"] and
                len(set(people["fused"]))==q["fusedBases"], "QUALITY_COUNTS")
        require(all(all(cut[stage][field]>0 for field in ("samples","elapsedMs","rssBytes","diskBytes"))
                    for stage in ("http","processor","linkage")), "MISSING_STAGE_METRICS")
    if os.environ.get("JORNADA_P3_TARGET_ORDER") == "cpf-vigente":
        from incremental_cpf_review import reference_coverage, summarize
        from incremental_p3_pair_state import candidate_reference
        expected = candidate_reference()["orders"][plan["order"]]
        require(round_.get("cpfReview") == summarize(cuts) and
                round_.get("cpfReferenceDifferences") == reference_coverage(cuts, expected), "CPF_REVIEW_ORDER")
    for cut in round_["cuts"]:
        if os.environ.get("JORNADA_P3_TARGET_ORDER") in ("vinculo-vigente", "cpf-vigente") or accepted2099.selected():
            verify_publication_timing(cut.get("runnerTiming"), cut["linkage"]["elapsedMs"])
        if os.environ.get("JORNADA_PROCESSOR_PHASES") == "true":
            from incremental_processor_timing import verify_receipt
            verify_receipt(cut.get("processorInternal"))
        ops = cut["individual"]["operationalSources"]
        require(ops["referencesWithPublishedRun"] + ops["referencesWithoutRun"] ==
                cut["individual"]["publicationProof"]["propagatedObservations"], "PROPAGATION_LEDGER_COUNT")
        rulers.validate(cut["individual"]["source"], cut["individual"]["operationalSources"],
                        cut["individual"]["publicationProof"]["propagatedObservations"])
        require(cut.get("p3Comparison") == p3.compare_cut(reference[round_["plan"]["order"],cut["ordinal"]], cut),
                "P3_COMPARISON_RECEIPT")


def consolidate(root):
    from itertools import combinations
    meta = dict(schema="V9_DEV_INCREMENTAL_10K_ORDERS_P3_V1", run=os.environ["GITHUB_RUN_ID"],
                attempt=os.environ["GITHUB_RUN_ATTEMPT"], sha=os.environ["GITHUB_SHA"])
    path = Path(os.environ["RUNNER_TEMP"])/"v9-incremental-orders.json"
    runner_path = path.parent/'incremental-runner-diagnostic.json'
    if runner_path.is_file():
        from incremental_runner_diagnostic import validate as validate_runner
        meta['runnerDiagnostic'] = validate_runner(http.get_json(runner_path),
            meta['sha'], meta['run'], meta['attempt'])
    if os.environ.get("JORNADA_P3_CAUSAL") == "true":
        marker = root / "causal-state/active"
        if not marker.is_file() or marker.is_symlink() or marker.read_text() != "P3":
            emit(path, dict(**meta, measured=False, acceptanceEvaluated=False, reason="CAUSAL_STATE_INCOMPLETE", rounds=[]))
            return
    states = {order:os.environ[f"ORDER_{order}_OUTCOME"] for order in ORDERS}
    if any(state != "success" for state in states.values()):
        partial = []
        for number, order in enumerate(ORDERS, 1):
            folder = root/f"round-{number}"
            cuts = [http.get_json(file) for file in sorted(folder.glob("aggregate-cut-*.json"))]
            require([c["ordinal"] for c in cuts] == list(range(1, len(cuts)+1)), "PARTIAL_CUT_SEQUENCE")
            entry = dict(order=order, outcome=states[order], cuts=cuts)
            if accepted2099.selected() and cuts:
                entry["p1CategoryContrast"] = accepted2099.order_contrast(
                    {"plan": {"order": order}, "cuts": cuts}, p3.load_reference())
            gap_file = folder / "source-gap.json"
            if gap_file.is_file():
                require(states[order] == "failure", "SOURCE_GAP_ORDER")
                entry["sourceGap"] = gap.public_receipt(http.get_json(gap_file), len(cuts) + 1)
            partial.append(entry)
        emit(path, dict(**meta, measured=False, costMeasurement="INCOMPLETE", rounds=partial, comparisons=[]))
        return
    rounds=[http.get_json(root/f"round-{i}/order.json") for i in range(1,4)]
    impacts=[http.get_json(root/f"round-{i}/affected-private.json") for i in range(1,4)]
    require([r["plan"]["order"] for r in rounds]==list("ABC") and len({r["plan"]["attempt"] for r in rounds})==3,"DISTINCT_ORDERS")
    def packages(r):return {(p["wave"],p["manager"]):p["zipSha256"] for p in r["plan"]["packages"]}
    require(all(packages(r)==packages(rounds[0]) and len(packages(r))==8 and r["plan"]["sha"]==os.environ["GITHUB_SHA"] for r in rounds),"SHARED_INPUT")
    parity = rounds[0]["plan"].get("corpusParity", {})
    require(parity.get("schema") == "V9_CORPUS_V2_PARITY_V2" and
            re.fullmatch(r"[0-9a-f]{64}", parity.get("receiptSha256", "")) and
            all(r["plan"].get("corpusParity") == parity for r in rounds), "SHARED_CORPUS_PARITY")
    evidence = parity.get("packages", [])
    require(len(evidence) == 8 and sum(p["versions"] for p in evidence) == 23204 and
            {(p["wave"], p["manager"]): p["zipSha256"] for p in evidence} == packages(rounds[0]), "PARITY_BINDING")
    reference = p3.load_reference()
    for round_, changed in zip(rounds, impacts):
        validate_order(round_, changed, reference)
    differences=[]
    for a,b in combinations(range(3),2):
        for cut in (4,8):
            # Equal admitted corpora at wave boundaries; intermediate stocks differ.
            delta={field:rounds[b]["cuts"][cut-1]["quality"][field]-rounds[a]["cuts"][cut-1]["quality"][field]
                   for field in ("tp","fp","fn","fusedGold","splitBases","resolved")}
            changes={}
            for field in ("fused","split"):
                left,right=[set(impacts[i][cut-1][field]) for i in (a,b)]
                changes[field]=dict(onlyFirst=len(left-right),onlySecond=len(right-left),both=len(left&right))
            differences.append(dict(first="ABC"[a],second="ABC"[b],cut=cut,delta=delta,affected=changes))
    if os.environ.get("JORNADA_P3_CAUSAL") == "true":
        require(all(r["pairedCausality"]["paired"] is True and r["pairedCausality"]["acceptanceEvaluated"] is False
                    and r["pairedCausality"]["order"] == r["plan"]["order"] and len(r["pairedCausality"]["cuts"]) == 8
                    for r in rounds), "CAUSAL_DIAGNOSTIC_COVERAGE")
        meta["acceptanceEvaluated"] = False
    comparisons = [c["p3Comparison"] for r in rounds for c in r["cuts"]]
    unchanged = all(not c["differentComponents"] for c in comparisons)
    fdr_ok = all(c["sourceFdrWithinLimit"] for c in comparisons)
    matching = all(c["individual"]["historicalPairParity"] for r in rounds for c in r["cuts"])
    result = dict(**meta, measured=True, rounds=rounds, comparisons=differences,
                    historicalPairParity=matching, referenceReceiptSha256=p3.REFERENCE_SHA256,
                    requiresCausalComparison=not unchanged, sourceFdrWithinLimit=fdr_ok, fusionContrast=baseline.contrast_fusions(root, impacts))
    if accepted2099.selected():
        result.update(acceptanceBasis='ADOPTED_DEV_2099_ORACLE',p1Role='HISTORICAL_DIAGNOSTIC',
                      acceptedDevProfiles=accepted2099.read_reports([r['plan']['attempt'] for r in rounds]))
        accepted2099.verify_orders(result)
    emit(path,result)


if __name__=="__main__":
    private=Path(os.environ["JORNADA_V9_E2E_PRIVATE_ROOT"])
    try:
        if sys.argv[1]=="consolidate":
            if os.getenv("JORNADA_ORDER_A_DIAGNOSTIC") == "true":
                from incremental_order_diagnostic import publish
                publish(private)
            else:
                consolidate(private)
        elif os.getenv("JORNADA_ORDER_A_DIAGNOSTIC") == "true":
            require(sys.argv[1] == "A", "DIAGNOSTIC_SCOPE")
            from incremental_order_diagnostic import Diagnostic
            with Diagnostic(private, private) as diagnostic:
                measure(private,"A", diagnostic)
        else:
            measure(private,sys.argv[1])
    except Exception as error:
        code = str(error)
        # Keys and parser errors can contain a private source version.
        if not re.fullmatch(r"[A-Z][A-Z0-9_]{2,90}",code):
            from incremental_order_diagnostic import error_location
            location = error_location(error.__traceback__)
            kind = {KeyError:"missing_key", subprocess.TimeoutExpired:"timeout",
                    subprocess.CalledProcessError:"child_exit", json.JSONDecodeError:"json_decode",
                    ValueError:"validation", MemoryError:"memory"}.get(type(error),"other")
            code = "INCREMENTAL_ORDER_PRIVATE_STEP_FAILED " + kind
            if location:
                code += f" {location['module']} line={location['line']}"
        raise SystemExit(code) from None
