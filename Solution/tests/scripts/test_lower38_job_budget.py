"""Real job metadata and simulated clocks; no scientific inputs or private package."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from lower38_job_budget import admit_cut, job_budget, main


class JobBudgetTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 12, 12, tzinfo=timezone.utc)
        self.payload = dict(total_count=1, jobs=[dict(name="dev-1k", status="in_progress",
            head_sha="a" * 40, run_id=123, started_at="2026-12-12T11:50:00Z")])

    def budget(self, payload=None):
        return job_budget(self.payload if payload is None else payload, "a" * 40, "123", self.now, 10000)

    def test_actual_job_start_includes_preparation(self):
        origin, minutes, started = self.budget()
        self.assertEqual(origin, 9399)
        self.assertEqual(minutes, 207)
        self.assertEqual(started, "2026-12-12T11:50:00+00:00")
        self.assertLessEqual(10000 + 60 + minutes * 60, origin + 219 * 60)

    def test_metadata_for_wrong_job_sha_run_or_status_is_rejected(self):
        for key, value in (("name", "other"), ("status", "completed"),
                           ("head_sha", "b" * 40), ("run_id", 124)):
            bad = deepcopy(self.payload)
            bad["jobs"][0][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "IDENTITY"):
                self.budget(bad)

    def test_incomplete_or_ambiguous_job_listing_is_rejected(self):
        for count, jobs in ((2, self.payload["jobs"]), (True, self.payload["jobs"]),
                            (0, []), (2, self.payload["jobs"] * 2)):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "IDENTITY"):
                self.budget(dict(total_count=count, jobs=jobs))

    def test_future_or_naive_clock_is_rejected(self):
        for stamp in ("2026-12-12T12:00:01Z", "2026-12-12T11:50:00"):
            bad = deepcopy(self.payload)
            bad["jobs"][0]["started_at"] = stamp
            with self.subTest(stamp=stamp), self.assertRaisesRegex(ValueError, "CLOCK"):
                self.budget(bad)

    def test_expired_work_step_is_rejected_before_scientific_work(self):
        self.now += timedelta(minutes=208)
        with self.assertRaisesRegex(ValueError, "CLOSURE"):
            self.budget()

    def test_closure_is_reserved_once_and_exact_boundary_is_rejected(self):
        # Minute 190 can admit a 20-minute delivery and leave 24 minutes.
        self.assertTrue(admit_cut(0, 190 * 60, []))
        self.assertFalse(admit_cut(0, 199 * 60, []))
        self.assertFalse(admit_cut(0, 219 * 60, []))

    def test_reference_history_is_conservative_for_the_next_arm(self):
        history = [30 * 60]
        self.assertTrue(admit_cut(0, 180 * 60, history))
        self.assertFalse(admit_cut(0, 182 * 60, history))
        self.assertTrue(admit_cut(0, 182 * 60, []))

    def test_entrypoint_binds_only_current_attempt_and_writes_both_outputs(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as temp:
            env = dict(GITHUB_REPOSITORY="lucianox777/Jornada", GITHUB_EVENT_NAME="workflow_dispatch",
                GITHUB_REF="refs/heads/master", GITHUB_REF_PROTECTED="true", RUNNER_ENVIRONMENT="github-hosted",
                JORNADA_P3_TARGET_ORDER="lower38-20k", GITHUB_ACTOR="owner", GITHUB_TRIGGERING_ACTOR="owner",
                GITHUB_REPOSITORY_OWNER="owner", GITHUB_RUN_ID="123", GITHUB_RUN_ATTEMPT="1",
                GITHUB_SHA="a" * 40, GITHUB_ENV=temp + "/env", GITHUB_OUTPUT=temp + "/output")
            with patch.dict(os.environ, env), patch("lower38_job_budget.subprocess.run",
                    return_value=SimpleNamespace(returncode=0, stdout=json.dumps(self.payload))) as api, \
                    patch("lower38_job_budget.datetime", wraps=datetime) as clock, \
                    patch("lower38_job_budget.time.monotonic", return_value=10000):
                clock.now.return_value = self.now
                main()
            self.assertIn("/123/attempts/1/jobs?per_page=100", api.call_args.args[0][-1])
            self.assertIn("JORNADA_P5_JOB_STARTED_AT=2026-12-12T11:50:00+00:00", Path(env["GITHUB_ENV"]).read_text())
            self.assertRegex(Path(env["GITHUB_OUTPUT"]).read_text(), r"^work_minutes=\d+\n$")

    def test_PO_330min_budget_keeps_closure_and_rejects_unapproved_totals(self):
        from lower38_job_budget import job_budget,admit_cut
        old=job_budget(self.payload,'a'*40,'123',self.now,10000)
        new=job_budget(self.payload,'a'*40,'123',self.now,10000,330)
        self.assertEqual(old[0],new[0]);self.assertEqual(new[1]-old[1],96)
        self.assertTrue(admit_cut(0,280*60,[60],330));self.assertFalse(admit_cut(0,280*60,[60]))
        self.assertFalse(admit_cut(0,315*60,[60],330))
        for total in (True,360,331,0,-1):
            with self.subTest(total=total),self.assertRaises(ValueError):admit_cut(0,0,[],total)

    def test_stock2099_uses_its_own_proof_and_PO_330min_window_with_same_job_clock(self):
        from types import SimpleNamespace
        import stock2099_admission as admission
        with tempfile.TemporaryDirectory() as temp:
            env = dict(GITHUB_REPOSITORY=admission.REPOSITORY,GITHUB_EVENT_NAME="workflow_dispatch",
                GITHUB_REF="refs/heads/"+admission.BRANCH,GITHUB_REF_PROTECTED="false",
                GITHUB_WORKFLOW_SHA="a"*40,RUNNER_ENVIRONMENT="github-hosted",
                JORNADA_STOCK2099="true",JORNADA_STOCK2097="false",
                JORNADA_P3_TARGET_ORDER="lower38-20k",GITHUB_ACTOR="lucianox777",
                GITHUB_TRIGGERING_ACTOR="lucianox777",GITHUB_REPOSITORY_OWNER="lucianox777",
                GITHUB_RUN_ID="123",GITHUB_RUN_ATTEMPT="1",GITHUB_SHA="a"*40,
                RUNNER_TEMP=temp,GITHUB_ENV=temp+"/env",GITHUB_OUTPUT=temp+"/output")
            proof=dict(schema="STOCK2099_CANDIDATE_ADMISSION_V1",repository=admission.REPOSITORY,
                sha="a"*40,branch=admission.BRANCH,pr=2100,sourceBodySha256=admission.SOURCE_BODY_SHA256,
                comments=admission.COMMENT_HASHES,run="123",attempt="1")
            file=Path(temp)/"stock2099-admission.json"
            file.write_text(json.dumps(proof));file.chmod(0o600)
            with patch.dict(os.environ,env,clear=True), patch("lower38_job_budget.subprocess.run",
                    return_value=SimpleNamespace(returncode=0,stdout=json.dumps(self.payload))) as api, \
                    patch("lower38_job_budget.datetime",wraps=datetime) as clock, \
                    patch("lower38_job_budget.time.monotonic",return_value=10000):
                clock.now.return_value=self.now
                main()
                self.assertIn("work_minutes=303",Path(env["GITHUB_OUTPUT"]).read_text())
                self.assertIn("JORNADA_P5_START=9399",Path(env["GITHUB_ENV"]).read_text())
                api.reset_mock()
                for key,value in (("run","124"),("attempt","2"),("sha","b"*40)):
                    bad={**proof,key:value};file.write_text(json.dumps(bad))
                    with self.subTest(key=key),self.assertRaises(ValueError):main()
                    api.assert_not_called()
                file.write_text(json.dumps(proof));file.chmod(0o644)
                with self.assertRaises(ValueError):main()
                api.assert_not_called()
                file.chmod(0o600);file.unlink()
                with self.assertRaises(ValueError):main()
                api.assert_not_called()
                os.environ["JORNADA_STOCK2097"]="true"
                with self.assertRaises(ValueError):main()
                api.assert_not_called()


if __name__ == "__main__":
    unittest.main()
