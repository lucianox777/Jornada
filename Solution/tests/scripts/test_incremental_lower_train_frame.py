import gzip
import json
import sys
import tempfile
import zipfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_lower_train_frame import collect, collect_trajectory
from v9_corpus_parity import file_digest


class LowerTrainFrameTests(unittest.TestCase):
    def fixture(self):
        snapshot = dict(cut=1,run="R",keys=[dict(feature="F",value="V",person="U")],
                        sources=[dict(id=1,passes=[dict(PassId="P",Clauses=[dict(Feature="F",Values=["V"])])])],
                        origins={"U":[{"Observations":[{"ObservationId":7}]}]})
        rank = dict(run="R",cut=1,sources=[dict(source=1,candidates=["U"])],
                    gold=[dict(source=1,person="U",record=7,posterior="0.0999998")])
        post = dict(versions=[dict(gestor="G",origem=o,versao=1,ordinal=1,probeId=i) for i,o in enumerate(["b","a"])],
                    decisions=[dict(gestor="G",origem="a",versao=1,ordinal=1,status="NAO_RESOLVIDO",
                                    motivo="ABAIXO_T_LINKAGE",firstUuid="U",score_melhor="0.09999980")])
        return snapshot,rank,{"u":["other"]},post,{("G","a"):"new",("G","b"):"other"}

    def test_exact_posterior_and_all_new_origins(self):
        admitted=set()
        rows,census,admissions=collect(1,*self.fixture(),"S","TRAIN",admitted)
        self.assertEqual(2, len(admissions))
        self.assertEqual(1, sum(a["representedBefore"] for a in admissions))
        self.assertEqual("0.0999998",rows[0]["score"])
        self.assertFalse(rows[0]["representedBefore"])
        self.assertEqual({"newOrigins":2,"withDecision":1,"representedBefore":1},census)
        self.assertEqual(([],dict(newOrigins=0,withDecision=0,representedBefore=0), []),
                         collect(1,*self.fixture(),"S","TRAIN",admitted))

    def test_resolved_decision_preserves_null_reason(self):
        fixture = self.fixture()
        decision = fixture[3]["decisions"][0]
        del decision["motivo"]
        with self.assertRaisesRegex(ValueError, "MISSING_REASON"):
            collect(1, *fixture, "S", "TRAIN", set())
        decision.update(status="RESOLVIDO", resolvedUuid="U")
        rows, _, _ = collect(1, *fixture, "S", "TRAIN", set())
        self.assertIsNone(rows[0]["reason"])
        self.assertEqual("U", rows[0]["resolved"])

    def test_private_trajectory_binds_packages_truth_and_runner(self):
        pre, rank, before, post, truth = self.fixture()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / "round-2"
            folder.mkdir()
            (root / "packages").mkdir()
            package = root / "packages" / "sample.zip"
            with zipfile.ZipFile(package, "w") as archive:
                archive.writestr("manifest.json", '{"codigoSistemaOrigem":"S"}')
            cut = dict(ordinal=1, manager="G", file=package.name, sha=file_digest(package),
                       origins={code: base for (_, code), base in truth.items()})
            with gzip.open(folder / "pre-decision-1.json.gz", "wt") as stream:
                json.dump(pre, stream)
            with gzip.open(root / "post-1.json.gz", "wt") as stream:
                json.dump(dict(rows=post, prelinks=before), stream)
            rank["delivery"] = "D"
            (folder / "rank-1.json").write_text(json.dumps(rank))
            binding = folder / "p5-runner-1.json"
            binding.write_text(json.dumps(dict(cut=1, run="R", delivery="D")))
            bases = dict.fromkeys(truth.values(), "TRAIN")
            frame = collect_trajectory(root, [cut], bases, "TRAIN")
            self.assertEqual((2, 1, 2), tuple(len(frame[k]) for k in ("bases", "rows", "admissions")))
            with self.assertRaisesRegex(ValueError, "POPULATION"):
                collect_trajectory(root, [cut], {"new": "TRAIN", "other": "TEST"}, "TRAIN")
            binding.write_text(json.dumps(dict(cut=1, run="R", delivery="other")))
            with self.assertRaisesRegex(ValueError, "RUN"):
                collect_trajectory(root, [cut], bases, "TRAIN")
            with self.assertRaisesRegex(ValueError, "PACKAGE"):
                collect_trajectory(root, [dict(cut, sha="0"*64)], bases, "TRAIN")

    def test_wrong_persisted_score_rejects_cut_without_advancing_admissions(self):
        fixture=self.fixture()
        fixture[3]["decisions"][0]["score_melhor"]="0.10000000"
        admitted=set()
        with self.assertRaisesRegex(ValueError,"POSTERIOR"):
            collect(1,*fixture,"S","TRAIN",admitted)
        self.assertFalse(admitted)

    def test_ranked_candidate_without_scored_observation_rejects_lower(self):
        snapshot, rank, *rest = self.fixture()
        snapshot["keys"].append(dict(feature="F", value="V", person="V2"))
        snapshot["origins"]["V2"] = [{"Observations": [{"ObservationId": 8}]}]
        rank["sources"][0]["candidates"].append("V2")
        with self.assertRaisesRegex(ValueError, "INCOMPLETE_SCORED_FRAME"):
            collect(1, snapshot, rank, *rest, "S", "TRAIN", set())
