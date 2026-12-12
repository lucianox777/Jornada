"""Conditional planning from matched engineering phases; never a campaign admission."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

PHASES=('read-gold-candidates','read-blocking-maintenance','publish-blocking-v9-maintenance')
EXCLUDED_OLD_WINDOW=('integrity','creation-metrics','receipts')


def forecast(benchmark,historical,variant):
    if historical.get('run')!='48828949587' or len(historical['stages']['3']['quality'])!=10:
        raise ValueError('FORECAST_HISTORICAL_REFERENCE')
    completed=[sample for sample in benchmark['results'] if sample.get('complete')]
    if not completed:raise ValueError('FORECAST_COMPLETE_PANEL_REQUIRED')
    sample=max(completed,key=lambda row:row['population'])
    reference={a['stage']:a for a in sample['arms'] if a['variant']=='reference'}
    candidate={a['stage']:a for a in sample['arms'] if a['variant']==variant}
    if set(reference)!={3,4} or set(candidate)!={3,4} or any(not a.get('equivalentToReference') for a in candidate.values()):
        raise ValueError('FORECAST_EQUIVALENT_BOTH_ARMS_REQUIRED')
    if any(a['includesCandidateAudit'] for a in candidate.values()):
        raise ValueError('FORECAST_AUDIT_NOT_PERFORMANCE_SAMPLE')
    ratios={}
    measured=[]
    for phase in PHASES:
        pair=[]
        for stage in (3,4):
            before=sum(q['timing']['phaseIntervalsMs'].get(phase,0) for q in reference[stage]['quality'])/1000
            after=sum(q['timing']['phaseIntervalsMs'].get(phase,0) for q in candidate[stage]['quality'])/1000
            if before<=0:raise ValueError('FORECAST_PHASE_DENOMINATOR')
            pair.append(after/before)
            measured.append(dict(stage=stage,phase=phase,referenceSeconds=before,candidateSeconds=after,ratio=after/before))
        ratios[phase]=max(pair) # never choose only the more favorable policy arm
    # These three phases were outside the historical cutSeconds assignment.
    # Snapshot, normalization and stock_quality were already inside it.
    extra_rates={phase:max(q['timing']['phasesSeconds'].get(phase,0)/max(1,q['originPairs']['people'])
        for arm in (*reference.values(),*candidate.values()) for q in arm['quality'])
        for phase in EXCLUDED_OLD_WINDOW}
    unaccounted=max(max(0,a['elapsedSeconds']-sum(q['timing']['cutSeconds'] for q in a['quality']))
                    for a in (*reference.values(),*candidate.values()))
    quality=historical['stages']['3']['quality']
    def adjusted(row):
        timing=row['timing'];parts=timing['phaseIntervalsMs']
        selected=sum(parts.get(phase,0) for phase in PHASES)/1000
        if selected>timing['cutSeconds']+0.001:raise ValueError('FORECAST_OVERLAPPING_PHASES')
        return timing['cutSeconds']-selected+sum(parts.get(phase,0)*ratios[phase]/1000 for phase in PHASES)
    anchor=quality[-1];anchor_seconds=adjusted(anchor);estimates=[]
    for people in (20000,40000,100000):
        cuts=people//10000*8;scenarios={}
        for mode in ('FLAT_B10','LINEAR_RESIDENT_STOCK','RESIDENT_STOCK_AND_EVALUATED'):
            seconds=sum(adjusted(q) for q in quality)
            extra=sum(sum(extra_rates.values())*q['originPairs']['people'] for q in quality)
            for cut in range(11,cuts+1):
                group,position=divmod(cut-1,8);template=quality[position]
                stock=group*10000+template['originPairs']['people']
                evaluated=group*2094+template['sourceVersions']['groups']['1']['evaluated']
                factor=1
                if mode!='FLAT_B10':factor*=max(1,stock/anchor['originPairs']['people'])
                if mode=='RESIDENT_STOCK_AND_EVALUATED':
                    factor*=max(1,evaluated/sum(g['evaluated'] for g in anchor['sourceVersions']['groups'].values()))
                seconds+=anchor_seconds*factor
                extra+=sum(extra_rates.values())*stock
            # The governing envelope applies 25% to active work, then reserves
            # fifteen minutes for safe closure. Never let a larger preparation
            # tail consume that fixed closure reserve.
            preparation=max(300,2*unaccounted*people/sample['population'])
            closure=900
            technical=preparation+closure
            total=(2*(seconds+extra)+preparation)*1.25+closure
            scenarios[mode]=dict(pairedMinutesWith25PercentMargin=total/60,
                referenceHistoricalWindowAdjustedMinutes=seconds/60,referenceAdditionalEvaluatorMinutes=extra/60,
                pairedTechnicalMinutes=technical/60,pairedPreparationMinutes=preparation/60,
                closureReserveMinutes=closure/60,withinJob330=total<=330*60,
                withinP5Balance=total<=10581)
        estimates.append(dict(peoplePerArm=people,cutsPerArm=cuts,scenarios=scenarios))
    return dict(forecastSchemaVersion=2,scope='CONDITIONAL_ENGINEERING_PLANNING_NOT_CERTIFICATION_OR_ADMISSION',
        historicalRun='48828949587',baseline=benchmark['baseline'],runtimePins=benchmark['runtimePins'],
        panelPeople=sample['population'],variant=variant,phaseMeasurements=measured,planningRatios=ratios,
        additionalEvaluatorSecondsPerResidentBase=extra_rates,
        maximumObservedCallOutsideCutWindowsSeconds=unaccounted,
        assumptions=dict(margin=0.25,armsCostEqualToReference=True,technicalMinimumMinutes=20,
          minimumPreparationMinutes=5,closureReserveMinutes=15,
          marginScope='ACTIVE_WORK_AND_PREPARATION_THEN_FIXED_CLOSURE',
          technicalScaling='MAX_5_MIN_OR_TWO_OBSERVED_CALL_TAILS_SCALED_LINEARLY_PLUS_15_MIN_CLOSURE',
          futureUnmeasuredCutFloor='ADJUSTED_B10',priorGroupReevaluations=2094,
          immutable='MODEL_THRESHOLDS_BLOCKING_MARGIN_DENOMINATORS_TEST'),
        limitations=['Engineering control winner differs from #38; phase ratios are hypotheses for the frozen model.',
          'No inference of quality or policy-arm benefit; both future arms cost as reference.',
          'No confidence interval or general scaling law; later stocks and reevaluations can exceed assumptions.',
          'Historical cut already included snapshot, normalization and stock_quality; do not add them again.',
          'Additional evaluator rates and technical envelope are planning assumptions, not exclusive processor time.',
          'Prototype or later runtime changes are not silently covered by these assembly pins.'],
        balanceP5Seconds=10581,maxJobMinutes=330,estimates=estimates,
        admission='NOT_AUTHORIZED_NO_NEW_A_P5')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--benchmark',type=Path,required=True);parser.add_argument('--artifact',type=Path,required=True)
    parser.add_argument('--variant',required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if hashlib.sha256(args.artifact.read_bytes()).hexdigest()!='d99fb781eb8f0f3f0829529648946826c90785be744bcaa8a1806c8e996ab918':
        raise ValueError('FORECAST_ARTIFACT_SHA256')
    with zipfile.ZipFile(args.artifact) as archive:historical=json.loads(archive.read('threshold-contrast.json'))
    args.output.write_text(json.dumps(forecast(json.loads(args.benchmark.read_bytes()),historical,args.variant),indent=2)+'\n')
