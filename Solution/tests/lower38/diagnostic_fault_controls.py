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


def replay_controls(build, output, private_root):
    if os.environ.get("GITHUB_ACTIONS") is not None:
        raise ValueError("ENGINEERING_LOCAL_FAILURE_SCOPE")
    os.umask(0o077)
    os.chdir(SOLUTION)
    start=time.monotonic()
    report=dict(scope="ENGINEERING_B_JOURNAL_SEQUENCE_ROLLBACK_REVOCATION_REPLAY",model38Used=False,
                accountAP5Seconds=0,complete=False,
                fixture="eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09",seed=31709,
                probeSha256=hashlib.sha256((SOLUTION/"tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll").read_bytes()).hexdigest(),
                runnerSha256=hashlib.sha256((build/"Solution/src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll").read_bytes()).hexdigest())
    def save():
        report["elapsedSeconds"]=time.monotonic()-start
        output.write_text(json.dumps(report,indent=2))
    private=None
    save()
    try:
        with tempfile.TemporaryDirectory(prefix="b14-replay-controls-",dir=private_root) as name:
            private=Path(name)
            prior=private/"stage3"
            prior.mkdir()
            began=time.monotonic()
            trajectory(build,prior,3,combined_check=True)
            report["prerequisite"]=dict(cuts=len((prior/"aggregate.jsonl").read_text().splitlines()),
                seconds=time.monotonic()-began,
                reason="Prior private receipts were discarded; public aggregates cannot replace stage-3 admission.")
            save()
            out=private/"controls"
            out.mkdir()
            began=time.monotonic()
            trajectory(build,out,4,prior=prior,controls=True,combined_check=True)
            report["controlsSeconds"]=time.monotonic()-began
            report["diagnostics"]=[json.loads(p.read_bytes()) for p in sorted(out.glob("diagnostic-*.json"))]
            report["controls"]=["canonical-publication-rollback","operator-revocation",
                                "grant-reuse-denied","zip-replay-original-delivery"]
            save()
            if len(report["diagnostics"])!=4 or len({d["sequence"] for d in report["diagnostics"]})!=4:
                raise ValueError("ENGINEERING_JOURNAL_SEQUENCE_CONTROL")
            sql_failure=private/"sql-batch-failure"
            sql_failure.mkdir()
            began=time.monotonic()
            trajectory(build,sql_failure,4,prior=prior,positive_rollback=True,
                       publication_sql_failure=True,combined_check=True)
            sql_diags=[json.loads(p.read_bytes()) for p in sql_failure.glob("diagnostic-*.json")]
            report["sqlBatchDiagnostics"]=sql_diags
            save()
            failed=[d for d in sql_diags if d.get("sqlNumber")==53005 and d.get("transaction")=="ROLLBACK_CONFIRMADO"]
            if (len(failed)!=1 or failed[0]["sqlServer"]["complete"]
                    or failed[0]["sqlServer"]["lastOperation"]!="publish-run-update"):
                raise ValueError("ENGINEERING_SQL_BATCH_FAILURE_DIAGNOSTIC")
            report["sqlBatchFailure"]=dict(seconds=time.monotonic()-began,verified=True,diagnostic=failed[0])
        report.update(complete=True,discarded=True)
    except Exception:
        report["failure"]="ENGINEERING_REPLAY_CONTROL_FAILED"
        raise
    finally:
        report["privateDiscarded"]=private is not None and not private.exists()
        save()
    print("ENGINEERING_REPLAY_CONTROLS_COMPLETE",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--replay-controls",action="store_true")
    parser.add_argument("--build",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--private-root",type=Path,required=True)
    args=parser.parse_args()
    (replay_controls if args.replay_controls else run)(args.build.resolve(),args.output.resolve(),args.private_root.resolve())
