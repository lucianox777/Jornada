import importlib.util
from pathlib import Path
import subprocess
import unittest


spec = importlib.util.spec_from_file_location("incremental", Path(__file__).resolve().parents[2] /
                                             "scripts/v9-incremental-repeat.py")
incremental = importlib.util.module_from_spec(spec)
spec.loader.exec_module(incremental)


def interval(clock, start, end=None, semantics="VERSIONED_ALIAS"):
    return {"gold": [{"personUuid": "p", "clockUtc": clock}],
            "versions": [{"currentUuid": "p", "sourceUtc": "2024", "estado": "RESOLVIDO"},
                         {"currentUuid": "p", "sourceUtc": "2026", "estado": "RESOLVIDO"}],
            "deliveries": [{"referenceUtc": "2025"}],
            "index": [{"personUuid": "p", "semantica_temporal": semantics,
                       "startUtc": start, "vigencia_inicio": start, "endUtc": end, "vigencia_fim": end}]}


class IncrementalReceiptTests(unittest.TestCase):
    def test_only_proven_clock_maps_to_its_original_cut(self):
        clocks = {}
        for ordinal, clock, expected in [(1, "2025", 1), (2, "2025", 1), (3, "2027", 3)]:
            rows = interval(clock, clock, semantics="STABLE_IDENTITY_DATUM")
            incremental.temporal_state(rows, clocks, ordinal)
            lower = rows["index"][0]["vigencia_inicio"]
            self.assertEqual((expected, clock == "2025", 1 if clock == "2025" else 3),
                             (lower["goldCut"], lower["equalsSource"], lower["sourceRank"]))
            self.assertIsNone(rows["index"][0]["vigencia_fim"])

    def test_alias_keeps_business_tie_and_closed_endpoints(self):
        for clock, start, end in [("2024", "2024", None), ("2027", "2024", "2026")]:
            rows = interval(clock, start, end)
            incremental.temporal_state(rows, {}, 1)
            self.assertEqual((start, end), (rows["index"][0]["vigencia_inicio"], rows["index"][0]["vigencia_fim"]))

    def test_alias_with_no_source_instant_must_match_current_clock(self):
        rows = interval("2023", "2023")
        incremental.temporal_state(rows, {}, 2)
        self.assertEqual(rows["index"][0]["vigencia_inicio"]["goldCut"], 2)
        for rows in [interval("2027", "2023"), interval("2027", "2024", "2027"),
                     interval("2023", "2024"), interval("2027", "2024", semantics="STABLE_IDENTITY_DATUM")]:
            with self.assertRaises(ValueError):
                incremental.temporal_state(rows, {}, 2)

    def test_sqlcmd_diagnostics_only_expose_exit_and_numeric_header(self):
        for output, expected in [("Msg 468, Level 16, State 9, Server private\nprivate", " msg=468 level=16 state=9"),
                                 ("private connection error", "")]:
            failed = subprocess.CompletedProcess([], 1, stdout="", stderr=output)
            with self.assertRaises(ValueError) as err:
                incremental.http.check_sql_result(failed, "SQL_FAILED")
            self.assertEqual(str(err.exception), "SQL_FAILED exit=1" + expected)
