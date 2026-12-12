"""Only regression paths affected by the policy validation hoist; engineering B."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

SOLUTION=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(SOLUTION/'scripts'),str(SOLUTION/'tests/lower38')]
from engineering_trajectory import trajectory


def run(build,output,private_root):
    if os.environ.get('GITHUB_ACTIONS') is not None:raise ValueError('PUBLICATION_ENGINEERING_LOCAL_ONLY')
    os.umask(0o077);os.chdir(SOLUTION);start=time.monotonic()
    report=dict(scope='ENGINEERING_B_POLICY_VALIDATION_FAILURES',accountAP5Seconds=0,complete=False,tests=[],
                publisherSha256=hashlib.sha256((build/'Solution/EngineeringGrant.sql').read_bytes()).hexdigest())
    def save():report['elapsedSeconds']=time.monotonic()-start;output.write_text(json.dumps(report,indent=2))
    save()
    try:
        with tempfile.TemporaryDirectory(prefix='policy-failure-controls-',dir=private_root) as name:
            root=Path(name);prior=root/'reference';prior.mkdir(mode=0o700)
            trajectory(build,prior,3,combined_check=True)
            report['prerequisiteCuts']=16;save()
            for mode in ('policy-snapshot','positive-rollback','commit-without-receipt'):
                out=root/mode;out.mkdir(mode=0o700);began=time.monotonic()
                options={'policy_snapshot_fault':True} if mode=='policy-snapshot' else {'positive_rollback':True} if mode=='positive-rollback' else {'diagnostic_fault':'after-commit-before-receipt'}
                trajectory(build,out,4,prior=prior,combined_check=True,**options)
                d=[json.loads(p.read_bytes()) for p in out.glob('diagnostic-*.json')]
                observed=dict(mode=mode,seconds=time.monotonic()-began,diagnostics=d)
                if mode=='policy-snapshot':
                    observed['proof']=json.loads((out/'policy-fault.json').read_bytes());assert observed['proof']['verified']
                elif mode=='positive-rollback':
                    assert any(x['transaction']=='ROLLBACK_CONFIRMADO' and x.get('guard')=='ENGINEERING_POSITIVE_BEFORE_COMMIT' for x in d)
                    observed['verified']=True
                else:
                    observed['proof']=json.loads((out/'fault-control.json').read_bytes());assert observed['proof']['verified']
                report['tests'].append(observed);save()
        report.update(complete=True,discarded=True);save()
    except Exception:
        report['failure']='PUBLICATION_FAILURE_CONTROL_FAILED';save();raise
    print('PUBLICATION_FAILURE_CONTROLS_COMPLETE',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--private-root',type=Path,required=True)
    a=p.parse_args();run(a.build,a.output,a.private_root)
