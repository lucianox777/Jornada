"""Capture the predeclared fixed panel in the protected winner custody job."""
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
    mode = env["JORNADA_P3_TARGET_ORDER"]
    require(mode in ("lower38-small", "lower38-train"), "LOWER38_PANEL_MODE")
    small = mode == "lower38-small"
    seed, population, budget = (31709, 160, 50) if small else (61709, 80000, 122)
    started = float(env["JORNADA_P5_START"])
    require(env["GITHUB_ACTIONS"] == "true" and env["RUNNER_ENVIRONMENT"] == "github-hosted"
            and env["GITHUB_REPOSITORY"] == "lucianox777/Jornada" and env["GITHUB_REF"] == "refs/heads/master"
            and env["GITHUB_REF_PROTECTED"] == "true" and env["GITHUB_EVENT_NAME"] == "workflow_dispatch"
            and sha == env["GITHUB_SHA"] == env["GITHUB_WORKFLOW_SHA"]
            and root.resolve() == root and root.parent == Path(env["RUNNER_TEMP"])
            and root.name.startswith("winner38.") and root.stat().st_mode & 0o077 == 0
            and subprocess.check_output(["git","rev-parse","HEAD:Solution/src"],text=True).strip() == RUNTIME
            and json.loads((root/"selection/winner-pin-receipt.json").read_bytes())["winnerSha256"] == WINNER,
            "LOWER38_PANEL_CUSTODY")
    require(0 <= time.monotonic() - started < 15 * 60, "LOWER38_PANEL_PREPARATION")
    destination = root.parent / "lower38-panel.json"
    receipt = dict(schema="LOWER38_PANEL_REHEARSAL_V1" if small else "LOWER38_TRAIN_SELECTION_V1", sha=sha, runtime=RUNTIME, winner=WINNER,
                   seed=seed, run=env["GITHUB_RUN_ID"], attempt=env["GITHUB_RUN_ATTEMPT"],
                   partition="TRAIN", acceptanceEvaluated=False, stateDisposition="discard", stop="PREPARING")
    save(receipt, destination)
    try:
        source = runpy.run_path("scripts/e2e-http-cohort-driver.py")["generate_waves"](root, seed, people=population)
        fixture = root / "fixture"
        runpy.run_path("scripts/v9_prepare_cadastral_corpus.py")["materialize"](source, fixture)
        sampler = Path("tests/Jornada.Tests/bin/Release/net10.0/Jornada.Tests.dll").resolve()
        cuts, bases, labels, profile, seal = prepare(fixture, root, seed=seed, partition="TRAIN", small=small,
                                                    probe=sampler)
        receipt.update(stop="SEALED", sealSha256=seal)
        save(receipt, destination)
        progress = dict(seed=seed, cuts=[], observedPeople=0, verifiedPeople=0, _start=started, stop="SEALED")
        os.environ["JORNADA_LOCAL_ORDER"] = "B"
        runpy.run_path("scripts/incremental-local-first-cut.py")["rehearse"](root, pilot=(
            mode, cuts, progress, root / "stock-progress.json", started + (budget - 1) * 60))
        require(progress["stop"] == "LOWER38_PANEL" and len(progress["cuts"]) == 10
                and progress["verifiedPeople"] == cuts[-1]["completePeople"], "LOWER38_PANEL_STOCK")
        receipt.update(reconcile(root, cuts, bases, labels, profile))
        receipt.update(stop="NATIVE_PARITY_COMPLETE", firstAdmissions=progress["firstAdmissions"],
                       stockCutSeconds=[c["seconds"] for c in progress["cuts"]])
        save(receipt, destination)
        if small:
            receipt["stop"] = "ENGINEERING_COMPLETE"
            return
        require(len(bases) == 12000 and cuts[7]["stock"] == 10000 and len(receipt["byManager"]) == 4
                and sum(profile["alreadyAdmittedPerManager"].values()) + len(labels) == profile["potentialOrigins"]
                and sum(n for n in profile["originsPerBase"].values()) == len(bases)
                and all(0 <= count <= 4 for count in profile["originsPerBase"]), "LOWER38_TRAIN_DESIGN")
        if receipt["census"]["representedBefore"] in (0, len(labels)):
            receipt["stop"] = "INSUFFICIENT_STOCK_SUPPORT"
            return
        evaluator = Path("tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll")
        subprocess.run(["dotnet", str(evaluator), "lower38-evaluate", "TRAIN"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        result = json.loads((root/"panel-evaluator/evaluation.json").read_bytes())
        require(result["partition"] == "TRAIN" and result["bases"] == 12000 and result["cap"] == 4
                and result["configurations"] == 94 and result["alpha"] == .05
                and result["iidValidated"] is False and result["operationallyCertified"] is False,
                "LOWER38_TRAIN_RECEIPT")
        curve = result["result"]
        if curve is None:
            receipt.update(stop="INSUFFICIENT_CALIBRATOR_SUPPORT", evaluation=result)
            return
        require([round(p["threshold"]*100) for p in curve["points"]] == list(range(1, 95)),
                "LOWER38_TRAIN_GRID")
        selection = max((p["threshold"] for p in curve["points"]
                         if p["upperFor"] is not None and p["upperFor"] <= .01), default=None)
        require(selection == curve["selected"], "LOWER38_TRAIN_SELECTION")
        receipt.update(stop="FLOOR_FROZEN" if selection is not None else "NO_ADMISSIBLE_FLOOR",
                       evaluation=result)
    finally:
        work = root / "round-2/lower38-work.json"
        if work.exists():
            values = json.loads(work.read_bytes())
            receipt["workEstimate"] = {k: values[k] for k in ("batches", "finished", "queries", "worstSeconds",
                                                              "projectedRemainingSeconds", "availableSeconds")}
            if values["availableSeconds"] <= values["projectedRemainingSeconds"]:
                receipt["stop"] = "INSUFFICIENT_COST_WINDOW"
        receipt["elapsedSeconds"] = round(time.monotonic() - started, 3)
        save(receipt, destination)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        code = str(exc)
        raise SystemExit(code if code.startswith(("LOWER38_", "P5_")) and code.replace("_","").isalnum()
                         else "LOWER38_PANEL_FAILED") from None
