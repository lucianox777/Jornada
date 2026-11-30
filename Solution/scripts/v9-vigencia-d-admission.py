#!/usr/bin/env python3
"""Verify the gates of the exact operational checkout before the one-use D cohort."""
import json
import os
from pathlib import Path
import re
import subprocess

REPO = "lucianox777/Jornada"
SCALE = "jornada-v9-phase4-scale"
CUSTODY = "jornada-v9-winner38-custody"
HOLDOUT = "v9-gold-independent-holdout-physical"
REQUIRED = {
    SCALE, "schema-inventory", "v9-experimental-fast-pr", HOLDOUT,
    "v9-worker-a2-safe-entry-canaries", "schema-consolidation-370",
    "v9-operational-model-sql-smoke", "jornada-pr-required-fast",
    "v9-test-fullschema-runasync-smoke", "v9-tf-frozen-artifact-schema-audit",
    "v9-gold-disposable-dt10-physical-preflight", "jornada-v9-dev-1k-physical",
    "jornada-v9-phase4-s4b-1k", "cluster-topology",
}
CONDITIONAL = {
    SCALE: {"six-arm-verification", "diagnostic-51835-once", "vigencia-d-once"},
    HOLDOUT: {"Gold holdout physical ${{ matrix.policy }} / ${{ matrix.order }} (NO TEST)",
              "Verify and aggregate six independent physical LocalDB results"},
}


def require(ok):
    if not ok:
        raise ValueError("D_COHORT_ADMISSION_REJECTED")


def pages(endpoint, key):
    response = subprocess.run(["gh", "api", "--paginate", "--slurp", f"repos/{REPO}/"+endpoint],
                              check=True, capture_output=True)
    return [row for page in json.loads(response.stdout) for row in page[key]]


def verify(sha, branch, runs, jobs_for):
    completed = {}
    for run in runs:
        require(run["head_sha"] == sha and run["status"] == "completed")
        workflow = Path(run["path"]).stem
        if workflow == CUSTODY and run["conclusion"] == "skipped":
            continue
        require(run["conclusion"] == "success")
        if run["event"] == "pull_request" and run["head_branch"] == branch:
            jobs = jobs_for(run)
            required = [job for job in jobs if job["name"] not in CONDITIONAL.get(workflow, set())]
            require(required and all(job["status"] == "completed" and job["conclusion"] == "success" for job in required))
            if workflow == SCALE:
                matrix = {f"scale-dev-nonpublish ({profile}, {n}, 355, clean)" for profile, n in (
                    ("diagnostic1k",1000), ("optimized1k",1000), ("optimized2k",2000), ("optimized4k",4000))}
                require(matrix | {"audit-curve","parity-1k","full10k-confirmation"} <= {job["name"] for job in required})
            require(all(job["conclusion"] in ("skipped", "success") for job in jobs))
            completed[workflow] = run["id"]
    require(REQUIRED <= completed.keys())
    return completed


def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    sha = os.environ["JORNADA_E2E_EXACT_SHA"]
    head = event["pull_request"]["head"]
    require(re.fullmatch("[0-9a-f]{40}",sha) and event["before"] == sha and event["after"] == head["sha"]
            and head["sha"] != sha and event["number"] == 1940 and event["action"] == "synchronize"
            and os.environ["GITHUB_RUN_ATTEMPT"] == "1" and os.environ["GITHUB_EVENT_NAME"] == "pull_request"
            and head["repo"]["full_name"] == os.environ["GITHUB_REPOSITORY"] == REPO
            and subprocess.check_output(["git","rev-parse","HEAD"], text=True).strip() == sha)
    runs = pages(f"actions/runs?head_sha={sha}&per_page=100","workflow_runs")
    verified = verify(sha, head["ref"], runs, lambda run: pages(
        f"actions/runs/{run['id']}/attempts/{run['run_attempt']}/jobs?per_page=100","jobs"))
    print(json.dumps(dict(operationalSha=sha, eventHead=head["sha"], event="synchronize", runAttempt=1,
                          admittedWorkflowRun=int(os.environ["GITHUB_RUN_ID"]), verified=verified),sort_keys=True))


if __name__ == "__main__":
    main()
