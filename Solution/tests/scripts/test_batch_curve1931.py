"""Offline controls for the disposable calibrator observer, no holdout access."""
import hashlib
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/Scale1931"
sys.path.insert(0, str(TOOL))
import instrument


class BatchCurve(unittest.TestCase):
    def test_accepted_silver_overlay_and_off_identity(self):
        src = ROOT / instrument.runner.SILVER
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            instrument.write(out)
            rendered = (out / src.name).read_text()
            self.assertIn('partition == "DEV" && BatchCapture.G4 && ExperimentalG4.Excludes', rendered)
            self.assertLess(rendered.index("snapshot.RankPreview("), rendered.index("if (Veto(edge.A"))
            self.assertLess(rendered.index("if (Veto(edge.A"), rendered.index("BuildDev(rows"))
            self.assertLess(rendered.index(".Where(r => !Veto"), rendered.index(".GroupBy(x => inferred"))
            self.assertIn("bool g4 = false", (TOOL / "Batch.cs").read_text())
            self.assertEqual(hashlib.sha256((ROOT / "tests/lower38/ExperimentalG4.cs").read_bytes()).hexdigest(),
                             "270fd1bd6d5bc500e44200022e2bb7cb133d795402d47353720870ea3a4a7e51")
            self.assertNotIn("ReplayTest(", (TOOL / "Batch.cs").read_text())
            self.assertNotIn("G4C", rendered)

    def test_matrix(self):
        workflow = (ROOT.parent / ".github/workflows/v9-batch-curve-1931.yml").read_text()
        cells = re.findall(r"- \{size: (\d+), seed: (\d+)\}", workflow)
        self.assertEqual(cells, [(str(size), str(2026122700 + 2*i + j))
                                 for i, size in enumerate([25000, 50000, 100000, 200000, 400000])
                                 for j in range(2)])
        self.assertTrue(all(int(seed) not in {42, 20261112001, 14500143065858666433} for _, seed in cells))
        self.assertIn("fail-fast: false", workflow)
        self.assertIn("retention-days: 90", workflow)
        self.assertIn('test "$EXACT_SHA" = "$GITHUB_SHA"', workflow)
        script = (TOOL / "run.sh").read_text()
        self.assertIn("--train-percent 0 --validation-percent 100 --test-percent 0", script)
        self.assertIn("measure SP_DECADE_TWINS_V1 --g4", script)
        self.assertIn("25000|100000|400000) measure demographic-primary ||", script)
        self.assertNotIn("Linkage.Runner", script)
