#!/usr/bin/env python3
"""Finalize the single authorized 51835 attempt without exposing private rows."""
import argparse
import hashlib
import json
from pathlib import Path


def require(value):
    if not value:
        raise ValueError("V9_51835_DIAGNOSTIC_EVIDENCE_REJECTED")


def read(path):
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= 32 * 1024 * 1024)
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--full-succeeded", choices=("true", "false"), required=True)
    args = parser.parse_args()
    require(not args.private_root.is_symlink() and args.output.name == "v9-51835-diagnostic.json")
    if args.output.exists():
        receipt = read(args.output)
        require(receipt["schema"] == "V9_51835_DIAGNOSTIC_V1"
                and receipt["profile"] == "diagnostic51835-10k"
                and receipt["population"] == 10000 and receipt["seed"] == 85229684
                and receipt["rawIdentifiersExported"] is False
                and receipt["rawAttributesExported"] is False)
        return

    if args.full_succeeded == "true":
        diagnostic_path = args.private_root / "diagnostic-receipt.json"
        if diagnostic_path.exists():
            diagnostic = read(diagnostic_path)
            complete = (diagnostic.get("schema") == "V9_DEV_FULL_SCALE_DIAGNOSTIC_V1"
                        and diagnostic.get("profile") == "diagnostic51835-10k"
                        and diagnostic.get("population") == 10000
                        and diagnostic.get("seed") == 85229684
                        and diagnostic.get("fullCompleted") is True
                        and isinstance(diagnostic.get("candidatePassEvidence"), dict)
                        and isinstance(diagnostic.get("qualityTrace"), dict)
                        and diagnostic["candidatePassEvidence"].get("incidences") ==
                            sum(diagnostic["qualityTrace"].get("candidateIncidences", {}).values()))
            logical_sha = hashlib.sha256(diagnostic_path.read_bytes()).hexdigest()
        else:
            complete, logical_sha = False, None
        outcome = "NOT_REPRODUCED_THIS_ATTEMPT"
        parity = "PROVEN" if complete else "NOT_PROVEN"
    else:
        outcome, parity, logical_sha = "EXECUTION_INCOMPLETE_WITHOUT_FAILURE_RECEIPT", "NOT_PROVEN", None
    receipt = dict(schema="V9_51835_DIAGNOSTIC_V1",
        decision="GOV-V9-51835-DIAGNOSTIC-20261128", outcome=outcome,
        profile="diagnostic51835-10k", population=10000, seed=85229684,
        freshPseudonymization=True, byteForByteCorpusReuse=False,
        passAggregateParity=parity, diagnosticReceiptSha256=logical_sha,
        rawIdentifiersExported=False, rawAttributesExported=False)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, sort_keys=True, separators=(",", ":"))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit("V9_51835_DIAGNOSTIC_EVIDENCE_REJECTED") from None
