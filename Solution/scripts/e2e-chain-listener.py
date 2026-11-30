"""Verify local TCP listeners in the current disposable Linux network namespace."""
from pathlib import Path
import os
import sys


def verify(mode, port, pid=None):
    if not 0 < port < 65536:
        return False
    matches = []
    for table in ("tcp", "tcp6"):
        for line in (Path("/proc/net") / table).read_text().splitlines()[1:]:
            fields = line.split()
            address, number = fields[1].split(":")
            if fields[3] == "0A" and int(number, 16) == port:
                matches.append((address, fields[9]))
    if mode == "free":
        return not matches
    if mode != "owner" or len(matches) != 1 or matches[0][0] != "0100007F":
        return False
    if os.getsid(pid) != pid or os.getpgid(pid) != pid:
        return False
    for fd in (Path("/proc") / str(pid) / "fd").iterdir():
        try:
            if os.readlink(fd) == f"socket:[{matches[0][1]}]":
                return True
        except FileNotFoundError:
            continue
    return False


if __name__ == "__main__":
    try:
        ok = verify(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) == 4 else None)
    except (OSError, ValueError):
        ok = False
    if not ok:
        sys.exit("E2E_CHAIN_LISTENER_PROOF_FAILED")
