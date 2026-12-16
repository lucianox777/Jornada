import copy
from decimal import Decimal
import sys
from pathlib import Path
import unittest
from uuid import UUID
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from stock2099_receipts import summarize,paired_differences

WINNER='a'*64;CONFIG='b'*64;TARGET='11111111-1111-4111-8111-111111111111'
MODEL=str(UUID(bytes_le=bytes.fromhex(WINNER)[:16]))
def fixture():
    raw=dict(Status=0,PessoaUuidResolvido=TARGET,ModeloId=MODEL,MelhorScore=Decimal('.99'))
    census=dict(CandidatePeople=1,SecureRecords=1,ComparedRecords=1,ScoreableRecords=1,PeopleWithoutScoreableEvidence=0)
    score=dict(Person=TARGET,Origin=10,Observation=100,Posterior=Decimal('.95'),LogOdds=Decimal('4.7'))
    evidence=dict(schema='CPF2099_DECISION_V1',assessment=dict(Person=TARGET,Outcome='CPF_PRIMEIRA_ANCORA_GOLD_2099',
        Raw=raw,Census=census,CurrentComparisons=1,CurrentScores=[score]),destinationOrigins=[10],
        currentRoster=[dict(Person=TARGET,Origin=10,Observation=100,State='VIGENTE')],
        timing=dict(loadMs=1,snapshotReadMs=2,scoringMs=3,revalidationMs=4))
    row=dict(observation=200,manager='SMADS',source='new',version=1,proposed=TARGET,anchor=TARGET,
             winner=WINNER,configuration=CONFIG,evidence=evidence,elapsedMs=10)
    return dict(schema='CPF2099_PRIVATE_CUT_V1',decisions=[row],origins=[dict(id=10,manager='SMADS',source='old')])
CUTS=[dict(manager='SMADS',origins=dict(new='base1',old='base1'))]

class Receipts2099(unittest.TestCase):
    def result(self,p,cuts=CUTS,enabled=True):return summarize(p,cuts,WINNER,CONFIG,enabled,Decimal('.95'))
    def test_package_cost_keeps_historical_unknown_separate_and_checks_detailed_bounds(self):
        p=fixture();r=self.result(p)
        self.assertEqual(r['cost']['unmeasuredEvaluations'],1)
        t=p['decisions'][0]['evidence']['timing']
        t.update(measurementVersion=2,packageAuditPerformed=True,connectionOpenMs=Decimal('.2'),
                 grantCheckMs=Decimal('.1'),indexAuditMs=1,freezePhases={'origins':Decimal('.5')},
                 revalidationPhases={'read-gold-independent':Decimal('.5')})
        r=self.result(p);self.assertEqual((r['cost']['measuredEvaluations'],r['cost']['packageAudits']),(1,1))
        changes=[('indexAuditMs',3),('indexAuditMs',True),('grantCheckMs',-1),
                 ('packageAuditPerformed',False),('freezePhases',{'PRIVATE_CANARY':1}),('measurementVersion',True)]
        for key,value in changes:
            broken=copy.deepcopy(p);broken['decisions'][0]['evidence']['timing'][key]=value
            with self.subTest(key=key),self.assertRaises((ValueError,TypeError)):self.result(broken)

    def test_positive_and_truth_purity_use_detailed_rows_and_explicit_denominators(self):
        p=fixture();r=self.result(p)
        self.assertEqual((r['evaluations'],r['approved'],r['correctPure'],r['wrongAttachments'],r['currentComparedRecords']),(1,1,1,0,1))
        r=self.result(p,[dict(manager='SMADS',origins=dict(new='base1',old='base2'))])
        self.assertEqual((r['wrongPure'],r['wrongAttachments'],r['wrongAffectedBases']),(1,1,1))
        p['origins'].append(dict(id=11,manager='SMADS',source='other'));p['decisions'][0]['evidence']['destinationOrigins'].append(11)
        r=self.result(p,[dict(manager='SMADS',origins=dict(new='base1',old='base1',other='base2'))])
        self.assertEqual((r['mixed'],r['wrongAttachments'],r['wrongPure']),(1,1,0))
    def test_incomplete_current_evidence_and_decimal_boundary_are_not_approvals(self):
        for value in (None,Decimal('.9499999999999999999999999999')):
            p=fixture();p['decisions'][0]['evidence']['assessment']['CurrentScores'][0]['Posterior']=value
            with self.assertRaises(ValueError):self.result(p)
    def test_count_tampering_duplicates_wrong_model_configuration_and_anchor_rejected(self):
        mutations=[lambda p:p['decisions'].append(copy.deepcopy(p['decisions'][0])),
            lambda p:p['decisions'][0].update(winner='c'*64),lambda p:p['decisions'][0].update(configuration='d'*64),
            lambda p:p['decisions'][0].update(anchor=None),
            lambda p:p['decisions'][0]['evidence']['assessment'].update(CurrentComparisons=0),
            lambda p:p['decisions'][0]['evidence']['assessment']['Census'].update(ComparedRecords=-1),
            lambda p:p['decisions'][0]['evidence']['assessment']['Census'].update(CandidatePeople=True),
            lambda p:p['decisions'][0]['evidence']['assessment']['Raw'].update(Status=False),
            lambda p:p['decisions'][0]['evidence']['assessment']['Raw'].update(ModeloId='wrong'),
            lambda p:p['decisions'][0]['evidence']['currentRoster'].clear()]
        for change in mutations:
            p=fixture();change(p)
            with self.assertRaises(ValueError):self.result(p)
    def test_off_arm_accepts_zero_only_and_rejection_retains_comparisons(self):
        p=fixture()
        with self.assertRaises(ValueError):self.result(p,enabled=False)
        p['decisions']=[];self.assertEqual(self.result(p,enabled=False)['evaluations'],0)
        p=fixture();r=p['decisions'][0];r['proposed']=None
        a=r['evidence']['assessment'];a.update(Person=None,Outcome='VERSAO_VIGENTE_NAO_APROVADA')
        a['CurrentScores'][0]['Posterior']=None;a['CurrentScores'][0]['LogOdds']=None
        result=self.result(p)
        self.assertEqual((result['rejected'],result['currentComparedRecords'],result['currentScoreableRecords']),(1,1,0))

class Comparison2099(unittest.TestCase):
    def test_both_arm_diagnostics_retained_and_only_sparse_counts_filled(self):
        a=dict(stock2097=dict(publishedByKind={}),cpf2099=dict(evaluations=0),pairSafety={},stock2097SplitBases={},rawReasons={'X':2})
        b=copy.deepcopy(a);b['stock2097']['publishedByKind']={'D1':3};b['cpf2099']['evaluations']=1;b['rawReasons']={'Y':1}
        r=paired_differences(a,b)
        self.assertEqual(r['stock2097']['publishedByKind']['D1']['absolute'],3)
        self.assertEqual(r['cpf2099']['evaluations']['absolute'],1)
        self.assertEqual(r['rawReasons']['X']['experimental'],0)
        self.assertEqual(a['rawReasons'],{'X':2})
        del b['cpf2099']
        with self.assertRaises(ValueError):paired_differences(a,b)
    def test_missing_measurement_and_bool_count_rejected(self):
        a=dict(stock2097={},cpf2099=dict(evaluations=0),pairSafety={},stock2097SplitBases={},rawReasons={})
        b=copy.deepcopy(a);del b['cpf2099']['evaluations']
        with self.assertRaises(ValueError):paired_differences(a,b)
        b=copy.deepcopy(a);b['rawReasons']['X']=True
        with self.assertRaises(ValueError):paired_differences(a,b)

if __name__=='__main__':unittest.main()
