"""Aggregate a private counterexample. No acceptance normalization here."""
import json
from collections import Counter
from decimal import Decimal


def diagnose(reference,optimized):
    report=[]
    for cut,(left,right) in enumerate(zip(reference,optimized,strict=True),1):
        before=json.loads(left);after=json.loads(right)
        fields=Counter(); proofs=Counter()
        if [r['ObservationId'] for r in before]!=[r['ObservationId'] for r in after]:
            report.append(dict(cut=cut,coverageMismatch=True));continue
        for a,b in zip(before,after,strict=True):
            if a==b:continue
            if a.get('RankWitnesses')!=b.get('RankWitnesses'):
                fields['RankWitnesses']+=1
            for key in a.keys()|b.keys():
                if key in ('Raw','Translated'):
                    for field in a[key].keys()|b[key].keys():
                        x,y=a[key].get(field),b[key].get(field)
                        if x==y:continue
                        fields[key+'.'+field]+=1
                        if field in ('MelhorCandidatoUuid','SegundoCandidatoUuid') and x and y:
                            ranks={r['Person']:r for r in a.get('RankWitnesses',[])}
                            valid=(a.get('RankWitnesses')==b.get('RankWitnesses') and
                                   x in ranks and y in ranks and ranks[x]['LogOdds'] is not None and
                                   ranks[y]['LogOdds'] is not None and
                                   Decimal(str(ranks[x]['LogOdds']))==Decimal(str(ranks[y]['LogOdds'])))
                            proofs['exactLogOddsTie' if valid else 'notProvenTie']+=1
                elif key!='RankWitnesses' and a.get(key)!=b.get(key):fields[key]+=1
        if fields:report.append(dict(cut=cut,fields=dict(fields),roleProofs=dict(proofs)))
    return report


def equivalent(reference,optimized):
    """Only proven role permutations inside EXACT LogOdds ties are equivalent.

    Original receipts remain unchanged. Published links, scores, reasons,
    candidate sets, multiplicities and every other field must still match.
    """
    if len(reference)!=len(optimized):return False
    for left,right in zip(reference,optimized,strict=True):
        before=json.loads(left);after=json.loads(right)
        if len(before)!=len(after):return False
        for a,b in zip(before,after,strict=True):
            if a.keys()!=b.keys():return False
            for row in (a,b):
                if row.get('RawRankAligned') is not True:return False
                census=row.get('Census',{})
                ranks=row.get('RankWitnesses',[])
                fields=('CandidatePeople','SecureRecords','ComparedRecords','ScoreableRecords','PeopleWithoutScoreableEvidence')
                if any(type(census.get(k)) is not int or census[k]<0 for k in fields):return False
                if len(ranks)!=census['CandidatePeople'] or len({r['Person'] for r in ranks})!=len(ranks):return False
                if any(type(r.get(k)) is not int or r[k]<0 for r in ranks for k in ('Records','ScoreableRecords')):return False
                if any(r['ScoreableRecords']>r['Records'] for r in ranks):return False
                if sum(r['Records'] for r in ranks)!=census['ComparedRecords']:return False
                if sum(r['ScoreableRecords'] for r in ranks)!=census['ScoreableRecords']:return False
                if sum(r['ScoreableRecords']==0 for r in ranks)!=census['PeopleWithoutScoreableEvidence']:return False
                if census['ComparedRecords']>census['SecureRecords']:return False
                for r in ranks:
                    if (r['LogOdds'] is None)!=(r['ScoreableRecords']==0):return False
                    if r['LogOdds'] is not None and not Decimal(str(r['LogOdds'])).is_finite():return False
            if a.get('RankWitnesses')!=b.get('RankWitnesses'):return False
            ranks={r['Person']:r for r in a['RankWitnesses']}
            for key in a:
                if a[key]==b[key]:continue
                if key not in ('Raw','Translated') or a[key].keys()!=b[key].keys():return False
                for row in (a[key],b[key]):
                    first,second=row.get('MelhorCandidatoUuid'),row.get('SegundoCandidatoUuid')
                    if first is not None and first==second:return False
                for field in a[key]:
                    x,y=a[key][field],b[key][field]
                    if x==y:continue
                    if field not in ('MelhorCandidatoUuid','SegundoCandidatoUuid'):return False
                    if x not in ranks or y not in ranks or ranks[x]['LogOdds'] is None or ranks[y]['LogOdds'] is None:return False
                    if Decimal(str(ranks[x]['LogOdds']))!=Decimal(str(ranks[y]['LogOdds'])):return False
    return True
