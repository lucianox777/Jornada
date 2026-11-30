#!/usr/bin/env python3
"""Read the disposable D ledger before cleanup. Publish aggregate evidence only."""
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid


def load(file):
    spec = importlib.util.spec_from_file_location(file, Path(__file__).with_name(file + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


scale = load("v9-phase4-scale")
curve = load("v9-publication-scale-curve")
legacy = load("v9-51835-diagnostic")
PROFILE = "diagnostic51835-10k"
SEED = 85229684
PROCEDURE = "identidade.sp_publicar_resolucao_progressiva_linkage_lote"


def require(ok):
    if not ok:
        raise ValueError("D_COLLECTION_EVIDENCE_REJECTED")


def optional(path):
    return legacy.read(path) if path.exists() or path.is_symlink() else None


def classify(physical, counts, failure, outcome):
    require(outcome in ("success", "failure", "cancelled", "skipped"))
    publication = "UNOBSERVED"
    origins = None
    state = "UNAVAILABLE" if physical is None else "NO_RUN"
    if physical is not None:
        require(isinstance(physical, list) and len(physical) <= 1)
    if physical:
        row, = physical
        require(str(uuid.UUID(row["runId"])) == row["runId"])
        state = row["status"]
        require(state in ("PREPARANDO","EXECUTANDO","PUBLICADO","CONCLUIDO_SEM_PUBLICACAO","FALHOU","CANCELADO"))
        if state == "PUBLICADO":
            publication = "OBSERVED"
            if counts is not None:
                origins = scale.origin_counts(counts)
                require(type(row["origins"]) is int and sum(origins.values()) == row["origins"] > 0)
    require(origins is not None or counts is None)
    rollback = "UNCONFIRMED"
    if failure is not None:
        require(failure["schema"] == "V9_51835_DIAGNOSTIC_V1" and failure["profile"] == PROFILE
                and failure["population"] == 10000 and failure["seed"] == SEED)
        sql = failure.get("sql") or {}
        if (failure.get("transactionCondition") == "SERIALIZABLE_ROLLBACK_COMPLETED"
                and failure.get("publicationStage") == "progressive-ledger"
                and failure.get("outcome") == "SQL_51835_REPRODUCED"
                and (sql.get("number"), sql.get("state"), sql.get("procedure")) == (51835, 1, PROCEDURE)):
            require(outcome == "failure" and publication != "OBSERVED")
            rollback = "CONFIRMED"
    return dict(fullStep=outcome, ledgerState=state, publication=publication, rollback=rollback,
                reconstruction="NOT_PERFORMED", observedOrigins=origins)


def query(db, container, script, variable):
    # The container holds its own credential. Never export stderr, SQL rows or IDs.
    command = ['docker', 'exec', container, 'sh', '-c',
               'cd /work/Solution && SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" exec '
               '/opt/mssql-tools18/bin/sqlcmd -I -C -S localhost -U sa -b -r 1 -t 120 '
               '-h -1 -W -w 4096 -d "$1" -i "$2" -v "$3"', 'sh', db, 'database/tests/'+script, variable]
    result = subprocess.run(command, capture_output=True, check=True, timeout=130)
    return json.loads(result.stdout)


def confirmation(physical, origins, diagnostic, runner, member, extra, timing, sha):
    require(runner["runId"] == physical[0]["runId"] and runner["status"] == "PUBLICADO"
            and runner["winnerSha256"] == curve.WINNER and diagnostic["seed"] == SEED
            and diagnostic["vigenciaOrigins"] == origins
            and runner["evaluated"] == runner["eligible"] == diagnostic["eligible"])
    result = curve.assess_full10k_confirmation(diagnostic, member, timing, extra, sha, PROFILE)
    quality = result["identityAcceptance"]
    fdr = result["identityQuality"]
    require(diagnostic["identityCensusStatus"] == quality["status"])
    metrics = {key: fdr[key] for key in ("FalseAccepted", "TotalAccepted", "UpperFdrConditional")}
    require(all(type(metrics[key]) is int and metrics[key] >= 0 for key in ("FalseAccepted", "TotalAccepted"))
            and (metrics["UpperFdrConditional"] is None or curve.number(metrics["UpperFdrConditional"])))
    for key in ("publicationPropagationErrors", "falseFusedGoldIdentities", "classifiedFusedGoldIdentities"):
        value = quality[key]
        require((value is None and key == "classifiedFusedGoldIdentities") or type(value) is int and value >= 0)
        metrics[key] = value
    metrics.update(observedFdr=quality["observedFdr"], allFusionsClassified=quality["allFusionsClassified"],
                   statisticalCertification=False, status=quality["status"])
    return dict(status=result["status"], reference4kRuns=result["reference4kRuns"],
                counters=result["counters"], candidatePeople=result["candidatePeople"],
                candidatePeopleObserved=member["candidatePeople"], identity=metrics,
                conditionalBoundRole="REPORTED_NOT_CERTIFICATION",
                timingAndCpuRole=result["timingAndCpuRole"], diagnostics=result["diagnostics"])


def context(profile, seed):
    env = os.environ
    attempt = str(uuid.UUID(env["JORNADA_V9_DEV_ATTEMPT"]))
    db = env["JORNADA_V9_DEV_ATTEMPT_DB"]
    temp = Path(env["RUNNER_TEMP"])
    root = Path(env["JORNADA_V9_E2E_PRIVATE_ROOT"])
    sha = env["JORNADA_E2E_EXACT_SHA"]
    require(env["GITHUB_ACTIONS"] == "true" and env["GITHUB_REPOSITORY"] == "lucianox777/Jornada"
            and env["GITHUB_EVENT_NAME"] == "pull_request" and re.fullmatch(r"[1-9][0-9]*", env["GITHUB_RUN_ATTEMPT"])
            and re.fullmatch(r"[1-9][0-9]*", env["GITHUB_RUN_ID"]) and re.fullmatch(r"[0-9a-f]{40}", sha)
            and env["SCALE_SEED"] == str(seed) and scale.profile() == (profile, (10000, seed, "clean"))
            and db == "JornadaV9Dev_" + attempt.replace("-", "") and root == temp / ("jornada-v9-e2e-" + attempt)
            and root.is_dir() and not root.is_symlink())
    container = "v9-probe-sql-"+env["GITHUB_RUN_ID"]+"-"+env["GITHUB_RUN_ATTEMPT"]
    return attempt, db, temp, root, sha, container


def observe(db, container, attempt):
    physical = counts = None
    try:
        physical = query(db, container, "20261129_DT10_Vigencia_Coleta_D.sql", "Attempt="+attempt)
        if len(physical) == 1 and physical[0]["status"] == "PUBLICADO":
            run = str(uuid.UUID(physical[0]["runId"]))
            counts = query(db, container, "20261129_DT10_Vigencia_Contagens.sql", "RunId="+run)
    except (ValueError, KeyError, subprocess.SubprocessError):
        pass
    return physical, counts


def verify_seed355():
    # Regression on the already-published, required seed 355, after its resource measurements.
    attempt, db, _, root, sha, container = context("optimized10k", 355)
    physical, counts = observe(db, container, attempt)
    result = classify(physical, counts, None, "success")
    runner = legacy.read(root / "runner-receipt.json")
    diagnostic = legacy.read(root / "diagnostic-receipt.json")
    require(result["publication"] == "OBSERVED" and result["observedOrigins"] is not None
            and physical[0]["runId"] == runner["runId"] and runner["status"] == "PUBLICADO"
            and runner["winnerSha256"] == curve.WINNER and diagnostic["commit"] == sha
            and diagnostic["seed"] == 355 and diagnostic["profile"] == "optimized10k"
            and diagnostic["vigenciaOrigins"] == result["observedOrigins"])
    print("V9_D_COLLECTOR_PHYSICAL_SEED355_PASS")
    return True


def main():
    env = os.environ
    require(env["GITHUB_RUN_ATTEMPT"] == "1")
    attempt, db, temp, root, sha, container = context(PROFILE, SEED)
    receipt = dict(schema="V9_VIGENCIA_D_COLLECTION_V1", commit=sha, profile=PROFILE, seed=SEED,
                   actionsRun=int(env["GITHUB_RUN_ID"]), runAttempt=1, status="INCONCLUSIVE")
    outcome = env["FULL_OUTCOME"]
    physical, counts = observe(db, container, attempt)
    try:
        receipt.update(classify(physical, counts, optional(temp / "v9-51835-diagnostic.json"), outcome))
        if receipt["publication"] == "OBSERVED" and receipt["observedOrigins"] is not None:
            result = confirmation(physical, receipt["observedOrigins"], legacy.read(root / "diagnostic-receipt.json"),
                                  legacy.read(root / "runner-receipt.json"), legacy.read(root / "membership-receipt.json"),
                                  legacy.read(temp / "v9-full-extra-resource.json"), optional(temp / "v9-full-diagnostic.json"), sha)
            receipt["confirmation"] = result
            if outcome == "success":
                receipt["status"] = result["status"]
    finally:
        scale.write(temp / "v9-vigencia-d-public.json", receipt)
    return receipt["status"] == "PASS"


if __name__ == "__main__":
    try:
        require(sys.argv[1:] in ([], ["--verify-seed355"]))
        passed = verify_seed355() if sys.argv[1:] else main()
    except Exception:
        raise SystemExit("D_COLLECTION_EVIDENCE_REJECTED") from None
    raise SystemExit(0 if passed else 1)
