import copy
import hashlib
import sys
import unittest
from decimal import Decimal
from pathlib import Path
S=Path(__file__).resolve().parents[2];sys.path.insert(0,str(S/'tests/lower38'))
from compare_cpf_engineering import eq,verify_membership
A='11111111-1111-4111-8111-111111111111';B='22222222-2222-4222-8222-222222222222'
def fixture():
    roster=[dict(Person=A,Origin=1,Observation=101,State='VIGENTE',ReferenceDate='2026-01-01',Confirmation=1),
            dict(Person=B,Origin=2,Observation=201,State='VIGENTE',ReferenceDate='2026-01-01',Confirmation=2)]
    digest=hashlib.sha256(('TEST\nP:'+A+'\nP:'+B+'\nE:'+A+':1:101\nE:'+B+':2:201\n').encode()).hexdigest()
    census=dict(Policy='TEST',CandidatePeople=2,ComparedRecords=2,SecureRecords=2,ScoreableRecords=2,
                PeopleWithoutScoreableEvidence=0,EvidenceMembershipSha256=digest)
    scores=[dict(Person=p,ObservationId=o,Posterior=Decimal('.9'),LogOdds=Decimal('4')) for p,o in ((A,101),(B,201))]
    raw=dict(Status=1,PessoaUuidResolvido=None,MelhorCandidatoUuid=A,SegundoCandidatoUuid=B,MelhorScore=Decimal('.9'),
             SegundoScore=Decimal('.9'),Margem=0,ModeloId='FIXED',Motivo='MARGEM')
    return dict(proposed=None,anchor='33333333-3333-4333-8333-333333333333',manager='PUBLIC',source='PUBLIC_SOURCE',version=1,winner='fixed',configuration='fixed',
        evidence=dict(currentRoster=roster,destinationOrigins=[],assessment=dict(Outcome='DENIED',Person=None,
          Census=census,Raw=raw,CurrentComparisons=0,CurrentScores=[],B1RecordScores=scores)))
class EngineeringEquivalence(unittest.TestCase):
    def test_approved_anchor_rejects_distinct_people_tied_in_best_even_without_role_change(self):
        a=fixture();a['anchor']=a['proposed']=A
        a['evidence']['assessment']['Outcome']='CPF_PRIMEIRA_ANCORA_GOLD_2099'
        self.assertFalse(eq(a,copy.deepcopy(a),a,{1:'BASE_A',2:'BASE_B'}))
        self.assertTrue(eq(a,copy.deepcopy(a),a,{1:'BASE_A',2:'BASE_A'}))
        self.assertFalse(eq(a,copy.deepcopy(a),a))  # No oracle cannot prove the exception.

    def test_approved_unique_best_allows_full_second_tie_set_permutation(self):
        a=fixture();c='44444444-4444-4444-8444-444444444444'
        a['anchor']=a['proposed']=A
        evidence=a['evidence'];assessment=evidence['assessment']
        assessment['Outcome']='CPF_PRIMEIRA_ANCORA_GOLD_2099'
        evidence['currentRoster'].append(dict(Person=c,Origin=3,Observation=301,State='VIGENTE',ReferenceDate='2026-01-01',Confirmation=3))
        assessment['B1RecordScores'][0]['LogOdds']=Decimal('8')
        assessment['B1RecordScores'].append(dict(Person=c,ObservationId=301,Posterior=Decimal('.9'),LogOdds=Decimal('4')))
        assessment['Census'].update(CandidatePeople=3,ComparedRecords=3,SecureRecords=3,ScoreableRecords=3)
        assessment['Raw'].update(MelhorScore=Decimal('.99'),Margem=Decimal('4'))
        b=copy.deepcopy(a);b['evidence']['assessment']['Raw']['SegundoCandidatoUuid']=c
        self.assertTrue(eq(a,b,a,{1:'BASE_A',2:'BASE_B',3:'BASE_C'}))
        changed=copy.deepcopy(a);changed['evidence']['assessment']['B1RecordScores'][-1]['LogOdds']+=Decimal('0.00000000000000000001')
        self.assertFalse(eq(a,b,changed,{1:'BASE_A',2:'BASE_B',3:'BASE_C'}))

    def test_only_exact_tie_roles_are_equivalent_not_equal_rounded_posteriors(self):
        a=fixture();b=copy.deepcopy(a);r=b['evidence']['assessment']['Raw'];r['MelhorCandidatoUuid'],r['SegundoCandidatoUuid']=B,A
        self.assertTrue(eq(a,b,a));self.assertFalse(eq(a,b))
        w=copy.deepcopy(a);w['evidence']['assessment']['B1RecordScores'][0]['LogOdds']+=Decimal('0.00000000000000000001')
        self.assertFalse(eq(a,b,w))
    def test_independent_membership_reconciliation_rejects_same_count_substitution(self):
        a=fixture();verify_membership(a,a)
        w=copy.deepcopy(a);w['evidence']['assessment']['B1RecordScores'][0]['Person']=B
        with self.assertRaises(ValueError):verify_membership(a,w)
    def test_business_date_destination_and_census_changes_are_not_normalizations(self):
        a=fixture()
        for mutate in (lambda r:r['evidence']['currentRoster'][0].__setitem__('ReferenceDate','2027-01-01'),
                       lambda r:r['evidence'].__setitem__('destinationOrigins',[1]),
                       lambda r:r['evidence']['assessment']['Census'].__setitem__('CandidatePeople',1)):
            b=copy.deepcopy(a);mutate(b);self.assertFalse(eq(a,b,a))
if __name__=='__main__':unittest.main()
