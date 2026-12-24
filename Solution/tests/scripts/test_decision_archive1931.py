import copy
import gzip
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from decision_aggregate1931 import aggregate
from decision_archive1931 import archive, observational, project, replay, twins


def fixture():
    header=dict(run="1",attempt="1",sha="test",seed=41709,order="B",parent="a",child="b",
                configuration="c",runtime="d",decisionProfile="decades",seal="e",secret="PRIVATE")
    fusion=SimpleNamespace(cut=1,total=0,active={},oracle={("A","PRIVATE1"):"P1",("B","PRIVATE2"):"P2"})
    presence=[dict(probeId=i,gestor=g,origem=f"PRIVATE{i}",versao=1,cpf="PRIVATE") for i,g in enumerate("AB",1)]
    versions=[dict(**r,ordinal=1,currentUuid="u",metodo="TEST_DOUBLE",estado="RESOLVIDO") for r in presence]
    stock=dict(versions=versions,decisions=[dict(**presence[0],ordinal=1,publishedUuid="u",
               resultado_publicacao="VINCULO",motivo_publicacao=None)])
    score=dict(PessoaUuid="u",Score=0.98,LogOdds=4,DemographicExactCollisionRisk=False,extra="PRIVATE")
    pair=dict(Id=2,Owner="u",Person="ExactFull",Mother="Missing",Birth="DIFF",Mask=0,Prior=-4.,Joint=10.,
              Dates=[-3.],PersonTf=1.,MotherTf=0.,MotherOnly=0.,BothTf=1.,OriginId=7,TargetBands=["GE_1E2"]*2,
              Compatible=False,Scores=[score]*6,fullname="PRIVATE")
    def decision(owner):
        return dict(Status=1,PessoaUuidResolvido=owner,MelhorCandidatoUuid=owner,MelhorScore=.98 if owner else 0,
            SegundoCandidatoUuid=None,SegundoScore=None,Margem=None,Motivo=None,secret="PRIVATE")
    links=["u"]*4+[None,"u"]
    row=dict(Id=1,People=["u"],Membership=[[7]],Bands=["GE_1E2","LT_1E4"],Records=[pair],
             Decisions=list(map(decision,links)),Links=links,SecureOrigins=[7],CpfChecks=None,raw="PRIVATE")
    census=dict(CandidatePeople=1,SecureRecords=1,ComparedRecords=1,ScoreableRecords=1,PeopleWithoutScoreableEvidence=0)
    context=dict(Id=1,Established=None,Neighbor=False,NoPass=False,Review=False,Groups=["g"]*6)
    silver=dict(row,Membership=[],People=[],Records=[],Decisions=[decision(None)]*6,Links=[None]*6)
    receipt=dict(observations=[dict(ObservationId=1,Translated=decision("u"),Census=census,CompleteEvidence=True,
                IdentifiedBlockingLoss=False,CpfReview=False,Region="UPPER")],
                anatomy=dict(Rows=[row],SilverRows=[silver],SilverEdges=[],Context=[context],
                             MinimumPair=.95,MaximumGroup=16,ConflictMargin=.5,Threshold=.95))
    cpf=dict(origins=[dict(id=7,manager="B",source="PRIVATE2")],
             decisions=[dict(observation=1,evidence=dict(assessment=dict(Census=census,Outcome="OK")),anchor="u",proposed="u")])
    guard=dict(Candidate="u",Anchored=False,Conflict=False,Complete=True,Current=[2],ConflictingRecords=[],OutsideB1=[])
    return header,fusion,presence,receipt,cpf,dict(anatomy=[dict(row,CpfChecks=[guard])]),stock


class Archive(unittest.TestCase):
    def test_only_once(self):
        env=dict(GITHUB_REPOSITORY="lucianox777/Jornada",GITHUB_RUN_NUMBER="86",GITHUB_RUN_ATTEMPT="1",
            GITHUB_WORKFLOW_REF="lucianox777/Jornada/.github/workflows/jornada-e2e-integral-v9-dev.yml@refs/heads/master",
            GITHUB_REF_PROTECTED="true",GITHUB_EVENT_NAME="workflow_dispatch",JORNADA_E2E_ACCEPTED_2099="true",
            JORNADA_E2E_ACCEPTED_PROFILE_MODE="SCALE40K",JORNADA_RUNTIME_MODE="DEV",JORNADA_P3_TARGET_ORDER="accepted-40k",
            JORNADA_DECISION_PROFILE="decades",JORNADA_MITIGATION_C="false")
        self.assertTrue(observational(env))
        for key in env:
            self.assertFalse(observational(env|{key:"control"}))
        for change in [dict(GITHUB_RUN_NUMBER="87"),dict(GITHUB_RUN_ATTEMPT="2")]:
            self.assertFalse(observational(env|change))

    def test_replay_custody_and_non_interference(self):
        args=fixture()
        baseline=aggregate(*args[1:-1])
        original=copy.deepcopy(args)
        with tempfile.TemporaryDirectory() as directory:
            data=project(*args)
            meta=archive(directory,data,baseline)
            self.assertEqual(args,original)
            self.assertEqual(aggregate(*args[1:-1]),baseline)
            payload=(Path(directory)/meta["file"]).read_bytes()
            self.assertEqual(hashlib.sha256(payload).hexdigest(),meta["sha256"])
            wire=gzip.decompress(payload)
            self.assertNotIn(b"PRIVATE",wire)
            result=replay(json.loads(wire))
            for route in ("runner","cpf","silver"):
                self.assertEqual(result[route],baseline[route])
            self.assertEqual(result["runner"]["static"]["vetoDate"]["falseAvoided"],1)
            self.assertEqual(result["silver"]["totals"]["withoutTrue"],1)
            data["runner"][0]["Links"][4]="u"
            with self.assertRaises(ValueError):archive(directory,data,baseline)
            with self.assertRaises(ValueError):twins(Path(directory)/meta["file"],set())
