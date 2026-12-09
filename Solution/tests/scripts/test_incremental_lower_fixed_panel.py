import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_lower_fixed_panel import reconcile
from incremental_p5_corpus import WINNER


class FixedPanelCensusTests(unittest.TestCase):
    def test_anchored_arrival_and_zero_origin_base_remain_in_the_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "round-2"
            evaluator = root / "panel-evaluator"
            folder.mkdir()
            evaluator.mkdir()
            def store(path, data):
                path.write_text(json.dumps(data))
            store(evaluator/"queries.json", [dict(token="q",hasCpf=False,manager="SMS",mother=None,birth=None),
                                              dict(token="p",hasCpf=True,manager="SMADS",mother="M",birth="2000-01-01")])
            store(evaluator/"prelinks.json", {"target":["resident"]})
            store(folder/"p5-runner-10.json", dict(run="r",cut=10))
            cost = dict(contextRows=2, queries=1, fullBatches=1, physicalEdges=2,
                        isolatedRows=1, isolatedEdges=0, graphSeconds=1, goldSeconds=2,
                        isolatedSeconds=3, fullSeconds=4)
            decision = dict(token="q", status="NAO_RESOLVIDO", reason="ABAIXO_T_LINKAGE", best="candidate",
                            score="0.04", second=None, secondScore=None, margin=None, resolved=None,
                            count=1, passAvailable=True, frameSha256="1"*64, evidenceSha256="2"*64)
            contents = (evaluator/"queries.json").read_bytes()
            (folder/"lower38-inputs.json").write_bytes(contents)
            raw = dict(winner=WINNER, run="r", decisions=[decision], cost=cost,
                       inputSha256=hashlib.sha256(contents).hexdigest())
            store(folder/"lower38-results.json", raw)
            args = (root, [dict(origins={"old":"resident"})], ["resident","fresh","zero"],
                    {"p":"resident","q":"fresh"}, dict(bases=3,origins=2))
            for bad in ([], [decision, decision], [dict(decision,token="p")]):
                store(folder/"lower38-results.json", {**raw, "decisions":bad})
                with self.assertRaisesRegex(ValueError, "ORIGIN_CENSUS"):
                    reconcile(*args)
            store(folder/"lower38-results.json", raw)
            (folder/"lower38-inputs.json").write_bytes(contents + b" ")
            with self.assertRaisesRegex(ValueError, "INPUT_DRIFT"):
                reconcile(*args)
            (folder/"lower38-inputs.json").write_bytes(contents)
            result = reconcile(*args)
            self.assertEqual(result["census"], dict(newOrigins=2,withDecision=1,representedBefore=1))
            private = json.loads((evaluator/"frame.json").read_bytes())
            self.assertEqual(len(private["bases"]), 3)
            self.assertEqual(len(private["admissions"]), 2)
            self.assertFalse(private["rows"][0]["representedBefore"])
            self.assertEqual(set(result), {"census","cost","profile","byManager"})
