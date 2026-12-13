"""Aggregate local receipts without treating phase markers as parent windows."""
import argparse
import gzip
import hashlib
import json
import re
from pathlib import Path
import zipfile


def ledger_export(rows):
    """Public traversal ordinals replace unnecessary private correlation IDs."""
    begun={};finished=set();public=[]
    for row in rows:
        key=row['token'];event=row['event']
        if event=='begin':
            if key in begun:raise ValueError('LOAD_LEDGER_DUPLICATE_BEGIN')
            begun[key]=(len(begun)+1,row['label'])
        elif event=='finish':
            if key not in begun or key in finished:raise ValueError('LOAD_LEDGER_FINISH')
            finished.add(key)
        else:raise ValueError('LOAD_LEDGER_EVENT')
        ordinal,label=begun[key]
        if row['label']!=label:raise ValueError('LOAD_LEDGER_LABEL')
        public.append(dict(event=event,traversalOrdinal=ordinal,label=label,
            **{k:row[k] for k in ('utc','seconds','status') if k in row}))
    if finished!=begun.keys():raise ValueError('LOAD_LEDGER_INCOMPLETE')
    return public


def processor_failure(raw):
    records=[json.loads(line) for line in raw.decode().splitlines() if line.startswith('{')]
    worker=[r for r in records if r.get('Category')=='Jornada.Processor.Worker.IngestionProcessor']
    lost=[r for r in worker if (r.get('State') or {}).get('{OriginalFormat}')==
          'Lease perdido para o lote {LoteId}; cancelando processamento local.']
    success=[r for r in worker if (r.get('State') or {}).get('{OriginalFormat}')==
             'Entrega {EntregaId} processada. Lote={LoteId} Tentativa={Attempt} Pessoas={Pessoas} Registros={Registros}']
    return dict(scope='SANITIZED_PRIVATE_PROCESSOR_LOG_AT_ENGINEERING_FAILURE',
        logSha256=hashlib.sha256(raw).hexdigest(),leaseLossEvents=len(lost),
        successEvents=len(success),
        conclusion='LEASE_LOSS_MESSAGE_WITHOUT_SUCCESS' if lost and not success else 'OTHER',
        limitation='Does not prove lease ownership at commit, a benign race, or the historical B14 cause.')


def gold_read_ms(intervals):
    # phase_intervals partitions one clock. These are disjoint intervals,
    # including repeated markers, rather than nested stopwatch durations.
    return sum(value for name,value in intervals.items()
               if name == 'read-gold-candidates' or name.startswith('read-gold-'))


def publication_export(report,case_root):
    """Preserve independently written public stock/grant receipts, without reruns."""
    report=json.loads(json.dumps(report))
    for arm in report['arms']:
        path=case_root/arm['label']/'aggregate.jsonl'
        raw=path.read_bytes() if path.exists() else b''
        rows=[json.loads(line) for line in raw.splitlines() if line.strip()]
        if len(rows)!=len(arm['cuts']):raise ValueError('LOAD_EXPORT_CUT_COVERAGE')
        for i,row in enumerate(rows,1):
            if set(row)!={'cut','evaluated','stockDigests','lowerPublications','grantConsumed'}:
                raise ValueError('LOAD_EXPORT_SCHEMA')
            if row['cut']!=i or any(type(row[k]) is not int or row[k]<0 for k in ('cut','evaluated','lowerPublications')):
                raise ValueError('LOAD_EXPORT_COUNTER')
            if type(row['grantConsumed']) is not bool:raise ValueError('LOAD_EXPORT_GRANT')
            if set(row['stockDigests'])!={'versions','origins','gold','facts','index'} or any(
                not isinstance(v,str) or not re.fullmatch('[a-f0-9]{64}',v) for v in row['stockDigests'].values()):
                raise ValueError('LOAD_EXPORT_STOCK_DIGESTS')
        arm['publications']=rows
        arm['publicationsFileSha256']=hashlib.sha256(raw).hexdigest() if raw else None
    report['exportScope']='PUBLIC_AGGREGATE_FILES_PRESERVED_AFTER_RUN_NOT_NEW_EXECUTION'
    return report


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
            if 'publications' in arm:
                rows[-1]['publication']=arm['publications'][cut['cut']-1]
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
