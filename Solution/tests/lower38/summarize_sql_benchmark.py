"""Aggregate engineering observations; no capacity certification or admission."""
import argparse
import json
from collections import Counter
from pathlib import Path


def summarize(report):
    results=[]
    for sample in report['results']:
        arms=[]
        for arm in sample['arms']:
            parent=Counter();internal=Counter();sql=Counter();complete_sql=Counter()
            cuts=[]
            for ordinal,row in enumerate(arm['quality'],1):
                timing=row['timing'];parent.update(timing['phasesSeconds'])
                internal.update(timing['phaseIntervalsMs'])
                phase_sql={}
                for phase,profile in row['sqlProfile'].items():
                    valid=profile.get('totals') is not None
                    complete_sql[phase]+=int(valid)
                    if valid:
                        for query in profile['queries']:
                            sql[phase+':'+query['category']]+=query['logicalReads']
                    phase_sql[phase]='COMPLETE_ADVISORY_DELTA' if valid else 'INCOMPLETE_ADVISORY_DELTA'
                cuts.append(dict(cut=ordinal,people=row['originPairs']['people'],
                    pendingOrigins=row['pendingOrigins'],census=row['census'],
                    cutSeconds=timing['cutSeconds'],parentSeconds=timing['phasesSeconds'],
                    internalMilliseconds=timing['phaseIntervalsMs'],sqlDeltaStatus=phase_sql))
            arms.append(dict(variant=arm['variant'],stage=arm['stage'],
                equivalentToReference=arm.get('equivalentToReference'),
                includesCandidateAudit=arm['includesCandidateAudit'],
                callElapsedSeconds=arm['elapsedSeconds'],cutWindowSeconds=sum(q['timing']['cutSeconds'] for q in arm['quality']),
                parentPhaseSeconds=dict(parent),internalPhaseSeconds={k:v/1000 for k,v in internal.items()},
                sqlCompleteCutsByPhase=dict(complete_sql),
                sqlReadsFromCompleteDeltasOnly=dict(sql),
                sqlCompilation=arm.get('sqlCompilation'),
                physicalLayoutSetup=arm['physicalLayoutSetup'],physicalLayoutAudit=arm['physicalLayoutAudit'],
                resources=arm['resources'],cuts=cuts))
        results.append(dict(population=sample['population'],complete=sample.get('complete',False),
                            sealedInputSha256=sample['sealedInputSha256'],arms=arms))
    return dict(scope='ENGINEERING_B_CONTROL_WINNER_OBSERVATIONS_NOT_SCIENTIFIC_CAPACITY',
        baseline=report['baseline'],runtimePins=report['runtimePins'],results=results,
        limitations=['Parent phases are disjoint; internal phases are subsets, never add both.',
          'Query Store IO is advisory statement IO, potentially nested; incomplete cuts are not zero.',
          'Host SUM_RSS and disk usage include other processes; no exclusive process footprint.',
          'Post-cut index rebuild pages are distinct from operational write cost.',
          'The control winner does not certify the frozen #38 or scientific quality.',
          'Literal role differences normalize only previously authorized exact LogOdds ties.'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('input',type=Path);parser.add_argument('output',type=Path)
    args=parser.parse_args()
    args.output.write_text(json.dumps(summarize(json.loads(args.input.read_bytes())),indent=2)+'\n')
