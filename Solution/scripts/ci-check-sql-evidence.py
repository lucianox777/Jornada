#!/usr/bin/env python3
"""Reject SQL secrets in the exact files selected by the upload action."""
import gzip
import os
from pathlib import Path
import sys
import zipfile


def check_stream(stream, markers):
    overlap = max(map(len, markers)) - 1
    tail = b""
    while block := stream.read(1024 * 1024):
        window = tail + block
        if any(marker in window for marker in markers):
            raise ValueError("SQL credential in evidence")
        tail = window[-overlap:] if overlap else b""


def check_file(path, markers):
    with path.open("rb") as stream:
        check_stream(stream, markers)
        stream.seek(0)
        if zipfile.is_zipfile(stream):
            with zipfile.ZipFile(stream) as archive:
                for entry in archive.infolist():
                    with archive.open(entry) as member:
                        check_stream(member, markers)
        else:
            stream.seek(0)
            if stream.read(2) == b"\x1f\x8b":
                stream.seek(0)
                with gzip.GzipFile(fileobj=stream) as member:
                    check_stream(member, markers)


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
                check_file(path, markers)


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
