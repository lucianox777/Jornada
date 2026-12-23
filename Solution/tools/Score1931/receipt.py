"""Fixed-shape projection of interval codes. Never copy private stdout to the artifact."""
import json
import os
from pathlib import Path
import re
import sys


def require(ok):
    if not ok:
        raise ValueError("SCORE1931_INVALID")


def guard(data, control=False):
    require(set(data) == {"control", "result"} and data["control"] is control)
    result = data["result"]
    require(set(result) == {"prior", "shifts", "rows"})
    shifts = result["shifts"]
    require(type(shifts) is list and len(shifts) == 4)
    require(all(type(i) is int and -128 <= i <= 128 for i in [result["prior"], *shifts]))
    require(shifts == sorted(shifts, reverse=True))
    rows = result["rows"]
    require(type(rows) is list and len(rows) == 256)
    for i, row in enumerate(rows):
        require(type(row) is list and len(row) == 11 and all(type(v) is int for v in row))
        require(all(-128 <= v <= 128 for v in row[:6]) and all(v in (0, 1, 2) for v in row[6:]))
        band, person, mother, birth = (i // 64, i // 16 % 4, i // 4 % 4, i % 4)
        require(row[0] == rows[i % 64 - birth][0] and row[1] == rows[birth][1])
        require(row[2] == rows[band * 64 + person * 16][2] and row[3] == rows[mother * 4][3])
        require((birth != 3 or row[1] == 0) and (person != 1 or row[2] == 0)
                and (mother == 0 or row[3] == 0))
    return result


def main():
    root = Path(os.environ["RUNNER_TEMP"])
    private = root / "score1931-private"
    raw = private / "scores"
    require(raw.is_file() and not raw.is_symlink() and 0 < raw.stat().st_size < 32768)
    result = guard(json.loads(raw.read_bytes()))
    sha, run = os.environ["GITHUB_SHA"], os.environ["GITHUB_RUN_ID"]
    require(re.fullmatch("[a-f0-9]{40}", sha) and run.isdigit() and os.environ["GITHUB_RUN_ATTEMPT"] == "1")
    receipt = dict(schema="SCORE1931_V1", sha=sha, run=int(run), attempt=1,
                   source=15076996165, result=result)
    with (root / "score1931.json").open("x", encoding="utf-8") as out:
        json.dump(receipt, out, separators=(",", ":"))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("SCORE1931_RECEIPT_REJECTED")
