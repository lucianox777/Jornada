"""Independent functional delivery after the measured cuts. Never used for scoring."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time
import uuid
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/ingestao/P3_fato_sem_atribuicao_v2"
PACKAGE_SHA = "b5abb397adb710fca6029079e69b7ccff518b64e6942f4093bdc6a079db24da3"
import e2e_accepted2099 as accepted2099
WINNER = accepted2099.operational_winner()


def require(ok, code):
    if not ok:
        raise ValueError(code)


def package():
    buf = io.BytesIO()
    with ZipFile(buf, "w") as z:
        for name in ("manifest.json", "pessoas.jsonl", "registros.jsonl"):
            info = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o600 << 16
            z.writestr(info, (FIXTURE / name).read_bytes(), ZIP_STORED)
    return buf.getvalue()


def history(sql_rows):
    # Hash immutable observation, published decision and transition rows individually.
    # New admissions may append transitions for existing sources.
    rows = set()
    for table, key in (("silver.pessoa_observacao", "pessoa_observacao_id"),
                       ("silver.registro_observacao", "registro_observacao_id"),
                       ("identidade.linkage_resultado", "linkage_resultado_id"),
                       ("identidade.pessoa_origem_progressiva_evento", "evento_id")):
        query = f"""SELECT CONCAT(t.{key},'|',CONVERT(char(64),HASHBYTES('SHA2_256',
                    (SELECT t.* FOR JSON PATH, INCLUDE_NULL_VALUES, WITHOUT_ARRAY_WRAPPER)),2))
                    FROM {table} t"""
        rows.update((table, row) for row in sql_rows(query))
    return rows


def verify_rows(sql, delivery, ordinal, get):
    # Oracle below is authored independently of the payload, schema and scorer.
    args = f"DECLARE @delivery uniqueidentifier='{uuid.UUID(delivery)}'; "
    check = (Path(__file__).with_name("incremental-directed-fact-v2.sql")).read_text()
    summary = sql(args + check)
    reference, positive_id, pending_id = summary.split("|")
    reference = str(uuid.UUID(reference))
    require(positive_id.isdecimal() and pending_id.isdecimal() and positive_id != pending_id,
            "DIRECTED_FACT_IDENTIFIERS")
    require(sql(f"""SELECT COUNT_BIG(*) FROM ingestao.v9_fila_entrega q
        JOIN identidade.linkage_run r ON r.linkage_run_id=q.run_id
        JOIN identidade.modelo_linkage m ON m.modelo_id=r.modelo_id
        WHERE q.ordinal={ordinal} AND q.entrega_id='{delivery}' AND q.indice_sha256 IS NOT NULL
        AND q.publicado_em=r.publicado_em AND r.avaliados=r.registros_elegiveis
        AND r.tipo_run='INCREMENTAL' AND r.status='PUBLICADO' AND r.modelo_versao=9
        AND m.snapshot_referencia='{WINNER}'
        AND UPPER(q.pacote_sha256) COLLATE Latin1_General_100_BIN2='{PACKAGE_SHA.upper()}'""") == "1",
        "DIRECTED_PUBLICATION")
    for route, field, present, absent in (("registros","registroId","B:"+positive_id,"B:"+pending_id),
                                          ("beneficios-concedidos","codigoRegistroOrigem","P3-AA01-CONTROLE","P3-AA01-PENDENTE")):
        status, records = get(f"/api/v1/pessoas/{reference}/{route}?codigo=AA01")
        require(status == 200 and isinstance(records,list), "DIRECTED_PERSON_RESPONSE")
        ids = [row[field] for row in records]
        require(ids.count(present) == 1 and absent not in ids, "DIRECTED_PERSON_ASSOCIATION")


def receipt(sha, run, attempt, ordinal):
    return dict(schema="P3_DIRECTED_FACT_V2", sha=sha, run=run, attempt=attempt, ordinal=ordinal,
                packageSha256=PACKAGE_SHA, silverFacts=2, goldFacts=2, servingFacts=2,
                unattributed=1, attributedControls=1, personViewsChecked=2, personRoutesChecked=2,
                historicalRowsPreserved=True, identicalReplay=True, statisticsIncluded=False)


def run(folder, ordinal, *, recover_poison=False):
    driver = runpy.run_path(str(ROOT / "scripts/v9-e2e-1k-http.py"))
    request = driver["http"]
    request.__globals__["API"] = os.environ["ASPNETCORE_URLS"]
    key = driver["credentials"]()["SEHAB"]
    attempt = uuid.UUID(os.environ["JORNADA_V9_DEV_ATTEMPT"])
    sql = lambda q: driver["sql_scalar"](q, attempt)
    rows = lambda q: driver["sql_rows"](q, attempt)
    cursor = "SELECT CONCAT(admitido,'|',concluido) FROM ingestao.v9_fila_cursor"
    require(sql(cursor) == f"{ordinal-1}|{ordinal-1}", "DIRECTED_START_CURSOR")
    before = history(rows)
    require(ordinal == 1 or bool(before), "DIRECTED_PREVIOUS_HISTORY")
    raw = package()
    require(hashlib.sha256(raw).hexdigest() == PACKAGE_SHA, "DIRECTED_PACKAGE_DIGEST")
    headers = {"Idempotency-Key":"p3-directed-"+PACKAGE_SHA[:24], "Content-Type":"application/zip",
               "Content-Disposition":"attachment; filename=ENTREGA_SEHAB_SEHAB_v2_"+PACKAGE_SHA+".zip"}
    endpoint = "/api/v1/ingestao/entregas"
    def submit():
        status, body = request(endpoint, "SEHAB", key, raw, headers)
        require(status in (200,202) and body, "DIRECTED_HTTP_ADMISSION")
        return str(uuid.UUID(body["entregaId"]))
    def get(route):
        return request(route,"SEHAB",key)
    if recover_poison:
        require(ordinal == 1 and os.environ.get("GITHUB_WORKFLOW") == "Jornada V9 DEV 1k physical INCREMENTAL"
                and os.environ.get("JORNADA_RUNTIME_MODE") == "DEV", "DIRECTED_RECOVERY_SCOPE")
        recovery = runpy.run_path(str(ROOT / "scripts/v9-e2e-1k-recovery.py"))
        recovery["install_fault"](sql)
    accepted2099.before_package()
    delivery = submit()
    if recover_poison:
        # Close the quarantined head before authorizing a new admission under D5.
        with (folder/"terminal-drain.log").open("xb") as log:
            subprocess.run(["dotnet", ROOT/"src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll",
                            "--v9-dev-incremental-queue", "drain"], cwd=ROOT, check=True, timeout=900,
                           stdout=log, stderr=subprocess.STDOUT)
        require(sql(cursor) == "1|1" and history(rows) == before, "DIRECTED_TERMINAL_HEAD")
        attempts = recovery["recover"](sql, delivery, PACKAGE_SHA.upper())
        require(attempts >= 2 and sql(cursor) == "2|1", "DIRECTED_RECOVERY_ADMISSION")
        ordinal = 2
    deadline = time.monotonic()+240
    delay = 1
    while True:
        status, body = get(endpoint+"/"+delivery)
        require(status == 200 and body, "DIRECTED_HTTP_STATUS")
        if body["status"] == "PROCESSADA":
            break
        require(body["status"] not in ("QUARENTENA","REJEITADA") and time.monotonic()+delay < deadline,
                "DIRECTED_PROCESSOR")
        time.sleep(delay)
        delay = min(10, delay*2)
    with (folder/"directed-drain.log").open("xb") as log:
        command=["dotnet",ROOT/"src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll","--v9-dev-incremental-queue","drain"]
        if accepted2099.enabled():command=["dotnet",ROOT/"tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll",delivery,str(ordinal)]
        subprocess.run(command, cwd=ROOT, check=True,
                       timeout=900, stdout=log, stderr=subprocess.STDOUT, env=accepted2099.drain_env())
    accepted2099.after_package(delivery,ordinal)
    verify_rows(sql, delivery, ordinal, get)
    after = history(rows)
    require(before < after, "DIRECTED_HISTORY_CHANGED")
    require(submit() == delivery and sql(cursor) == f"{ordinal}|{ordinal}", "DIRECTED_REPLAY")
    verify_rows(sql, delivery, ordinal, get)
    require(history(rows) == after, "DIRECTED_REPLAY_HISTORY")
    proof = receipt(os.environ["JORNADA_E2E_EXACT_SHA"], os.environ["GITHUB_RUN_ID"],
                    os.environ["GITHUB_RUN_ATTEMPT"], ordinal)
    if recover_poison:
        proof.update(recoveredPoisonAttempts=attempts, terminalOrdinal=1)
    with (folder/"directed-fact.json").open("x") as f:
        json.dump(proof, f)
    print("P3_DIRECTED_FACT_PHYSICAL_PASS")


if __name__ == "__main__":
    try:
        require(sys.argv[3:] in ([], ["--recover-poison"]), "DIRECTED_ARGUMENTS")
        run(Path(sys.argv[1]), int(sys.argv[2]), recover_poison=bool(sys.argv[3:]))
    except Exception as exc:
        code = type(exc).__name__
        if isinstance(exc, ValueError) and re.fullmatch(
                r"DIRECTED_[A-Z_]+|SQL_LINEAGE_QUERY_FAILED exit=[0-9]+(?: msg=[0-9]+ level=[0-9]+ state=[0-9]+)?", str(exc)):
            code = str(exc)
        raise SystemExit("P3_DIRECTED_FACT_FAILED " + code) from None
