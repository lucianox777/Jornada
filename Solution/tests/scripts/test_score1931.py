import copy
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("receipt", ROOT / "Solution/tools/Score1931/receipt.py")
receipt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(receipt)


class ScoreReceipt(unittest.TestCase):
    def test_closed_shape(self):
        d = dict(control=False, result=dict(prior=-1, shifts=[2, 1, 0, -1],
                                           rows=[[0] * 11 for _ in range(256)]))
        receipt.guard(d)
        for mutate in (lambda x: x.update(payload="private"), lambda x: x.update(control=True),
                       lambda x: x["result"]["rows"].pop(),
                       lambda x: x["result"]["rows"][0].__setitem__(1, True),
                       lambda x: x["result"]["rows"][0].__setitem__(6, 3),
                       lambda x: x["result"]["rows"][0].__setitem__(0, "name"),
                       lambda x: x["result"]["rows"][7].__setitem__(1, 15),
                       lambda x: x["result"].update(term="forbidden")):
            bad = copy.deepcopy(d)
            mutate(bad)
            with self.assertRaises(ValueError):
                receipt.guard(bad)

    def test_isolation(self):
        text = (ROOT / ".github/workflows/jornada-v9-winner38-custody.yml").read_text()
        job = text.split("  score1931:\n")[1].split("  microprofile:\n")[0]
        for token in ("github.ref_protected", "github.ref == 'refs/heads/master'",
                      "github.actor == github.repository_owner", "github.triggering_actor == github.repository_owner",
                      "github.run_attempt == 1", "inputs.operation == 'score1931'", "timeout-minutes: 15",
                      "if: always()", "if: success()", "v9-winner38-custody.py runner",
                      "path: ${{ runner.temp }}/score1931.json", "actions: read", "contents: read"):
            self.assertIn(token, job)
        self.assertLess(job.index("receipt.py"), job.index("rm -rf"))
        self.assertLess(job.index("test ! -e"), job.index("upload-artifact"))
        self.assertEqual(job.count("upload-artifact@"), 1)
        for token in ("write", "dotnet run", "Jornada.Linkage.Runner/", "Jornada.Linkage.Parameters.Worker/"):
            self.assertNotIn(token, job.replace("overwrite: false", ""))
        source = (ROOT / "Solution/tools/Score1931/Program.cs").read_text()
        self.assertIn("CalculateCompositeNominalV9PreviewWithBreakdown", source)
        for token in ("ResolvePreview", "RankPreview", "RunAsync", "Fit(", "ScoreControlledDevCohort"):
            self.assertNotIn(token, source)
