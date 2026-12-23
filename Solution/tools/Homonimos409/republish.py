"""Reissue only the pinned synthetic aggregate. Never infer hidden items or open a cohort."""
import hashlib
import json
import subprocess
import sys

SOURCE = "07ee89844034db2fd869d5453ab553cb25094aac8e23f47f2290b66d20ae7736"


def reissue(row):
    # Missing keys in the 5-cell release cannot be interpreted as zero.
    for key in list(row):
        if not key.endswith(".keys"):
            continue
        prefix = key[:-4]
        keys, members = row[key], row[prefix + "members"]
        repeated = row[prefix + "repeated"][0]
        if not repeated or sum(x or 0 for x in keys[1:]) < 10:
            row[prefix + "coarse"] = [None, None]
            row[prefix + "pairs"] = row[prefix + "repeated"] = [None]
        else:
            row[prefix + "coarse"] = [members[0], repeated]
        if any(x is None or x < 10 for x in keys + members):
            row[key] = row[prefix + "members"] = [None] * 7
    for key, vector in row.items():
        if any(v is not None and v < 10 for v in vector):
            row[key] = [None] * len(vector)
        else:
            row[key] = [v // 10 * 10 if v else None for v in vector]
    return json.dumps(row, separators=(",", ":"))


if __name__ == "__main__":
    raw = sys.stdin.buffer.read()
    if hashlib.sha256(raw).hexdigest() != SOURCE:
        raise SystemExit("KIT409_SOURCE_REJECTED")
    lines = [reissue(json.loads(line)) for line in raw.splitlines()]
    for line in lines:
        subprocess.run(["dotnet", "tools/Homonimos409/bin/Release/net10.0/Homonimos409.dll", "verify"],
                       input=line, text=True, check=True)
    print(*lines, sep="\n")
