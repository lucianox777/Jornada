import importlib.util
import json
from pathlib import Path
import unittest
from tests.scripts import test_v9_publication_scale_curve as curves


script = Path(__file__).resolve().parents[2] / "scripts/v9-vigencia-d-collector.py"
spec = importlib.util.spec_from_file_location("collector_d", script)
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)
A = D.load("v9-vigencia-d-admission")
RUN = "00000000-0000-4000-8000-000000000001"


class CollectorTests(unittest.TestCase):
    def test_admission_requires_the_complete_green_operational_sha(self):
        sha, branch = "a"*40, "work/phase-a"
        runs = [dict(path=f".github/workflows/{name}.yml", head_sha=sha, head_branch=branch,
                     event="pull_request", status="completed", conclusion="success", id=i)
                for i,name in enumerate(sorted(A.REQUIRED),1)]
        jobs = {r["id"]:[dict(name="required",status="completed",conclusion="success")] for r in runs}
        scale = next(r for r in runs if r["path"].endswith(A.SCALE+".yml"))
        for name in ("parity-1k","audit-curve","full10k-confirmation",
                     *(f"scale-dev-nonpublish ({p}, {n}, 355, clean)" for p,n in
                       (("diagnostic1k",1000),("optimized1k",1000),("optimized2k",2000),("optimized4k",4000)))):
            jobs[scale["id"]].append(dict(name=name,status="completed",conclusion="success"))
        def verify(selected):
            return A.verify(sha, branch, selected, lambda r: jobs[r["id"]])
        self.assertEqual(set(verify(runs)), A.REQUIRED)
        for change in (dict(head_sha="b"*40), dict(status="in_progress"), dict(conclusion="failure"),
                       dict(event="workflow_dispatch"), dict(head_branch="other")):
            with self.assertRaises(ValueError):
                verify([dict(runs[0], **change),*runs[1:]])
        with self.assertRaises(ValueError):
            verify(runs[1:])
        jobs[scale["id"]][-1]["conclusion"]="skipped"
        with self.assertRaises(ValueError):
            verify(runs)
        jobs[scale["id"]].pop()
        with self.assertRaises(ValueError):
            verify(runs)

    def test_observed_only_from_published_run_and_all_origins_accounted_for(self):
        published = [dict(runId=RUN, status="PUBLICADO", origins=4)]
        rows = [dict(estado="VIGENTE_NO_RUN", origens=3), dict(estado="EVIDENCIA_INCOMPLETA", origens=1)]
        for outcome in ("success", "failure"):
            result = D.classify(published, rows, None, outcome)
            self.assertEqual((result["fullStep"], result["publication"]), (outcome, "OBSERVED"))
            self.assertEqual(result["observedOrigins"]["EVIDENCIA_INCOMPLETA"], 1)
            self.assertNotIn(RUN, json.dumps(result))
        for invalid in (rows[:1], rows+rows, [dict(estado="PRIVATE", origens=4)]):
            with self.assertRaises(ValueError):
                D.classify(published, invalid, None, "success")
        with self.assertRaises(ValueError):
            D.classify([], rows, None, "failure")

    def test_rollback_requires_positive_evidence_and_never_creates_observed_counts(self):
        failure = dict(schema="V9_51835_DIAGNOSTIC_V1", profile=D.PROFILE, population=10000,
                       seed=D.SEED, outcome="SQL_51835_REPRODUCED", publicationStage="progressive-ledger",
                       transactionCondition="SERIALIZABLE_ROLLBACK_COMPLETED",
                       sql=dict(number=51835, state=1, procedure=D.PROCEDURE))
        confirmed = D.classify([dict(runId=RUN,status="FALHOU")], None, failure, "failure")
        self.assertEqual(confirmed["rollback"], "CONFIRMED")
        self.assertIsNone(confirmed["observedOrigins"])
        self.assertEqual(confirmed["reconstruction"], "NOT_PERFORMED")
        with self.assertRaises(ValueError):
            D.classify([dict(runId=RUN,status="PUBLICADO")], None, failure, "failure")
        for other in (None, dict(failure, transactionCondition="UNAVAILABLE"),
                      dict(failure, sql=dict(number=51835,state=1,procedure="unrelated"))):
            result = D.classify(None, None, other, "failure")
            self.assertEqual(result["rollback"], "UNCONFIRMED")
            self.assertEqual(result["publication"], "UNOBSERVED")

    def test_confirm_uses_exact_seed_and_existing_gates_and_exports_only_aggregates(self):
        receipt, member, timing, extra = curves.CurveTests().full10k_evidence()
        origins = D.scale.origin_counts([dict(estado="VIGENTE_NO_RUN", origens=5)])
        receipt.update(vigenciaOrigins=origins, profile=D.PROFILE, seed=D.SEED)
        receipt["identityFdr"].update(FalseAccepted=1, TotalAccepted=1000, privatePerson="PRIVATE_MARKER")
        receipt["phaseAIdentityAcceptance"].update(falseFusedGoldIdentities=1, classifiedFusedGoldIdentities=1)
        runner = dict(runId=RUN,status="PUBLICADO",eligible=receipt["eligible"],evaluated=receipt["eligible"],
                      winnerSha256=D.curve.WINNER)
        args = ([dict(runId=RUN)], origins, receipt, runner, member, extra, timing, "a"*40)
        actual = D.confirmation(*args)
        self.assertEqual(actual["status"], "ESCALATED_DENSITY_INCREASE")
        self.assertFalse(actual["candidatePeople"]["seed355ExceptionApplied"])
        self.assertEqual(actual["identity"]["FalseAccepted"], 1)
        self.assertNotIn("PRIVATE_MARKER", json.dumps(actual))
        for field, value in (("seed", 355), ("vigenciaOrigins", {}), ("identityCensusStatus", "FAIL")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                D.confirmation(*args[:2],dict(receipt, **{field:value}),*args[3:])


if __name__ == "__main__":
    unittest.main()
