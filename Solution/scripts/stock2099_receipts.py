"""Evaluator-only first-anchor diagnostics. Oracle never reaches the Runner."""
from collections import Counter
from decimal import Decimal
from uuid import UUID
import math
from incremental_p5_measure import require

OUTCOMES={'CPF_PRIMEIRA_ANCORA_GOLD_2099','REGRA_LINKAGE_NAO_APROVADA','CANDIDATA_COM_ANCORA',
          'ORIGEM_VIGENTE_NAO_COMPROVADA','VERSAO_VIGENTE_NAO_APROVADA','CONSISTENCIA_CPF_NAO_APROVADA'}

def count(value):
    require(type(value)is int and value>=0,'CPF2099_COUNT')
    return value


def summarize(private,cuts,winner,configuration,enabled,upper,*,audit_best=False):
    upper=Decimal(str(upper))
    model=str(UUID(bytes_le=bytes.fromhex(winner)[:16]))
    require(private['schema']=='CPF2099_PRIVATE_CUT_V1' and type(enabled)is bool,'CPF2099_SCHEMA')
    oracle={(c['manager'],code):base for c in cuts for code,base in c['origins'].items()}
    origin_map={r['id']:(r['manager'],r['source']) for r in private['origins']}
    require(len(origin_map)==len(private['origins']),'CPF2099_ORIGIN_CENSUS')
    decisions=private['decisions'];ids=set();outcomes=Counter({k:0 for k in OUTCOMES})
    totals=dict(evaluations=0,approved=0,rejected=0,correctPure=0,wrongPure=0,mixed=0,wrongAttachments=0,
                candidatePeople=0,b1ComparedRecords=0,b1ScoreableRecords=0,currentComparedRecords=0,currentScoreableRecords=0,
                elapsedMs=0,loadMs=0,snapshotReadMs=0,scoringMs=0,revalidationMs=0)
    cost=dict(schema='CPF2099_COST_V1',measuredEvaluations=0,unmeasuredEvaluations=0,packageAudits=0,
              connectionOpenMs=0,indexAuditMs=0,grantCheckMs=0,
              freezePhases={k:0 for k in ('read-gold-plan','read-gold-open','read-gold-stream','read-gold-independent',
                  'read-gold-hydrate','read-gold-membership-guard','read-gold-remount','origins','current-roster-and-anchors')},
              revalidationPhases={k:0 for k in ('read-gold-plan','read-gold-open','read-gold-stream','read-gold-independent',
                  'read-gold-hydrate','read-gold-membership-guard','read-gold-remount','origins','current-roster-and-anchors')})
    affected=set()
    best_ties = approved_best_ties = 0
    for row in decisions:
        require(enabled and row['winner']==winner and row['configuration']==configuration
                and row['observation'] not in ids and row['anchor'] is not None,'CPF2099_BINDING')
        ids.add(row['observation']);e=row['evidence'];a=e['assessment'];c=a['Census']
        require(e['schema']=='CPF2099_DECISION_V1' and a['Outcome'] in OUTCOMES,'CPF2099_DECISION_SCHEMA')
        for key in ('CandidatePeople','SecureRecords','ComparedRecords','ScoreableRecords','PeopleWithoutScoreableEvidence'):count(c[key])
        require(c['ScoreableRecords']<=c['ComparedRecords']<=c['SecureRecords']
                and c['PeopleWithoutScoreableEvidence']<=c['CandidatePeople'],'CPF2099_CENSUS_BALANCE')
        pairs=count(a['CurrentComparisons']);scores=a['CurrentScores']
        for score in scores:
            for field in ('Posterior','LogOdds'):
                value=score[field]
                require(value is None or type(value)in(int,float,Decimal) and math.isfinite(value),'CPF2099_SCORE_TYPE')
            require((score['Posterior'] is None)==(score['LogOdds'] is None),'CPF2099_ABSTENTION_BALANCE')
            require(score['Posterior'] is None or 0<=score['Posterior']<=1,'CPF2099_POSTERIOR_RANGE')
        require(len(scores)==pairs and len({(s['Person'],s['Observation']) for s in scores})==pairs,
                'CPF2099_CURRENT_COMPARISON_BALANCE')
        roster=e['currentRoster'];valid={(r['Person'],r['Observation']) for r in roster if r['State']=='VIGENTE' and r['Observation'] is not None}
        require(not pairs or {(s['Person'],s['Observation']) for s in scores}==valid,'CPF2099_CURRENT_ROSTER_BALANCE')
        totals['evaluations']+=1;outcomes[a['Outcome']]+=1
        totals['candidatePeople']+=c['CandidatePeople'];totals['b1ComparedRecords']+=c['ComparedRecords'];totals['b1ScoreableRecords']+=c['ScoreableRecords']
        totals['currentComparedRecords']+=pairs;totals['currentScoreableRecords']+=sum(s['Posterior'] is not None for s in scores)
        require(type(row['elapsedMs'])in(int,float,Decimal) and math.isfinite(row['elapsedMs']) and row['elapsedMs']>=0,'CPF2099_TIME')
        totals['elapsedMs']+=float(row['elapsedMs'])
        for field in ('loadMs','snapshotReadMs','scoringMs','revalidationMs'):
            value=e['timing'][field];require(type(value)in(int,float,Decimal) and math.isfinite(value) and value>=0,'CPF2099_TIME');totals[field]+=float(value)
        require(abs(sum(e['timing'][f] for f in ('loadMs','snapshotReadMs','scoringMs','revalidationMs'))-row['elapsedMs'])<Decimal('0.000001'),
                'CPF2099_PHASE_TIME_BALANCE')
        t=e['timing']
        if t.get('measurementVersion')==2:
            require(type(t['measurementVersion'])is int and type(t.get('packageAuditPerformed'))is bool,'CPF2099_COST_SCHEMA')
            cost['measuredEvaluations']+=1;cost['packageAudits']+=int(t['packageAuditPerformed'])
            for key in ('connectionOpenMs','indexAuditMs','grantCheckMs'):
                value=t[key];require(type(value)in(int,float,Decimal) and math.isfinite(value) and value>=0,'CPF2099_COST_TYPE')
                cost[key]+=float(value)
            require(t['packageAuditPerformed'] or t['indexAuditMs']==t['connectionOpenMs']==t['grantCheckMs']==0,'CPF2099_COST_REUSE')
            require(t['indexAuditMs']<=t['snapshotReadMs'] and t['connectionOpenMs']+t['grantCheckMs']<=t['loadMs'],'CPF2099_COST_BOUNDS')
            for key,bound in (('freezePhases',t['snapshotReadMs']-t['indexAuditMs']),('revalidationPhases',t['revalidationMs'])):
                phases=t[key];require(type(phases)is dict and set(phases)<=set(cost[key]),'CPF2099_COST_PHASES')
                for phase,value in phases.items():
                    require(type(value)in(int,float,Decimal) and math.isfinite(value) and value>=0,'CPF2099_COST_TYPE')
                    cost[key][phase]+=float(value)
                require(Decimal(str(sum(phases.values())))<=Decimal(str(bound))+Decimal('0.001'),'CPF2099_COST_BOUNDS')
        else:
            require('measurementVersion' not in t,'CPF2099_COST_SCHEMA');cost['unmeasuredEvaluations']+=1
        if audit_best:
            raw = a['Raw']
            best, second, margin = (raw[key] for key in ('MelhorCandidatoUuid','SegundoCandidatoUuid','Margem'))
            # For the frozen V9 decision, Margem is the exact Best−Second LogOdds.
            require((second is None) == (margin is None) and (second is None or best != second and best is not None),
                    'CPF2099_BEST_TIE_WITNESS')
            tied = second is not None and Decimal(str(margin)) == 0
            best_ties += tied
            approved_best_ties += tied and row['proposed'] is not None
        if row['proposed'] is None:
            require(a['Person'] is None and a['Outcome']!='CPF_PRIMEIRA_ANCORA_GOLD_2099','CPF2099_REJECTION_BALANCE')
            totals['rejected']+=1;continue
        target=row['proposed'];raw=a['Raw']
        require(a['Person']==target==row['anchor'] and a['Outcome']=='CPF_PRIMEIRA_ANCORA_GOLD_2099'
                and type(raw['Status'])is int and raw['Status']==0 and raw['PessoaUuidResolvido']==target
                and raw['ModeloId']==model and Decimal(str(raw['MelhorScore']))>=upper,'CPF2099_POSITIVE_BINDING')
        selected=[s for s in scores if s['Person']==target]
        current=[r for r in roster if r['Person']==target]
        require(selected and len(selected)==len(current) and all(s['Posterior'] is not None and Decimal(str(s['Posterior']))>=upper for s in selected),
                'CPF2099_ALL_ORIGINS_REQUIRED')
        source=(row['manager'],row['source']);require(source in oracle,'CPF2099_SOURCE_ORACLE')
        members=e['destinationOrigins'];require(members and len(set(members))==len(members),'CPF2099_DESTINATION_CENSUS')
        require(all(i in origin_map and origin_map[i] in oracle for i in members),'CPF2099_DESTINATION_ORACLE')
        bases={oracle[origin_map[i]] for i in members};base=oracle[source]
        category='correctPure' if bases=={base} else 'wrongPure' if len(bases)==1 else 'mixed'
        totals[category]+=1;totals['approved']+=1
        if category!='correctPure':totals['wrongAttachments']+=1;affected.add(base)
    require(totals['evaluations']==totals['approved']+totals['rejected']==sum(outcomes.values())
            and totals['approved']==totals['correctPure']+totals['wrongPure']+totals['mixed'], 'CPF2099_TOTAL_BALANCE')
    tie_counts = dict(bestTies=best_ties, approvedBestTies=approved_best_ties) if audit_best else {}
    return dict(schema='CPF2099_CUT_V1',unit='FIRST_CPF_CONSTITUTION_DECISIONS',pairUnit='RECORD_COMPARISON_INCIDENCES',
                timingScope='SUBSET_OF_PROCESSOR_NOT_ADDITIVE_EXCLUDES_AUDIT_AND_ANCHOR_WRITER',
                cost=cost,wrongAffectedBases=len(affected),outcomes=dict(outcomes),**totals,**tie_counts)



def paired_differences(reference,experimental,*,creation=False):
    """Compare all measures on both D1–D8 arms; no B-only diagnostics removed.

    Only declared sparse COUNT maps get zero-filled. Missing measurements or
    ordinary schema differences fail closed. Full receipts retain categories,
    arrays and timing bounds; numeric deltas use the historical denominator.
    """
    import copy
    from incremental_threshold_stock import differences
    left,right=copy.deepcopy(reference),copy.deepcopy(experimental)
    sparse={'rawReasons','r1Reasons','originStates','publishedByKind','cohesiveGroupSizes',
            'zeroSecureRecordCandidateReasons','excludedOriginReasons','candidateIncidences'}
    def align(a,b,path=()):
        require(type(a)is dict and type(b)is dict,'CPF2099_COMPARISON_SCHEMA')
        if path and path[-1] in sparse:
            require(all(type(k)is str and k for k in a.keys()|b.keys()),'CPF2099_COMPARISON_SCHEMA')
            for counts in (a,b):
                for value in counts.values():count(value)
            names=a.keys()|b.keys()
            for name in names:a.setdefault(name,0);b.setdefault(name,0)
        require(a.keys()==b.keys(),'CPF2099_COMPARISON_SCHEMA')
        for key in a:
            if key=='phaseIntervalsMs':continue # existing explicitly sparse marker inventory
            if isinstance(a[key],dict) or isinstance(b[key],dict):align(a[key],b[key],(*path,key))
    if creation:
        require('stock2097Creations' in left and 'stock2097Creations' in right,'CPF2099_COMPARISON_SCHEMA')
    else:
        require(all(k in left and k in right for k in ('stock2097','cpf2099','pairSafety','stock2097SplitBases')),
                'CPF2099_COMPARISON_SCHEMA')
    align(left,right)
    return differences(left,right)
