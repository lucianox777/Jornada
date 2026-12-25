"""Offline controls for the pre-registered G4–G6 contrasts. No model or linkage run."""
import sys
import unittest
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import diagnostic_twins1931 as diag
from decision_aggregate1931 import LEVELS


class TwinContrasts(unittest.TestCase):
    def test_nominal_levels_dates_and_preceding_scenarios(self):
        for person, mother, mask in product(LEVELS, LEVELS, range(-1, 8)):
            pair = dict(Person=person, Mother=mother, Mask=mask)
            flags = diag.exclusions(pair, 1, 2)
            self.assertEqual(len(flags), len(diag.SCENARIOS))
            self.assertEqual(flags[:6], (False, False, False, False, mask == 0, False))
            g1 = mother == "ExactFull" and mask == 7
            g2 = mother in ("ExactFull", "HighFull") and mask == 7
            self.assertEqual(flags[6:9], (g1, g2, g1 or mask == 0))
            weak = person in {"ExactLast", "Other"}
            self.assertEqual(flags[9:12], (weak and g1, weak and g2, (weak and g1) or mask == 0))
            self.assertEqual(flags[12], weak and mother == "Missing" and mask == 7)
            self.assertEqual(diag.exclusions(pair, None, 2)[9:], flags[9:])
            self.assertEqual(diag.exclusions(pair, 1, 1)[6:9], (False, False, mask == 0))

    def test_reselect_without_rescoring_or_waiving_b1(self):
        def record(owner, level, odds):
            pair = dict(Owner=owner, Person=level, Mother="ExactFull", Mask=7,
                        Scores=[dict(LogOdds=odds, Score=0.99)])
            return pair | dict(drop=diag.exclusions(pair, 1, 2))

        criteria = dict(Threshold=0.95, ConflictMargin=0.5)
        records = [record("a", "Other", 8), record("b", "HighFull", 6)]
        row = dict(Records=records, n=2)
        def evaluate(rule):
            return diag.evaluate(row, diag.SCENARIOS.index(rule), criteria, {}, "runner")

        self.assertEqual(evaluate(""), ("a", "a"))
        self.assertEqual(evaluate("G1"), (None, None))
        self.assertEqual(evaluate("G4"), ("b", "b"))
        row["n"] = 3
        self.assertEqual(evaluate("G4"), ("b", None))
        records.append(record("c", "ExactFirstLast", 5.6))
        self.assertEqual(evaluate("G4"), ("b", None))

    def test_exposure_requires_all_initiators_to_move(self):
        def event(move):
            return ("runner", [None if move and name == "G4" else "dest" for name in diag.SCENARIOS])

        key = ("dest", "x", "y")
        receipt = {"decision1931": {"activeExposure": {"PROBABILISTIC": {"episodes": 1, "fp": 4}}}}
        for both in (False, True):
            ep = {key: (1, [event(True), event(both)], 0)}
            result = diag.check_exposure(receipt, ep, {key: 4}, {"x": "y"})
            self.assertEqual(result["PROBABILISTIC", "G4"], (1, 4, 1, 4) if both else (0, 0, 0, 0))
            self.assertEqual(result["CPF_FIRST", "G4"], (0, 0, 0, 0))


if __name__ == "__main__":
    unittest.main()
