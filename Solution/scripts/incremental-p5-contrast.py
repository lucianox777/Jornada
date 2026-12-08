#!/usr/bin/env python3
"""Single prospective 10k prefix. Generate the parent population once, in custody."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import time

from incremental_p5_corpus import RUNTIME, WINNER, aggregate_digest, prepare, prepare_local_diagnostic
from incremental_p5_input_witness import witness
from incremental_p5_measure import require, save
from incremental_p5_diagnostic import analyze


def execute(root, destination, hosted, admission):
    seed, population, prefix = (41709, 40000, 10000) if hosted else (31709,160,160)
    mode = "contrast-hosted" if hosted else "contrast-local"
    sha = subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    require(subprocess.check_output(["git","rev-parse","HEAD:Solution/src"],text=True).strip()==RUNTIME
            and json.loads((root/"selection/winner-pin-receipt.json").read_bytes())["winnerSha256"]==WINNER, "PINS")
    receipt = dict(schema="P5_PROSPECTIVE_BATCH_V1", mode=mode, sha=sha, runtime=RUNTIME, winner=WINNER,
                   seed=seed, parentBases=population, targetBases=prefix, run=os.getenv("GITHUB_RUN_ID"),
                   attempt=os.getenv("GITHUB_RUN_ATTEMPT"), acceptanceEvaluated=False, cuts=[],
                   verifiedPeople=0, observedPeople=0, stop="PREPARATION", stateDisposition="discard")
    save(receipt,destination)
    try:
        source=runpy.run_path("scripts/e2e-http-cohort-driver.py")["generate_waves"](root,seed,people=population)
        fixture=root/"fixture"
        runpy.run_path("scripts/v9_prepare_cadastral_corpus.py")["materialize"](source,fixture)
        if hosted:
            plan=prepare(fixture,root/"all-packages",seed)
            (root/"packages").mkdir(mode=0o700)
            cuts=plan[:8]
            for cut in cuts:
                (root/"all-packages"/cut["file"]).rename(root/"packages"/cut["file"])
        else:
            cuts=prepare_local_diagnostic(fixture,root/"packages",population)
        proof=witness(fixture,prefix)
        require(len(cuts)==8 and cuts[-1]["completePeople"]==prefix and
                all((p["manager"],p["wave"],p["versions"])==(c["manager"],c["wave"],c["versions"])
                    for p,c in zip(proof["deliveries"],cuts,strict=True)), "PREFIX")
        receipt["input"]=proof
        receipt["orderedPackagesSha256"]=[c["sha"] for c in cuts]
        receipt["sealSha256"]=aggregate_digest([proof,receipt["orderedPackagesSha256"]])
        receipt["stop"]="SEALED"
        save(receipt,destination)
        os.environ["JORNADA_LOCAL_ORDER"]="B"
        receipt["_start"]=admission
        runpy.run_path("scripts/incremental-local-first-cut.py")["rehearse"](root,pilot=(
            mode,cuts,receipt,destination,admission+105*60))
        require(receipt["stop"]=="CONTRAST" and len(receipt["cuts"])==8 and
                receipt["verifiedPeople"]==receipt["comparison"]["bases"]==prefix, "INCOMPLETE")
        # The analyzer's fixture is normally beside the arm. Both are in the same
        # private root in this one-arm invocation.
        receipt["incrementalDiagnostic"]=analyze(root,cuts,fixture=fixture)
        require(receipt["comparison"]["versions"]==sum(c["versions"] for c in cuts), "CONTRAST_VOLUME")
    except Exception:
        receipt["stop"]="FAILED"
        raise
    finally:
        receipt.pop("_start",None)
        receipt["elapsedSeconds"]=round(time.monotonic()-admission,3)
        save(receipt,destination)

if __name__=="__main__":
    os.umask(0o077)
    os.chdir(Path(__file__).resolve().parents[1])
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--hosted",action="store_true")
    mode.add_argument("--local-winner",type=Path)
    args=parser.parse_args()
    if args.hosted:
        e=os.environ
        root=Path(e["JORNADA_V9_E2E_PRIVATE_ROOT"])
        require(e["GITHUB_ACTIONS"]=="true" and e["GITHUB_REPOSITORY"]=="lucianox777/Jornada"
                and e["GITHUB_REF"]=="refs/heads/master" and e["GITHUB_REF_PROTECTED"]=="true"
                and e["GITHUB_EVENT_NAME"]=="workflow_dispatch" and e["RUNNER_ENVIRONMENT"]=="github-hosted"
                and e["GITHUB_SHA"]==e["GITHUB_WORKFLOW_SHA"]==subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
                and e["JORNADA_P3_TARGET_ORDER"]=="p5-b-contraste" and root.resolve()==root
                and root.parent==Path(e["RUNNER_TEMP"]) and root.name.startswith("winner38."), "HOSTED_SCOPE")
        admission=float(e["JORNADA_P5_START"])
        require(0<=time.monotonic()-admission<30*60,"PREPARATION_TIME")
        try:
            execute(root,root.parent/"p5-contrast.json",True,admission)
        except Exception:
            raise SystemExit("P5_PROSPECTIVE_CONTRAST_FAILED") from None
    else:
        require(not os.getenv("GITHUB_ACTIONS"),"LOCAL_SCOPE")
        with tempfile.TemporaryDirectory(prefix="p5-contrast-31709-") as tmp:
            root=Path(tmp)
            runpy.run_path("scripts/v9-e2e-1k-winner-pin.py")["verify"](args.local_winner.resolve(strict=True),root/"selection")
            execute(root,root/"receipt.json",False,time.monotonic())
            r=json.loads((root/"receipt.json").read_bytes())
            print("LOCAL_BATCH_PASS",json.dumps(r["comparison"]),r["elapsedSeconds"])
