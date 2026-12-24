"""Offline custody and causal comparison contracts, without a private winner."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"scripts"), str(ROOT/"tests/scripts")]
from decision_aggregate1931 import aggregate, veto
from decision_archive1931 import archive, g4_enabled, observational, project
from decision_profile1931 import overlays, render, FILE, GOLD, SILVER
from diagnostic_twins1931 import exclusions, SCENARIOS
from g4_outcomes1931 import compare, pair_bounds
from test_decision_archive1931 import fixture
import test_stock2099_workflow as workflow


class DiagnosticG4(unittest.TestCase):
    def test_two_dispatches_only(self):
        script = next(s["script"] for s in workflow.steps() if s.get("id") == "admission")
        with tempfile.NamedTemporaryFile() as out:
            env = workflow.Stock2099WorkflowTests().env(out.name)
            env.update(GITHUB_REF="refs/heads/master", GITHUB_REF_PROTECTED="true", JORNADA_STOCK2099="false",
                       JORNADA_P3_TARGET_ORDER="accepted-40k", JORNADA_MITIGATION_C="false",
                       JORNADA_E2E_ACCEPTED_PROFILE_MODE="SCALE40K", JORNADA_RUNTIME_MODE="DEV",
                       JORNADA_E2E_ACCEPTED_2099="true", GITHUB_RUN_ATTEMPT="1", JORNADA_G4_1931="true",
                       GITHUB_REPOSITORY="lucianox777/Jornada", GITHUB_EVENT_NAME="workflow_dispatch",
                       GITHUB_WORKFLOW_REF="lucianox777/Jornada/.github/workflows/jornada-e2e-integral-v9-dev.yml@refs/heads/master")
            for number,profile in [("87","decades"),("88","control")]:
                env.update(GITHUB_RUN_NUMBER=number, JORNADA_DECISION_PROFILE=profile)
                self.assertTrue(g4_enabled(env))
                self.assertEqual(observational(env), profile=="decades")
                self.assertFalse(g4_enabled(env|dict(JORNADA_G4_1931="false")))
                for changes in [{},dict(GITHUB_RUN_ATTEMPT="2"),dict(GITHUB_RUN_NUMBER="89"),
                                dict(JORNADA_DECISION_PROFILE="control" if profile=="decades" else "decades"),
                                dict(JORNADA_MITIGATION_C="true"),dict(JORNADA_P3_TARGET_ORDER="none"),
                                dict(JORNADA_E2E_ACCEPTED_2099="false"),dict(JORNADA_G4_1931="yes")]:
                    code = subprocess.run(["bash","-euo","pipefail"], input=script, env=env|changes,
                                          text=True,capture_output=True)
                    self.assertEqual(code.returncode==0, not changes, code.stderr)
                    if changes:
                        with self.assertRaises(ValueError):
                            g4_enabled(env|changes)
                        self.assertFalse(observational(env|changes))

    def test_no_change_in_off_build(self):
        self.assertEqual(overlays(ROOT, False), {FILE:render((ROOT/FILE).read_bytes())})
        on = overlays(ROOT, True)
        self.assertEqual(set(on), {FILE, GOLD, SILVER})
        for source in on.values():
            self.assertIn(b"ExperimentalG4.Excludes", source)

    def test_historical_veto_replay_and_publication(self):
        args = fixture()
        before = json.loads(json.dumps(project(*args)))
        header,fusion,presence,receipt,cpf,side,stock = args
        header["experiment1931"] = dict(arm="G4")
        fusion.twins = {("P1","P2")}
        row = receipt["anatomy"]["Rows"][0]
        pair = row["Records"][0]
        pair.update(Person="ExactLast", Mother="ExactFull", Mask=7)
        self.assertTrue(veto(pair))
        self.assertTrue(exclusions(pair,None,None)[SCENARIOS.index("G4")])
        row["Links"] = [None]*6
        row["Decisions"] = [row["Decisions"][4]]*6
        side["anatomy"][0].update(Links=row["Links"], Decisions=row["Decisions"])
        summary = aggregate(*args[1:-1],g4=True)
        self.assertEqual(summary["runner"]["totals"]["unscored"],0)
        self.assertEqual(summary["runner"]["totals"]["g4ExcludedRecords"],1)
        data = project(*args)
        self.assertEqual(data["runner"][0]["TieGroups"],[])
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(archive(d,data,summary)["replay"],"PASS")
        after = json.loads(json.dumps(data))
        for value,expected in [("u","stillWithTwin"), ("unique","ownPure"), (None,"pending")]:
            after["versions"]["1"].update(currentUuid=value,estado="RESOLVIDO" if value else "NAO_RESOLVIDO")
            self.assertEqual(compare(before,after)["destinations"], {expected:1})
        after["versions"]["3"] = dict(after["versions"]["2"],base="P3",currentUuid="unique")
        after["versions"]["1"].update(currentUuid="unique",estado="RESOLVIDO")
        self.assertEqual(compare(before,after)["destinations"], {"other":1})
        after["versions"]["4"] = copy.copy(after["versions"]["1"])
        with self.assertRaises(ValueError):
            compare(before,after)

    def test_net_change_cannot_identify_all_lost_pairs(self):
        self.assertEqual(pair_bounds(dict(truePairs=10,tp=8),dict(truePairs=10,tp=7)),
                         dict(netLoss=1,minimum=1,maximum=3))
