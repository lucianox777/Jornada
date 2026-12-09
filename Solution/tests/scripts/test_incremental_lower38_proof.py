import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest

SOLUTION = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SOLUTION / "scripts"))
witness = runpy.run_path(str(SOLUTION / "tests/lower38/native_evidence.py"))["witness"]
counts = runpy.run_path(str(SOLUTION / "scripts/incremental-lower38-proof.py"))["public_counts"]


class LowerProof(unittest.TestCase):
    def setUp(self):
        self.snapshot = dict(run="run", cut=1, keys=[dict(person=p, feature="y", value="v") for p in ("a","b")],
            sources=[dict(id=7, passes=[dict(PassId="pass", Clauses=[dict(Feature="y", Values=["v"])])])],
            origins={p: [dict(Observations=[dict(ObservationId=i)])] for i,p in enumerate(("a","b"))})
        self.ranking = dict(run="run", cut=1, delivery="d", sources=[dict(source=7, candidates=["b","a"])],
            gold=[dict(source=7, record=i, person=p, posterior="0.009999999999", odds="-4.6")
                  for i,p in enumerate(("a","b"))])

    def test_engineering_cases_are_bounded_and_fixed_before_scoring(self):
        module = runpy.run_path(str(SOLUTION / "tests/lower38/engineering_cases.py"))
        from incremental_p5_corpus import aggregate_digest
        self.assertEqual(aggregate_digest([module["TWIN"], module["SINGLE"], module["QUERIES"]]),
                         "4f529263fd59d75e614ae8ae873f78975201d91595158ae56778f58fe937bea8")
        for population in (0, 20000):
            with self.assertRaisesRegex(ValueError, "ENGINEERING_SCOPE"):
                module["engineering_plan"](Path("."), [dict(completePeople=population)] * 16, {})

    def test_native_leaders_are_ranked_at_full_precision(self):
        first = witness(self.snapshot, self.ranking)["rows"][0]
        self.assertTrue(first["complete"])
        self.assertEqual(len(first["leaders"]), 2)
        self.ranking["gold"][1].update(odds="-4.5999999999", posterior="0.010000000001")
        best = witness(self.snapshot, self.ranking)["rows"][0]
        self.assertEqual(best["leaders"], [dict(person="b",score="0.010000000001")])
        self.assertNotEqual(first["frame"], best["frame"])

    def test_unscored_candidate_is_incomplete(self):
        self.ranking["gold"][1].update(posterior=None, odds=None)
        self.assertFalse(witness(self.snapshot, self.ranking)["rows"][0]["complete"])

    def test_rejects_different_epoch_missing_candidate_or_duplicate(self):
        for key,value in (("cut",3),("sources",[dict(source=7,candidates=["a"])]),
                          ("gold",self.ranking["gold"] * 2)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                witness(self.snapshot, {**self.ranking,key:value})

    def test_private_stack_emits_only_registered_file_and_possible_line(self):
        from incremental_lower38_failure import diagnostic_site
        self.assertIsNone(diagnostic_site(b'File "/private/unknown.py", line 33, in fail'))
        self.assertIsNone(diagnostic_site(b'File "/private/native_evidence.py", line 99999, in fail'))
        self.assertEqual(diagnostic_site(b'sensitive text\nFile "/private/native_evidence.py", line 22, in fail'),
                         {"file": "native_evidence.py", "line": 22})

    def test_interruption_reports_only_bound_phase_cut_and_known_guard(self):
        locate = runpy.run_path(str(SOLUTION / "scripts/incremental-lower38-proof.py"))["failure_location"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "round-2").mkdir()
            marker = root / "round-2/lower38-guard-2.txt"
            state = dict(inFlightOrdinal=2, proofPhase="DRAIN")
            for message, code in (("LOWER38_RAW_OR_REFERENCE_CHANGED", "LOWER38_RAW_OR_REFERENCE_CHANGED"),
                                  ("private fixture text", "UNCLASSIFIED")):
                marker.write_text(message)
                self.assertEqual(locate(state, root), dict(cut=2, phase="DRAIN", guard=code))
            stage = root / "round-2/lower38-stage-2.txt"
            stage.write_text("EXPERIMENTAL")
            self.assertEqual(locate(state, root)["phase"], "EXPERIMENTAL")
            stage.write_text("private fixture")
            self.assertEqual(locate(state, root)["phase"], "DRAIN")
            self.assertEqual(locate(dict(state, inFlightOrdinal=True), root), {})
            self.assertEqual(locate(dict(state, proofPhase="private fixture text"), root), {})

    def test_public_counts_reject_private_fields_and_false_balance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/"round-2").mkdir()
            path = root/"round-2/lower38-counts-1.json"
            row = dict(cut=1, compared=8, creations=1, propagated=1, preserved=6,
                       intermediate=2, above=1, conflicts=1, protected=1, protectedLinks=2, anchors=1)
            path.write_text(json.dumps(row))
            self.assertEqual(counts(root), [row])
            for change in (dict(creations=True), dict(propagated=-1), dict(protected=7), dict(compared=7), dict(extra=1)):
                path.write_text(json.dumps({**row,**change}))
                with self.assertRaises(ValueError):
                    counts(root)
