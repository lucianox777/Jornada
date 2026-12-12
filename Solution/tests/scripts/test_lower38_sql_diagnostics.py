import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"lower38"))
from sql_profile import observed_difference,wait_difference,wait_snapshot


class SqlDiagnosticsTests(unittest.TestCase):
    def test_missing_or_regressed_waits_are_incomplete_never_zero(self):
        before={("A"*16,3):dict(hash="A"*16,category=3,waitMs=10)}
        for after in ({},{("A"*16,3):dict(hash="A"*16,category=3,waitMs=9)}):
            r=wait_difference(before,after)
            self.assertEqual(r["status"],"INCOMPLETE_MUTABLE_QUERY_STORE")
            self.assertIsNone(r["waitMs"])

    def test_wait_delta_keeps_query_and_category_multiplicity_without_parent_time_addition(self):
        before={("A"*16,3):dict(hash="A"*16,category=3,waitMs=10)}
        after={**before,("B"*16,1):dict(hash="B"*16,category=1,waitMs=20)}
        after["A"*16,3]={**before["A"*16,3],"waitMs":15}
        result=wait_difference(before,after)
        self.assertEqual(result["waitMs"],25)
        self.assertEqual(len(result["queries"]),2)
        self.assertIn("NOT_RUNNER_WALL_CLOCK",result["scope"])

    def test_query_store_diagnostic_does_not_export_even_a_stripped_sql_shape(self):
        key=("A"*16,"gold")
        before={key:dict(hash=key[0],category=key[1],executions=1,logicalReads=2,cpuUs=3,durationUs=4)}
        def sql(*args,**kwargs):
            return json.dumps(dict(query_id=1,plan_id=1,execution_type=0,count_executions=1,
                                  template="PRIVATE_SQL_AND_PARAMETERS",templateTruncated=0))
        result=observed_difference(sql,"unused",before,{})
        self.assertNotIn("PRIVATE",json.dumps(result))
        self.assertNotIn("shape",result["diagnostics"][0])
        self.assertIsNone(result["totals"])

    def test_wait_schema_rejects_unknown_hash_and_boolean_category(self):
        for row in (dict(hash="private",category=3,waitMs=1),dict(hash="A"*16,category=True,waitMs=1)):
            with self.assertRaises(ValueError):wait_snapshot(lambda *a,**kw:json.dumps(row),"unused")


if __name__=="__main__":unittest.main()
