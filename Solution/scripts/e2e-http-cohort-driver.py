#!/usr/bin/env python3
"""Private stage execution and allowlisted aggregate for the HTTP seed-355 cohort."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import secrets
import shutil
import subprocess
import sys
import time

from e2e_http_admission import admit, admit_dispatch
from e2e_http_cohort import SCHEMA, TREES, require, validate
from e2e_http_resources import ResourceWindow


def dump(path, data):
    with path.open("x") as output:
        json.dump(data, output, allow_nan=False)


def read(path):
    return json.loads(path.read_bytes())


def script(name, *args):
    subprocess.run([sys.executable, Path(__file__).with_name(name), *args], check=True)


def generate_waves(root, seed, *, people=10000):
    original = root / "fixture-v1"
    original.mkdir(mode=0o700)
    binary = "src/Jornada.Linkage.SyntheticCorpus/bin/Release/net10.0/Jornada.Linkage.SyntheticCorpus.dll"
    command = ["dotnet", binary, "generate-ingestion-waves", "--out", original, "--reference-root",
               "data/reference/ibge-nomes-2022", "--population-profile", "demographic-primary", "--birth-daily-source",
               "data/reference/synthetic-birth-sp/birth_daily_sp_projection2024_2026.json", "--people", str(people),
               "--seed", str(seed), "--error-profile", "clean", "--gestores", "4", "--wave-count", "2",
               "--wave-delayed-arrival-rate", "0", "--wave-cpf-reveal-rate", "0", "--wave-name-correction-rate", "1",
               "--wave-mother-correction-rate", "1", "--wave-birth-recovery-rate", "1",
               "--data-referencia", "2026-11-22T00:00:00+00:00"]
    with (root / "generator.log").open("x") as log:
        subprocess.run(command, check=True, stdout=log, stderr=log,
                       env={**os.environ, "JORNADA_SYNTH_PSEUDONYMIZATION_KEY": secrets.token_hex(32)})
    return original


def generate(root):
    fixture = root / "fixture"
    original = generate_waves(root, 355)
    script("e2e-http-cohort-preflight.py", original, root / "cohort-input-v1.json")
    script("v9_prepare_cadastral_corpus.py", original, fixture)
    script("e2e-http-cohort-preflight.py", fixture, root / "cohort-input.json")
    admit(os.environ, read(root / "cohort-input.json"))
    phase = runpy.run_path(str(Path(__file__).with_name("v9-phase4-scale.py")))
    phase["preflight_inputs"](fixture, "http-cohort-10k", 10000, 355, "clean")
    shutil.copyfile(fixture / "delivery-preflight-receipt.json", root / "wave-preflight-receipt.json")


def combine(windows):
    rows = sum(row["rows"] for row in windows)
    elapsed = sum(row["elapsedMs"] for row in windows)
    return dict(rows=rows, elapsedMs=elapsed, rowsPerSecond=rows*1000/elapsed,
                rssBytes=max(row["rssBytes"] for row in windows), diskBytes=max(row["diskBytes"] for row in windows),
                samples=sum(row["samples"] for row in windows), resourceScope=windows[0]["resourceScope"])


def aggregate(root):
    pre = read(root / "cohort-input.json")
    admit(os.environ, pre)
    census = read(root / "cohort-census.json")
    cuts = read(root / "fixture/deliveries-private.json")
    lineage = read(root / "http-lineage.json")
    member = read(root / "membership-receipt.json")
    pin = read(root / "selection/winner-pin-receipt.json")
    require(lineage["attempt"] == os.environ["JORNADA_V9_DEV_ATTEMPT"] and
            lineage["deliveries"] == lineage["sameKeyReplayDeliveries"] == len(cuts) == 8, "DELIVERY_LINEAGE")
    deliveries = []
    for declared, physical in zip(pre["deliveries"], cuts, strict=True):
        require(declared["manager"] == physical["manager"] and declared["zipSha256"] == physical["zipSha256"].lower(),
                "DELIVERY_ORDER")
        def hashed(identifier):
            return hashlib.sha256(identifier.lower().encode()).hexdigest()
        deliveries.append(dict(**declared, part=1, parts=1, truthVersions=declared["versions"],
                               silverVersions=sum(physical["lotVersions"]), originalZipSha256=declared["zipSha256"],
                               bronzeSha256=physical["zipSha256"].lower(), receiptDigest=hashed(physical["deliveryId"]),
                               replayReceiptDigest=hashed(physical["replayId"]), truthMembersDigest=physical["sourceSetSha256Utf16le"].lower(),
                               silverMembersDigest=physical["sqlSourceDigest"], metrics=physical["metrics"],
                               lotVersions=physical["lotVersions"], lotRecords=physical["lotRecords"]))
    stages = {s: read(root / (s + "-metrics.json")) for s in ("generation", "full", "oracle", "serving")}
    stages.update(http=combine([row["submit"] for row in cuts]), processor=combine([row["processor"] for row in cuts]))
    preflight = read(root / "wave-preflight-receipt.json")
    receipt = dict(**census, schema=SCHEMA, sha=os.environ["GITHUB_SHA"], run=os.environ["GITHUB_RUN_ID"],
                   attempt=os.environ["GITHUB_RUN_ATTEMPT"], seed=preflight["seed"], generatorTrees=TREES,
                   winnerSha256=pin["winnerSha256"], corpusFingerprint=preflight["sourceFingerprint"].lower(),
                   verifiedInputFingerprint=pre["inputFingerprint"], truthVersions=pre["versions"],
                   originalVersionsDigest=pre["originalVersionsDigest"], sqlUniqueDeliveries=lineage["deliveries"],
                   deliveries=deliveries, stages=stages, stageOutcomes=dict.fromkeys(stages, "success"),
                   durationMs=(time.monotonic_ns()-read(root / "start.json"))//1000000,
                   independentScoreVerified=member["independentScoreOracleVerified"],
                   independentDecisionVerified=member["independentR1DecisionVerified"],
                   signedSelectionVerified=pin["status"] == "PASS" and pin["custodyArtifactId"] == 15076996165,
                   isolationVerified=read(root / "chain-isolation.json") == [os.environ["JORNADA_V9_DEV_ATTEMPT"], "closed"])
    validate(receipt, receipt["sha"], receipt["run"], receipt["attempt"])
    dump(Path(os.environ["RUNNER_TEMP"]) / "http-cohort-10k.json", receipt)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("generation", "full", "oracle", "serving", "receipt"))
    stage = parser.parse_args().stage
    admit_dispatch(os.environ)
    root = Path(os.environ["JORNADA_V9_E2E_PRIVATE_ROOT"])
    if stage == "receipt":
        aggregate(root)
        return
    with ResourceWindow(root) as window:
        if stage == "generation":
            dump(root / "start.json", time.monotonic_ns())
            generate(root)
        elif stage == "full":
            with (root / "runner-full.log").open("x") as log:
                subprocess.run(["dotnet", "src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll",
                                "--v9-dev-integral-http-10k", "full"], check=True, stdout=log, stderr=log)
        elif stage == "oracle":
            script("v9-e2e-1k-membership-oracle.py", "--root", root)
            script("e2e-http-cohort-census.py", root, root / "cohort-census.json")
        else:
            shutil.copyfile(root / "sql-census.json", root / "fixture/sql-census.json")
            script("v9-e2e-1k-http.py", "cohort-api", "--root", root / "fixture")
    dump(root / (stage + "-metrics.json"), window.receipt(23204 if stage != "serving" else 4))


if __name__ == "__main__":
    main()
