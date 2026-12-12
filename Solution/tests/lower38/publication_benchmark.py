"""Bounded local publication load, existing Runner orchestration and fixture only."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import tempfile

SOLUTION=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(SOLUTION/'scripts'),str(SOLUTION/'tests/lower38')]
from publication_cases import materialize
from engineering_trajectory import trajectory


def run(args):
    if os.environ.get('GITHUB_ACTIONS') is not None:raise ValueError('PUBLICATION_ENGINEERING_LOCAL_ONLY')
    os.chdir(SOLUTION);os.umask(0o077)
    start=time.monotonic()
    global_clock=json.loads((SOLUTION/'.local/publication-engineering-start.json').read_bytes())
    if start-global_clock['startedMonotonic']>=global_clock['maxWallSeconds']:raise ValueError('PUBLICATION_ENGINEERING_BUDGET_EXHAUSTED')
    report=dict(scope='PUBLICATION_ENGINEERING_B_NOT_SCIENTIFIC',startedUtc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                case=args.case,template=args.template,baseline='4bf1d7fb2c105f75fbd226f4879802cdd3c16bab',
                probeSha256=hashlib.sha256((SOLUTION/'tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll').read_bytes()).hexdigest(),
                runtimeSha256=hashlib.sha256((args.build/'Solution/src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll').read_bytes()).hexdigest(),
                accountAP5Seconds=0,complete=False)
    def save():
        report['elapsedSeconds']=time.monotonic()-start;args.output.write_text(json.dumps(report,indent=2))
    save()
    with tempfile.TemporaryDirectory(prefix='publication-case-',dir=args.private_root) as name:
        root=Path(name);inputs=root/'input';inputs.mkdir(mode=0o700)
        report['input']=materialize(SOLUTION,inputs,args.case,args.template);save()
        previous=root/'reference';previous.mkdir(mode=0o700)
        stage_start=time.monotonic()
        def budget(*unused):
            if time.monotonic()-stage_start>=900 or time.monotonic()-global_clock['startedMonotonic']>=21600:
                raise ValueError('PUBLICATION_ENGINEERING_BUDGET_EXHAUSTED')
            save()
        trajectory(args.build,previous,3,profile_input=inputs,combined_check=True,on_phase=budget)
        report['referenceCuts']=16;save()
        measured=root/'measured';measured.mkdir(mode=0o700)
        stage_start=time.monotonic()
        try:
            trajectory(args.build,measured,4,prior=previous,profile_input=inputs,combined_check=True,engineering_stop_after=2,on_phase=budget)
        finally:
            for key,file in [('publication','publication-statements.json'),('plans','sql-plan-operators.json'),('measurement','engineering-measurement.json')]:
                if (measured/file).exists():report[key]=json.loads((measured/file).read_bytes())
            report['cuts']=[json.loads(p.read_bytes()) for p in sorted(measured.glob('quality-*.json'))]
            report['publications']=[json.loads(l) for l in (measured/'aggregate.jsonl').read_text().splitlines()] if (measured/'aggregate.jsonl').exists() else []
            report['diagnostics']=[json.loads(p.read_bytes()) for p in measured.glob('diagnostic-*.json')]
            save()
        report['complete']=True;save()
    report['discarded']=True;save();print('PUBLICATION_CASE_COMPLETE',args.case,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--private-root',type=Path,required=True);p.add_argument('--case',choices=['P8','P64','P256','P760','S512','U32'],required=True)
    p.add_argument('--template',type=int,choices=[6,7,8],default=8);args=p.parse_args();run(args)
