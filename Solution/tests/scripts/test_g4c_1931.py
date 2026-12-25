"""G4C admission, unchanged OFF/G4, full blocking census and synthetic attribution."""
import ast
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"scripts"),str(ROOT/"tests/scripts")]
from decision_archive1931 import observational, g4_enabled, g4c_enabled, project, replay
from decision_profile1931 import overlays, FILE, COHORT, GOLD, SILVER
from g4c1931 import exposures, creations, emptied
from test_decision_archive1931 import fixture
import test_stock2099_workflow as workflow


class G4C(unittest.TestCase):
    def test_protected_profiles_and_attempt_one_no_fdr_exception(self):
        script = next(s["script"] for s in workflow.steps() if s.get("id") == "admission")
        with tempfile.NamedTemporaryFile() as out:
            env = workflow.Stock2099WorkflowTests().env(out.name)
            env.update(GITHUB_REF="refs/heads/master", GITHUB_REF_PROTECTED="true", JORNADA_STOCK2099="false",
                       JORNADA_P3_TARGET_ORDER="accepted-40k", JORNADA_MITIGATION_C="false",
                       JORNADA_E2E_ACCEPTED_PROFILE_MODE="SCALE40K", JORNADA_RUNTIME_MODE="DEV",
                       JORNADA_E2E_ACCEPTED_2099="true", GITHUB_RUN_ATTEMPT="1", JORNADA_G4_1931="false",
                       JORNADA_G4C_1931="true", GITHUB_REPOSITORY="lucianox777/Jornada",
                       GITHUB_EVENT_NAME="workflow_dispatch",
                       GITHUB_WORKFLOW_REF="lucianox777/Jornada/.github/workflows/jornada-e2e-integral-v9-dev.yml@refs/heads/master")
            for number,profile in [("91","decades"),("92","control")]:
                env.update(GITHUB_RUN_NUMBER=number, JORNADA_DECISION_PROFILE=profile)
                self.assertTrue(g4c_enabled(env) and g4_enabled(env))
                self.assertFalse(g4_enabled(env|dict(JORNADA_G4C_1931="false")))
                for changes in [{},dict(GITHUB_RUN_ATTEMPT="2"),dict(GITHUB_RUN_NUMBER="87"),
                                dict(GITHUB_RUN_NUMBER="89"),dict(GITHUB_RUN_NUMBER="90"),
                                dict(GITHUB_RUN_NUMBER="93"),dict(JORNADA_G4_1931="true"),
                                dict(JORNADA_DECISION_PROFILE="control" if profile=="decades" else "decades"),
                                dict(JORNADA_MITIGATION_C="true"),dict(JORNADA_P3_TARGET_ORDER="none"),
                                dict(JORNADA_E2E_ACCEPTED_2099="false"),dict(JORNADA_G4C_1931="yes")]:
                    trial=env|changes
                    code=subprocess.run(["bash","-euo","pipefail"],input=script,env=trial,text=True,capture_output=True)
                    self.assertEqual(code.returncode==0,not changes,code.stderr)
                    self.assertFalse(observational(trial))
                    if changes:
                        with self.assertRaises(ValueError):
                            g4_enabled(trial)

    def test_cut_one_g4c_receipt_does_not_replace_publication_counter(self):
        # Exercise the actual trajectory statements in the same local scope across cuts.
        source = ROOT / "tests/lower38/engineering_trajectory.py"
        tree = ast.parse(source.read_text())
        trajectory, = (f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "trajectory")
        init, = (n for n in ast.walk(trajectory) if isinstance(n, ast.Assign)
                 and ast.unparse(n) == "creations = 0")
        add, = (n for n in ast.walk(trajectory) if isinstance(n, ast.AugAssign)
                and ast.unparse(n) == "creations += lower")
        report, = (n for n in ast.walk(trajectory) if isinstance(n, ast.If)
                   and ast.unparse(n.test) == "data.get('g4c')")
        program = compile(ast.Module([init, add, report], []), str(source), "exec")
        next_cut = compile(ast.Module([add], []), str(source), "exec")

        # B1 aggregates from 51807072470/1 and 51807124279/1. B2 is a sentinel.
        for profile, lower, count in [("decades", 197, 2), ("control", 157, 0)]:
            with self.subTest(profile=profile):
                data = dict(header=dict(decisionProfile=profile), g4=True, g4c=True,
                            runner=[], silver=[], cpf=[], versions={})
                for i in range(count):
                    data["runner"].append(dict(Id=i, Records=[dict(Person="ExactLast",
                        Mother="ExactFull", Mask=7)]))
                    data["versions"][str(i)] = dict(base=i, estado="RESOLVIDO", currentUuid=str(i),
                        publication=dict(resultado_publicacao="NOVA_IDENTIDADE", publishedUuid=str(i)))
                scope = dict(data=data, lower=lower, quality={})
                exec(program, scope)
                self.assertEqual(scope["quality"]["g4c1931"], dict(created=count, splitAtCut=0,
                    emptiedByRoute={"runner": count} if count else {}))
                scope["lower"] = 1
                exec(next_cut, scope)
                self.assertEqual(scope["creations"], lower + 1)

    def test_only_diagnostic_overlay(self):
        self.assertEqual(overlays(ROOT,False),overlays(ROOT,False,False))
        with self.assertRaises(ValueError):
            overlays(ROOT,False,True)
        old,new=overlays(ROOT,True),overlays(ROOT,True,True)
        self.assertEqual(set(new)-set(old),{COHORT})
        for f in [FILE,SILVER]:
            self.assertEqual(old[f],new[f])
        self.assertIn(b"ExperimentalG4C.Emptied",new[GOLD])
        self.assertIn(b"verified.CandidatesByObservation",new[COHORT])
        self.assertIn(b"physical.Edges.Select",new[COHORT])

    def test_only_total_exclusion_and_unique_destinations(self):
        header,fusion,presence,receipt,cpf,side,stock=fixture()
        fusion.twins={("P1","P2")}
        header["experiment1931"]=dict(arm="G4C")
        row=receipt["anatomy"]["Rows"][0]
        pair=row["Records"][0]
        pair.update(Person="ExactLast",Mother="ExactFull",Mask=7)
        row.update(Links=[None]*6,Decisions=[row["Decisions"][4]]*6)
        side["anatomy"][0].update(Links=row["Links"],Decisions=row["Decisions"])
        stock["decisions"][0].update(resultado_publicacao="NOVA_IDENTIDADE",
                                     motivo_publicacao="NOVA_IDENTIDADE_APOS_BUSCA_COMPLETA")
        data=project(header,fusion,presence,receipt,cpf,side,stock)
        self.assertTrue(data["g4c"])
        self.assertEqual(creations(data)["created"],1)
        wire=json.loads(json.dumps(data))
        self.assertEqual(creations(data),creations(wire))
        self.assertEqual(replay(wire)["runner"]["totals"]["g4ExcludedRecords"],1)
        self.assertEqual(next(exposures(wire))[1],"twin")
        wire["origins"]["7"]="P1"
        self.assertEqual(next(exposures(wire))[1],"self")
        self.assertEqual(creations(wire)["splitAtCut"],0)
        wire["versions"]["3"]=dict(wire["versions"]["1"],currentUuid="second")
        self.assertEqual(creations(wire)["splitAtCut"],1)
        self.assertFalse(emptied(dict(Records=[])))
        self.assertFalse(emptied(dict(Records=[pair,dict(pair,Mask=6)])))
        self.assertTrue(emptied(dict(Records=[pair,dict(pair,Person="Other")])))
