"""Compare native publications at one sealed prepublication state per engineering cut."""
import json
import os
from pathlib import Path
import runpy
import secrets
import subprocess
import time

from incremental_p5_corpus import RUNTIME, WINNER, aggregate_digest
from incremental_p5_measure import require, save


def public_counts(root):
    counts = []
    for cut in range(1, 17):
        path = root / "round-2" / f"lower38-counts-{cut}.json"
        if not path.is_file():
            break
        row = json.loads(path.read_bytes())
        require(set(row) == {"cut", "compared", "creations", "propagated", "preserved", "intermediate",
                             "above", "conflicts", "protected", "protectedLinks", "anchors"} and all(type(v) is int and v >= 0 for v in row.values())
                and row["cut"] == cut and row["protected"] <= row["preserved"]
                and row["compared"] == row["creations"] + row["propagated"] + row["preserved"]
                and row["intermediate"] + row["above"] + row["conflicts"] <= row["compared"], "LOWER38_COUNTERS")
        counts.append(row)
    return counts


PHASES = {"SUBMIT", "OBSERVE", "PROCESSOR", "PREDECISION", "DRAIN", "RECONCILE", "SNAPSHOT"}
GUARDS = {"LOWER38_CUSTODY", "LOWER38_WITNESS_PROCESS", "LOWER38_WITNESS_FAILED", "LOWER38_EPOCH",
          "LOWER38_PROTECTION_INVENTORY", "LOWER38_RAW_OR_REFERENCE_CHANGED", "LOWER38_PROTECTED_OR_UNEXPLAINED",
          "LOWER38_UNEXPLAINED_CREATION", "LOWER38_PROPAGATION", "LOWER38_PUBLICATION_CONTRACT",
          "LOWER38_PUBLICATION_DIGEST", "LOWER38_ROLLBACK_OR_CENSUS", "LOWER38_PUBLICATION_STATE_MISSING", "LOWER38_RAW_STATUS_MISSING", "SQL", "RESULT_TYPE", "MISSING_MEMBER"}


def failure_location(progress, root):
    cut = progress.get("inFlightOrdinal")
    phase = progress.get("proofPhase")
    if type(cut) is not int or not 1 <= cut <= 16 or phase not in PHASES:
        return {}
    marker = root / "round-2" / f"lower38-guard-{cut}.txt"
    guard = marker.read_bytes() if not marker.is_symlink() and marker.is_file() and marker.stat().st_size <= 64 else b""
    code = next((known for known in GUARDS if known.encode() == guard), "UNCLASSIFIED")
    stage = root / "round-2" / f"lower38-stage-{cut}.txt"
    if phase == "DRAIN" and not stage.is_symlink() and stage.is_file() and stage.stat().st_size <= 16:
        value = stage.read_bytes()
        phase = next((s for s in ("OPERATIONAL", "REFERENCE", "EXPERIMENTAL", "COMPARE")
                      if s.encode() == value), phase)
    return {"cut": cut, "phase": phase, "guard": code}


def main():
    os.umask(0o077)
    os.chdir(Path(__file__).resolve().parents[1])
    env = os.environ
    root = Path(env["JORNADA_V9_E2E_PRIVATE_ROOT"])
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    require(env["GITHUB_ACTIONS"] == "true" and env["RUNNER_ENVIRONMENT"] == "github-hosted"
            and env["GITHUB_REPOSITORY"] == "lucianox777/Jornada" and env["GITHUB_REF"] == "refs/heads/master"
            and env["GITHUB_REF_PROTECTED"] == "true" and env["GITHUB_EVENT_NAME"] == "workflow_dispatch"
            and sha == env["GITHUB_SHA"] == env["GITHUB_WORKFLOW_SHA"]
            and env["JORNADA_P3_TARGET_ORDER"] == "lower38-proof"
            and root.resolve() == root and root.parent == Path(env["RUNNER_TEMP"])
            and root.name.startswith("winner38.") and root.stat().st_mode & 0o077 == 0
            and subprocess.check_output(["git","rev-parse","HEAD:Solution/src"],text=True).strip() == RUNTIME
            and json.loads((root/"selection/winner-pin-receipt.json").read_bytes())["winnerSha256"] == WINNER,
            "LOWER38_CUSTODY")
    start = float(env["JORNADA_P5_START"])
    dest = root.parent / "lower38-proof.json"
    result = dict(schema="LOWER38_NATIVE_DISCRIMINANT_V1", sha=sha, runtime=RUNTIME, winner=WINNER,
                  run=env["GITHUB_RUN_ID"], attempt=env["GITHUB_RUN_ATTEMPT"], seed=31709, floor="0.01",
                  acceptanceEvaluated=False, stateDisposition="discard", stop="PREPARING")
    save(result, dest)
    progress = {}
    try:
        require(0 <= time.monotonic() - start < 15*60, "LOWER38_PREPARATION")
        # Outside every application mount. One creation for the entire job.
        key_path = root / "engineering-pseudonymization.key"
        with key_path.open("x") as stream:
            stream.write(secrets.token_hex(32))
        require(key_path.stat().st_mode & 0o077 == 0, "LOWER38_KEY_PERMISSIONS")
        cuts, seal = runpy.run_path("scripts/incremental-p5-groups.py")["materialize"](
            root, True, engineering_key=key_path.read_text())
        historical = [{**p, "deliveries": [
            {k: v for k, v in delivery.items() if k != "rowOrder"} for delivery in p["deliveries"]
        ]} for p in seal["proofs"]]
        require(aggregate_digest(historical) == "79372de57725c2e444c85ff33ffa581b4776447402c9488a691e750ba4d818ee"
                and seal["planProfile"] == "c1d64e0ad3ce009abab32f9a3307ca4cd19c1616c33ffa602dbf4c627a5fb89c",
                "LOWER38_SOURCE_TRUTH")
        save(seal, root / "engineering-source-seal.json")
        require(len(cuts) == 16 and cuts[-1]["completePeople"] == 160, "LOWER38_PLAN")
        engineering = runpy.run_path("tests/lower38/engineering_cases.py")
        cuts, seal = engineering["engineering_plan"](root, cuts, seal)
        logical = engineering["logical_digest"](root, cuts)
        require(logical == "159618091bfdd535852c47fc826926587a7ae13727df5149930653c48a72cb77", "LOWER38_LOGICAL_INPUT")
        save(seal, root / "engineering-directed-seal.json")
        result["logicalInputSha256"] = logical
        result.update(stop="SEALED", sealSha256=aggregate_digest(seal))
        save(result, dest)
        progress = dict(seed=31709, cuts=[], observedPeople=0, verifiedPeople=0, _start=start, stop="SEALED")
        env["JORNADA_LOCAL_ORDER"] = "B"
        runpy.run_path("scripts/incremental-local-first-cut.py")["rehearse"](
            root, pilot=("lower38-proof", cuts, progress, root/"progress.json", start+52*60))
        rows = public_counts(root)
        require(progress["stop"] == "LOWER38_PROOF" and progress["verifiedPeople"] == 160
                and len(rows) == 16, "LOWER38_INCOMPLETE")
        require(sum(r["creations"] for r in rows)>0, "LOWER38_NO_DISCRIMINANT")
        require(all(sum(r[k] for r in rows)>0 for k in ("above", "intermediate", "conflicts", "protectedLinks", "anchors")),
                "LOWER38_INCOMPLETE_CONTROLS")
        result["stop"] = "NATIVE_DISCRIMINANT_VERIFIED"
    except Exception as exc:
        result["stop"] = "INCOMPLETE"
        result["failureLocation"] = failure_location(progress, root)
        if progress.get("proofSite"):
            result["failureLocation"]["site"] = progress["proofSite"]
        if str(exc) in ("P5_LOWER38_NO_DISCRIMINANT", "P5_LOWER38_INCOMPLETE_CONTROLS"):
            result["stop"] = str(exc)
        for cut in range(1, 17):
            path = root/"round-2"/f"lower38-failure-{cut}.json"
            if path.is_file():
                row = json.loads(path.read_bytes())
                if (set(row) == {"cut", "arm", "number"} and type(row["cut"]) is int and row["cut"] == cut
                        and row["arm"] in ("operational", "reference", "experimental") and type(row["number"]) is int):
                    result["sqlFailure"] = row
                break
        raise
    finally:
        result.update(elapsedSeconds=round(time.monotonic()-start,3), cuts=public_counts(root))
        save(result,dest)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        code = str(exc)
        raise SystemExit(code if code.startswith("P5_") and code.replace("_", "").isalnum()
                         else "LOWER38_NATIVE_PROOF_FAILED") from None
