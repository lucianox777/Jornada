"""Aggregate local receipts without treating phase markers as parent windows."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import zipfile


def gold_read_ms(intervals):
    # phase_intervals partitions one clock. These are disjoint intervals,
    # including repeated markers, rather than nested stopwatch durations.
    return sum(value for name,value in intervals.items()
               if name == 'read-gold-candidates' or name.startswith('read-gold-'))


def summarize(report):
    arms=[]
    for arm in report['arms']:
        rows=[]
        for cut in arm['cuts']:
            q=cut['quality'];t=q['timing'];p=t['phaseIntervalsMs']
            rows.append(dict(cut=cut['cut'],load=cut['load'],census=q['census'],
                counters=q['engineeringLoad']['counters'],
                cutSeconds=t['cutSeconds'],runnerSeconds=t['phasesSeconds']['runner'],
                processorSeconds=t['processorObservedSeconds'],
                ledgerSeconds=p.get('publish-progressive-ledger',0)/1000,
                goldReadFamilySeconds=gold_read_ms(p)/1000,
                goldReadMarkerSeconds=p.get('read-gold-candidates',0)/1000,
                blockingReadSeconds=p.get('read-blocking-maintenance',0)/1000,
                blockingPublishSeconds=p.get('publish-blocking-v9-maintenance',0)/1000))
        arms.append(dict(label=arm['label'],stage=arm['stage'],status=arm.get('status'),
            equivalence=arm.get('equivalence','REFERENCE_ONLY'),seconds=arm.get('seconds'),cuts=rows))
    return dict(case=report['case'],complete=report['complete'],arms=arms,
        limitation='Family intervals partition the Runner clock; do not add them again to Runner or cut.')


def forecast(historical,artifact_sha):
    if artifact_sha!='189a107f048ea20431f853d18ee931e43853cead2289cac48be8d27db5c1315a':
        raise ValueError('LOAD_FORECAST_HISTORICAL_SHA')
    stages=historical['stages']
    if len(stages['3']['quality'])!=16 or len(stages['4']['quality'])!=13:
        raise ValueError('LOAD_FORECAST_HISTORICAL_COVERAGE')
    observed=[q['timing']['cutSeconds'] for s in stages.values() for q in s['quality']]
    tail=[q['timing']['cutSeconds'] for q in stages['4']['quality']]
    # Both policy arms, all observed top-level cut work, plus the complete
    # historical remainder. Never add phase subsets a second time.
    consumed=5425
    remainder=consumed-sum(observed)
    if remainder<0:raise ValueError('LOAD_FORECAST_CLOCK_BALANCE')
    balance=8615;closure=900;margin=1.25
    low=(consumed+3*min(tail))*margin+closure
    high=(consumed+3*max(tail))*margin+closure
    return dict(scope='CONDITIONAL_PLANNING_NOT_CAMPAIGN_ADMISSION',
        historicalRun='48993654671/1',artifactSha256=artifact_sha,
        bothArmsConsumedSeconds=consumed,observed29CutSeconds=sum(observed),
        preservedUnallocatedSeconds=remainder,
        missingExperimentalCuts=[14,15,16],missingCutRangeSeconds=[min(tail),max(tail)],
        measuredComponentScope='Observed cut windows include HTTP, Processor, Runner, publication, evaluator and historical checks; remainder includes preparation, closure and failed work without exclusive attribution.',
        newInstrumentationIncrementSeconds=None,margin=margin-1,closureSeconds=closure,
        noTransferRangeMinutes=[low/60,high/60],balanceP5Seconds=balance,
        upperScenarioExceedsBalanceSeconds=max(0,high-balance),
        robustlyFitsBalance=False,localPercentTransferredToScientificRuntime=0,
        unresolved=['Actual #38 snapshot length/shape and repeated per-policy validation cost.',
                    'Candidate-set diversity and zero-safe-record provenance in historical Gold reads.',
                    'Missing B14-B16 costs and new instrumentation overhead are not measured.'],
        admission='NO_NEW_A_P5_AUTHORIZED')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--receipt',type=Path,action='append',required=True)
    p.add_argument('--historical',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();raw=a.historical.read_bytes()
    with zipfile.ZipFile(a.historical) as z:historical=json.loads(z.read(z.namelist()[0]))
    reports=[]
    for path in a.receipt:
        data=path.read_bytes();data=gzip.decompress(data) if path.suffix=='.gz' else data
        reports.append(summarize(json.loads(data)))
    a.output.write_text(json.dumps(dict(cases=reports,forecast=forecast(historical,hashlib.sha256(raw).hexdigest())),indent=2)+'\n')
