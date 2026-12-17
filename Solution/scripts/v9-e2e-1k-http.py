#!/usr/bin/env python3
"""Real loopback HTTP delivery and private SQL lineage, then API observations.
No identity-level material or credentials are printed or uploaded.
"""
import argparse
from contextlib import nullcontext
import hashlib
import json
import runpy
import os
from pathlib import Path
import re
import sys
import subprocess
import time
import urllib.error
import urllib.request
import uuid
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Produtos/ApoioSecretarias"))
from apoio.http_retry import open_with_retry

API = "http://127.0.0.1:5088"
MANAGERS = {"SEHAB", "SMADS", "SMDET", "SMS"}
DIGEST = re.compile(r"[0-9A-F]{64}")
ROUTES = "/api/v1"


def require(condition, label):
    if not condition:
        raise ValueError(label)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())


def get_json(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 32 * 1024 * 1024,
            "PRIVATE_JSON_INVALID")
    return json.loads(path.read_bytes())


def credentials():
    entries = get_json(Path("config/security/test-access-keys.json"))["credentials"]
    result = {}
    for manager in MANAGERS:
        matches = [x for x in entries if x["type"] == "GESTOR" and x.get("gestorCodigo") == manager]
        require(len(matches) == 1, "MANAGER_CREDENTIAL_REQUIRED")
        result[manager] = matches[0]["accessKey"]
    return result


def request_base_url():
    cohort = (os.environ.get("JORNADA_HTTP_COHORT_PROFILE") == "clean"
              and os.environ.get("GITHUB_WORKFLOW") == "Jornada E2E integral V9 DEV"
              and os.environ.get("JORNADA_E2E_HTTP_VOLUME_COUNT") == "10000")
    order = os.environ.get("JORNADA_INCREMENTAL_ORDER")
    if order:
        ports = {"A": 5089, "B": 5090, "C": 5091}
        require(cohort and order in ports, "ORDER_HTTP_SCOPE")
        expected = f"http://127.0.0.1:{ports[order]}"
        require(API == expected == os.environ.get("ASPNETCORE_URLS"), "ORDER_HTTP_LISTENER")
        return expected
    return "http://127.0.0.1:5098" if cohort else API


def http(route, manager=None, key=None, data=None, extra=None):
    headers = dict(extra or {})
    if manager is not None:
        require(manager in MANAGERS and bool(key), "MANAGER_INVALID")
        headers.update({"X-Jornada-Gestor": manager, "X-Jornada-Access-Key": key})
    try:
        request = urllib.request.Request(request_base_url() + route, data=data, headers=headers)
        with open_with_retry(OPENER, request, timeout=60) as response:
            raw = response.read(4 * 1024 * 1024 + 1)
            require(len(raw) <= 4 * 1024 * 1024, "HTTP_RESPONSE_BOUND")
            return response.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        return exc.code, None


def check_sql_result(completed, label):
    if completed.returncode:
        # SQL Server can quote source values even in a conversion error. Only
        # emit the numeric header, never the command, server or message text.
        match = re.search(r"^Msg ([0-9]{1,10}), Level ([0-9]{1,2}), State ([0-9]{1,3})(?:,|$)",
                          completed.stderr + "\n" + completed.stdout, re.MULTILINE)
        detail = " msg=%s level=%s state=%s" % match.groups() if match else ""
        raise ValueError(f"{label} exit={completed.returncode}{detail}")


def sql_rows(query, attempt):
    db = "JornadaV9Dev_" + attempt.hex
    container = "v9-probe-sql-" + os.environ["GITHUB_RUN_ID"] + "-" + os.environ["GITHUB_RUN_ATTEMPT"]
    require(re.fullmatch(r"v9-probe-sql-[0-9]+-[0-9]+", container), "CI_CONTAINER_INVALID")
    # The password stays in the container's environment, not command arguments.
    try:
        completed = subprocess.run(["docker", "exec", container, "sh", "-c",
            'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -I -S localhost -U sa -C -b -W -h -1 -d "$1" -Q "$2"',
            "sh", db, "SET NOCOUNT ON; " + query], capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        raise ValueError("SQL_LINEAGE_QUERY_TIMEOUT") from None
    check_sql_result(completed, "SQL_LINEAGE_QUERY_FAILED")
    return [x.strip() for x in completed.stdout.splitlines() if x.strip()]


def sql_scalar(query, attempt):
    lines = sql_rows(query, attempt)
    require(len(lines) == 1, "SQL_LINEAGE_SCALAR_INVALID")
    return lines[0]


def ingest(root, attempt, population=1000, *, after_delivery=None, manager_order=None, after_wave=None, receipt_dir=None, cohort=False, diagnostic=None):
    scale_profile = os.environ.get('JORNADA_V9_PHASE4_SCALE')
    allowed_scale_profiles = ({f'diagnostic{population//1000}k', f'optimized{population//1000}k'}
                              if population in (2000, 4000) else
                              {'optimized10k', 'diagnostic51835-10k'} if population == 10000 else set())
    if cohort:
        from e2e_http_admission import admit
        admit(os.environ, get_json(root.parent / "cohort-input.json"))
        require(population == 10000 and root == Path(os.environ["JORNADA_V9_E2E_PRIVATE_ROOT"]) / "fixture", "COHORT_ROOT")
    require(cohort or population == 1000 or (population in (2000,4000,10000) and os.environ.get('GITHUB_ACTIONS') == 'true'
            and os.environ.get('GITHUB_REPOSITORY') == 'lucianox777/Jornada'
            and os.environ.get('GITHUB_EVENT_NAME') == 'pull_request'
            and os.environ.get('JORNADA_V9_FULL_DIAGNOSTIC') == 'true'
            and os.environ.get('JORNADA_RUNTIME_MODE') == 'DEV'
            and scale_profile in allowed_scale_profiles
            and os.environ.get('JORNADA_E2E_HTTP_VOLUME_COUNT') == str(population)), 'VOLUME_ADMISSION')
    preflight_path = root / "delivery-preflight-receipt.json"
    pre = get_json(preflight_path)
    require(pre["schema"] == "V9_E2E_1K_WAVE_PREFLIGHT_V1" and pre["status"] == "PASS"
            and pre["baseIdentities"] == population and pre["waveCount"] == 2,
            "WAVE_PREFLIGHT_REQUIRED")
    require(sql_scalar("SELECT COUNT_BIG(*) FROM silver.pessoa_observacao;", attempt) == "0",
            "DIRTY_SILVER_ATTEMPT")
    require(sql_scalar("SELECT COUNT_BIG(*) FROM identidade.linkage_run;", attempt) == "0",
            "DIRTY_RUN_ATTEMPT")
    timed = os.environ.get("JORNADA_PROCESSOR_PHASES") == "true"
    if timed:
        require(cohort and receipt_dir and os.environ.get("JORNADA_RUNTIME_MODE") == "DEV",
                "PROCESSOR_TIMING_MODE")
        from incremental_processor_timing import post_commit_events, cut_measurements, read_lot_times
    log_offset = 0
    keys = credentials()
    observed = 0
    deliveries = 0
    delivery_rows = []
    recovery = None
    recovery_attempts = 0
    if os.environ.get("JORNADA_E2E_PROVE_POISON") == "true":
        require(population == 1000 and os.environ.get("GITHUB_ACTIONS") == "true"
                and os.environ.get("JORNADA_RUNTIME_MODE") == "DEV"
                and os.environ.get("JORNADA_E2E_V9_DEV_FULL") == "true", "RECOVERY_ADMISSION")
        recovery = runpy.run_path(str(Path(__file__).with_name("v9-e2e-1k-recovery.py")))
        recovery["install_fault"](lambda query: sql_scalar(query, attempt))
    for group in pre["packagesByWave"]:
        wave = group["wave"]
        packages = group["packages"]
        if manager_order is not None:
            managers = manager_order[wave] if isinstance(manager_order, dict) else manager_order
            require(len(managers) == len(MANAGERS) and set(managers) == MANAGERS, "PACKAGE_MANAGER_ORDER")
            packages = sorted(packages, key=lambda item: managers.index(item["manager"]))
        for item in packages:
            manager, name = item["manager"], item["fileName"]
            expected = item["versions"]
            ordinal = deliveries + 1
            if diagnostic:
                diagnostic.mark(ordinal, "package", expected)
            sha = item["zipSha256"]
            source_sha = item["sourceSetSha256Utf16le"]
            require(manager in MANAGERS and name == Path(name).name and name.endswith(".zip")
                    and DIGEST.fullmatch(sha) and DIGEST.fullmatch(source_sha)
                    and type(expected) is int and 0 < expected <= population,
                    "PACKAGE_RECEIPT_INVALID")
            if cohort:
                from e2e_http_resources import ResourceWindow
            with (ResourceWindow(root) if cohort else nullcontext()) as measured:
                path = root / "ingestion" / f"wave-{wave:02}" / "delivery" / name
                require(path.is_file() and not path.is_symlink() and path.stat().st_size == item["zipBytes"],
                        "PACKAGE_SIZE_DRIFT")
                raw = path.read_bytes()
                require(hashlib.sha256(raw).hexdigest().upper() == sha, "PACKAGE_BYTES_DRIFT")
                from e2e_accepted2099 import before_package
                before_package()
                upload_headers = {"Idempotency-Key": "v9-1k-" + str(wave) + "-" + manager + "-" + sha[:18],
                                  "Content-Type": "application/zip",
                                  "Content-Disposition": "attachment; filename=" + name}
                if diagnostic:
                    from incremental_order_diagnostic import PROCESSOR_SQL
                    diagnostic.mark(ordinal, "processor_sql_sample")
                    diagnostic.sql_sample(sql_rows(PROCESSOR_SQL, attempt), before=True)
                    diagnostic.mark(ordinal, "submit")
                if timed:
                    earliest_commit_ns = time.monotonic_ns()
                with (ResourceWindow(root) if cohort else nullcontext()) as submit:
                    status, response = http(ROUTES + "/ingestao/entregas", manager, keys[manager], raw, upload_headers)
                require(status == 202 and response, "HTTP_INGESTION_NOT_ACCEPTED")
                delivery = str(uuid.UUID(response["entregaId"]))
                if recovery and not deliveries:
                    recovery_attempts = recovery["recover"](lambda query: sql_scalar(query, attempt), delivery, sha)
                if diagnostic:
                    diagnostic.mark(ordinal, "status")
                with (ResourceWindow(root) if cohort else nullcontext()) as processor:
                    deadline = time.monotonic() + (480 if population == 1000 else 7200)
                    poll_wait = 1
                    while time.monotonic() < deadline:
                        if timed:
                            poll_start_ns = time.monotonic_ns()
                        status, receipt = http(ROUTES + "/ingestao/entregas/" + delivery, manager, keys[manager])
                        require(status == 200 and receipt, "HTTP_STATUS_UNAVAILABLE")
                        if receipt["status"] == "PROCESSADA":
                            if timed:
                                observed_us = time.time_ns() // 1000
                                upper_us = (time.monotonic_ns() - earliest_commit_ns + 999) // 1000
                            break
                        if timed:
                            earliest_commit_ns = poll_start_ns
                        if diagnostic and receipt["status"] in ("REJEITADA","QUARENTENA"):
                            reason = sql_scalar(f"""SELECT CASE
                                WHEN EXISTS (SELECT 1 FROM ingestao.lote WHERE entrega_id='{delivery}'
                                    AND erro_codigo='LEASE_EXPIRADO_MAX_TENTATIVAS') THEN 'lease_expired'
                                WHEN EXISTS (SELECT 1 FROM ingestao.lote WHERE entrega_id='{delivery}'
                                    AND erro_codigo='PACOTE_OU_CONTRATO_INVALIDO') THEN 'contract' ELSE 'other' END""", attempt)
                            if reason in ("contract","lease_expired"):
                                diagnostic.failure = dict(ordinal=ordinal,phase="processor",error=reason)
                        require(receipt["status"] not in ("REJEITADA", "QUARENTENA"), "PROCESSOR_REJECTED")
                        time.sleep(min(poll_wait, max(0, deadline - time.monotonic())))
                        poll_wait = min(30, 2 * poll_wait)
                    else:
                        raise ValueError("PROCESSOR_TIMEOUT")
                if diagnostic:
                    diagnostic.mark(ordinal, "processor_sql_sample")
                    diagnostic.sql_sample(sql_rows(PROCESSOR_SQL, attempt), before=False)
                    diagnostic.mark(ordinal, "lineage")
                sql = f"""SELECT CONCAT(COUNT_BIG(*),'|',UPPER(CONVERT(varchar(64),
                    HASHBYTES('SHA2_256',STRING_AGG(CONVERT(nvarchar(max),po.codigo_pessoa_origem+NCHAR(10)),N'')
                    WITHIN GROUP (ORDER BY po.codigo_pessoa_origem COLLATE Latin1_General_100_BIN2)),2)))
                    FROM silver.pessoa_observacao po JOIN ingestao.lote l ON l.lote_id=po.lote_id
                    WHERE l.entrega_id='{delivery}';"""
                observed_sources = sql_scalar(sql, attempt)
                require(observed_sources == f"{expected}|{source_sha}", "SILVER_SOURCE_SET_DIVERGENCE")
                sql = f"""SELECT COUNT_BIG(*) FROM ingestao.entrega e
                    JOIN ref.gestor g ON g.gestor_id=e.gestor_id
                    JOIN bronze.entrega_arquivo b ON b.entrega_id=e.entrega_id
                    WHERE e.entrega_id='{delivery}' AND g.codigo=N'{manager}'
                    AND e.status=N'PROCESSADA' AND e.payload_sha256=b.payload_sha256
                    AND UPPER(e.payload_sha256)='{sha}' AND e.bytes_recebidos={len(raw)}
                    AND b.tamanho_bytes=e.bytes_recebidos
                    AND EXISTS(SELECT 1 FROM ingestao.lote l WHERE l.entrega_id=e.entrega_id
                    GROUP BY l.entrega_id HAVING COUNT_BIG(*)=MAX(l.lote_total)
                    AND MIN(l.lote_seq)=1 AND MAX(l.lote_seq)=MAX(l.lote_total)
                    AND SUM(CASE WHEN l.status=N'PROCESSADO' THEN 1 ELSE 0 END)=COUNT_BIG(*));"""
                require(sql_scalar(sql, attempt) == "1", "BRONZE_LINEAGE_DIVERGENCE")
                # Same key and exact bytes must not create a second delivery or version.
                if diagnostic:
                    diagnostic.mark(ordinal, "replay")
                status, replay = http(ROUTES + "/ingestao/entregas", manager, keys[manager], raw, upload_headers)
                require(status == 202 and replay and str(uuid.UUID(replay["entregaId"])) == delivery,
                        "HTTP_IDEMPOTENCY_DIVERGENCE")
                with zipfile.ZipFile(path) as archive:
                    facts = len(archive.read("registros.jsonl").splitlines())
                delivery_rows.append({**item, "deliveryId": delivery, "facts": facts})
                if cohort:
                    if diagnostic:
                        diagnostic.mark(ordinal, "lot_census")
                    lots = sql_rows(f"""SELECT CONCAT((SELECT COUNT_BIG(*) FROM silver.pessoa_observacao p WHERE p.lote_id=l.lote_id),'|',
                        (SELECT COUNT_BIG(*) FROM silver.registro_observacao r WHERE r.lote_id=l.lote_id))
                        FROM ingestao.lote l WHERE l.entrega_id='{delivery}' ORDER BY l.lote_seq""", attempt)
                    if timed:
                        times, query_window = read_lot_times(lambda query: sql_rows(query, attempt), delivery)
                        require(len(times) == len(lots), "PROCESSOR_TIMING_LOTS")
                        with (receipt_dir / "processor.log").open(encoding="utf-8") as worker_log:
                            worker_log.seek(log_offset)
                            events = post_commit_events(worker_log, delivery)
                            log_offset = worker_log.tell()
                        delivery_rows[-1]["processorInternal"] = cut_measurements(
                            times, events, observed_us, upper_us, query_window)
                    parts = [tuple(map(int, line.split("|"))) for line in lots]
                    require(parts and all(len(row) == 2 for row in parts), "SQL_LOT_CENSUS")
                    delivery_rows[-1].update(lotVersions=[row[0] for row in parts], lotRecords=[row[1] for row in parts],
                                             sqlSourceDigest=observed_sources.split("|")[1].lower(),
                                             replayId=replay["entregaId"], submit=submit.receipt(expected),
                                             processor=processor.receipt(expected))
            if cohort:
                delivery_rows[-1]["metrics"] = measured.receipt(expected)
            observed += expected
            deliveries += 1
            if after_delivery is not None:
                after_delivery(deliveries, wave, delivery_rows[-1], observed)
            # Rate-limit bucket is scoped per credential. No raw response is logged.
        if after_wave is not None:
            after_wave(wave, observed)
    if diagnostic:
        diagnostic.mark(deliveries, "final_census")
    require(observed == pre["sourceVersions"]
            and int(sql_scalar("SELECT COUNT_BIG(*) FROM silver.pessoa_observacao;", attempt)) == observed,
            "SILVER_COMPLETE_CENSUS_DIVERGENCE")
    require(len({x["deliveryId"] for x in delivery_rows}) == deliveries
            and int(sql_scalar("SELECT COUNT_BIG(*) FROM ingestao.entrega;", attempt)) == deliveries,
            "HTTP_DELIVERY_IDEMPOTENCY_CENSUS")
    destination = root if receipt_dir is None else receipt_dir
    with (destination / "deliveries-private.json").open("x", encoding="utf-8") as output:
        json.dump(delivery_rows, output)
    with (destination / "http-lineage.json").open("x", encoding="utf-8") as output:
        json.dump({"schema": "V9_E2E_1K_HTTP_LINEAGE_V1", "status": "PASS",
                   "attempt": str(attempt), "sourceVersions": observed, "deliveries": deliveries,
                   "sameKeyReplayDeliveries": deliveries, "recoveredPoisonAttempts": recovery_attempts,
                   "preflightSha256": hashlib.sha256(preflight_path.read_bytes()).hexdigest()}, output)
    print(f"V9_E2E_HTTP_PROCESSOR_LINEAGE_PASS deliveries={deliveries} versions={observed}")


def api(root, *, cohort=False):
    rows = get_json(root / "sql-census.json")
    if cohort:
        from e2e_http_admission import admit
        admit(os.environ, get_json(root.parent / "cohort-input.json"))
        require(get_json(root.parent / "cohort-census.json")["matchedDistinctVersions"] == 23204, "COHORT_CENSUS_REQUIRED")
    else:
        oracle = get_json(root / "identity-receipt.json")
        require(oracle["status"] == "PASS", "IDENTITY_ORACLE_REQUIRED")
    proof = public_identity_sample(root, rows)
    with (root / "api-receipt.json").open("x", encoding="utf-8") as output:
        json.dump(proof, output)
    print("V9_E2E_API_SAMPLE_PASS_NOT_INTEGRAL")


def public_identity_sample(root, rows):
    keys = credentials()
    # At least one actually published association without CPF and the
    # matching deterministic CPF reference. Use only SQL-census output.
    cpf_by_uuid = {}
    for row in rows:
        if row["hasCpf"] and row["currentStatus"] == "RESOLVIDO":
            cpf_by_uuid.setdefault(row["currentUuid"], row)
    matched = next((row for row in rows if not row["hasCpf"]
                    and row["runResult"] == "ASSOCIACAO_EXISTENTE"
                    and row["currentUuid"] in cpf_by_uuid), None)
    require(matched is not None, "API_ASSOCIATED_PERSON_MISSING")
    reference = cpf_by_uuid[matched["currentUuid"]]
    cpf = None
    for package in root.glob("ingestion/wave-*/delivery/" + reference["package"]):
        with zipfile.ZipFile(package) as archive:
            for line in archive.read("pessoas.jsonl").splitlines():
                row = json.loads(line)
                if row["codigoPessoaOrigem"] == reference["opaque"]:
                    cpf = row["cpf"]
                    break
    require(isinstance(cpf, str) and len(cpf) == 11, "API_SYNTHETIC_CPF_MISSING")
    manager = reference["manager"]
    status, resolution = http(ROUTES + "/identidade/resolver", manager, keys[manager],
        json.dumps({"cpf": cpf}).encode(), {"Content-Type": "application/json"})
    require(status == 200 and resolution and resolution.get("pessoaUuid") == matched["currentUuid"],
            "API_CPF_RESOLUTION_DIVERGENCE")
    manager = matched["manager"]
    destination = str(uuid.UUID(matched["currentUuid"]))
    for suffix in ("", "/registros", "/beneficios-concedidos"):
        status, result = http(ROUTES + "/pessoas/" + destination + suffix, manager, keys[manager])
        require(status == 200 and result is not None, "API_PERSON_QUERY_FAILED")
    return {"schema":"V9_E2E_1K_API_SAMPLE_V1", "status":"PASS",
            "cpfResolveMatchesSql":True, "associatedPersonRoutes":3,
            "scope":"IDENTITY_AND_PERSON_API_SAMPLE_NO_FACTUAL_PAYLOAD_CERTIFICATION"}



def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("ingest", "api", "cohort-ingest", "cohort-api"))
    p.add_argument("--root", type=Path, required=True)
    a = p.parse_args()
    try:
        require(os.environ.get("GITHUB_ACTIONS") == "true"
                and os.environ.get("JORNADA_E2E_V9_DEV_FULL") == "true"
                and os.environ.get("JORNADA_RUNTIME_MODE") == "DEV"
                and a.root.is_dir() and not a.root.is_symlink(), "DISPOSABLE_CI_REQUIRED")
        attempt = uuid.UUID(os.environ["JORNADA_V9_DEV_ATTEMPT"])
        if a.mode == "ingest":
            ingest(a.root, attempt)
        elif a.mode == "cohort-ingest":
            ingest(a.root, attempt, 10000, cohort=True)
        else:
            api(a.root, cohort=a.mode == "cohort-api")
    except (OSError, ValueError, KeyError, TypeError, StopIteration, subprocess.SubprocessError):
        raise SystemExit("V9_E2E_HTTP_OR_API_FAILED") from None


if __name__ == "__main__":
    main()
