import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_p3_retrieval import reconcile


class RetrievalTests(unittest.TestCase):
    def test_pass_intersection_and_record_provenance(self):
        clauses = [dict(Feature=f, Values=["x", "y"]) for f in ("first", "second")]
        snapshot = dict(cut=7, run="run", sources=[dict(id=1, passes=[dict(PassId="p", Clauses=clauses)])],
                        keys=[dict(person=p, feature=f, value="x") for p, f in
                              [("a", "first"), ("a", "second"), ("b", "first")]],
                        origins={"a": [dict(Observations=[dict(ObservationId=21)])]})
        rank = dict(cut=7, run="run", sources=[dict(source=1, candidates=["a"])],
                    gold=[dict(source=1, person="a", record=21)])
        self.assertEqual(reconcile(snapshot, rank)[1]["a"],
                         [["p", [["first", ["x"]], ["second", ["x"]]]]])
        snapshot["keys"][1]["person"] = "b"
        with self.assertRaisesRegex(ValueError, "PRE_CANDIDATES"):
            reconcile(snapshot, rank)
        snapshot["keys"][1]["person"] = "a"
        rank["gold"][0]["record"] = 22
        with self.assertRaisesRegex(ValueError, "PRE_SCORED_ORIGIN"):
            reconcile(snapshot, rank)
