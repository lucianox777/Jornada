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


def incomplete_summary(reference_rows):
    rows=[o for r in reference_rows for o in r['observations']]
    incomplete=[o for o in rows if o['Census']['CandidatePeople']>0 and not o['CompleteEvidence']]
    return dict(eligibleLower=sum(o['Region']=='ELEGIVEL_NOVA_IDENTIDADE' for o in rows),
                incompleteObservations=len(incomplete),
                incompleteEligibleLower=sum(o['Region']=='ELEGIVEL_NOVA_IDENTIDADE' for o in incomplete),
                lowerByCut=[sum(o['Region']=='ELEGIVEL_NOVA_IDENTIDADE' for o in r['observations']) for r in reference_rows])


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
        if args.case=='U32':
            reference_rows=[json.loads((previous/'round-2'/f'threshold-{i}.json').read_bytes()) for i in range(1,17)]
            report['goldNegative']=dict(stage4Admitted=False,
                reason='Reference-only evidence-incompleteness control; no experimental admission.',
                quality=json.loads((previous/'quality-2.json').read_bytes()),
                diagnostic=next(json.loads(p.read_bytes()) for p in previous.glob('diagnostic-2-*.json')))
            save()
            report['goldNegative'].update(incomplete_summary(reference_rows));save()
            if report['goldNegative']['incompleteEligibleLower']:
                raise ValueError('PUBLICATION_UNSCOREABLE_INCOMPLETE_LOWER')
        variants=[] if args.case=='U32' else [('A1',args.build)] if args.candidate is None else [
            ('A1',args.build),('B1',args.candidate),('B2',args.candidate),('A2',args.build)]
        report['order']=[name for name,_ in variants]
        report['arms']=[]
        baseline=None
        from compare_engineering_decisions import equivalent
        for label,build in variants:
            measured=root/label;measured.mkdir(mode=0o700)
            stage_start=time.monotonic()
            observed=dict(variant=label,runtimeSha256=hashlib.sha256((build/'Solution/src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll').read_bytes()).hexdigest(),
                publisherSha256=hashlib.sha256((build/'Solution/EngineeringGrant.sql').read_bytes()).hexdigest())
            report['arms'].append(observed)
            try:
                trajectory(build,measured,4,prior=previous,profile_input=inputs,combined_check=True,engineering_stop_after=2,on_phase=budget)
            finally:
                for key,file in [('publication','publication-statements.json'),('plans','sql-plan-operators.json'),('measurement','engineering-measurement.json'),('policyGuard','policy-guard-equivalence.json')]:
                    if (measured/file).exists():observed[key]=json.loads((measured/file).read_bytes())
                observed['cuts']=[json.loads((measured/f'quality-{i}.json').read_bytes()) for i in (1,2) if (measured/f'quality-{i}.json').exists()]
                observed['publications']=[json.loads(l) for l in (measured/'aggregate.jsonl').read_text().splitlines()] if (measured/'aggregate.jsonl').exists() else []
                observed['diagnostics']=[json.loads(p.read_bytes()) for p in measured.glob('diagnostic-*.json')]
                observed['elapsedSeconds']=time.monotonic()-stage_start
                save()
            decisions=[(measured/f'decisions-{i}.private.json').read_bytes() for i in (1,2)]
            observed['decisionDigests']=[hashlib.sha256(x).hexdigest() for x in decisions]
            def functional(q):
                return {k:v for k,v in q.items() if k not in {'timing','historicalTimingWindowSeconds','processorInternal','sqlProfile','observerMilliseconds','candidateReadAuditObservations'}}
            value=(observed['publications'],decisions,[functional(q) for q in observed['cuts']])
            if baseline is None:baseline=value;observed['equivalence']='BASELINE'
            else:
                if value[0]!=baseline[0] or value[2]!=baseline[2] or not equivalent(baseline[1],decisions):
                    observed['equivalence']='FAIL';save();raise ValueError('PUBLICATION_SAME_POLICY_EQUIVALENCE_FAILED')
                observed['equivalence']='PASS'
            save()
        report['complete']=True;save()
    report['discarded']=True;save();print('PUBLICATION_CASE_COMPLETE',args.case,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--private-root',type=Path,required=True);p.add_argument('--case',choices=['P8','P64','P256','P760','S512','U32'],required=True)
    p.add_argument('--candidate',type=Path)
    p.add_argument('--template',type=int,choices=[6,7,8],default=8);args=p.parse_args();run(args)
