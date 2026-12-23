import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"scripts"),str(ROOT/"tests/scripts")]
import decision_profile1931 as probe
from decision_aggregate1931 import aggregate, bucket, classify, summarize
import test_stock2099_workflow as dispatch


class Decisions(unittest.TestCase):
    def test_scope(self):
        script = next(s["script"] for s in dispatch.steps() if s.get("id")=="admission")
        with tempfile.NamedTemporaryFile() as output:
            env = dispatch.Stock2099WorkflowTests().env(output.name)
            env.update(GITHUB_REF="refs/heads/master",GITHUB_REF_PROTECTED="true",JORNADA_STOCK2099="false",
                       JORNADA_P3_TARGET_ORDER="accepted-40k",JORNADA_MITIGATION_C="false",JORNADA_E2E_ACCEPTED_2099="true")
            for mode in ("control","decades"):
                env.update(JORNADA_DECISION_PROFILE=mode)
                for other in ({},{"JORNADA_P3_TARGET_ORDER":"none"},{"JORNADA_MITIGATION_C":"true"},
                              {"JORNADA_DECISION_PROFILE":"other"},{"JORNADA_E2E_ACCEPTED_2099":"false"}):
                    result = subprocess.run(["bash","-euo","pipefail"],env=env|other,input=script,text=True,capture_output=True)
                    self.assertEqual(result.returncode==0, not other, result.stderr)

    def test_frozen_build(self):
        payload = (ROOT/probe.FILE).read_bytes()
        injected = probe.render(payload)
        self.assertEqual(injected.replace(probe.OBSERVE.encode(),b""),payload)
        with self.assertRaises(ValueError):
            probe.render(injected)

    def test_every_cut(self):
        check = runpy.run_path(str(ROOT/"scripts/accepted-scale-40k.py"))["check_control"]
        data = json.loads((ROOT/"scripts/decision_control1931.json").read_bytes())
        self.assertEqual((len(data["rows"]),data["rows"][-1][:2]),(32,[179,67]))
        for ordinal,values in enumerate(data["rows"],1):
            metrics = dict(zip(data["fields"],values))
            check(ordinal,metrics)
            for key in data["fields"]:
                with self.assertRaisesRegex(ValueError,"CONTROL_1931_DIVERGENCE"):
                    check(ordinal,metrics | {key:(metrics[key] or 0)+1})

    def test_labels(self):
        self.assertEqual(classify(1,{"A":{1,2}},"A"),"false")
        self.assertEqual(classify(1,{"A":{1}},"A"),"true")
        self.assertEqual(classify(1,{"A":{1}},None),"withTrue")
        self.assertEqual(classify(1,{},None),"withoutTrue")
        self.assertEqual([bucket(v) for v in (0,-.5,.499,200)], [0,-2,1,128])

    def test_swaps_misses_and_no_individual_data(self):
        def pair(owner):
            return dict(Id=1,Owner=owner,Person="ExactFull",Mother="Missing",Birth="EXACT",Mask=7,Prior=-4.13,Joint=2.45,
                        PersonTf=.61,MotherTf=0,Dates=[4.12],Scores=[dict(LogOdds=3)]*6)
        a,b="privateA","privateB"
        def row(i,links):
            return dict(Id=i,People=[a,b],Records=[pair(a),pair(b)],Membership=[[7],[8]],Links=links,
                        Bands=["GE_1E2","UNPUBLISHED"],Decisions=[dict(MelhorCandidatoUuid=k,Margem=None) for k in links])
        rows = [row(1,[b,a,b,b,None,b]), row(2,[a,b,a,a,None,a])]
        census = {i:dict(CandidatePeople=2,ScoreableRecords=2,ComparedRecords=2) for i in (1,2)}
        data = summarize(rows,{1:1,2:1},{7:1,8:2},census,{})
        self.assertNotIn("private",json.dumps(data))
        self.assertEqual([data["static"]["noPerson"][k] for k in
                          ["falseAvoided","newTrue","trueLost","newFalse","linkSwitch"]],[1,1,1,1,2])
        self.assertEqual(data["static"]["vetoDate"]["newFalse"],0)
        self.assertEqual(data["static"]["vetoDate"]["winnerRemoved"],2)
        with self.assertRaises(ValueError):
            summarize(rows[:1],{1:1},{7:1,8:2},census,{})
        rows[0]["Bands"][0]="private"
        with self.assertRaises(ValueError):
            summarize(rows,{1:1,2:1},{7:1,8:2},census,{})

    def test_episode_is_not_counted_twice(self):
        history = SimpleNamespace(oracle={},active={("x",1,2):((1,(),"PROBABILISTIC"),{1,2,3},None,[])},
            opening_bands={("x",1,2):[(["x"]+[None]*5,{"n":"1"})]*2},cut=2,total=3)
        report = aggregate(history,[],dict(observations=[],anatomy=dict(Rows=[],SilverRows=[])),
                           dict(origins=[],decisions=[]),dict(anatomy=[]))
        self.assertEqual(report["activeExposure"]["PROBABILISTIC"]["noTfExposedFP"],3)
