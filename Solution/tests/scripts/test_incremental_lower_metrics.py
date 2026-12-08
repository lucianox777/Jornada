import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_lower_metrics import OriginOutcome, metrics


class LowerMetricsTests(unittest.TestCase):
    def test_disjoint_clocks_and_partial_coverage(self):
        def case(i, before, now, lower, later):
            return OriginOutcome(("G", "S", str(i)), str(i), 1, before, now, lower, later)
        rows = [case(1, True, "a", True, True), case(2, False, "b", True, True),
                case(3, False, "c", False, False), case(4, False, None, False, False)]
        result = metrics(rows)
        self.assertEqual(result["coverageAtDecision"]["estimate"], 2 / 3)
        self.assertEqual(result["immediateDuplication"]["estimate"], 1)
        self.assertEqual(result["retrospectiveAmongCreatedWithoutPriorReference"]["estimate"], .5)
        self.assertEqual(result["lowerImmediateFOR"]["estimate"], .5)
        self.assertEqual(result["lowerRetrospectiveFOR"]["estimate"], .5)
        with self.assertRaises(ValueError):
            metrics([rows[0], rows[0]])

    def test_no_creation_and_invalid_lower_claim(self):
        self.assertIsNone(metrics([])["lowerImmediateFOR"]["estimate"])
        with self.assertRaises(ValueError):
            metrics([OriginOutcome(("G","S","1"), "b", 1, False, None, True, False)])
