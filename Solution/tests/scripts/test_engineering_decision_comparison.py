import copy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lower38'))
from compare_engineering_decisions import equivalent


def observation():
    decision=dict(Status=0,PessoaUuidResolvido=None,MelhorCandidatoUuid='A',SegundoCandidatoUuid='B',
                  MelhorScore='0.01',SegundoScore='0.01',Margem='0',Motivo='CONTROLE',ModeloId='FROZEN')
    return dict(ObservationId=1,Raw=decision,Translated=copy.deepcopy(decision),Region='INDEFINIDA',RawRankAligned=True,
                Census=dict(CandidatePeople=2,SecureRecords=2,ComparedRecords=2,ScoreableRecords=2,PeopleWithoutScoreableEvidence=0),
                RankWitnesses=[dict(Person=p,LogOdds='-4.1234567890123456789012345678',Records=1,ScoreableRecords=1) for p in ('A','B')])


def compare(a,b):return equivalent([json.dumps([a])],[json.dumps([b])])


class EngineeringDecisionComparisonTests(unittest.TestCase):
    def test_proven_exact_tie_roles_only(self):
        a=observation();b=copy.deepcopy(a)
        for key in ('Raw','Translated'):
            b[key]['MelhorCandidatoUuid'],b[key]['SegundoCandidatoUuid']='B','A'
        self.assertTrue(compare(a,b))

    def test_same_rounded_posterior_does_not_prove_logodds_tie(self):
        a=observation();a['RankWitnesses'][1]['LogOdds']='-4.1234567890123456789012345679'
        b=copy.deepcopy(a);b['Raw']['MelhorCandidatoUuid'],b['Raw']['SegundoCandidatoUuid']='B','A'
        self.assertFalse(compare(a,b))

    def test_link_reason_score_census_candidate_loss_and_duplicate_roles_reject(self):
        a=observation()
        cases=[]
        for field,value in (('PessoaUuidResolvido','B'),('Motivo','ALTERADO'),('MelhorScore','0.02')):
            b=copy.deepcopy(a);b['Raw'][field]=value;cases.append(b)
        b=copy.deepcopy(a);b['Census']['CandidatePeople']=1;cases.append(b)
        b=copy.deepcopy(a);b['RankWitnesses'].pop();cases.append(b)
        b=copy.deepcopy(a);b['Raw']['SegundoCandidatoUuid']='A';cases.append(b)
        b=copy.deepcopy(a);b['RankWitnesses'][0]['Records']=0;cases.append(b)
        b=copy.deepcopy(a);b['RawRankAligned']=False;cases.append(b)
        for b in cases:
            with self.subTest(case=b):self.assertFalse(compare(a,b))
