#!/usr/bin/env python3
"""Exercise the diagnostic capture on eight small local packages. No hosted dispatch."""
import argparse
import json
import os
from pathlib import Path
import runpy
import shutil
import tempfile
import time

from incremental_p5_corpus import prepare_local_diagnostic
from incremental_p5_diagnostic import analyze, publication_digests
from incremental_p5_measure import require
from incremental_p5_input_witness import witness

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("winner", type=Path)
    parser.add_argument("--profile-1k", action="store_true", help="profile repeated work on the local 31709 corpus")
    args = parser.parse_args()
    population = 1000 if args.profile_1k else 160
    original = args.winner.resolve(strict=True)
    require(not os.getenv("GITHUB_ACTIONS"), "LOCAL")
    os.chdir(Path(__file__).resolve().parents[1])
    os.umask(0o077)
    os.environ["JORNADA_LOCAL_ORDER"] = "B"
    with tempfile.TemporaryDirectory(prefix="p5-small-diagnostic-") as tmp:
        root = Path(tmp)
        runpy.run_path("scripts/v9-e2e-1k-winner-pin.py")["verify"](original,root/"selection")
        source = runpy.run_path("scripts/e2e-http-cohort-driver.py")["generate_waves"](root,31709,people=population)
        runpy.run_path("scripts/v9_prepare_cadastral_corpus.py")["materialize"](source,root/"fixture")
        cuts = prepare_local_diagnostic(root/"fixture",root/"packages",population)
        sealed = witness(root/"fixture", population)
        require([p["versions"] for p in sealed["deliveries"]] == [c["versions"] for c in cuts], "DIAGNOSTIC_INPUT")
        # Fix the bytes once. Neither the baseline nor the observer can select its cases.
        observations = []
        modes = ("local-diagnostic",) if args.profile_1k else ("local-reference", "local-diagnostic")
        for mode in modes:
            side = root / mode
            side.mkdir(mode=0o700)
            for name in ("packages", "selection"):
                shutil.copytree(root/name, side/name)
            started = time.monotonic()
            receipt = dict(seed=31709, cuts=[], _start=started)
            runpy.run_path("scripts/incremental-local-first-cut.py")["rehearse"](
                side, pilot=(mode, cuts, receipt, side/"progress.json", started+45*60))
            require(receipt["stop"] == ("LOCAL_CAPTURE" if mode == "local-diagnostic" else "LOCAL_REFERENCE")
                    and len(receipt["cuts"]) == 8 and receipt["verifiedPeople"] == population, "DIAGNOSTIC_INCOMPLETE")
            if not args.profile_1k:
                observations.append(publication_digests(side, cuts))
        if not args.profile_1k:
            require(observations[0] == observations[1], "SMALL_PUBLICATION_DIFFERENCE")
            print("LOCAL_CAPTURE_PAIRED_8_CUTS_PASS")
        print("LOCAL_DIAGNOSTIC "+json.dumps(analyze(root/"local-diagnostic",cuts),allow_nan=False))
