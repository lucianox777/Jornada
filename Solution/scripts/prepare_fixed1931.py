"""One-time release preparation only. Never called from a measurement lane."""
import hashlib
import os
from pathlib import Path
import runpy
import subprocess
import sys
import zipfile

from accepted_scale_metrics import verify_population
from decision_archive1931 import twins
from incremental_p5_measure import save


def package(root, blocks):
    plan = runpy.run_path("scripts/incremental-p5-groups.py")["package_waves"]
    cuts, proof = plan(root, root/"fixture-v1", False, blocks, True, blocks*10000, 10000, 41709)
    verify_population(cuts, proof, blocks)
    twins(root/"fixture-v1/twins1931.txt", {b for c in cuts for b in c["origins"].values()})
    save(dict(cuts=cuts, proof=proof), root/"sealed.json")
    archive = root.parent/f"decades-41709-B-{blocks*10}k.zip"
    with zipfile.ZipFile(archive, "x") as output:
        for name in ["sealed.json", "fixture-v1/twins1931.txt", *("packages/"+c["file"] for c in cuts)]:
            output.writestr(zipfile.ZipInfo(name), (root/name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    print(archive.name, len(cuts), sum(c["versions"] for c in cuts),
          hashlib.sha256(archive.read_bytes()).hexdigest(), flush=True)


def build(destination):
    destination.mkdir()
    for blocks, mode in ((4, "decades-waves"), (10, "decades-waves-100k")):
        root = destination/str(blocks)
        source = root/"fixture-v1"
        source.mkdir(parents=True)
        subprocess.run(["dotnet", "tools/Homonimos409/bin/Release/net10.0/Homonimos409.dll", mode, source],
                       env={**os.environ, "JORNADA_SYNTH_PSEUDONYMIZATION_KEY": "1931417090"*6+"1931"},
                       check=True)
        package(root, blocks)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
