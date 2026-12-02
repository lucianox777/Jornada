#!/usr/bin/env python3
"""Reject SQL secrets in the exact files selected by the upload action."""
import gzip
import os
from pathlib import Path
import sys
import tarfile
import zipfile


def check_stream(stream, markers):
    overlap = max(map(len, markers)) - 1
    tail = b""
    while block := stream.read(1024 * 1024):
        window = tail + block
        if any(marker in window for marker in markers):
            raise ValueError("SQL credential in evidence")
        tail = window[-overlap:] if overlap else b""


def check_name(name, markers):
    encoded = os.fsencode(name)
    if any(marker in encoded for marker in markers):
        raise ValueError("SQL credential in evidence name")


def check_content(stream, markers, depth=0):
    header = stream.read(512)
    stream.seek(0)
    check_stream(stream, markers)
    # The baseline SQL seed owns three literal Bronze objects of four or nine
    # bytes. Their entire contents have just been scanned. None has ZIP members.
    # Match the complete object, never a name, path, prefix or parse failure.
    literal_seed = stream.tell() == len(header) and header in (
        b"PK\x03\x04", b"PK\x03\x04SEHAB", b"PK\x03\x04SMADS")
    stream.seek(0)
    if literal_seed:
        return
    if header.startswith((b"PK\x03\x04", b"PK\x05\x06")):
        if depth >= 4:
            raise ValueError("Nested archive could not be inspected")
        with zipfile.ZipFile(stream) as archive:
            for entry in archive.infolist():
                check_name(entry.filename, markers)
                if not entry.is_dir():
                    with archive.open(entry) as member:
                        check_content(member, markers, depth + 1)
    elif header.startswith(b"\x1f\x8b"):
        if depth >= 4:
            raise ValueError("Nested archive could not be inspected")
        with gzip.GzipFile(fileobj=stream) as member:
            check_content(member, markers, depth + 1)
    elif header[257:262] == b"ustar":
        if depth >= 4:
            raise ValueError("Nested archive could not be inspected")
        with tarfile.open(fileobj=stream, mode="r:") as archive:
            for entry in archive:
                check_name(entry.name, markers)
                if entry.isfile():
                    with archive.extractfile(entry) as member:
                        check_content(member, markers, depth + 1)


def check_paths(workspace, paths, markers):
    for raw in paths.splitlines():
        relative = Path(raw.strip())
        if (not raw.strip() or relative.is_absolute() or ".." in relative.parts
                or any(c in raw for c in "*?[]!") or relative == Path(".")):
            raise ValueError("Expected explicit evidence paths")
        root = workspace / relative
        if any(p.is_symlink() for p in (root, *root.parents) if p.is_relative_to(workspace)):
            raise ValueError("Symlink in evidence path")
        if not root.exists():
            continue  # Preserve the caller's if-no-files-found setting.
        for path in (root.rglob("*") if root.is_dir() else [root]):
            if path.is_symlink() or not (path.is_dir() or path.is_file()):
                raise ValueError("Unexpected file in evidence")
            if path.is_file():
                if not markers:
                    raise ValueError("Missing job credential for evidence inspection")
                check_name(str(path.relative_to(workspace)), markers)
                with path.open("rb") as stream:
                    check_content(stream, markers)


def main():
    registry = Path(os.environ["RUNNER_TEMP"]) / "jornada-ci-sql-markers"
    values = registry.read_text().splitlines() if registry.exists() else []
    markers = {value.encode(encoding) for value in values if value
               for encoding in ("utf-8", "utf-16le", "utf-16be")}
    check_paths(Path(os.environ["GITHUB_WORKSPACE"]), os.environ["EVIDENCE_PATHS"], markers)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("SQL evidence rejected before upload")
