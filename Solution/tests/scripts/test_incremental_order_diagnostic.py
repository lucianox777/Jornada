import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from incremental_order_diagnostic import Diagnostic, classify, publish


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root=Path(directory.name)
        self.env=patch.dict(os.environ,dict(GITHUB_RUN_ID="10",GITHUB_RUN_ATTEMPT="1",GITHUB_SHA="a"*40,
                RUNNER_TEMP=directory.name,ORDER_A_OUTCOME="failure",ORDER_B_OUTCOME="skipped",ORDER_C_OUTCOME="skipped"))
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_failure_preserves_exclusive_intervals_shared_time_and_privacy(self):
        d=Diagnostic(self.root,self.root)
        d.resources.sample=lambda _: (101,202)
        with self.assertRaises(KeyError), d:
            d.mark(1,"package",10)
            d.mark(1,"drain")
            events=self.root/"phases"
            events.write_text("queue|0|ok|full-lease\nlinkage|2|ok|full-prepare\nindex|7|ok|publish-blocking\nindex|12|sql_timeout|publish-blocking\n")
            d.read_probe(events)
            raise KeyError("private-person-value")
        publish(self.root)
        text=(self.root/"v9-incremental-orders.json").read_text()
        self.assertNotIn("private-person-value",text)
        r=json.loads(text)
        self.assertFalse(r["acceptanceEvaluated"])
        self.assertEqual(r["error"],dict(ordinal=1,phase="index",error="sql_timeout",operation="publish-blocking"))
        self.assertAlmostEqual(sum(r["cutElapsedMs"].values()),r["elapsedMs"])
        self.assertEqual(r["drainWithinLinkage"]["1"]["phaseMs"],dict(queue=2,linkage=5,index=5))
        self.assertEqual((r["runnerPeakRssBytes"],r["runnerPeakDiskBytes"]),(101,202))
        self.assertEqual(r["universe"],{"1":{"newVersions":10}})

    def test_closed_sets_and_exclusive_dispatch(self):
        d=Diagnostic(self.root,self.root)
        with self.assertRaises(ValueError): d.mark(1,"private")
        with self.assertRaises(ValueError): d.count(1, newVersions="private")
        with self.assertRaises(ValueError): d.sql_sample(["private|1|1|1|1|1"],True)
        path=self.root/"phases"
        path.write_text("index|42|private")
        with self.assertRaises(ValueError): d.read_probe(path)
        self.assertEqual(classify(ValueError("SQL_LINEAGE_QUERY_FAILED exit=1 msg=1205 level=13 state=7"),"snapshot"),"deadlock")
        self.assertEqual(classify(KeyError("1205 private"),"snapshot"),"other")
        with patch.dict(os.environ,ORDER_B_OUTCOME="success"),self.assertRaises(ValueError): publish(self.root)

    def test_partial_retains_cuts_without_accepting_and_rejects_false_success(self):
        publish(self.root)
        self.assertFalse(json.loads((self.root/"v9-incremental-orders.json").read_text())["acceptanceEvaluated"])
        with patch.dict(os.environ,ORDER_A_OUTCOME="success"),self.assertRaises(ValueError): publish(self.root)
