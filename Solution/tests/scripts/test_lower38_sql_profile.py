import sys
import json
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lower38"))
from sql_profile import difference, observed_difference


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


class AdvisoryQueryStoreTests(unittest.TestCase):
    def test_missing_diagnostic_rows_remain_explicit_and_never_become_zero_totals(self):
        key = ("0123456789ABCDEF", "other")
        before = {key: dict(hash=key[0],category=key[1],executions=2,logicalReads=4,cpuUs=6,durationUs=8)}
        def sql(database,statement,**options):
            return json.dumps(dict(query_id=1,plan_id=2,template="SELECT N'ENG_SYNTHETIC_VALUE', 0xABCDEF, 123 -- comment"))
        result = observed_difference(sql,"discardable",before,{})
        self.assertEqual(result["status"],"INCOMPLETE_MUTABLE_QUERY_STORE")
        self.assertIsNone(result["totals"])
        self.assertEqual(result["before"],list(before.values()))
        self.assertEqual(result["missingQueries"],[dict(hash=key[0],category=key[1])])
        shape=result["diagnostics"][0]["shape"]
        self.assertNotIn("ENG_SYNTHETIC_VALUE",shape)
        self.assertNotIn("ABCDEF",shape)
        self.assertNotIn("123",shape)
        self.assertNotIn("comment",shape)

    def test_complete_delta_uses_no_extra_diagnostic_query(self):
        key=("0123456789ABCDEF","other")
        after={key:dict(executions=2,logicalReads=4,cpuUs=6,durationUs=8)}
        def forbidden(*args,**kwargs):
            raise AssertionError("unexpected diagnostic query")
        result=observed_difference(forbidden,"discardable",{},after)
        self.assertEqual(result["status"],"COMPLETE_OBSERVED_DELTA")
        self.assertEqual(result["totals"]["logicalReads"],4)
