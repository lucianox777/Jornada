#!/usr/bin/env python3
"""Private stage execution and allowlisted aggregate for the HTTP seed-355 cohort."""
import argparse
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
from e2e_http_resources import ResourceWindow


def dump(path, data):
    with path.open("x") as output:
        json.dump(data, output, allow_nan=False)


def read(path):
    return json.loads(path.read_bytes())


def script(name, *args):
    subprocess.run([sys.executable, Path(__file__).with_name(name), *args], check=True)


def generate_waves(root, seed, *, people=10000, engineering_key=None, decades=False):
    if engineering_key is not None and not (seed == 31709 and people == 160
            and os.environ.get("JORNADA_P3_TARGET_ORDER") in ("lower38-proof", "lower38-parity")
            and root == Path(os.environ["JORNADA_V9_E2E_PRIVATE_ROOT"])):
        raise ValueError("LOWER38_ENGINEERING_KEY_SCOPE")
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
    if decades:
        if people not in (40000,100000) or (seed,engineering_key) != (41709,None):
            raise ValueError("DECADES_409_SCOPE")
        command = ["dotnet", "tools/Homonimos409/bin/Release/net10.0/Homonimos409.dll", "decades-waves-100k" if people == 100000 else "decades-waves", original]
    with (root / "generator.log").open("x") as log:
        subprocess.run(command, check=True, stdout=log, stderr=log,
                       env={**os.environ, "JORNADA_SYNTH_PSEUDONYMIZATION_KEY": engineering_key or ("1931417090"*6+"1931" if people==100000 and decades else secrets.token_hex(32))})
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("generation",))
    parser.parse_args()
    admit_dispatch(os.environ)
    root = Path(os.environ["JORNADA_V9_E2E_PRIVATE_ROOT"])
    with ResourceWindow(root) as window:
        dump(root / "start.json", time.monotonic_ns())
        generate(root)
    dump(root / "generation-metrics.json", window.receipt(23204))


if __name__ == "__main__":
    main()
