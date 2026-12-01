#!/usr/bin/env python3
"""Seal the eight original seed-355 deliveries before the first HTTP POST."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import zipfile

from e2e_http_cohort import INPUT_FINGERPRINT, VERSION_DIGEST, INPUT_OUTPUTS, MANAGERS, MAX_COMPRESSED, MAX_ROWS, MAX_UNCOMPRESSED, TREES, require


def prepare(root):
    repo = Path(__file__).resolve().parents[2]
    for path, expected in TREES.items():
        tree = subprocess.check_output(["git", "rev-parse", f"HEAD:{path}"], cwd=repo, text=True)
        require(tree.strip() == expected, "GENERATOR_TREE")
    spec = importlib.util.spec_from_file_location("phase_a", Path(__file__).with_name("v9-phase4-scale.py"))
    phase_a = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(phase_a)
    bridge = phase_a.W.BRIDGE
    bridge.PEOPLE, bridge.SEED = 10000, 355
    bridge.MAX_SOURCE_CSV_BYTES = bridge.MAX_TRUTH_BYTES = 128 * 1024**2
    bridge.MAX_PERSON_MEMBER_BYTES = 32 * 1024**2
    manifest = phase_a.read(root / "corpus/generation-manifest.json")
    require(manifest["error_profile"] == "clean" and manifest["input_fingerprint_sha256"].lower() == INPUT_FINGERPRINT
            and {item["path"]: item["sha256"].lower() for item in manifest["outputs"]} == INPUT_OUTPUTS,
            "REFERENCE_INPUT")
    settings = phase_a.read(root / "ingestion/waves-manifest.json")["scenario"]
    require(settings == dict(waveCount=2, delayedArrivalProbability=0, cpfRevealProbability=0,
                             nameCorrectionProbability=1, motherCorrectionProbability=1,
                             birthDateRecoveryProbability=1), "WAVE_SETTINGS")
    pre = phase_a.W.verify(root)
    require(pre["baseIdentities"] == 10000 and pre["sourceVersions"] == 23204 and pre["waveCount"] == 2,
            "REFERENCE_COUNTS")
    groups = []
    logical = []
    for group in pre["packagesByWave"]:
        wave = group["wave"]
        directory = root / "ingestion" / f"wave-{wave:02}"
        header = phase_a.read(directory / "bridge-manifest.json")
        require(header["dataReferencia"] == f"2026-11-{21 + wave}T00:00:00+00:00", "REFERENCE_DATE")
        require([p["manager"] for p in group["packages"]] == list(MANAGERS), "MANAGER_ORDER")
        for line in (directory / "bridge-truth.jsonl").read_bytes().splitlines():
            row = phase_a.I.load(line)
            logical.append((row["BasePersonId"], row["GestorCodigo"], wave, row["ObservationId"]))
        for item in group["packages"]:
            package = directory / item["fileName"]
            with zipfile.ZipFile(package) as archive:
                size = sum(member.file_size for member in archive.infolist())
                records = len(archive.read("registros.jsonl").splitlines())
            require(item["versions"] <= MAX_ROWS and records <= MAX_ROWS and
                    size <= MAX_UNCOMPRESSED and item["zipBytes"] <= MAX_COMPRESSED, "ORIGINAL_REQUIRES_SPLIT")
            groups.append(dict(wave=wave, manager=item["manager"], versions=item["versions"],
                               records=records, zipSha256=item["zipSha256"].lower(),
                               zipBytes=item["zipBytes"], uncompressedBytes=size))
    require(len(logical) == len(set(logical)) == 23204 and len({x[0] for x in logical}) == 10000, "CENSUS")
    canonical = json.dumps(sorted(logical), separators=(",", ":")).encode()
    require(hashlib.sha256(canonical).hexdigest() == VERSION_DIGEST, "VERSION_SET")
    return dict(inputFingerprint=INPUT_FINGERPRINT, originalVersionsDigest=hashlib.sha256(canonical).hexdigest(),
                baseIdentities=10000, versions=len(logical), deliveries=groups)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("fixture", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    result = prepare(args.fixture)
    with args.receipt.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
