"""Build a distinct synthetic ZIP containing exactly the original business payload."""
import hashlib
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path


def build(source):
    def digest(path):
        with path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    prefix, separator, original_sha = source.stem.rpartition("_")
    if not separator or source.suffix != ".zip" or original_sha != digest(source):
        raise ValueError("O ZIP de origem deve ter nome canônico correspondente aos bytes.")
    with tempfile.TemporaryDirectory(dir=source.parent) as temp:
        candidate = Path(temp) / "reenvio.zip"
        shutil.copyfile(source, candidate)
        with zipfile.ZipFile(candidate, "a") as archive:
            archive.comment += b"/Jornada-E2E-D8"
        new_sha = digest(candidate)
        if new_sha == original_sha:
            raise ValueError("O segundo envelope deve ter bytes distintos.")
        target = source.with_name(f"{prefix}_{new_sha}.zip")
        candidate.replace(target)
    return target


if __name__ == "__main__":
    print(build(Path(sys.argv[1])))
