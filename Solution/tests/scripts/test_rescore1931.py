"""Structural checks for reproducible offline diagnostics, without evaluating the grid."""
import hashlib
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/Rescore1931"
WORKFLOW = (ROOT.parent / ".github/workflows/v9-rescore-1931.yml").read_text()


class RescoreContract(unittest.TestCase):
    def test_pinned_release(self):
        pins = (TOOL / "inputs.sha256").read_bytes()
        self.assertEqual(hashlib.sha256(pins).hexdigest(), "28ffb27cddb9f8f311b4f54053bd74c2a26782742bfaa280aeea2a9f60c34654")
        rows = [line.split() for line in pins.decode().splitlines()]
        self.assertEqual(len(rows), 10)
        self.assertEqual({k for _, k in rows},
                         {f"batch-{25000 << (i // 2)}-{2026122700+i}.zip" for i in range(10)})
        script = (TOOL / "run.sh").read_text()
        self.assertLess(script.index("sha256sum --check -"), script.index("unzip -q"))
        self.assertIn("dados-sinteticos-52206547812/", script)
        self.assertIn("--train-percent 0 --validation-percent 100 --test-percent 0",
                      (TOOL / "observations.sh").read_text())
        for f in TOOL.glob("*.sh"):
            subprocess.run(["bash", "-n", str(f)], check=True)

    def test_freeze_before_confirmation(self):
        self.assertIn("needs: select", WORKFLOW)
        self.assertIn("suffix: [0, 1, 2, 3, 4, 5, 6, 7, 9]", WORKFLOW)
        self.assertIn("bash tools/Rescore1931/run.sh 8", WORKFLOW)
        self.assertIn("contents: read", WORKFLOW)
        self.assertIn('test "$EXACT_SHA" = "$GITHUB_SHA"', WORKFLOW)
        self.assertEqual(WORKFLOW.count('test "$GITHUB_RUN_ATTEMPT" = 1'), 2)
        self.assertNotIn("Linkage.Runner", WORKFLOW)
        self.assertNotIn("Linkage.Parameters.Worker", WORKFLOW)
        self.assertNotIn("push:", WORKFLOW)
        self.assertIn("workflow_dispatch:", WORKFLOW)
