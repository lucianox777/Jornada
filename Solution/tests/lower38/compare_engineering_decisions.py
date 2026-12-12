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
