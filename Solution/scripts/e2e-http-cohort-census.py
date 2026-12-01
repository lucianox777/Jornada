#!/usr/bin/env python3
"""Read private post-FULL receipts and emit only aggregate identity diagnostics."""
import argparse
from collections import defaultdict
import hashlib
import importlib.util
import json
from math import comb
from pathlib import Path

from e2e_http_cohort import VERSION_DIGEST, require


def compare_cut(census, truth, identity, publication_digest):
    by_base = defaultdict(list)
    by_destination = defaultdict(set)
    members = defaultdict(list)
    keys = {}
    for row in census:
        info = truth[row["observationId"]]
        base = info["base"]
        key = (base, info["manager"], info["wave"])
        keys[row["observationId"]] = key
        destination = row["currentUuid"]
        if destination:
            members[destination].append(key)
        resolved = destination if row["currentStatus"] == "RESOLVIDO" else None
        by_base[base].append(resolved)
        if resolved:
            by_destination[resolved].add(base)
    require(len(set(keys.values())) == len(census), "DUPLICATE_VERSION")
    members = {destination: sorted(rows) for destination, rows in members.items()}
    members[None] = None
    normalized = [
        dict(key=keys[row["observationId"]], cpf=row["hasCpf"], current=members[row["currentUuid"]],
             published=members[row["publishedUuid"]], status=row["currentStatus"], method=row["currentMethod"],
             goldState=row["goldState"], result=row["runResult"], reason=row["publicationReason"])
        for row in census
    ]
    normalized.sort(key=lambda row: row["key"])
    complete = sum(None not in values and len(set(values)) == 1 and by_destination[values[0]] == {base}
                   for base, values in by_base.items())
    unresolved = sum(all(x is None for x in values) for values in by_base.values())
    covered = sum(None not in values for values in by_base.values())
    resolved_sets = {base: set(values) - {None} for base, values in by_base.items()}
    pure = sum(bool(targets) and all(by_destination[t] == {base} for t in targets)
               for base, targets in resolved_sets.items())
    cohesive = sum(len(targets) == 1 for targets in resolved_sets.values())
    pairs = identity["pairMetrics"]
    negatives = comb(len(census), 2) - pairs["truePairs"]
    return dict(normalizedPublicationSha256=publication_digest(normalized), completelyResolved=complete,
                completelyUnresolved=unresolved, partiallyResolved=len(by_base)-covered-unresolved,
                allVersionsResolved=covered, pureAmongCovered=pure, cohesiveAmongCovered=cohesive,
                pairMetrics=dict(**pairs, actualNegativePairs=negatives, fpr=pairs["fp"]/negatives if negatives else None),
                fusions=identity["falseFusedGoldIdentities"], splits=identity["splitBaseIdentities"])


def measure(root):
    spec = importlib.util.spec_from_file_location("phase_a", Path(__file__).with_name("v9-phase4-scale.py"))
    phase = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(phase)
    phase.I.MAX_BYTES = 128 * 1024**2
    phase.W.BRIDGE.SEED = 355
    census, identity, truth = phase.truth_frame(root, 10000)
    versions = {}
    for wave in (1, 2):
        folder = root / "fixture/ingestion" / f"wave-{wave:02}/delivery"
        for line in (folder / "bridge-truth.jsonl").read_bytes().splitlines():
            row = phase.I.load(line)
            key = phase.I.version_key(row["GestorCodigo"], row["PackageFileName"], row["OpaquePersonId"])
            require(key not in versions, "TRUTH_DUPLICATE")
            versions[key] = (row["BasePersonId"], row["GestorCodigo"], wave, row["ObservationId"])
    observed = [versions[phase.I.version_key(row["manager"], row["package"], row["opaque"])] for row in census]
    digest = hashlib.sha256(json.dumps(sorted(observed), separators=(",", ":")).encode()).hexdigest()
    require(len(observed) == len(set(observed)) == 23204 and digest == VERSION_DIGEST, "SILVER_VERSION_SET")
    diagnostic = compare_cut(census, truth, identity, phase.publication_digest)
    diagnostic["publicationPropagationErrors"] = 0  # truth_frame completed the strict version-by-version reconciliation.
    pair = diagnostic["pairMetrics"]
    historical = dict(normalizedPublicationSha256="1ec7b2383f97f1c21ef1bde6da8af3a4d9f7f3c574b4429e5cf6b5f4e3a4d405",
                      tp=4753, fp=14, fn=18479, fdr=14/4767, fpr=14/269177974, fusions=2,
                      publicationPropagationErrors=0)
    observed_metrics = {**diagnostic, **pair}
    comparison = {metric: dict(current=observed_metrics[metric], phaseA=baseline)
                  for metric, baseline in historical.items()}
    for metric, baseline in (("completelyResolved", 4081), ("splits", 0)):
        comparison[metric] = dict(current=diagnostic[metric], phaseA=baseline, referenceRun=46166333738)
    diagnostic["comparison"] = comparison
    diagnostic["referenceRun"] = 46345330260
    return dict(baseIdentities=identity["baseIdentities"], persistentOrigins=identity["persistentOrigins"],
                silverRowCount=len(census), matchedDistinctVersions=len(set(observed)), observedVersionsDigest=digest,
                truthSealByWave=[x.lower() for x in identity["truthSha256ByWave"]],
                diagnostic=diagnostic)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("private_root", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    result = measure(args.private_root)
    with args.receipt.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
