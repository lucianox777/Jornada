"""Small, prospective engineering rehearsal of the fixed panel in winner custody."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import time

from incremental_lower_fixed_panel import prepare, reconcile
from incremental_p5_corpus import RUNTIME, WINNER
from incremental_p5_measure import require, save


def main():
    os.umask(0o077)
    os.chdir(Path(__file__).resolve().parents[1])
    env = os.environ
    root = Path(env["JORNADA_V9_E2E_PRIVATE_ROOT"])
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    started = float(env["JORNADA_P5_START"])
    require(env["GITHUB_ACTIONS"] == "true" and env["RUNNER_ENVIRONMENT"] == "github-hosted"
            and env["GITHUB_REPOSITORY"] == "lucianox777/Jornada" and env["GITHUB_REF"] == "refs/heads/master"
            and env["GITHUB_REF_PROTECTED"] == "true" and env["GITHUB_EVENT_NAME"] == "workflow_dispatch"
            and sha == env["GITHUB_SHA"] == env["GITHUB_WORKFLOW_SHA"]
            and env["JORNADA_P3_TARGET_ORDER"] == "lower38-small"
            and root.resolve() == root and root.parent == Path(env["RUNNER_TEMP"])
            and root.name.startswith("winner38.") and root.stat().st_mode & 0o077 == 0
            and subprocess.check_output(["git","rev-parse","HEAD:Solution/src"],text=True).strip() == RUNTIME
            and json.loads((root/"selection/winner-pin-receipt.json").read_bytes())["winnerSha256"] == WINNER,
            "LOWER38_PANEL_CUSTODY")
    require(0 <= time.monotonic() - started < 15 * 60, "LOWER38_PANEL_PREPARATION")
    destination = root.parent / "lower38-panel.json"
    receipt = dict(schema="LOWER38_PANEL_REHEARSAL_V1", sha=sha, runtime=RUNTIME, winner=WINNER,
                   seed=31709, run=env["GITHUB_RUN_ID"], attempt=env["GITHUB_RUN_ATTEMPT"],
                   partition="TRAIN", acceptanceEvaluated=False, stateDisposition="discard", stop="PREPARING")
    save(receipt, destination)
    try:
        source = runpy.run_path("scripts/e2e-http-cohort-driver.py")["generate_waves"](root, 31709, people=160)
        fixture = root / "fixture"
        runpy.run_path("scripts/v9_prepare_cadastral_corpus.py")["materialize"](source, fixture)
        sampler = Path("tests/Jornada.Tests/bin/Release/net10.0/Jornada.Tests.dll").resolve()
        cuts, bases, labels, profile, seal = prepare(fixture, root, seed=31709, partition="TRAIN", small=True,
                                                    probe=sampler)
        receipt.update(stop="SEALED", sealSha256=seal)
        save(receipt, destination)
        progress = dict(seed=31709, cuts=[], observedPeople=0, verifiedPeople=0, _start=started, stop="SEALED")
        os.environ["JORNADA_LOCAL_ORDER"] = "B"
        runpy.run_path("scripts/incremental-local-first-cut.py")["rehearse"](root, pilot=(
            "lower38-small", cuts, progress, root / "stock-progress.json", started + 49 * 60))
        require(progress["stop"] == "LOWER38_PANEL" and len(progress["cuts"]) == 10
                and progress["verifiedPeople"] == cuts[-1]["completePeople"], "LOWER38_PANEL_STOCK")
        receipt.update(reconcile(root, cuts, bases, labels, profile))
        receipt.update(stop="ENGINEERING_COMPLETE", stockCutSeconds=[c["seconds"] for c in progress["cuts"]])
    finally:
        receipt["elapsedSeconds"] = round(time.monotonic() - started, 3)
        save(receipt, destination)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        code = str(exc)
        raise SystemExit(code if code.startswith(("LOWER38_", "P5_")) and code.replace("_","").isalnum()
                         else "LOWER38_PANEL_FAILED") from None
