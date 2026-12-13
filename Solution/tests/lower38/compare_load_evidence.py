"""Existing, aggregate evidence only. This is not a new physical measurement."""
import gzip
import hashlib
import json
from pathlib import Path
import zipfile
from summarize_load_representativeness import gold_read_ms

SOLUTION=Path(__file__).resolve().parents[2]
ROOT=SOLUTION/'docs/evidence/V9_Limiar_Inferior_38'


def describe(label,cut,q,publications=None,evaluated=None):
    c=q['census'];t=q['timing'];n=evaluated
    return dict(source=label,cut=cut,origins=q['totalOrigins'],pendingOrigins=q['pendingOrigins'],
        evaluatedObservations=n,lowerPublications=publications,census=c,
        candidatesPerObservation=None if not n else c['CandidatePeople']/n,
        incompleteCandidateIncidences=c['PeopleWithoutScoreableEvidence'],
        unscoreableRecordIncidences=c['ComparedRecords']-c['ScoreableRecords'],
        zeroRecordCandidateIncidencesLowerBound=max(0,c['PeopleWithoutScoreableEvidence']-(c['ComparedRecords']-c['ScoreableRecords'])),
        zeroRecordCandidateIncidencesUpperBound=c['PeopleWithoutScoreableEvidence'],
        ledgerMs=t['phaseIntervalsMs'].get('publish-progressive-ledger'),
        goldReadMs=t['phaseIntervalsMs'].get('read-gold-candidates'),
        goldReadFamilyMs=gold_read_ms(t['phaseIntervalsMs']),
        cutSeconds=t['cutSeconds'],physicalLedgerRows=None,
        limitation='Repeated observations/candidates are incidences, not distinct bases. Historical ledger row count unavailable.')


def existing():
    result=[]
    for name in ['P760-ABBA','S512-ABBA']:
        d=json.loads(gzip.decompress((ROOT/'publication-engineering'/f'{name}.json.gz').read_bytes()))
        for a in d['arms']:
            if a['variant'].startswith('B'):
                q=a['cuts'][1];p=a['publications'][1]
                result.append(describe('#2077/'+name+'/'+a['variant'],2,q,p['lowerPublications'],p['evaluated']))
    d=json.loads(gzip.decompress((ROOT/'publication-engineering/U32-v2-negative.json.gz').read_bytes()))
    result.append(describe('#2077/U32V2-reference',2,d['goldNegative']['quality'],0,64))
    for file,pop in [('shared-hydration-source-4000-equivalent.json.gz',4000),('lookup-8000-equivalent.json.gz',8000)]:
        d=json.loads(gzip.decompress((ROOT/'sql-engineering'/file).read_bytes()))
        for a in d['results'][0]['arms']:
            if a['variant']=='optimized-none' and a['stage']==4:
                for i in (9,12,13,16):
                    p=a['cuts'][i-1];result.append(describe(f'#2073/{pop}-control',i,a['quality'][i-1],p['lowerPublications'],p['evaluated']))
    with zipfile.ZipFile(ROOT/'48993654671-1.zip') as z:
        d=json.loads(z.read(z.namelist()[0]))
    for stage in ['3','4']:
        a=d['stages'][stage]
        for i in range(9,14):
            p=a['cuts'][i-1];result.append(describe('48993654671/'+('reference' if stage=='3' else 'experimental'),i,a['quality'][i-1],p['lowerPublications'],p['evaluated']))
    return dict(scope='RECONCILIATION_OF_EXISTING_EVIDENCE_NOT_NEW_MEASUREMENT',rows=result,
        knownControlSnapshotBytes=45402,scientificSnapshotBytes=None,
        scientificResources='hosted_pilot: no Docker cpu/memory cap; actual SQL allocation unknown; host-shared RSS/disk available',
        controlResources='SQL 2 CPU,3072MiB; MSSQL_MEMORY_LIMIT_MB=2304; engine 8201830400 bytes,16 CPU',
        limitations=['Exact #38 dictionary sizes and snapshot byte length unavailable; no local custody access.',
          'Candidate incidence without scoreable evidence can arise from zero secure records or TF abstention; aggregate historical receipt does not split them.',
          'Existing 4k/8k have many unscoreable records, while historical experimental B9-B13 have zero or one; do not equate mechanisms.',
          'Same aggregate candidate count does not prove the same distinct candidate sets/transport/alias history.',
          'Do not sum nested statement CPU or internal phases into parent time.'])


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args();a.output.write_text(json.dumps(existing(),indent=2))
