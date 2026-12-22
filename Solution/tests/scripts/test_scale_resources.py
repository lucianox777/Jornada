import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from accepted_scale_metrics import CutResources, STOCK, TEMPDB, WAITS


class ResourceTests(unittest.TestCase):
    def window(self, samples, waits=("SQL_A|10|2", "SQL_A|18|5")):
        values = {TEMPDB:iter(samples), STOCK:iter(["11|12","14|15"]), WAITS:iter(waits)}

        def query(db, statement, timeout):
            self.assertEqual((db,timeout),("fixture",10))
            value = next(values[statement])
            if isinstance(value, Exception):
                raise value
            return value

        window = CutResources(query, "fixture", Path.cwd())
        window.host = MagicMock()
        window.host.receipt.return_value = dict(rssBytes=123,diskBytes=456,samples=5)
        return window

    def test_cut21_interruption_is_recorded_and_sampling_resumes(self):
        w = self.window(["1|2|3|10|2", subprocess.CalledProcessError(1,"sensitive",output="private"),
                         "2|19|5|7|4", "1|3|2|17|2"])
        # Deterministic scheduler simulates two periodic samples before the final one.
        w.stop = Mock()
        w.stop.wait.side_effect = [False, False, True]
        w.start()
        result = w.close(collect=True)
        self.assertEqual(result["samplingFailures"],{"TEMPDB_PERIODIC_SQL":1})
        self.assertNotIn("private",json.dumps(result))
        self.assertEqual(result["tempdb"]["samples"],3)
        self.assertEqual(result["tempdb"]["peak"]["internalBytes"],19)
        self.assertEqual(result["tempdb"]["minimumUnallocatedBytes"],7)
        self.assertEqual(result["sqlWaits"]["SQL_A"]["tasks"],3)
        self.assertIsNone(w.close(collect=True))

    def test_no_valid_sample_is_missing_not_zero(self):
        w = self.window([TimeoutError(), "malformed"], waits=("SQL_A|10|2","SQL_A|1|1"))
        w.host.__enter__ = Mock(side_effect=OSError("private"))
        w.start()
        result = w.close(collect=True)
        self.assertEqual(result["tempdb"]["samples"],0)
        for field in ("peak","before","after","minimumUnallocatedBytes"):
            self.assertIsNone(result["tempdb"][field])
        self.assertIsNone(result["sqlWaits"])
        self.assertIsNone(result["peakRssBytes"])
        self.assertNotIn("private",json.dumps(result))
        self.assertEqual(result["stockAfter"]["goldPeople"],14)
        self.assertEqual(len(result["samplingFailures"]),4)

    def test_capacity_failure_still_stops(self):
        for failure in (MemoryError(), subprocess.CalledProcessError(1,"cmd",output="Msg 1105, Level 17, State 2, tempdb")):
            w=self.window(["1|2|3|10|2",failure,"1|2|3|10|2"])
            w.stop = Mock()
            w.stop.wait.side_effect = [False,True]
            w.start()
            with self.assertRaisesRegex(ValueError,"SCALE_CAPACITY"):
                w.close(collect=True)

    def test_failed_periodic_start_keeps_endpoints_and_scope(self):
        w=self.window(["1|2|3|10|2","4|2|1|11|3"])
        w.begin_thread = Mock(side_effect=RuntimeError("private"))
        w.start()
        result=w.close(collect=True)
        self.assertEqual(result["samplingFailures"],{"SAMPLER_START_UNAVAILABLE":1})
        self.assertFalse(result["samplingComplete"])
        self.assertEqual(result["tempdb"]["samples"],2)
        w.host.__exit__.assert_called_once()

    def test_regular_window(self):
        w=self.window(["1|2|3|10|2","4|2|1|11|3"])
        w.start()
        result=w.close(collect=True)
        self.assertEqual(result["samplingFailures"],{})
        self.assertEqual(result["tempdb"]["samples"],2)
        self.assertEqual(result["peakRssBytes"],123)
        self.assertEqual(result["sqlWaits"],{"SQL_A":dict(milliseconds=8,tasks=3)})
