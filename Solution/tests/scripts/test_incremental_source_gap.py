from copy import deepcopy
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import incremental_source_baseline as baseline
import incremental_source_gap as gap


class MissingDecisionTests(unittest.TestCase):
    def setUp(self):
        self.keys = [(manager, f"private-origin-{i}", 1) for i, manager in enumerate("ABCA")]
        self.versions = {k: dict(hasCpf=False, metodo="PROPAGACAO_NA_ORIGEM", estado="RESOLVIDO", probeId=i)
                         for i, k in enumerate(self.keys)}
        self.bases = dict(zip(self.keys, ["base1", "base1", "base2", "base3"]))
        self.targets = dict(zip(self.keys, ["private-person-1", "private-person-1", "private-person-2", "private-person-1"]))
        self.events = [dict(observation=i, gestor=k[0], origem=k[1], person=self.targets[k], withPublishedRun=i == 0)
                       for i,k in enumerate(self.keys[:3])]
        self.events[1]["origem"] = "another-private-origin"
        self.missing = set(self.keys[:3])

    def diagnose(self):
        return gap.diagnose(5, self.missing, self.versions, self.bases, self.targets, {0: self.targets[self.keys[0]]},
                            {1}, {1}, self.events)

    def test_d4_projection_has_no_individual_decision_and_still_trips_the_existing_gate(self):
        with self.assertRaisesRegex(ValueError, "ELIGIBLE_WITHOUT_DECISION"):
            baseline.published_sources(self.bases, self.versions, self.targets, {}, set(), set(self.bases.values()), None)
        receipt = gap.public_receipt(self.diagnose(), 5)
        self.assertEqual(receipt["missingIndividualDecisions"], 3)
        a,b,other = [receipt["groups"][name] for name in gap.CATEGORIES]
        self.assertEqual((a["impureDestination"],a["residentBeforeThisRun"]), (1,1))
        self.assertEqual((b["pureDestination"],b["versions"]), (1,1))
        self.assertEqual((other["versions"],other["inCurrentWitness"],other["eligibleBeforeThisRun"]), (1,1,1))
        self.assertNotIn("private", json.dumps(receipt))
        self.assertNotIn("base1", json.dumps(receipt))

    def test_partial_receipt_cannot_certify_cut_or_export_private_fields(self):
        consolidate = runpy.run_path(str(SCRIPTS / "v9-incremental-orders.py"))["consolidate"]
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, dict(
                RUNNER_TEMP=temp, GITHUB_RUN_ID="717", GITHUB_RUN_ATTEMPT="1", GITHUB_SHA="1"*40,
                JORNADA_P3_CAUSAL="false", ORDER_A_OUTCOME="failure", ORDER_B_OUTCOME="skipped", ORDER_C_OUTCOME="skipped")):
            root = Path(temp)
            folder = root / "round-1"
            folder.mkdir()
            for cut in range(1,5):
                (folder / f"aggregate-cut-{cut}.json").write_text(json.dumps({"ordinal":cut}))
            diagnostic = self.diagnose()
            (folder / "source-gap.json").write_text(json.dumps(diagnostic))
            consolidate(root)
            result = json.loads((root / "v9-incremental-orders.json").read_bytes())
            self.assertFalse(result["measured"])
            self.assertEqual(result["rounds"][0]["sourceGap"],diagnostic)
            self.assertEqual(len(result["rounds"][0]["cuts"]),4)
            bad = deepcopy(diagnostic)
            bad["groups"]["unexplained"]["privateIdentifier"] = "sensitive"
            (folder / "source-gap.json").write_text(json.dumps(bad))
            with self.assertRaisesRegex(ValueError, "SOURCE_GAP_COUNTS"):
                consolidate(root)
            with self.assertRaisesRegex(ValueError, "SOURCE_GAP_SCHEMA"):
                gap.public_receipt(diagnostic, 6)
