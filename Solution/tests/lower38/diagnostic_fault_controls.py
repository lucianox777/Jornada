"""Local disposable control-winner failures; never a #38 campaign or an acceptance receipt."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

SOLUTION=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(SOLUTION/"scripts"),str(SOLUTION/"tests/lower38")]
from engineering_trajectory import trajectory


def run(build, output, private_root):
    if os.environ.get("GITHUB_ACTIONS") is not None:
        raise ValueError("ENGINEERING_LOCAL_FAILURE_SCOPE")
    os.umask(0o077)
    os.chdir(SOLUTION)
    began=time.monotonic()
    report=dict(scope="ENGINEERING_B_CONTROL_FAILURES_NOT_HISTORICAL_B14_CAUSE",seed=31709,
                people=160,versions=360,tests=[],model38Used=False,accountAP5Seconds=0)
    with tempfile.TemporaryDirectory(prefix="b14-fault-controls-",dir=private_root) as name:
        root=Path(name)
        for mode in ("sql-timeout","sql-error","cancel","child-exit"):
            folder=root/mode;folder.mkdir(mode=0o700)
            started=time.monotonic()
            trajectory(build,folder,3,combined_check=True,diagnostic_fault=mode)
            receipt=json.loads((folder/"fault-control.json").read_bytes())
            assert receipt["verified"] is True and receipt["cut"]==1
            report["tests"].append(dict(mode=mode,seconds=time.monotonic()-started,**receipt))
            output.write_text(json.dumps(report,indent=2))
        prior=root/"normal-stage3";prior.mkdir(mode=0o700)
        trajectory(build,prior,3,combined_check=True)
        report["prerequisiteStage3Cuts"]=len((prior/"aggregate.jsonl").read_text().splitlines())
        folder=root/"commit-before-receipt";folder.mkdir(mode=0o700)
        started=time.monotonic()
        trajectory(build,folder,4,prior=prior,combined_check=True,diagnostic_fault="after-commit-before-receipt")
        receipt=json.loads((folder/"fault-control.json").read_bytes())
        assert receipt["verified"] is True and receipt["cut"]==2
        report["tests"].append(dict(mode="after-commit-before-receipt",seconds=time.monotonic()-started,**receipt))
        # Existing positive-creation trigger proves the canonical publication rollback.
        folder=root/"positive-rollback";folder.mkdir(mode=0o700)
        started=time.monotonic()
        trajectory(build,folder,4,prior=prior,combined_check=True,positive_rollback=True)
        diagnostics=[json.loads(p.read_bytes()) for p in folder.glob("diagnostic-*.json")]
        rolled=[d for d in diagnostics if d.get("transaction")=="ROLLBACK_CONFIRMADO"]
        assert rolled and any(d.get("guard")=="ENGINEERING_POSITIVE_BEFORE_COMMIT" for d in rolled)
        report["tests"].append(dict(mode="positive-rollback",seconds=time.monotonic()-started,
            verified=True,diagnostics=rolled,scope="CANONICAL_SERIALIZABLE_PUBLICATION_NOT_WHOLE_PROCESSOR_CUT"))
    report.update(complete=True,discarded=True,elapsedSeconds=time.monotonic()-began)
    output.write_text(json.dumps(report,indent=2))
    print("ENGINEERING_DIAGNOSTIC_FAULTS_COMPLETE",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--build",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--private-root",type=Path,required=True)
    args=parser.parse_args()
    run(args.build.resolve(),args.output.resolve(),args.private_root.resolve())
