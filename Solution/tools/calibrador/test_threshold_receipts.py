"""Targeted reproduction with the original VALIDATION aggregate and plan, without TEST."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "docs/evidence/V9_Limiar_Inferior_38"
if __name__ == "__main__":
    WORKER, VALIDATION = sys.argv[1:]
    del sys.argv[1:]


@unittest.skipUnless(__name__ == "__main__", "requires explicit frozen VALIDATION receipt and worker")
class ThresholdReceipts(unittest.TestCase):
    def read_report(self, *parameters, validation=None):
        command = ["dotnet", WORKER, "--v9-calibrator-thresholds", validation or VALIDATION,
                   EVIDENCE / "train.json", *parameters]
        return json.loads(subprocess.check_output(command))

    def test_historical_selection_digest_and_exact_receipts(self):
        expected = json.loads((EVIDENCE / "calibrator-thresholds-v1.json").read_bytes())
        self.assertEqual(self.read_report(), expected)

    def test_unmeasured_thresholds_never_borrow_metrics(self):
        report = self.read_report(".93", ".055", ".01", ".05")
        for metric in ("fdr", "for"):
            check = report[metric]["check"]
            self.assertEqual(check["status"], "NÃO AVALIADO")
            self.assertIsNone(check["upperBound"])
        self.assertFalse(report["matchesWinnerUpper"])

    def test_different_upper_alone_invalidates_train_verification(self):
        report = self.read_report(".93", ".05", ".01", ".05")
        self.assertEqual(report["for"]["check"]["status"], "NÃO AVALIADO")
        self.assertIsNone(report["for"]["check"]["upperBound"])

    def test_tolerances_verify_without_reselection(self):
        report = self.read_report(".95", ".05", ".001", ".01")
        self.assertEqual(report["winnerSha256"], self.read_report()["winnerSha256"])
        for metric in ("fdr", "for"):
            self.assertEqual(report[metric]["check"]["status"], "REPROVADO")

    def test_corrupt_validation_preserves_separate_train_result(self):
        with tempfile.NamedTemporaryFile() as fake:
            fake.write(b"{}")
            fake.flush()
            report = self.read_report(validation=fake.name)
        self.assertEqual(report["fdr"]["check"]["status"], "ERRO")
        self.assertEqual(report["for"]["check"]["status"], "NÃO AVALIADO")


if __name__ == "__main__":
    unittest.main()
