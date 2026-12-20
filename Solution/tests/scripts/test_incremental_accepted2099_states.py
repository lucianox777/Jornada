import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import accepted2099_states as states


class CoverageTests(unittest.TestCase):
    def test_absence_of_indefinida_is_diagnostic_only_in_f1(self):
        counts = states.aggregate({"a":"PROVISORIA", "b":"REFERENCIA"},
                                  {"a":"REFERENCIA", "b":"REFERENCIA"})
        states.require_coverage(counts, "F1")
        with self.assertRaisesRegex(ValueError, "STATE_CUT_COVERAGE"):
            states.require_coverage(counts, "V10")
        counts = states.aggregate({"a":"INDEFINIDA", "b":"REFERENCIA"},
                                  {"a":"INDEFINIDA", "b":"REFERENCIA"})
        with self.assertRaisesRegex(ValueError, "STATE_REQUIRED_TRANSITIONS"):
            states.require_coverage(counts, "V10")

    def test_failed_coverage_retains_only_bound_aggregates(self):
        with TemporaryDirectory() as folder, patch.dict(os.environ, {
            "RUNNER_TEMP":folder, "GITHUB_SHA":"a"*40, "GITHUB_RUN_ID":"123", "GITHUB_RUN_ATTEMPT":"1"
        }):
            counts = states.aggregate({"private-origin":"PROVISORIA", "b":"REFERENCIA"},
                                      {"private-origin":"INDEFINIDA", "b":"INDEFINIDA"})
            states.record(1, counts)
            self.assertEqual(states.read_base(Path(folder), 1), counts)
            with self.assertRaisesRegex(ValueError, "STATE_CUT_COVERAGE"):
                states.require_coverage(counts, "F1")
            path = Path(folder) / "accepted2099-states-1.json"
            self.assertNotIn("private-origin", path.read_text())
            value = json.loads(path.read_text())
            value["counts"]["after"]["INDEFINIDA"] = True
            path.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError, "STATE_PUBLIC_COUNTS"):
                states.read_base(Path(folder), 1)
