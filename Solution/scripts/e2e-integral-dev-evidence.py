#!/usr/bin/env python3
"""Emit only verified aggregate DEV observations and fail unproved milestones."""
import importlib.util
import json
import math
import os
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / ".local/e2e"
COUNTS = {"personCount": 1000, "bronzeFiles": 1, "silverPersons": 1000,
          "silverRecords": 1000, "processedItems": 2000, "goldPersons": 1000,
          "servingRecords": 1000}


# Only small, local, unambiguous aggregate receipts can influence PASS rows.
MAX_RECEIPT_BYTES = 1024 * 1024


def reject_duplicate_keys(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError(f"Duplicate key in E2E receipt: {key}")
        seen[key] = value
    return seen


def reject_nonfinite(token):
    raise ValueError(f"Non-finite number in E2E receipt: {token}")


def read(path):
    if path.is_symlink():
        raise ValueError("Symlink E2E receipt forbidden")
    if not path.is_file():
        return {}
    if path.stat().st_size > MAX_RECEIPT_BYTES:
        raise ValueError("Oversized E2E receipt")
    value = json.loads(path.read_text(encoding="utf-8"),
                       object_pairs_hook=reject_duplicate_keys,
                       parse_constant=reject_nonfinite)
    if not isinstance(value, dict):
        raise ValueError("Expected a receipt object")
    return value


def validate_volume(receipt, sha):
    expected = dict(COUNTS, seed=355, status="PASS", commitSha=sha,
                    httpAccepted=True, processed=True, httpIdempotencyReplaySameDelivery=True,
                    scientificValidation=False, activated=False)
    for key, value in expected.items():
        if type(receipt.get(key)) is not type(value) or receipt[key] != value:
            return {}
    elapsed = receipt.get("e2eElapsedMs")
    if type(elapsed) is not int or elapsed <= 0:
        return {}
    counts = dict(COUNTS, elapsedMs=elapsed, personsPerSecond=round(1_000_000 / elapsed, 3))
    waited = receipt.get("replayWaitedForIngestionWindow")
    if type(waited) is bool:
        counts["replayWaitedForIngestionWindow"] = waited
    return counts


def verify_ibge_http_lineage(directory, ibge, sha):
    # V2 receipts are verified against the independently generated ZIP
    # preflight, not merely accepted by a status or aggregate count flag.
    path = Path(__file__).with_name("v9-e2e-ibge-http-lineage.py")
    spec = importlib.util.spec_from_file_location("v9_e2e_ibge_http_lineage", path)
    if spec is None or spec.loader is None:
        raise ValueError("Missing HTTP/SQL lineage validator")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.verify(read(directory / "ibge-1k-preflight.json"), ibge, sha)


def verify_delivery_replays(directory, detail):
    initial = read(directory / "post1.json")
    same_key = read(directory / "post-idempotent.json")
    same_zip = read(directory / "post-d8.json")
    next_zip = read(directory / "post2.json")
    pipeline = read(directory / "evidence.json")
    original_id = initial.get("entregaId")
    next_id = next_zip.get("entregaId")
    original_sha = same_key.get("payloadSha256")
    next_sha = next_zip.get("payloadSha256")
    return (isinstance(original_id, str) and bool(original_id)
            and original_id == same_key.get("entregaId") == same_zip.get("entregaId") == pipeline.get("firstEntregaId")
            and same_zip.get("status") == "PROCESSADA"
            and isinstance(next_id, str) and next_id != original_id
            and next_id == pipeline.get("retransmissionEntregaId") == detail.get("entregaId")
            and all(isinstance(value, str) and len(value) == 64
                    and all(char in "0123456789abcdefABCDEF" for char in value) for value in (original_sha, next_sha))
            and original_sha == same_zip.get("payloadSha256") and original_sha.lower() != next_sha.lower()
            and pipeline.get("sameManagerShaReplaySameEntrega") is True)


def disabled_search_verified(semiblind, sha, config):
    if (semiblind.get("sha") != sha or semiblind.get("scope") != "SEMIBLIND_DEV_ACCESS_DENIALS"
            or config.get("SemiblindIdentitySearch", {}).get("Enabled") is not False
            or semiblind.get("processEnabled") is not False):
        return False
    cases = semiblind.get("cases")
    expected = [("missing_auth", 401), ("missing_scope", 403), ("disabled", 503)]
    if not isinstance(cases, list) or len(cases) != len(expected):
        return False
    correlations = set()
    for case, (name, status) in zip(cases, expected):
        if (not isinstance(case, dict) or case.get("case") != name or case.get("httpStatus") != status
                or type(case.get("responseBytes")) is not int or case["responseBytes"] != 0
                or type(case.get("auditEvents")) is not int or case["auditEvents"] != 1
                or not isinstance(case.get("correlationId"), str) or not case["correlationId"]):
            return False
        correlations.add(case["correlationId"])
    return len(correlations) == len(expected)


def inspect_run(directory, sha):
    counts = validate_volume(read(directory / "http-volume-1k-summary.json"), sha)
    result = read(directory / "resultado-api-evidence.json")
    semiblind = read(directory / "semiblind-denials.json")
    ibge = read(directory / "ibge-http-1k-summary.json")
    codes = {"semCredencial": 401, "nomeInvalido": 400, "outroGestor": 404,
             "tipoBeneficio": 403, "cabecalhosAmbiguos": 400,
             "consulta": 200, "releitura": 200}
    result_ok = (result.get("sha") == sha and result.get("http") == codes
                 and result.get("registrosRetransmitidos") == 1 and result.get("entregasMesmoNome") == 1
                 and result.get("payloadSha256Verified") is True
                 and result.get("payloadBytesVerified") is True
                 and type(result.get("lotesProcessados")) is int
                 and result["lotesProcessados"] >= 1
                 and result.get("resumoItensConsistente") is True)
    config = read(Path(__file__).resolve().parents[1] / "src/Jornada.Api/appsettings.json")
    denied = disabled_search_verified(semiblind, sha, config)
    ibge_ok = (
        ibge.get("schema") == "V9_E2E_IBGE_HTTP_1K_V2"
        and ibge.get("status") == "PASS" and ibge.get("commitSha") == sha
        and ibge.get("generatorVersion") == "JORNADA_SYNTH_CORPUS_CSHARP_V1"
        and ibge.get("populationProfile") == "DEMOGRAPHIC_PRIMARY_V1"
        and ibge.get("seed") == 355 and ibge.get("baseIdentities") == 1000
        and ibge.get("sourceObservations") == ibge.get("materializedObservations")
        and type(ibge.get("silverPersons")) is int
        and 1000 <= ibge["silverPersons"] <= 4000
        and ibge["silverPersons"] == ibge.get("sourceObservations")
        and ibge.get("excludedObservations") == 0
        and ibge.get("deliveries") == ibge.get("bronzeFiles") == 4
        and type(ibge.get("silverSourceIdentitySetsVerified")) is int
        and ibge["silverSourceIdentitySetsVerified"] == 4
        and ibge.get("silverSourceIdentityDigestMethod")
            == "SHA256_UTF16LE_LF_SORTED_OPAQUE_SOURCE_V1"
        and verify_ibge_http_lineage(directory, ibge, sha) is True
        and ibge.get("scientificValidation") is False
        and ibge.get("activated") is False
        and ibge.get("v9RunnerVerified") is False
        and all(isinstance(ibge.get(key), str) and len(ibge[key]) == 64
                and all(char in "0123456789ABCDEF" for char in ibge[key])
                for key in ("generatorFingerprintSha256",
                            "bridgeManifestSha256", "groundTruthSidecarSha256"))
    )
    return {"counts": counts, "gestorShaReplay": verify_delivery_replays(directory, result), "resultadoHttp": codes if result_ok else {},
            "semiblindHttpDenials": [401, 403, 503] if denied else [],
            "ibgeSyntheticHttp": {
                "baseIdentities": 1000, "silverPersons": ibge["silverPersons"],
                "deliveries": 4, "bridgeManifestSha256": ibge["bridgeManifestSha256"]}
            if ibge_ok else {}}


def volume_replay_diagnostic(directory):
    def read_field(name):
        path = directory / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 16:
            return b""
        return path.read_bytes().strip()

    check = read_field("volume-1k-replay-check")
    if check not in (b"http", b"receipt", b"deliveries", b"silver", b"serving"):
        return {}
    result = {"lastCheck": check.decode("ascii")}
    status = read_field("volume-1k-replay.code")
    if len(status) == 3 and status.isdigit() and 100 <= int(status) <= 599:
        result["httpStatus"] = int(status)
    return result


def ibge_post_failure(directory):
    path = directory / "ibge-1k-post-failure"
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 24:
        return {}
    fields = path.read_bytes().split()
    if (len(fields) != 3 or fields[0] not in (b"SEHAB", b"SMADS", b"SMDET", b"SMS")
            or fields[1] not in (b"http", b"receipt") or len(fields[2]) != 3
            or not fields[2].isdigit() or not 100 <= int(fields[2]) <= 599):
        return {}
    return {"manager": fields[0].decode(), "condition": fields[1].decode(), "httpStatus": int(fields[2])}


def single_full_summary(directory, sha, run_id, attempt):
    # Only a freshly accepted single FULL can supply this row of the integral receipt.
    marker = directory / "github-attempt.txt"
    if (not marker.is_file() or marker.is_symlink() or marker.stat().st_size > 64
            or marker.read_text().splitlines() != [run_id, attempt]):
        return {}
    proof = read(directory / "nucleus-receipt.json")
    runner = read(directory / "runner-receipt.json")
    pin = read(directory / "winner-pin-receipt.json")
    lineage = read(directory / "http-lineage.json")
    if (proof.get("schema") != "V9_E2E_PHASE3_NUCLEUS_V1" or proof.get("commit") != sha
            or proof.get("scope") != "DEV_1K_SINGLE_PHYSICAL_FULL_NUCLEUS"
            or proof.get("E2E_NUCLEO_PASS") is not True or proof.get("E2E_INTEGRAL_PASS") is not False
            or not runner.get("runId") or runner["runId"] != proof.get("runId")
            or runner.get("mode") != "FULL" or runner.get("status") != "PUBLICADO"
            or pin.get("custodyArtifactId") != 15076996165
            or pin.get("custodyEnvelopeSha256") != "2293cfd88020516824079550c17b5d3a9b722413bd4202a9057d9a3975f6b920"
            or pin.get("zipSha256") != "24a890243dff4d988515ac17532ee3720bff0c0b01261aa36c9e0d74426d5de7"
            or pin.get("winnerSha256") != "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee"
            or runner.get("winnerSha256") != pin["winnerSha256"]
            or lineage.get("deliveries") != 8 or lineage.get("sameKeyReplayDeliveries") != 8
            or lineage.get("recoveredPoisonAttempts") != 2
            or type(lineage.get("sourceVersions")) is not int or lineage["sourceVersions"] < 1000):
        return {}
    return {"deliveries": 8, "sourceVersions": lineage["sourceVersions"],
            "baseIdentities": 1000, "physicalFulls": 1, "recoveredPoisonAttempts": 2, "custodyArtifactId": 15076996165}



def progressive_states(directory, sha, run, attempt):
    proof = read(directory / "progressive-state-receipt.json")
    if (proof.get("schema") != "V9_DEV_1K_PROGRESSIVE_STATES" or proof.get("sha") != sha
            or proof.get("githubRun") != run or proof.get("attempt") != attempt or proof.get("managers") != 4):
        return {}
    origins = proof.get("origins")
    before, after = proof.get("before"), proof.get("after")
    if type(origins) is not int or origins < 1000:
        return {}
    for counts, required in ((before, {"PROVISORIA", "REFERENCIA"}), (after, {"INDEFINIDA", "REFERENCIA"})):
        if (not isinstance(counts, dict) or not required <= counts.keys() <= {"PROVISORIA", "REFERENCIA", "INDEFINIDA"}
                or not all(type(n) is int and n > 0 for n in counts.values()) or sum(counts.values()) != origins):
            return {}
    return {"origins": origins, "before": before, "after": after}


def manager_api_chain(directory, full, states):
    """Join the manager-facing measurements produced on the same isolated FULL."""
    if not full or not states:
        return {}
    person = read(directory / "person-census-receipt.json")
    api = read(directory / "api-receipt.json")
    facts = read(directory / "factual-receipt.json")
    system = read(directory / "system-api-receipt.json")
    schemas = [(person, "V9_E2E_PERSON_CENSUS_V1"), (api, "V9_E2E_1K_API_SAMPLE_V1"),
               (facts, "V9_E2E_FACTUAL_V1"), (system, "V9_E2E_SYSTEM_API_V1")]
    if any(r.get("schema") != schema or r.get("status") != "PASS" for r, schema in schemas):
        return {}
    attributed, pending = facts.get("attributed"), facts.get("unattributed")
    if (type(attributed) is not int or type(pending) is not int or min(attributed, pending) <= 0
            or attributed + pending != facts.get("facts") or facts["facts"] != 16
            or facts.get("benefits") != 8 or facts.get("services") != 8 or facts.get("apiFacts") != attributed
            or facts.get("truthOutsideZip") is not True or person.get("managers") != 4
            or type(person.get("goldPeople")) is not int or person["goldPeople"] <= 0
            or person["goldPeople"] != person.get("servingPeople") or person.get("negativeCases") != 2
            or api.get("cpfResolveMatchesSql") is not True or api.get("associatedPersonRoutes") != 3
            or system.get("monitorFullVerified") is not True or system.get("monitorDeliveries") != full["deliveries"]
            or system.get("monitorResidentComponents") != 3):
        return {}
    return {"managers": 4, "people": person["goldPeople"], "apiFacts": attributed,
            "unattributed": pending, "monitorDeliveries": full["deliveries"], "origins": states["origins"]}


def repeated_full(directory, sha):
    repeat = read(directory / "repeat-receipt.json")
    runner = read(directory / "runner-receipt.json")
    lineage = read(directory / "http-lineage.json")
    if (repeat.get("schema") != "V9_DEV_1K_REPEAT" or repeat.get("commit") != sha
            or repeat.get("attempt") != lineage.get("attempt") or not repeat.get("firstRunId")
            or repeat["firstRunId"] != runner.get("runId") or not repeat.get("secondRunId")
            or repeat["firstRunId"] == repeat["secondRunId"] or repeat.get("winnerSha256") != runner.get("winnerSha256")
            or repeat.get("bidirectionalNegativeControl") is not True or repeat.get("comparisonBudgetSeconds") != 30
            or repeat.get("eligible") != runner.get("eligible") or repeat.get("fulls") != 2
            or any(repeat.get(k) != 0 for k in ("origins", "links", "people"))):
        return {}
    return {"physicalFulls": 2, "eligible": repeat["eligible"], "currentStateDifferences": 0}

def cohort_coverage(temp, sha, run, attempt):
    title = "10.000 pessoas-base completas, 23.204 versões, duas ondas HTTP e métricas por entrega e etapa"
    row = dict(requirement=title, scope="nucleo", sha=sha, status="BLOQUEADO",
               reason="#1851: falta a prova HTTP da coorte seed 355 nesta tentativa.")
    if os.environ.get("HTTP_COHORT_10K_STEP") != "success":
        return row, {}
    spec = importlib.util.spec_from_file_location("e2e_http_cohort", Path(__file__).with_name("e2e_http_cohort.py"))
    cohort = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cohort)
    try:
        receipt = cohort.validate(read(temp / "http-cohort-10k.json"), sha, run, attempt)
    except (ValueError, KeyError, TypeError, AttributeError, OSError, OverflowError):
        row.update(status="NAO_VALIDADO", reason="O recibo da etapa 10k diverge do contrato da coorte.")
        return row, {}
    row.update(status="PASS", reason=None, measurement="httpCohort10k", steps={"HTTP_COHORT_10K": "success"})
    summary = {"baseIdentities": receipt["baseIdentities"], "versions": receipt["matchedDistinctVersions"],
               "deliveries": len(receipt["deliveries"]), "durationMs": receipt["durationMs"]}
    fields = ("rows", "elapsedMs", "rowsPerSecond", "rssBytes", "diskBytes", "samples", "resourceScope")
    summary["stageMetrics"] = {name: {k: row[k] for k in fields} for name, row in receipt["stages"].items()}
    summary["deliveryMetrics"] = [
        {**{k: item[k] for k in ("wave", "manager", "part", "parts", "truthVersions", "zipSha256",
                                  "lotVersions", "lotRecords", "zipBytes", "uncompressedBytes")},
         "metrics": {k: item["metrics"][k] for k in fields}}
        for item in receipt["deliveries"]]
    summary["corpusFingerprint"] = receipt["corpusFingerprint"]
    summary["observedVersionsDigest"] = receipt["observedVersionsDigest"]
    summary["diagnostic"] = cohort.diagnostic_summary(receipt["diagnostic"])
    return row, summary


def typed_apoio_receipt(proof, sha, run, attempt):
    expected = {"schema": "APOIO_TIPO_HTTP_V1", "sha": sha, "run": run, "attempt": attempt,
                "resources": ["AA01", "CRA1"], "bronzeSilverGoldServing": 2, "identicalReplays": 2,
                "processedStatuses": 2, "authorizedResults": 2, "scopedDenials": 4}
    return expected if proof == expected else {}


def main():
    temp = Path(os.environ["RUNNER_TEMP"])
    sha = os.environ["GITHUB_SHA"]
    step_names = ("ADMISSION", "CHECKOUT", "CUSTODY", "ISOLATION", "HTTP", "CONTRACTS", "APOIO", "RUNTIME", "CLEANUP", "FULL_1K")
    steps = {name: os.environ[name + "_STEP"] for name in step_names}
    failures = [name for name, outcome in steps.items() if outcome != "success"]
    try:
        measurements = inspect_run(OUT, sha)
        measurements["singleFull1k"] = single_full_summary(
            temp / "v9-e2e-1k-aggregate", sha, os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"])
        measurements["progressiveStates"] = progressive_states(
            temp / "v9-e2e-1k-aggregate", sha, os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"])
        measurements["repeatedFull1k"] = repeated_full(temp / "v9-e2e-1k-aggregate", sha)
        if not all(measurements.values()):
            failures.append("Recibo físico ausente ou incompatível. Conferir os componentes sem valores.")
    except (ValueError, OSError, TypeError, AttributeError):
        measurements = {}
        failures.append("Formato inválido de recibo físico.")
    resources = temp / "harness-resources"
    if resources.is_file():
        try:
            user_cpu, sys_cpu, rss = resources.read_text().split()
            cpu = float(user_cpu) + float(sys_cpu)
            if math.isfinite(cpu) and cpu >= 0 and int(rss) > 0:
                measurements["harnessProcessTree"] = {"cpuSeconds": round(cpu, 2), "maxRssKiB": int(rss)}
        except ValueError:
            failures.append("Métricas de recursos indisponíveis.")
    try:
        measurements["managerApiChain"] = manager_api_chain(
            temp / "v9-e2e-1k-aggregate", measurements.get("singleFull1k"), measurements.get("progressiveStates"))
    except (ValueError, OSError, TypeError):
        measurements["managerApiChain"] = {}
    verified = [
        ("Despacho, ref protegida, SHA local e remoto", ("ADMISSION", "CHECKOUT"), None),
        ("Custódia 15076996165: origem, envelope, ZIP e JSON operacional verificados", ("CUSTODY",), None),
        ("Isolamento e limpeza da tentativa", ("ISOLATION", "CLEANUP"), None),
        ("HTTP 1k, Bronze, Processor, Silver, Gold de pessoas e Serving; replay HTTP",
         ("HTTP",), "counts"),
        ("Gerador IBGE C# (1k) → ponte ZIP por gestor → HTTP/Bronze/Silver; sem Runner",
         ("HTTP",), "ibgeSyntheticHttp"),
        ("Resultado.Api por entrega, releitura e negativas", ("HTTP",), "resultadoHttp"),
        ("Busca semicega desabilitada: negativas HTTP e auditoria SQL", ("HTTP",), "semiblindHttpDenials"),
        ("OpenAPI versionado e igualdade de operações mapeadas nos dois hosts",
         ("CONTRACTS", "RUNTIME"), None),
        ("Duas ondas HTTP, FULL V9, publicação, oráculos e APIs na mesma base DEV de 1k",
         ("CUSTODY", "FULL_1K"), "singleFull1k"),
        ("ZIP sintético determinístico do Apoio sem envio", ("APOIO",), None),
        ("Estados por origem em Gold, Serving e consulta de Pessoa antes e depois do FULL",
         ("CUSTODY", "FULL_1K"), "progressiveStates"),
        ("Segundo FULL físico e estabilidade de origens, vínculos e pessoas na mesma base",
         ("CUSTODY", "FULL_1K"), "repeatedFull1k"),
    ]
    coverage = []
    for requirement, gates, measurement in verified:
        passed = all(steps[gate] == "success" for gate in gates)
        passed = passed and (measurement is None or bool(measurements.get(measurement)))
        coverage.append({
            "requirement": requirement, "sha": sha, "status": "PASS" if passed else "NAO_VALIDADO",
            "steps": {gate: steps[gate] for gate in gates}, "measurement": measurement,
            "reason": None if passed else "Etapa incompleta, negativa ou sem recibo físico compatível.",
        })

    cohort_row, cohort_summary = cohort_coverage(temp, sha, os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"])
    coverage.append(cohort_row)
    if cohort_summary:
        measurements["httpCohort10k"] = cohort_summary
    api_ok = bool(measurements["managerApiChain"]) and steps["FULL_1K"] == "success"
    coverage.append({"requirement": "APIs de pessoa, identidade, registros, benefícios, serviços e monitor no FULL V9 (GESTOR)",
                     "scope": "integral", "sha": sha, "status": "PASS" if api_ok else "NAO_VALIDADO",
                     "measurement": "managerApiChain", "steps": {"FULL_1K": steps["FULL_1K"]},
                     "reason": None if api_ok else "Recibos do FULL, estados ou APIs incompletos."})
    try:
        apoio = typed_apoio_receipt(read(OUT / "apoio-tipo.json"), sha, os.environ["GITHUB_RUN_ID"],
                                   os.environ["GITHUB_RUN_ATTEMPT"])
        system = read(temp / "v9-e2e-1k-aggregate/system-api-receipt.json")
        typed_reads = system.get("typedPersonAndRestrictedRoutes") == ["AA01", "CRA1"]
    except (ValueError, OSError):
        apoio, typed_reads = {}, False
    measurements["typedApoio"] = apoio
    for requirement, passed, gates in (
        ("ZIP do Apoio até Gold/Serving com replay, status e resultado por recurso", bool(apoio), ("APOIO", "HTTP")),
        ("Contratos por tipo de fato e superfícies restritas na cadeia FULL V9", api_ok and typed_reads and bool(apoio),
         ("FULL_1K", "HTTP")),
    ):
        passed = passed and all(steps[gate] == "success" for gate in gates)
        coverage.append({"requirement": requirement, "scope": "integral", "sha": sha,
                         "steps": {gate: steps[gate] for gate in gates},
                         "status": "PASS" if passed else "NAO_VALIDADO",
                         "reason": None if passed else "Recibo físico por tipo ausente ou incompatível."})
    blocked = {
        "busca_semicega": [
            ("Busca semicega DEV habilitada: Top 5, Nenhum destes, busca completa/incompleta, "
             "passes seletivos, fan-out/timeout sem truncamento",
             "#1854/#612: faltam SQL/HTTP sintéticos com combinações opcionais, "
             "busca_completa/motivo_incompletude, seletividade e limites de custo; "
             "as negativas 401/403/503 não comprovam esses casos."),
            ("Busca semicega: projeção restrita, visibilidade por órgão/atributo e auditoria",
             "#1854/#539/#378: faltam política institucional e prova SQL/HTTP "
             "entre órgãos com pessoa restrita; HML/PROD permanecem bloqueados."),
        ],
    }
    for scope, entries in blocked.items():
        coverage.extend(
            {"requirement": requirement, "scope": scope, "sha": sha, "status": "BLOQUEADO", "reason": reason}
            for requirement, reason in entries
        )
    nucleus = not failures and all(r["status"] == "PASS" for r in coverage if r.get("scope", "nucleo") == "nucleo")
    integral = nucleus and all(r["status"] == "PASS" for r in coverage if r.get("scope") != "busca_semicega")
    receipt = {
        "sha": sha, "runId": os.environ["GITHUB_RUN_ID"], "attempt": os.environ["GITHUB_RUN_ATTEMPT"],
        "job": os.environ["GITHUB_JOB"], "ref": os.environ["GITHUB_REF"], "event": os.environ["GITHUB_EVENT_NAME"],
        "runUrl": f'https://github.com/{os.environ["GITHUB_REPOSITORY"]}/actions/runs/{os.environ["GITHUB_RUN_ID"]}/attempts/{os.environ["GITHUB_RUN_ATTEMPT"]}',
        "ibgePostFailure": ibge_post_failure(OUT),
        "steps": steps, "volumeReplayFailure": volume_replay_diagnostic(OUT), "measurements": measurements, "failedOrMissing": failures, "coverage": coverage,
        "acceptanceVersion": "V9_INTEGRAL_BUSCA_DESABILITADA_V2",
        "E2E_NUCLEO_PASS": nucleus, "E2E_INTEGRAL_PASS": integral,
    }
    (temp / "e2e-integral-dev.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
        print(f"## E2E V9 DEV\n\nE2E_NUCLEO_PASS={nucleus}; E2E_INTEGRAL_PASS={integral}\n", file=summary)
        print("| Requisito | Resultado | Evidência ou bloqueio |", file=summary)
        print("| --- | --- | --- |", file=summary)
        for row in coverage:
            detail = row["reason"] or ", ".join(row["steps"])
            print(f'| {row["requirement"]} | {row["status"]} | {detail} |', file=summary)
        if failures:
            print("\nFalhas ou evidências ausentes: " + ", ".join(failures), file=summary)
    return 0 if integral else 1


def incremental_1k():
    temp = Path(os.environ["RUNNER_TEMP"])
    sha, run, attempt = (os.environ[key] for key in ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"))
    names = ("ADMISSION", "CHECKOUT", "CUSTODY", "ISOLATION", "HTTP", "CONTRACTS", "APOIO", "RUNTIME", "CLEANUP", "REPEAT")
    steps = {name: os.environ[name + "_STEP"] for name in names}
    passed = False
    diagnostic = None
    transport = None
    runner_diagnostic = None
    states_by_base = {}
    accepted_profiles = None
    try:
        import e2e_accepted2099 as accepted2099
        if accepted2099.selected():
            from accepted2099_states import read_base, require_coverage
            for base in (1, 2):
                if (temp / f"accepted2099-states-{base}.json").is_file():
                    states_by_base[str(base)] = read_base(temp, base)
            for counts in states_by_base.values():
                require_coverage(counts, "F1")
        diagnostic_path=temp/'e2e-http-diagnostic.json'
        if diagnostic_path.is_file():
            from e2e_http_diagnostic import validate
            diagnostic=validate(read(diagnostic_path),sha,run,attempt)
        runner_path=temp/'incremental-runner-diagnostic.json'
        if runner_path.is_file():
            from incremental_runner_diagnostic import validate as validate_runner
            runner_diagnostic=validate_runner(read(runner_path),sha,run,attempt)
        transport_path=OUT/'ibge-cadastral-transport-parity.json'
        if transport_path.is_file():
            from e2e_ibge_cadastral import validate_receipt
            transport=validate_receipt(read(transport_path))
        measurements = inspect_run(OUT, sha)
        apoio = typed_apoio_receipt(read(OUT / "apoio-tipo.json"), sha, run, attempt)
        repeat = read(temp / "v9-incremental-repeat.json")
        import e2e_accepted2099 as accepted2099
        if accepted2099.selected():
            if set(states_by_base) != {'1', '2'}:raise ValueError('ACCEPTED2099_STATE_RECEIPTS')
            if transport is None:raise ValueError('ACCEPTED2099_IBGE_TRANSPORT_RECEIPT')
            profiles=accepted2099.read_reports([r['attempt'] for r in repeat['rounds']])
            if profiles!=repeat.get('acceptedDevProfiles'):raise ValueError('ACCEPTED2099_PROFILE_RECEIPT')
            accepted_profiles = profiles
        elif repeat.get('acceptedDevProfiles') is not None:
            raise ValueError('ACCEPTED2099_UNEXPECTED_PROFILE')
        cpu_user, cpu_system, rss = (temp / "harness-resources").read_text().split()
        cpu = float(cpu_user) + float(cpu_system)
        passed = (all(outcome == "success" for outcome in steps.values()) and all(measurements.values())
                  and bool(apoio) and math.isfinite(cpu) and cpu >= 0 and int(rss) > 0
                  and repeat["schema"] == "V9_DEV_INCREMENTAL_REPEAT_1K_V2"
                  and (repeat["run"], repeat["attempt"]) == (run, attempt)
                  and len(repeat["rounds"]) == 2 and all(r["plan"]["commit"] == sha for r in repeat["rounds"])
                  and repeat["functionalStatus"] == "PASS" and repeat["p3Passed"] is True
                  and repeat["acceptanceEvaluated"] is True and repeat["reproducible"] is True
                  and repeat["divergentCuts"] == [] and len(repeat["diagnosticCuts"]) == 8)
    except (ValueError, OSError, KeyError, TypeError, AttributeError):
        pass
    receipt = dict(schema="V9_DEV_INCREMENTAL_HTTP_1K_V1", sha=sha, run=run, attempt=attempt,
                   steps=steps, functional1kPassed=passed, integralAcceptanceEvaluated=False)
    if states_by_base:receipt['progressiveStatesByBase']=states_by_base
    if passed and accepted_profiles is not None:receipt['acceptedDevProfiles']=accepted_profiles
    if diagnostic is not None:receipt['httpDiagnostic']=diagnostic
    if transport is not None:receipt['ibgeCadastralTransport']=transport
    if runner_diagnostic is not None:receipt['runnerDiagnostic']=runner_diagnostic
    (temp / "e2e-integral-dev.json").write_text(json.dumps(receipt, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["incremental-1k"]:
        raise SystemExit(incremental_1k())
    if sys.argv[1:]:
        raise SystemExit("EVIDENCE_MODE_UNKNOWN")
    raise SystemExit(main())
