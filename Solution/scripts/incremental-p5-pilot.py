#!/usr/bin/env python3
"""Admit only the preregistered hosted 40k diagnostic or its isolated first-cut rehearsal."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import time

from incremental_p5_corpus import POPULATION, REHEARSAL, RUNTIME, SEED, WINNER, aggregate_digest, prepare, file_digest
from incremental_p5_measure import require, save, verify_progress

SOLUTION=Path(__file__).resolve().parents[1]


def pilot(private, destination, mode, deadline, started):
    seed=REHEARSAL if mode=="rehearsal" else SEED
    pin=json.loads((private/"selection/winner-pin-receipt.json").read_bytes())
    require(pin["winnerSha256"]==WINNER and pin["activated"] is False and pin["refitted"] is False,"WINNER")
    sha=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    runtime=subprocess.check_output(["git","rev-parse","HEAD:Solution/src"],text=True).strip()
    require(runtime==RUNTIME,"RUNTIME")
    subprocess.run(["git","diff","--quiet","HEAD","--","src","database"],check=True)
    receipt=dict(schema="V9_DEV_P5_B40_V1",mode=mode,sha=sha,runtime=runtime,winner=WINNER,seed=seed,
                 run=os.getenv("GITHUB_RUN_ID") if mode=="hosted" else None,attempt=os.getenv("GITHUB_RUN_ATTEMPT") if mode=="hosted" else None,
                 trajectory="B",targetPeople=POPULATION,verifiedPeople=0,observedPeople=0,cuts=[],stateDisposition="discard",stop="PREPARATION")
    save(receipt,destination)
    try:
        old=runpy.run_path("scripts/e2e-http-cohort-driver.py")["generate_waves"](private,seed,people=POPULATION)
        fixture=private/"fixture"
        runpy.run_path("scripts/v9_prepare_cadastral_corpus.py")["materialize"](old,fixture)
        cuts=prepare(fixture,private/"packages",seed)
        receipt["plan"]=[{k:c[k] for k in ("ordinal","wave","manager","block","role","versions","bytes","sha","stock","completePeople","profile")} for c in cuts]
        receipt["planSha256"]=aggregate_digest(receipt["plan"])
        receipt["oracleSha256"]=file_digest(fixture/"corpus/gabarito.json")
        receipt["semanticOracleSha256"]=aggregate_digest([(c["ordinal"],sorted(c["origins"].items())) for c in cuts])
        receipt["stop"]="IN_PROGRESS"
        save(receipt,destination)
        print("P5_SEALED_PLAN "+json.dumps({k:v for k,v in receipt.items() if k!="cuts"},separators=(",",":")),flush=True)
        receipt["_start"]=started
        os.environ["JORNADA_LOCAL_ORDER"]="B"
        rehearsal=runpy.run_path("scripts/incremental-local-first-cut.py")
        rehearsal["rehearse"](private,pilot=(mode,cuts,receipt,destination,deadline))
    except Exception as error:
        receipt.pop("_start",None)
        receipt["stop"]="FAILED"
        receipt["elapsedSecondsIncludingCleanup"]=round(time.monotonic()-started,3)
        # Keep aggregate last-verified progress, never transport payloads, keys or SQL messages.
        name=str(error)
        receipt["reason"]=name if name.startswith("P5_") and name.replace("_","").isalnum() else type(error).__name__
        save(receipt,destination)
        if mode=="rehearsal":
            raise
        raise SystemExit("P5_DIAGNOSTIC_FAILED_"+receipt["reason"]) from None
    require(receipt["stop"] in ("COMPLETE","REHEARSAL","SAFE_DEADLINE"),"FINAL_RECEIPT")
    verify_progress(receipt)
    receipt["elapsedSecondsIncludingCleanup"]=round(time.monotonic()-started,3)
    save(receipt,destination)
    print("P5_STOP "+receipt["stop"], flush=True)


if __name__=="__main__":
    os.umask(0o077)
    os.chdir(SOLUTION)
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--hosted",action="store_true")
    group.add_argument("--rehearse",type=Path,metavar="ORIGINAL_WINNER_ZIP")
    args=parser.parse_args()
    started=time.monotonic()
    if args.hosted:
        env=os.environ
        root=Path(env["JORNADA_V9_E2E_PRIVATE_ROOT"])
        require(env["GITHUB_REPOSITORY"]=="lucianox777/Jornada" and env["GITHUB_ACTIONS"]=="true"
                and env["GITHUB_REF"]=="refs/heads/master" and env["GITHUB_REF_PROTECTED"]=="true"
                and env["GITHUB_EVENT_NAME"]=="workflow_dispatch" and env["RUNNER_ENVIRONMENT"]=="github-hosted"
                and env["GITHUB_SHA"]==env["GITHUB_WORKFLOW_SHA"] and env["JORNADA_P3_TARGET_ORDER"]=="p5-b-40k"
                and root.resolve()==root and root.parent==Path(env["RUNNER_TEMP"]) and root.name.startswith("winner38."),"HOSTED")
        admission=float(env["JORNADA_P5_START"])
        require(0<=started-admission<30*60,"PREPARATION_TIME")
        pilot(root,root.parent/"p5-b40-receipt.json","hosted",min(admission+330*60, started+310*60),admission)
    else:
        require(not os.getenv("GITHUB_ACTIONS"),"LOCAL_SCOPE")
        original=args.rehearse.resolve(strict=True)
        with tempfile.TemporaryDirectory(prefix="jornada-p5-31709-") as work:
            root=Path(work)
            runpy.run_path("scripts/v9-e2e-1k-winner-pin.py")["verify"](original,root/"selection")
            pilot(root,root/"receipt.json","rehearsal",started+330*60,started)
