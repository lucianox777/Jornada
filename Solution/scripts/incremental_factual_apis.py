"""Validate the public 1k projections against the final private incremental state."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import runpy
import uuid

from incremental_order_census import metrics, require


def peer(name):
    return runpy.run_path(str(Path(__file__).with_name(name)))


def versions(fixture, rows, deliveries):
    oracle = {}
    origins = {}
    for wave in (1, 2):
        directory = fixture / "ingestion" / f"wave-{wave:02}" / "delivery"
        raw = (directory / "bridge-truth.jsonl").read_bytes()
        seal = json.loads((directory / "bridge-manifest.json").read_bytes())["truthSidecar"]
        require(seal["path"] == "bridge-truth.jsonl" and seal["allowedForScoring"] is False and
                seal["sha256"].lower() == hashlib.sha256(raw).hexdigest(), "FACTUAL_TRUTH")
        for line in raw.splitlines():
            item = json.loads(line)
            key = item["GestorCodigo"], item["PackageFileName"], item["OpaquePersonId"]
            require(item["Status"] == "MATERIALIZADA" and item["ExclusionReason"] is None and key not in oracle,
                    "FACTUAL_VERSION_TRUTH")
            base = item["BasePersonId"]
            require(item["Partition"] in {"TRAIN","VALIDATION","TEST"} and isinstance(base,str) and base
                    and origins.setdefault((key[0],key[2]),base) == base, "FACTUAL_TRUTH_ORIGIN")
            oracle[key] = base
    require(len(set(oracle.values())) == 1000 and len(deliveries) == 8, "FACTUAL_BASES")
    latest = {}
    for r in sorted(rows["decisions"],key=lambda r:r["ordinal"]):
        latest[r["gestor"],r["origem"],r["versao"]]=r
    by_uuid = {r["personUuid"]:r["goldState"] for r in rows["gold"]}
    census, mapped, anchors = [], {}, defaultdict(set)
    cpf_origins = Counter()
    protected = {}
    for r in rows["versions"]:
        pkg = deliveries[r["ordinal"]-1]
        key = r["gestor"],pkg["fileName"],r["origem"]
        require(r["estado"] in ("RESOLVIDO","CONFLITO","NAO_RESOLVIDO"), "FACTUAL_SOURCE_STATE")
        resident = r["currentUuid"]
        target = str(uuid.UUID(resident)) if r["estado"] == "RESOLVIDO" and resident else None
        require(pkg["manager"] == key[0] and key in oracle and key not in mapped and
                (target is not None) == (r["estado"] == "RESOLVIDO"), "FACTUAL_VERSION_PUBLICATION")
        if target:
            require(by_uuid.get(resident) == "REFERENCIA", "FACTUAL_GOLD_REFERENCE")
        has_cpf = r.get("cpf") is not None
        if has_cpf:
            require(target and r["metodo"] == "CPF_DETERMINISTICO", "FACTUAL_PROTECTED")
            require(protected.setdefault((key[0],key[2]),target) == target, "FACTUAL_CPF_ORIGIN")
            cpf_origins[key[0],key[2]] += 1
            anchors[target].add((oracle[key],key[0],key[2]))
        decision = latest.get((key[0],key[2],r["versao"]), {})
        census.append(dict(manager=key[0],package=key[1],opaque=key[2],hasCpf=has_cpf,
                           currentUuid=target,currentStatus=r["estado"],currentMethod=r["metodo"],
                           runResult=decision.get("resultado_publicacao")))
        mapped[key] = target
    require(mapped.keys() == oracle.keys(), "FACTUAL_VERSION_COVERAGE")
    pair, _, _ = metrics(oracle,mapped)
    cross = sum(any(base == oracle[r["manager"],r["package"],r["opaque"]] and
                    (manager, opaque) != (r["manager"],r["opaque"])
                    for base,manager,opaque in anchors.get(r["currentUuid"],()))
                for r in census if not r["hasCpf"] and r["runResult"]=="ASSOCIACAO_EXISTENTE")
    require(pair["fusedGold"] == 0 and any(count > 1 for count in cpf_origins.values()) and cross > 0,
            "FACTUAL_IDENTITY_CENSUS")
    return census, dict(schema="V9_P3_1K_IDENTITY_CENSUS_V1",status="PASS",baseIdentities=1000,
                        sourceVersions=len(census),crossOriginCpfAssociations=cross,**pair)


def verify(fixture, folder, attempt, http, rows):
    # Only exercise the projections after the eight measured cuts of round two.
    require(http.API == "http://127.0.0.1:5090", "FACTUAL_LISTENER")
    delivered = http.get_json(folder/"deliveries-private.json")
    census, result = versions(fixture, rows, delivered)
    for name, obj in (("sql-census.json", census), ("identity-receipt.json",result),
                      ("deliveries-private.json",delivered)):
        with (fixture/name).open("x") as f:
            json.dump(obj,f)
    import e2e_accepted2099 as accepted2099
    sql = f"""SELECT CONCAT(LOWER(CONVERT(char(36),r.linkage_run_id)),'|',r.registros_elegiveis,'|',r.avaliados)
             FROM ingestao.v9_fila_entrega q JOIN identidade.linkage_run r ON r.linkage_run_id=q.run_id
             JOIN identidade.modelo_linkage m ON m.modelo_id=r.modelo_id
             WHERE r.status='PUBLICADO' AND r.tipo_run='INCREMENTAL' AND r.modelo_versao=9
               AND r.registros_elegiveis=r.avaliados
               AND m.snapshot_referencia='{accepted2099.operational_winner()}'
             ORDER BY q.ordinal"""
    runs = []
    for line in http.sql_rows(sql,attempt):
        run,eligible,evaluated=line.split("|")
        runs.append(dict(runId=str(uuid.UUID(run)),eligible=int(eligible),evaluated=int(evaluated)))
    require(len(runs)==8, "FACTUAL_PUBLISHED_RUNS")
    http.api(fixture)
    for script in ("v9-e2e-1k-person-census.py","v9-e2e-1k-factual.py","v9-e2e-1k-system-api.py"):
        tool = peer(script)
        tool["HTTP"].API = http.API
        if script.endswith("system-api.py"):
            tool["verify"](fixture,incremental_runs=runs,attempt=attempt)
        elif script.endswith("factual.py"):
            try:
                tool["verify"](fixture,attempt)
            except tool["MissingAttributionClass"]:
                require(http.get_json(fixture/"factual-receipt.json")["status"] == "FAIL", "FACTUAL_FAILURE_RECEIPT")
        else:
            tool["verify"](fixture,attempt)
    receipts = {key:http.get_json(fixture/(key+"-receipt.json")) for key in
                ("person-census","factual","system-api","api")}
    require(all(r["status"]=="PASS" for name,r in receipts.items() if name != "factual"), "FACTUAL_RECEIPTS")
    return dict(identity=result,checks=receipts,publishedRuns=len(runs))


def functional_receipt(second, apoio, sha, run, attempt, directed, *, accepted_profile=False):
    from incremental_directed_fact import receipt as expected_directed
    gate = peer("e2e-integral-dev-evidence.py")
    require(second["plan"]["commit"] == sha and gate["typed_apoio_receipt"](apoio,sha,run,attempt),
            "FACTUAL_APOIO_BINDING")
    check = second["factualApis"]
    system = check["checks"]["system-api"]
    require(check["publishedRuns"] == 8 and system["monitorRunType"] == "INCREMENTAL"
            and system["monitorRunsCompared"] == 5 and system["monitorDeliveries"] == 8
            and system["resultadoDeliveries"] == 8 and system["monitorResidentComponents"] == 3
            and system["auditedSemiblindDenials"] == 3 and system["semiblindDisabledNegatives"] == [401,403,503]
            and system["typedPersonAndRestrictedRoutes"] == ["AA01","CRA1"], "FACTUAL_SYSTEM_COVERAGE")
    states = second["progressiveStates"]
    require((states["sha"],states["githubRun"],states["attempt"]) == (sha,run,attempt)
            and states["managers"] == 4 and states["origins"] >= 1000
            and (accepted_profile or states["transitions"]["PROVISORIA_INDEFINIDA"] > 0)
            and states["transitions"]["REFERENCIA_REFERENCIA"] > 0, "FACTUAL_PROGRESSIVE_STATES")
    facts = check["checks"]["factual"]
    if json.dumps(directed, sort_keys=True) != json.dumps(expected_directed(sha,run,attempt,11), sort_keys=True):
        raise ValueError("DIRECTED_FUNCTIONAL_PROOF_REQUIRED")
    expected_status = "PASS" if facts["unattributed"] > 0 else "FAIL"
    require(facts["facts"] == facts["attributed"] + facts["unattributed"] == 16
            and facts["attributed"] == facts["apiFacts"] > 0 and facts["unattributed"] >= 0
            and facts["status"] == expected_status and facts["benefits"] == facts["services"] == 8
            and facts["truthOutsideZip"] is True, "FACTUAL_LAYERS")
    require(all(r["status"] == "PASS" for key,r in check["checks"].items() if key != "factual")
            and check["identity"]["baseIdentities"] == 1000 and check["identity"]["fusedGold"] == 0
            and check["checks"]["api"]["cpfResolveMatchesSql"] is True
            and check["checks"]["person-census"]["managers"] == 4, "FACTUAL_CENSUS")
    return {"schema":"V9_P3_1K_FUNCTIONAL_V2","directedFunctionalDelivery":directed,"apoio":apoio,"publishedRuns":8,
            "factualDeliveries":8,"additionalApoioDeliveries":2,"apiFacts":facts["apiFacts"],
            "unattributedFacts":facts["unattributed"],"progressiveOrigins":states["origins"]}
