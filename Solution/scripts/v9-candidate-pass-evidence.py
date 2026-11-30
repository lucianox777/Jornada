"""Aggregate first-FULL candidate provenance. Only aggregate counts leave the attempt."""
from collections import Counter, defaultdict


def checked(condition, reason):
    if not condition:
        raise ValueError("SCALE_PASS_EVIDENCE_" + reason)


def bucket(n):
    if n <= 1:
        return str(n)
    if n <= 4:
        return "2-4"
    if n <= 9:
        return "5-9"
    return "10+"


def pass_evidence(data, before, graphs, truth, expected, *, score_counts=None):
    passes = {p["PassId"]: tuple(p["Fields"]) for p in data["passes"]}
    checked(len(passes) == len(data["passes"]) == 3 and all(passes.values()), "PASSES")
    keys = {r["Id"]: r["keys"] for r in data["rows"]}
    before_ids = {r["Id"] for r in before}
    checked(len(keys) == len(data["rows"]) == len(before) and keys.keys() == before_ids, "ROWS")
    summaries = {r["Person"]: r["keys"] for r in data["summaries"]}
    checked(len(summaries) == len(data["summaries"]), "REFERENCES")
    records = defaultdict(list)
    for row in before:
        if row["Status"] == "RESOLVIDO":
            checked(row["Current"] in summaries, "RESOLVED_REFERENCE")
            records[row["Current"]].append(row["Id"])
    alias_fields = set(data["aliases"])
    fields = sorted({f for fs in passes.values() for f in fs})
    missing_source, missing_target = Counter(), Counter()
    index = defaultdict(set)
    for dest, summary in summaries.items():
        for field in fields:
            values = set(summary.get(field, ()))
            if field in alias_fields:
                for i in records[dest]:
                    values.update(keys[i].get(field, ()))
            if not values:
                missing_target[field] += 1
            for value in values:
                index[field, value].add(dest)

    physical = {g["observationId"]: g["candidates"] for g in graphs}
    eligible = {r["Id"] for r in before if not r["HasCpf"]}
    checked(physical.keys() == eligible and len(physical) == len(graphs), "ELIGIBLE")
    histogram, extra_by_signature, by_mask = Counter(), Counter(), Counter()
    support, degrees, inclusive = Counter(), Counter(), Counter()
    multi_masks = Counter()
    signatures = {p: {} for p in passes}
    # First enumerate all hits without truth, then compare each exact set with
    # physical membership. No pass attribution can enter the public receipt
    # unless the entire source universe reconciles.
    memberships = {}
    for i in eligible:
        src = keys[i]
        missing_source.update(f for f in fields if not src.get(f))
        hits = defaultdict(list)
        for p, fs in passes.items():
            signature = tuple(tuple(src.get(f, ())) for f in fs)
            if not all(signature):
                continue
            targets = set.intersection(*(set().union(*(index[f, v] for v in vs))
                                         for f, vs in zip(fs, signature)))
            stats = signatures[p].setdefault(signature, [0, len(targets)])
            stats[0] += 1
            for dest in targets:
                hits[dest].append(p)
        checked(len(physical[i]) == len(set(physical[i])) and hits.keys() == set(physical[i]), "MEMBERSHIP")
        memberships[i] = hits

    bases = {dest: {truth[i]["base"] for i in ids} for dest, ids in records.items()}
    record_histogram = Counter()
    for i, hits in memberships.items():
        src = keys[i]
        n = len(hits)
        histogram[n] += 1
        if n > 1:
            pattern = sorted({p for mask in hits.values() for p in mask})
            extra_by_signature["+".join(pattern)] += n - 1
        for dest, mask in hits.items():
            known = bases.get(dest, set())
            kind = ("unmappedReference" if not known else "foreignBase" if truth[i]["base"] not in known
                    else "mixedReference" if len(known) > 1 else "ownBase")
            pass_mask = "+".join(sorted(mask))
            if score_counts is not None:
                record_histogram[kind, pass_mask, score_counts.get((i, dest.lower()), 0)] += 1
            by_mask[kind, pass_mask] += 1
            if n > 1:
                multi_masks[kind, "+".join(sorted(mask))] += 1
            for p in mask:
                inclusive[kind, p] += 1
                fs = passes[p]
                def satisfies(projection):
                    return all(set(src[f]).intersection(projection.get(f, ())) for f in fs)
                canonical = satisfies(summaries[dest])
                single_record = any(satisfies(keys[r]) for r in records[dest])
                support[kind, p, canonical, single_record] += 1
            degrees[kind] += 1

    total = sum(degrees.values())
    with_candidate = sum(count for n, count in histogram.items() if n)
    extra = sum(extra_by_signature.values())
    checked(total == expected["total"] == with_candidate + extra and dict(degrees) == expected["composition"]
            and with_candidate == expected["withCandidate"] and extra == expected["extra"]
            and len(bases) == expected["G"], "TOTALS")

    concentration = []
    for p, values in signatures.items():
        cells = defaultdict(lambda: [0, 0, 0])
        for sources, targets in values.values():
            cell = cells[bucket(sources), bucket(targets)]
            cell[0] += 1
            cell[1] += sources
            cell[2] += sources * targets
        checked(sum(x[2] for x in cells.values()) == sum(v for (k, q), v in inclusive.items() if q == p),
                "CONCENTRATION")
        concentration.extend(dict(passId=p, sourceBin=a, referenceBin=b, signatures=c[0],
                                  sources=c[1], incidences=c[2]) for (a, b), c in sorted(cells.items()))
    diagnostics = {}
    if score_counts is not None:
        checked(sum(n * count for (_, _, n), count in record_histogram.items()) == sum(score_counts.values())
                and sum(record_histogram.values()) == total, "GOLD_RECORD_PARTITION")
        diagnostics["goldRecordsByPassMask"] = [
            dict(base=kind, passMask=mask, recordsPerIncidence=n, incidences=count, goldRecordScores=n*count)
            for (kind,mask,n), count in sorted(record_histogram.items())]
    return dict(**diagnostics, scope="firstPhysicalFull", sourceEligible=len(eligible), resolvedReferences=len(bases),
                indexedReferences=len(summaries), composition=dict(degrees), incidences=total,
                withCandidate=with_candidate, additional=extra, degreeHistogram=dict(sorted(histogram.items())),
                passFields=passes, aliasFields=sorted(alias_fields),
                missingSource={f: missing_source[f] for f in fields},
                missingIndexedReference={f: missing_target[f] for f in fields},
                distinctMasks=[dict(base=k, passes=m, count=v) for (k, m), v in sorted(by_mask.items())],
                multiDestinationMasks=[dict(base=k, passes=m, count=v) for (k, m), v in sorted(multi_masks.items())],
                inclusive=[dict(base=k, passId=p, count=v) for (k, p), v in sorted(inclusive.items())],
                support=[dict(base=k, passId=p, summarySufficient=c, oneVersionSufficient=r, count=v)
                         for (k, p, c, r), v in sorted(support.items())],
                additionalBySourcePassUnion=dict(sorted(extra_by_signature.items())),
                queriedSignatureConcentration=concentration)
