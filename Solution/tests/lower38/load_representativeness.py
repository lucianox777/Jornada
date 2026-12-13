"""Finite, counted local engineering matrix. Never accesses the private #38."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import runpy
import secrets
import sys
import time

SOLUTION=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(SOLUTION/'scripts'),str(SOLUTION/'tests/lower38')]
from engineering_trajectory import trajectory
from publication_cases import materialize
from incremental_p5_corpus import _packages,aggregate_digest
from incremental_p5_input_witness import witness
from compare_engineering_decisions import equivalent
from e2e_http_resources import ResourceWindow


class Budget:
    def __init__(self):
        self.start=json.loads((SOLUTION/'.local/load-representativeness-start.json').read_text())
        self.ledger=SOLUTION/'.local/load-representativeness-ledger.jsonl'
    def check(self,reserve=900):
        if time.monotonic()-self.start['startedMonotonic']+reserve>=self.start['maxWallSeconds']:
            raise ValueError('LOAD_WINDOW_SAFE_CLOSURE')
    def begin(self,label):
        self.check(35*60+900)
        rows=[json.loads(l) for l in self.ledger.read_text().splitlines()] if self.ledger.exists() else []
        if sum(r['event']=='begin' for r in rows)>=self.start['maxTraversals']:
            raise ValueError('LOAD_TRAVERSAL_LIMIT')
        token=secrets.token_hex(8);self.record(dict(event='begin',token=token,label=label,monotonic=time.monotonic(),utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
        return token
    def record(self,row):
        with self.ledger.open('a') as f:f.write(json.dumps(row)+'\n')


def census(rows,seen):
    observations={r['ObservationId'] for r in rows}
    ranks=[r for row in rows for r in row['RankWitnesses']]
    return dict(observations=len(rows),newObservations=len(observations-seen),reevaluatedObservations=len(observations&seen),
        candidateIncidences=len(ranks),distinctCandidatePeople=len({r['Person'] for r in ranks}),
        distinctCandidateSets=len({tuple(sorted(r['Person'] for r in row['RankWitnesses'])) for row in rows}),
        withoutSecureRecords=sum(r['Records']==0 for r in ranks),
        withOnlyUnscoreableRecords=sum(r['Records']>0 and r['ScoreableRecords']==0 for r in ranks),
        withPartialScoreableRecords=sum(0<r['ScoreableRecords']<r['Records'] for r in ranks))


def prepare(inputs,case):
    if case!='G8K':return materialize(SOLUTION,inputs,case)
    source=runpy.run_path('scripts/e2e-http-cohort-driver.py')['generate_waves'](inputs,31709,people=8000)
    fixture=inputs/'fixture';runpy.run_path('scripts/v9_prepare_cadastral_corpus.py')['materialize'](source,fixture)
    cuts=_packages(fixture,inputs/'packages',31709,8000,4000)
    proofs=[witness(fixture,4000,offset=n) for n in (0,4000)]
    sealed=dict(scope='ENGINEERING_B_SQL_GROWTH',seed=31709,people=8000,cuts=cuts,proof=dict(proofs=proofs,orderedPackages=[c['sha'] for c in cuts]))
    (inputs/'sealed.json').write_text(json.dumps(sealed))
    return dict(case=case,people=8000,logicalInputSha256=aggregate_digest(proofs),orderedPackagesSha256=aggregate_digest(sealed['proof']))


def run(a):
    if os.environ.get('GITHUB_ACTIONS') is not None:raise ValueError('LOAD_LOCAL_ONLY')
    os.umask(0o077);os.chdir(SOLUTION);budget=Budget();start=time.monotonic()
    a.private_root=a.private_root.resolve();a.private_root.mkdir(mode=0o700,exist_ok=True)
    if a.resume_case:
        root=a.resume_case.resolve()
        if root.parent!=a.private_root or not root.name.startswith('load-'+a.case+'-'):raise ValueError('LOAD_PRIVATE_CASE_SCOPE')
        report=json.loads(a.output.read_bytes())
    else:
        root=a.private_root/('load-'+a.case+'-'+secrets.token_hex(6));root.mkdir(mode=0o700)
        report=dict(scope='ENGINEERING_B_LOAD_REPRESENTATIVENESS_NOT_SCIENTIFIC_ACCEPTANCE',baseline='4c15462c2dc6330ff2186f0017a2f5aa72f7face',case=a.case,accountAP5Seconds=0,complete=False,arms=[])
    inputs=root/'input';previous=root/'reference'
    def save():
        report['controllerSeconds']=time.monotonic()-start;a.output.write_text(json.dumps(report,indent=2))
    def execute(label,build,stage,partial,reserved=None):
        token,began=reserved if reserved is not None else (budget.begin(a.case+'/'+label),time.monotonic())
        out=previous if stage==3 else root/label
        out.mkdir(mode=0o700)
        item=dict(label=label,stage=stage,publisherSha256=hashlib.sha256((build/'Solution/EngineeringGrant.sql').read_bytes()).hexdigest(),runtimeSha256=hashlib.sha256((build/'Solution/src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll').read_bytes()).hexdigest(),cuts=[])
        report['arms'].append(item);save();seen=set()
        def phase(cut,name,timing):
            budget.check()
            if time.monotonic()-began>=35*60:raise ValueError('LOAD_PATH_TIME_LIMIT')
            (root/'progress.json').write_text(json.dumps(dict(label=label,stage=stage,cut=cut,phase=name,seconds=time.monotonic()-began)))
        def on_cut(cut):
            q=json.loads((out/f'quality-{cut}.json').read_bytes());rows=json.loads((out/f'decisions-{cut}.private.json').read_bytes())
            detail=census(rows,seen);seen.update(r['ObservationId'] for r in rows)
            item['cuts'].append(dict(cut=cut,load=detail,quality=q));save()
        try:
            with ResourceWindow(root) as resources:
                trajectory(build,out,stage,prior=previous if stage==4 else None,combined_check=True,
                    profile_input=inputs,engineering_stop_after=2 if partial else None,engineering_load_profile=True,on_phase=phase,on_cut=on_cut)
            processed=len(item['cuts'])
            input_versions=sum(c['versions'] for c in json.loads((inputs/'sealed.json').read_text())['cuts'][:processed])
            item['resources']=resources.receipt(input_versions)
            item['resourceRowsUnit']='INPUT_PERSON_VERSIONS_ACTUALLY_ADMITTED'
            item['status']='PASS'
        except BaseException as exc:
            item['status']='FAIL';item['failureClass']=type(exc).__name__ if type(exc).__name__ in {'RuntimeError','ValueError','TimeoutError','CalledProcessError'} else 'OTHER'
            raise
        finally:
            item['seconds']=time.monotonic()-began
            for key,file in [('statements','statement-costs.json'),('publication','publication-statements.json'),('plans','sql-plan-operators.json'),('compilation','sql-compilation.json')]:
                if (out/file).exists():item[key]=json.loads((out/file).read_bytes())
            item['diagnostics']=[json.loads(p.read_bytes()) for p in out.glob('diagnostic-*.json')]
            budget.record(dict(event='finish',token=token,label=a.case+'/'+label,seconds=item['seconds'],status=item.get('status','FAIL')));save()
        return out,item
    try:
        if not a.resume_case:
            token=budget.begin(a.case+'/reference');began=time.monotonic()
            try:
                inputs.mkdir(mode=0o700);report['input']=prepare(inputs,a.case);save()
            except BaseException:
                budget.record(dict(event='finish',token=token,label=a.case+'/reference',seconds=time.monotonic()-began,status='FAIL'));raise
            execute('reference',a.current,3,False,reserved=(token,began))
        variants=[('compare-A1',a.current),('compare-B1',a.optimized),('compare-B2',a.optimized),('compare-A2',a.current)] if a.resume_case else [('A1',a.previous),('B1',a.current),('B2',a.current),('A2',a.previous)] if a.case=='L4K760' else [('B1',a.current)]
        reference=None
        for label,build in variants:
            out,item=execute(label,build,4,a.case!='G8K')
            number=len(item['cuts']);publications=[json.loads(l) for l in (out/'aggregate.jsonl').read_text().splitlines()]
            decisions=[(out/f'decisions-{i}.private.json').read_bytes() for i in range(1,number+1)]
            def functional(q):
                return {k:v for k,v in q.items() if k not in {'timing','historicalTimingWindowSeconds','processorInternal','sqlProfile','observerMilliseconds','candidateReadAuditObservations','engineeringLoad'}}
            value=(publications,decisions,[functional(c['quality']) for c in item['cuts']],[c['quality']['engineeringLoad']['counters'] for c in item['cuts']])
            item['decisionDigests']=[hashlib.sha256(d).hexdigest() for d in decisions]
            if reference is None:reference=value;item['equivalence']='BASELINE'
            else:
                if value[0]!=reference[0] or value[2:]!=reference[2:] or not equivalent(reference[1],decisions):
                    item['equivalence']='FAIL';save();raise ValueError('LOAD_INDIVIDUAL_EQUIVALENCE_FAILED')
                item['equivalence']='PASS'
            save()
        report.update(complete=True,privateRetainedForAuthorizedComparison=True);save()
    except BaseException:
        report['complete']=False;report['failure']='LOAD_ENGINEERING_INCOMPLETE';save();raise
    print('LOAD_CASE_COMPLETE',a.case,'seconds',round(report['controllerSeconds'],3),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--case',choices=['L4K64','L4K760','G8K'],required=True)
    for n in ['current','previous','output','private-root']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--resume-case',type=Path);p.add_argument('--optimized',type=Path)
    a=p.parse_args()
    if a.resume_case and a.optimized is None:p.error('resume requires optimized')
    run(a)
