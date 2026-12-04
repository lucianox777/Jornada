#!/usr/bin/env python3
"""Verify Resultado.Api, monitor and disabled semiblind boundary in the same DEV run."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

SPEC = importlib.util.spec_from_file_location("http_driver", Path(__file__).with_name("v9-e2e-1k-http.py"))
HTTP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HTTP)
require = HTTP.require


def query(base, route, headers, body=None):
    require(base in (HTTP.API, "http://127.0.0.1:5089", "http://127.0.0.1:5096"), "SYSTEM_API_LOOPBACK_REQUIRED")
    req = urllib.request.Request(base + route, data=body, headers=headers)
    try:
        with HTTP.open_with_retry(HTTP.OPENER, req, timeout=60) as response:
            raw = response.read(4*1024*1024+1)
            require(len(raw) <= 4*1024*1024, "SYSTEM_API_RESPONSE_BOUND")
            return response.status, raw
    except urllib.error.HTTPError as exc:
        raw = exc.read(1024*1024+1)
        require(len(raw) <= 1024*1024, "SYSTEM_API_NEGATIVE_BOUND")
        return exc.code, raw


def headers(manager, keys):
    return {"X-Jornada-Gestor": manager, "X-Jornada-Access-Key": keys[manager]}


def check_detail(detail, delivery):
    def count(x):
        return type(x) is int and x >= 0
    require(detail["nomeArquivoConsultado"] == delivery["fileName"]
            and detail["entregasEncontradasParaOMesmoNome"] == 1
            and detail["finalizado"] is True, "RESULTADO_DELIVERY_CENSUS")
    e = detail["entrega"]
    require(e["entregaId"] == delivery["deliveryId"] and e["gestor"] == delivery["manager"]
            and e["nomeArquivo"] == delivery["fileName"] and e["status"] == "PROCESSADA"
            and e["payloadSha256"].upper() == delivery["zipSha256"]
            and type(e["bytesRecebidos"]) is int and e["bytesRecebidos"] == delivery["zipBytes"],
            "RESULTADO_PAYLOAD_DIVERGENCE")
    p = detail["processamento"]
    lots = p["lotes"]
    require(isinstance(lots, list) and len(lots) > 0, "RESULTADO_LOTS_MISSING")
    ids, seqs = set(), set()
    people = records = 0
    for lot in lots:
        lid = str(uuid.UUID(lot["loteId"]))
        seq = lot["loteSeq"]
        require(lid not in ids and type(seq) is int and 1 <= seq <= len(lots)
                and seq not in seqs and lot["loteTotal"] == len(lots)
                and lot["status"] == "PROCESSADO"
                and count(lot["qtdPessoas"]) and count(lot["qtdRegistros"]),
                "RESULTADO_LOT_CENSUS")
        ids.add(lid)
        seqs.add(seq)
        people += lot["qtdPessoas"]
        records += lot["qtdRegistros"]
    require((people, records) == (delivery["versions"], delivery["facts"]), "RESULTADO_LOT_TOTAL")
    by_class = {"PESSOA": 0, "REGISTRO": 0}
    seen = set()
    detailed = consolidated = 0
    for row in p["resumoItens"]:
        key = row["classeItem"], row["resultado"]
        a, b, total = row["quantidadeDetalhada"], row["quantidadeConsolidada"], row["totalObservado"]
        require(key not in seen and key[0] in by_class and all(count(v) for v in (a,b,total))
                and a+b == total, "RESULTADO_ITEM_CENSUS")
        seen.add(key)
        detailed += a
        consolidated += b
        by_class[key[0]] += total
    require(by_class == {"PESSOA": people, "REGISTRO": records}
            and p["itensDetalhadosDisponiveis"] == detailed
            and p["itensConsolidados"] == consolidated
            and p["detalheItemAItemIntegral"] is (consolidated == 0),
            "RESULTADO_ITEM_TOTAL")
    return len(lots)


def verify(root, *, incremental_runs=None, attempt=None):
    deliveries = HTTP.get_json(root / "deliveries-private.json")
    require(len(deliveries) == 8 and len({x["deliveryId"] for x in deliveries}) == 8,
            "SYSTEM_DELIVERY_CENSUS")
    keys = HTTP.credentials()
    endpoint = "/api/v1/ingestao/resultados/"
    base = "http://127.0.0.1:5089" if incremental_runs is None else "http://127.0.0.1:5096"
    count_lots = 0
    for delivery in deliveries:
        route = endpoint + urllib.parse.quote(delivery["fileName"], safe="")
        status, raw = query(base, route, headers(delivery["manager"], keys))
        require(status == 200, "RESULTADO_HTTP_FAILED")
        detail = json.loads(raw)
        count_lots += check_detail(detail, delivery)
        status, again = query(base, route, headers(delivery["manager"], keys))
        require(status == 200 and json.loads(again) == detail, "RESULTADO_RELOAD_DIVERGENCE")
    first = deliveries[0]
    route = endpoint + urllib.parse.quote(first["fileName"], safe="")
    manager = first["manager"]
    other = next(m for m in sorted(keys) if m != manager)
    negative = [(route, {}, 401), (route, headers(other, keys), 404),
                (endpoint + "invalido.txt", headers(manager, keys), 400)]
    credentials = HTTP.get_json(Path("config/security/test-access-keys.json"))["credentials"]
    typed = next(x for x in credentials if x["type"] == "BENEFICIO" and x["publicCode"] == "AA01")
    typed_headers = {"X-Jornada-Beneficio": "AA01", "X-Jornada-Access-Key": typed["accessKey"]}
    negative.extend([(route, typed_headers, 403),
                     (route, {**typed_headers, "X-Jornada-Gestor": "SEHAB"}, 400)])
    for path, auth, expected in negative:
        status, raw = query(base, path, auth)
        require(status == expected and first["fileName"].encode() not in raw
                and first["deliveryId"].encode() not in raw, "RESULTADO_NEGATIVE_DIVERGENCE")
    monitor_path = "/api/v1/monitor/status"
    status, raw = query(HTTP.API, monitor_path, {})
    require(status == 401, "MONITOR_AUTH_NEGATIVE")
    status, raw = query(HTTP.API, monitor_path, headers("SEHAB", keys))
    require(status == 200, "MONITOR_HTTP_FAILED")
    result = json.loads(raw)
    monitor = result["monitor"]
    require(result["readiness"]["ready"] is True and monitor["linkageModelGovernance"]["activeModelCount"] == 0,
            "MONITOR_READINESS")
    if incremental_runs is None:
        expected_type = "FULL"
        expected_runs = [HTTP.get_json(root / "runner-receipt.json")]
    else:
        require(len(incremental_runs) == 8 and len({r["runId"] for r in incremental_runs}) == 8,
                "MONITOR_INCREMENTAL_RUN_CENSUS")
        expected_type = "INCREMENTAL"
        # O contrato do Monitor mostra as cinco execuções mais recentes.
        expected_runs = list(reversed(incremental_runs[-5:]))
    require(len(monitor["linkageRuns"]) == len(expected_runs), "MONITOR_RUN_CENSUS")
    for observed, expected in zip(monitor["linkageRuns"], expected_runs):
        require(observed["runId"] == expected["runId"] and observed["runType"] == expected_type
                and observed["status"] == "PUBLICADO" and observed["modelVersion"] == 9
                and observed["eligible"] == expected["eligible"] and observed["evaluated"] == expected["evaluated"],
                "MONITOR_RUN_DIVERGENCE")
    recent = {(x["deliveryId"], x["fileName"], x["manager"], x["status"]) for x in monitor["recentDeliveries"]}
    require(recent == {(x["deliveryId"], x["fileName"], x["manager"], "PROCESSADA") for x in deliveries}
            and not monitor["processing"], "MONITOR_DELIVERY_DIVERGENCE")
    online = {x["component"] for x in monitor["components"] if x["online"] is True}
    require({"Api", "Processor", "ResultadoApi"} <= online, "MONITOR_HEARTBEAT_MISSING")
    # Disabled search is a real negative, not evidence of enabled semiblind
    # visibility, positive Top5 or authorization for new institutional policy.
    semiblind = "/api/v1/identidade/candidatos"
    body = b'{"nomeCompleto":"Pessoa sintetica"}'
    audit = []
    for name, auth, expected in (("missing_auth",{},401), ("missing_scope",typed_headers,403),
                                 ("disabled",headers("SEHAB",keys),503)):
        correlation = str(uuid.uuid4())
        status, raw = query(HTTP.API, semiblind, {**auth, "Content-Type":"application/json", "X-Correlation-Id":correlation}, body)
        require(status == expected and not raw, "SEMIBLIND_NEGATIVE_DIVERGENCE")
        if incremental_runs is not None:
            require(isinstance(attempt, uuid.UUID), "SEMIBLIND_ATTEMPT")
            audited = HTTP.sql_scalar(f"""DECLARE @deadline datetime2=DATEADD(second,10,SYSUTCDATETIME());
                WHILE NOT EXISTS(SELECT 1 FROM controle.api_evento WHERE correlation_id='{correlation}')
                      AND SYSUTCDATETIME()<@deadline WAITFOR DELAY '00:00:00.250';
                SELECT CASE WHEN COUNT(*)=1 AND MAX(CASE WHEN rota='{semiblind}' AND metodo='POST'
                    AND status_http={expected} AND pessoa_uuid IS NULL THEN 1 ELSE 0 END)=1 THEN 1 ELSE 0 END
                FROM controle.api_evento WHERE correlation_id='{correlation}'""",attempt)
            require(audited == "1", "SEMIBLIND_AUDIT_MISSING")
            audit.append(dict(case=name,httpStatus=status,responseBytes=len(raw),correlationId=correlation,auditEvents=1))
    if incremental_runs is not None:
        import runpy
        gate = runpy.run_path(str(Path(__file__).with_name("e2e-integral-dev-evidence.py")))
        sha = os.environ["GITHUB_SHA"]
        require(os.environ.get("SemiblindIdentitySearch__Enabled") == "false", "SEMIBLIND_PROCESS_CONFIG")
        proof = dict(sha=sha, scope="SEMIBLIND_DEV_ACCESS_DENIALS", processEnabled=False, cases=audit)
        require(gate["disabled_search_verified"](proof,sha,HTTP.get_json(Path("src/Jornada.Api/appsettings.json"))),
                "SEMIBLIND_AUDIT_DIVERGENCE")

    for gate in ("openapi-contract-gate.py", "resultado-openapi-contract-gate.py"):
        run = subprocess.run(["python3", str(Path(__file__).with_name(gate))],
                             capture_output=True, timeout=60)
        require(run.returncode == 0, "SYSTEM_OPENAPI_CONTRACT_FAILED")
    typed_reads = []
    if os.environ.get("GITHUB_WORKFLOW") == "Jornada E2E integral V9 DEV":
        census = HTTP.get_json(root / "sql-census.json")
        person_id = next(str(uuid.UUID(r["currentUuid"])) for r in census
                         if r["hasCpf"] and r["currentStatus"] == "RESOLVIDO")
        person_route = "/api/v1/pessoas/" + person_id
        for nature, code, header in (("BENEFICIO", "AA01", "X-Jornada-Beneficio"),
                                    ("SERVICO", "CRA1", "X-Jornada-Servico")):
            record = next(r for r in credentials if r["type"] == nature and r["publicCode"] == code)
            auth = {header: code, "X-Jornada-Access-Key": record["accessKey"]}
            status, raw = query(HTTP.API, person_route, auth)
            require(status == 200 and isinstance(json.loads(raw), dict), "TYPED_PERSON_READ")
            for path in (monitor_path, person_route + "/registros", person_route + "/beneficios-concedidos",
                         person_route + "/servicos-prestados"):
                status, raw = query(HTTP.API, path, auth)
                require(status == 403 and not raw, "TYPED_RESOURCE_BOUNDARY")
            typed_reads.append(code)
    with (root / "system-api-receipt.json").open("x", encoding="utf-8") as out:
        json.dump({"schema":"V9_E2E_SYSTEM_API_V1", "status":"PASS",
                   "resultadoDeliveries":len(deliveries), "resultadoLots":count_lots,
                   "resultadoNegativeCases":5, "monitorDeliveries":len(recent),
                   "monitorFullVerified":incremental_runs is None, "monitorRunsCompared":len(expected_runs),
                   "monitorRunType":expected_type, "monitorResidentComponents":3,
                   "auditedSemiblindDenials":len(audit), "semiblindDisabledNegatives":[401,403,503], "openapiContractGates":2,
                   "typedPersonAndRestrictedRoutes":typed_reads, "semiblindEnabledVerified":False, "e2eSystemCertified":False}, out)
    print("V9_E2E_RESULTADO_MONITOR_CONTRACT_PASS_NOT_INTEGRAL")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", required=True, type=Path)
    a = p.parse_args()
    try:
        require(os.environ.get("GITHUB_ACTIONS") == "true"
                and os.environ.get("JORNADA_E2E_V9_DEV_FULL") == "true"
                and os.environ.get("JORNADA_RUNTIME_MODE") == "DEV"
                and a.root.is_dir() and not a.root.is_symlink(), "SYSTEM_API_DISPOSABLE_REQUIRED")
        verify(a.root)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration, subprocess.SubprocessError):
        raise SystemExit("V9_E2E_SYSTEM_API_FAILED") from None


if __name__ == "__main__":
    main()
