from copy import deepcopy
from pathlib import Path
import json
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_p3_causal import classify_rows
from incremental_source_baseline import digest


def fixture():
    source = ["A", 1, 2]
    peer = ["B", 2, 1]
    def side(ref):
        target = None if ref else "person"
        raw = [source, 5, "NAO_RESOLVIDO", "MARGEM", "INDEFINIDA", "ABSTENCAO", None, 2.0, 2.0, 0.0]
        link = [source, "NAO_RESOLVIDO", "LINKAGE_PROBABILISTICO", None] if ref else [
            source, "RESOLVIDO", "PROPAGACAO_NA_ORIGEM", target]
        components = dict(identityPartitions=[[source, target], [peer, "person"]],
                          decisionsByOrigin=[raw] if ref else [], pendingVersions=[source] if ref else [],
                          publishedEffects=[link, [peer, "RESOLVIDO", "CPF_DETERMINISTICO", "person"]],
                          validity=[[source, "2026-01-10", 5]], fusedBases=[] if ref else [1, 2], splitBases=[])
        return dict(order="A", cut=5, variant="P1" if ref else "P3", components=components,
                    sourceFields=[[source, False, "private-name", None, None, "2026-01-10", 5]], ledger=[],
                    events=[] if ref else [[source, target, None]], groups=[[source]] if ref else [],
                    evidence=[[source, {"gold": [], "silver": [], "candidates": []}]] if ref else [])
    return side(True), side(False)


def pins(trace):
    return {k: digest(v) for k, v in trace["components"].items()}


class CausalTests(unittest.TestCase):
    def test_direct_propagation_of_a_wrong_identity_preserves_the_false_fusion(self):
        old, new = fixture()
        report = classify_rows(old, new, pins(old), pins(new), set())
        self.assertEqual(report["directlyPropagatedChangedBindings"], 1)
        self.assertEqual(report["priorAbstentionsAmongOmitted"], 1)
        self.assertEqual(report["partitionImpact"]["introducedFalsePairs"], 1)
        self.assertEqual(report["partitionImpact"]["newlyImpureUnchangedBinding"], 1)
        self.assertEqual(report["partitionImpact"]["newlyImpurePropagatedBeforeEligibility"], 1)
        self.assertEqual(report["components"]["fusedBases"]["directD4Added"], 2)
        self.assertEqual(report["components"]["decisionsByOrigin"]["directD4Removed"], 1)
        self.assertTrue(all(not c["unexplainedRemoved"] and not c["unexplainedAdded"] for c in report["components"].values()))
        self.assertNotIn("person", json.dumps(report))
        self.assertNotIn("MARGEM", json.dumps(report))

    def test_historical_digest_business_date_and_absent_origin_witness_are_discriminating(self):
        old, new = fixture()
        saved = pins(new)
        new["components"]["validity"][0][1] = "2026-02-10"
        with self.assertRaisesRegex(ValueError, "HISTORICAL_REPRODUCTION"):
            classify_rows(old, new, pins(old), saved, set())
        new["events"] = []
        report = classify_rows(old, new, pins(old), pins(new), set())
        self.assertEqual(report["components"]["validity"]["unexplainedAdded"], 1)
        self.assertEqual(report["components"]["fusedBases"]["unexplainedAdded"], 2)
        self.assertEqual(report["otherOnlyP1"], 1)

    def test_unchanged_private_witness_does_not_explain_changed_own_decision(self):
        old, new = fixture()
        new = deepcopy(old)
        new["variant"] = "P3"
        new["components"]["decisionsByOrigin"][0][3] = "ANOTHER_REASON"
        report = classify_rows(old, new, pins(old), pins(new), set())
        self.assertEqual(report["changedOwnDecisionsWithIdenticalWitness"], 1)
        self.assertEqual(report["components"]["decisionsByOrigin"]["unexplainedAdded"], 1)

    def test_false_fusion_cannot_be_hidden_by_deleting_impacted_base(self):
        old, new = fixture()
        new["components"]["fusedBases"] = [1]
        with self.assertRaisesRegex(ValueError, "BASE_IMPACTS"):
            classify_rows(old, new, pins(old), pins(new), set())

    def test_changed_own_score_on_unchanged_source_is_not_labeled_direct_d4(self):
        old, new = fixture()
        new = deepcopy(old)
        new["variant"] = "P3"
        new["components"]["decisionsByOrigin"][0][7] = 2.00000001
        report = classify_rows(old, new, pins(old), pins(new), set())
        self.assertEqual(report["decisionDetails"]["changedRawOrScores"], 1)
        self.assertEqual(report["changedOwnDecisionsWithIdenticalWitness"], 1)
        self.assertEqual(report["components"]["decisionsByOrigin"]["directD4Added"], 0)


class PairStateTests(unittest.TestCase):
    def test_historical_candidate_digest_and_private_error_boundary(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import incremental_p3_pair_state as pair
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "baseline.json"
            path.write_text('{"sha":"alterado"}')
            with patch.object(pair, "CANDIDATE_REFERENCE", path), self.assertRaisesRegex(ValueError, "CAUSAL_CANDIDATE_BASELINE"):
                pair.candidate_reference()
        self.assertEqual(pair.public_error(KeyError("private-name")), "INCREMENTAL_P3_PRIVATE_COMPARISON_FAILED")
        self.assertEqual(pair.public_error(ValueError("INCREMENTAL_ORDER_CAUSAL_PLAN")), "INCREMENTAL_ORDER_CAUSAL_PLAN")

    def test_interruption_in_reference_restores_only_the_candidate_receipt(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import incremental_p3_pair_state as pair
        with TemporaryDirectory() as tmp, patch.dict("os.environ", RUNNER_TEMP=tmp):
            temp = Path(tmp)
            root = temp / "winner38.example"
            state = root / "causal-state"
            for name in ("P1", "P3"):
                (state / name).mkdir(parents=True)
            (state / "active").write_text("P3")
            public = temp / "v9-incremental-order-A.json"
            public.write_text("candidate evidence")
            (root / "round-1").mkdir()
            (root / "round-1/aggregate-cut-1.json").write_text("candidate cut")
            pair.switch(root, "A", "P3", "P1")
            self.assertFalse(public.exists())
            (root / "round-1").mkdir()
            (root / "round-1/aggregate-cut-1.json").write_text("reference cut")
            pair.switch(root, "A", "P1", "P3", incomplete=True)
            self.assertEqual(public.read_text(), "candidate evidence")
            self.assertEqual((root / "round-1/aggregate-cut-1.json").read_text(), "candidate cut")
            self.assertEqual((state / "P1/round-1/aggregate-cut-1.json").read_text(), "reference cut")
            self.assertEqual((state / "active").read_text(), "P3")

    def test_unfinished_state_cannot_publish_reference_rows_as_candidate(self):
        import runpy
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        script = Path(__file__).resolve().parents[2] / "scripts/v9-incremental-orders.py"
        with TemporaryDirectory() as tmp, patch.dict("os.environ", RUNNER_TEMP=tmp, GITHUB_RUN_ID="1",
                                                     GITHUB_RUN_ATTEMPT="1", GITHUB_SHA="a"*40, JORNADA_P3_CAUSAL="true"):
            root = Path(tmp)
            state = root / "causal-state"
            state.mkdir()
            (state / "active").write_text("SWITCHING")
            (root / "round-1").mkdir()
            (root / "round-1/aggregate-cut-1.json").write_text('{"private":"private-identifier"}')
            runpy.run_path(str(script))["consolidate"](root)
            result = json.loads((root / "v9-incremental-orders.json").read_bytes())
            self.assertFalse(result["measured"])
            self.assertEqual(result["rounds"], [])
            self.assertNotIn("private-identifier", json.dumps(result))
