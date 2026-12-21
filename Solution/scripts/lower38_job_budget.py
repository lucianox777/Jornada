"""Bind the one 20k attempt's monotonic budget to its actual hosted job start."""
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import subprocess
import time


def admit_cut(start, now, history, total_minutes=234):
    if type(total_minutes)is not int or total_minutes not in (234,330):
        raise ValueError("LOWER38_JOB_ADMISSION")
    from incremental_p5_measure import next_cut_deadline
    return (now < start + (total_minutes-15) * 60
            and next_cut_deadline(now, history, start + total_minutes * 60) is not None)


def job_budget(payload, sha, run_id, now, monotonic, total_minutes=234):
    if type(total_minutes)is not int or total_minutes not in (234,330):
        raise ValueError("LOWER38_JOB_ADMISSION")
    jobs = payload.get("jobs", [])
    if (type(payload.get("total_count")) is not int
            or payload["total_count"] != len(jobs) or len(jobs) != 1):
        raise ValueError("LOWER38_JOB_IDENTITY")
    job = jobs[0]
    if (job.get("name") != "dev-1k" or job.get("status") != "in_progress"
            or job.get("head_sha") != sha or str(job.get("run_id")) != run_id):
        raise ValueError("LOWER38_JOB_IDENTITY")
    started = datetime.fromisoformat(job["started_at"].replace("Z", "+00:00"))
    if started.utcoffset() is None or started.utcoffset().total_seconds() != 0:
        raise ValueError("LOWER38_JOB_CLOCK")
    elapsed = (now - started).total_seconds()
    if not math.isfinite(elapsed) or elapsed < 0:
        raise ValueError("LOWER38_JOB_CLOCK")
    # Round elapsed upward and reserve one extra second for clock conversion.
    origin = monotonic - math.ceil(elapsed) - 1
    # Preserve 15min for closure; allow one extra minute to enter the work step.
    minutes = math.floor(((total_minutes-15) * 60 - math.ceil(elapsed) - 1 - 60) / 60)
    if minutes < 1:
        raise ValueError("LOWER38_JOB_CLOSURE")
    return origin, minutes, started.isoformat()


def main():
    env = os.environ
    scale = env.get("JORNADA_P3_TARGET_ORDER") == "accepted-40k"
    if scale:
        from e2e_accepted2099 import verify_runtime
        verify_runtime()
    stock_candidate = False
    if env.get("JORNADA_STOCK2099") == "true":
        if env.get("JORNADA_STOCK2097") == "true":
            raise ValueError("LOWER38_JOB_ADMISSION")
        from stock2099_admission import read_admission
        try:
            read_admission(env)
        except (ValueError, OSError, KeyError, TypeError):
            raise ValueError("LOWER38_JOB_CANDIDATE_PROOF") from None
        stock_candidate = True
    elif env.get("JORNADA_STOCK2097") == "true":
        from stock2097_admission import read_admission
        read_admission(env)
        stock_candidate = True
    if not (env["GITHUB_REPOSITORY"] == "lucianox777/Jornada"
            and env["GITHUB_EVENT_NAME"] == "workflow_dispatch"
            and (stock_candidate or env["GITHUB_REF"] == "refs/heads/master"
                 and env["GITHUB_REF_PROTECTED"] == "true")
            and env["RUNNER_ENVIRONMENT"] == "github-hosted"
            and (env["JORNADA_P3_TARGET_ORDER"] == "lower38-20k" or scale)
            and env["GITHUB_ACTOR"] == env["GITHUB_TRIGGERING_ACTOR"] == env["GITHUB_REPOSITORY_OWNER"]):
        raise ValueError("LOWER38_JOB_ADMISSION")
    run_id, attempt = env["GITHUB_RUN_ID"], env["GITHUB_RUN_ATTEMPT"]
    if not run_id.isdecimal() or not attempt.isdecimal():
        raise ValueError("LOWER38_JOB_IDENTITY")
    result = subprocess.run(["gh", "api", "--hostname", "github.com",
        f"repos/lucianox777/Jornada/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100"],
        capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise ValueError("LOWER38_JOB_METADATA")
    total_minutes=330 if scale or env.get("JORNADA_STOCK2099")=="true" else 234
    origin, minutes, started = job_budget(json.loads(result.stdout), env["GITHUB_SHA"],
        run_id, datetime.now(timezone.utc), time.monotonic(),total_minutes)
    with Path(env["GITHUB_ENV"]).open("a") as target:
        target.write(f"JORNADA_P5_START={origin}\nJORNADA_P5_JOB_STARTED_AT={started}\n")
    with Path(env["GITHUB_OUTPUT"]).open("a") as target:
        target.write(f"work_minutes={minutes}\n")
    print(f"LOWER38_JOB_BUDGET total={total_minutes} closure=15 work_step={minutes}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        allowed = {"LOWER38_JOB_ADMISSION", "LOWER38_JOB_CANDIDATE_PROOF",
            "LOWER38_JOB_IDENTITY", "LOWER38_JOB_CLOCK", "LOWER38_JOB_CLOSURE", "LOWER38_JOB_METADATA"}
        code = str(error) if type(error) is ValueError and str(error) in allowed else "LOWER38_JOB_UNCLASSIFIED"
        raise SystemExit("LOWER38_JOB_BUDGET_REJECTED:" + code) from None
