import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lower38"))
from sql_profile import difference


class SqlProfileTests(unittest.TestCase):
    def test_disjoint_statement_deltas_keep_all_counters(self):
        key = ("1234", "blocking")
        before = {key: dict(executions=2, logicalReads=30, cpuUs=40, durationUs=50)}
        after = {key: dict(executions=3, logicalReads=50, cpuUs=70, durationUs=90)}
        result = difference(before, after)
        self.assertEqual(result["totals"], dict(executions=1, logicalReads=20, cpuUs=30, durationUs=40))
        self.assertEqual(result["queries"][0]["hash"], "1234")
        self.assertEqual(difference(after, after)["queries"], [])

    def test_reset_and_disappearing_query_fail_closed(self):
        key = ("1234", "blocking")
        before = {key: dict(executions=2, logicalReads=30, cpuUs=40, durationUs=50)}
        for after in ({}, {key: dict(executions=1, logicalReads=30, cpuUs=40, durationUs=50)}):
            with self.subTest(after=after), self.assertRaisesRegex(ValueError, "QUERY_STORE_RESET"):
                difference(before, after)
