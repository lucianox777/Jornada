"""One protected custody job. Only fixed-schema aggregate receipts leave its private root."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import runpy
import secrets
import subprocess
import sys
import time

from incremental_p5_corpus import WINNER, aggregate_digest
from incremental_p5_measure import save, require

SOLUTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOLUTION / "tests/lower38"))
from engineering_cases import engineering_plan, logical_digest
from engineering_trajectory import trajectory

def main():
    os.umask(0o077)
    os.chdir(SOLUTION)
    env = os.environ
    root = Path(env["JORNADA_V9_E2E_PRIVATE_ROOT"])
    require(env["GITHUB_ACTIONS"] == "true" and env["RUNNER_ENVIRONMENT"] == "github-hosted"
            and env["GITHUB_REPOSITORY"] == "lucianox777/Jornada" and env["GITHUB_REF_PROTECTED"] == "true"
            and env["GITHUB_REF"] == "refs/heads/master" and env["GITHUB_EVENT_NAME"] == "workflow_dispatch"
            and env["GITHUB_SHA"] == env["GITHUB_WORKFLOW_SHA"] == subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
            and env["JORNADA_P3_TARGET_ORDER"] == "lower38-parity" and root == root.resolve()
            and root.parent == Path(env["RUNNER_TEMP"]) and root.name.startswith("winner38.")
            and root.stat().st_mode & 0o077 == 0, "PARITY_CUSTODY")
    require(json.loads((root/"selection/winner-pin-receipt.json").read_bytes())["winnerSha256"] == WINNER, "PARITY_WINNER")
    start = float(env["JORNADA_P5_START"])
    dest = root.parent/"threshold-parity.json"
    runtime = subprocess.check_output(["git","rev-parse","HEAD:Solution/src"],text=True).strip()
    report = dict(runtime=runtime, configuration=hashlib.sha256((SOLUTION/"docs/evidence/V9_Limiar_Inferior_38/calibrator-thresholds-v1.json").read_bytes()).hexdigest(), schema="RUNNER_THRESHOLD_PARITY_V1", sha=env["GITHUB_SHA"], run=env["GITHUB_RUN_ID"],
                  attempt=env["GITHUB_RUN_ATTEMPT"], winner=WINNER, seed=31709, stages={}, phase="prepare")
    save(report,dest)
    try:
        cuts, source = runpy.run_path("scripts/incremental-p5-groups.py")["materialize"](root, True, engineering_key=secrets.token_hex(32))
        require(source["planProfile"]=="c1d64e0ad3ce009abab32f9a3307ca4cd19c1616c33ffa602dbf4c627a5fb89c"
                and aggregate_digest([{**p,"deliveries":[{k:v for k,v in d.items() if k!="rowOrder"} for d in p["deliveries"]]}
                                     for p in source["proofs"]])=="79372de57725c2e444c85ff33ffa581b4776447402c9488a691e750ba4d818ee",
                "PARITY_SOURCE")
        cuts, proof = engineering_plan(root,cuts,source)
        logical = logical_digest(root,cuts)
        require(logical=="159618091bfdd535852c47fc826926587a7ae13727df5149930653c48a72cb77","PARITY_LOGICAL_INPUT")
        save(dict(cuts=cuts,proof=proof),root/"sealed.json")
        report.update(logical=logical,seal=aggregate_digest(proof))
        require(time.monotonic()-start < 45*60, "PARITY_PREPARATION_WINDOW")
        previous = None
        for stage in (3,4):
            require(stage == 3 or report["stages"]["3"]["pass"],"PARITY_ADMISSION")
            folder=root/f"stage-{stage}"
            folder.mkdir(mode=0o700)
            report["phase"]=f"stage-{stage}"
            save(report,dest)
            def record_diagnostic(diagnostic):
                report.setdefault("childDiagnostics", []).append(diagnostic)
                save(report,dest)
            trajectory(None,folder,stage,prior=previous,custody=root,on_diagnostic=record_diagnostic)
            rows = [json.loads(line) for line in (folder/"aggregate.jsonl").read_text().splitlines()]
            require([r["cut"] for r in rows]==list(range(1,17)) and all(set(r)=={"cut","evaluated","lowerPublications","grantConsumed","stockDigests"}
                    and set(r["stockDigests"])=={"versions","origins","gold","facts","index"}
                    and all(len(h)==64 and set(h)<=set("0123456789abcdef") for h in r["stockDigests"].values())
                    and type(r["evaluated"]) is int and r["evaluated"]>=0 and type(r["lowerPublications"]) is int
                    and r["lowerPublications"]>=0 and r["grantConsumed"] is (stage==4) for r in rows),"PARITY_RECEIPTS")
            totals = Counter()
            regions = Counter()
            for i in range(1,17):
                private = json.loads((folder/"round-2"/f"threshold-{i}.json").read_bytes())
                for obs in private["observations"]:
                    regions[obs["Region"]]+=1
                    for key in ("CandidatePeople","SecureRecords","ComparedRecords","ScoreableRecords","PeopleWithoutScoreableEvidence"):
                        totals[key]+=obs["Census"][key]
            require(sum(regions.values())==sum(r["evaluated"] for r in rows),"PARITY_DENOMINATORS")
            if stage == 3:
                probe=SOLUTION/"tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll"
                subprocess.run(["dotnet",probe,"threshold-custody-receipts",folder/"round-2",
                                SOLUTION/"docs/evidence/V9_Limiar_Inferior_38/calibrator-thresholds-v1.json"],check=True)
            report["stages"][str(stage)]={"pass":True,"cuts":rows,"census":dict(totals),"regions":dict(regions)}
            previous=folder
        report["phase"]="complete"
    except Exception as exc:
        # Only codes from a closed vocabulary may leave custody.
        known = {"THRESHOLD_CLOSURE_WINDOW","ENGINEERING_PERMISSION_INVENTORY","ENGINEERING_CHILD_FAILED",
                 "PROPAGATION","LOWER_ELIGIBILITY","LOWER_PUBLICATION","NO_POSITIVE_CREATION",
                 "STOCK_BEFORE_POLICY_DIFFERENCE","QUEUE_INDEX_RECEIPT","GRANT_CONSUMPTION","SERVING",
                 "P5_PARITY_SOURCE","P5_PARITY_LOGICAL_INPUT","P5_PARITY_RECEIPTS","P5_PARITY_DENOMINATORS"}
        report["failure"] = next((code for code in known if str(exc).split(" ",1)[0] == code),"INSTRUMENT_OR_COVERAGE")
        if report["phase"] in ("stage-3","stage-4"):
            log = root/report["phase"]/"aggregate.jsonl"
            report["completedCuts"] = len(log.read_text().splitlines()) if log.is_file() else 0
        raise
    finally:
        report["elapsedSeconds"]=round(time.monotonic()-start,3)
        save(report,dest)

if __name__=="__main__":
    try:
        main()
    except Exception:
        raise SystemExit("THRESHOLD_PARITY_INCOMPLETE") from None
