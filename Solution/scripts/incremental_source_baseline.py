"""Private post-publication P1 oracle. Only counts, numerical summaries and component hashes leave custody."""
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import time

from incremental_order_census import require


def digest(rows):
    # Sort serialized tuples, preserving duplicate rows and typed NULLs.
    encoded = sorted(json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False)
                     for row in rows)
    return hashlib.sha256(("\n".join(encoded) + "\n").encode()).hexdigest()


def historical_pairs(order, ordinal, quality):
    ref = json.loads(Path(__file__).with_name("incremental-p1-pair-baseline.json").read_bytes())
    return [quality[field] for field in ref["fields"]] == ref["orders"][order][ordinal - 1]


def component_rows(rows, stable, by_key, destinations, pending, fused, split, names):
    founders = defaultdict(list)
    members = defaultdict(list)
    for key, row in by_key.items():
        if row["currentUuid"]:
            members[row["currentUuid"]].append(stable[key])
    origin_names = {key[:2]: value[:2] for key, value in stable.items()}
    require(len(origin_names) == len(set(origin_names.values())), "STABLE_ORIGINS")
    origins = []
    for row in rows["origins"]:
        origin = origin_names[row["gestor"], row["origem"]]
        if row["initialUuid"]:
            founders[row["initialUuid"]].append(origin)
        if row["canonicalUuid"]:
            members[row["canonicalUuid"]].append(origin)
        origins.append((origin, row))
    for target in members.keys() | founders.keys():
        names[target] = digest([("founders", sorted(founders[target]))] if target in founders
                               else [("members", sorted(members[target]))])
    require(len({names[t] for t in members.keys() | founders.keys()}) == len(members.keys() | founders.keys()),
            "AMBIGUOUS_SEMANTIC_IDENTITY")

    decisions = [(name, r["versao"], r["estado"], names.get(r["initialUuid"]), names.get(r["canonicalUuid"]))
                 for name, r in origins]
    for row in rows["decisions"]:
        key = row["gestor"], row["origem"], row["versao"]
        # Rankings may permute within an exact tie. The publication and its destination remain literal.
        decisions.append((stable[key], row["ordinal"], row["status"], row["motivo"],
                          row["resultado_publicacao"], row["motivo_publicacao"],
                          names[row["publishedUuid"]] if row["publishedUuid"] else None,
                          row["score_melhor"], row["score_segundo"], row["margem"]))
    partitions = [(stable[k], names[target] if target else None) for k, target in destinations.items()]
    temporal = [(stable[k], r["sourceUtc"], r["ordinal"]) for k, r in by_key.items()]
    temporal.extend((names[r["personUuid"]], r["atributo"], r["valor_normalizado"], r["semantica_temporal"],
                     r["normalizacao_versao"], r["projection_fingerprint_sha256"], r["vigencia_inicio"], r["vigencia_fim"])
                    for r in rows["index"])
    effects = [(names[r["personUuid"]], {k: v for k, v in r.items() if k != "personUuid"}) for r in rows["gold"]]
    effects.extend((stable[k], r["estado"], r["metodo"], names[t] if t else None)
                   for k, r in by_key.items() for t in [r["currentUuid"]])
    require(not rows["facts"], "P1_UNEXPECTED_FACTS")
    return dict(decisionsByOrigin=decisions, identityPartitions=partitions,
                      pendingVersions=[stable[k] for k in pending], validity=temporal,
                      publishedEffects=effects, fusedBases=sorted(fused), splitBases=sorted(split))


def semantic_components(rows, stable, by_key, destinations, pending, fused, split, names, *, propagation_scope=None):
    started = time.monotonic()
    components = component_rows(rows, stable, by_key, destinations, pending, fused, split, names)
    from incremental_p3_causal import write_trace
    write_trace(components, rows, by_key, stable, destinations, names, propagation_scope)
    digests = {k: digest(v) for k, v in components.items()}
    import os
    target = os.environ.get("JORNADA_P3_TARGET_ORDER")
    if target in ("A", "B", "C"):
        from incremental_p3_progress import checkpoint
        require(target == os.environ.get("JORNADA_INCREMENTAL_ORDER"), "CAUSAL_TARGET_ORDER")
        checkpoint(os.environ["JORNADA_P3_CAUSAL_VARIANT"], target, len(rows["deliveries"]), digests,
                   Path(os.environ["JORNADA_V9_E2E_PRIVATE_ROOT"]),
                   timings=dict(snapshotSeconds=rows["causalSnapshotSeconds"],traceAndDigestSeconds=time.monotonic()-started))
    return digests


CAUSES = ("counterpartUnavailable", "blockingMiss", "belowThreshold", "margin", "resolutionRule",
          "historicalPendingResolvedOrigin", "pending", "establishedReference", "multipleOrUndetermined")


def unprotected_sources(by_key, protected):
    return {k for k, row in by_key.items() if not row["hasCpf"] and row["metodo"] not in protected}


def published_sources(bases, by_key, destinations, latest, protected, population, group_counter):
    eligible = unprotected_sources(by_key, protected)
    accepted = []
    for k in eligible:
        require(k in latest, "ELIGIBLE_WITHOUT_DECISION")
        if latest[k]["resultado_publicacao"] != "INDEFINIDA":
            require(destinations[k] is not None and latest[k]["publishedUuid"] == destinations[k],
                    "ACCEPTED_DESTINATION")
            accepted.append((k, destinations[k]))
    return source_metrics(bases, destinations, eligible, dict(accepted), population, group_counter)


def source_metrics(bases, destinations, eligible, accepted, population, group_counter):
    """Classify individual associations against every member of the published destination."""
    require(accepted.keys() <= eligible <= bases.keys(), "SOURCE_POPULATION")
    truth_members = defaultdict(set)
    published_members = defaultdict(set)
    for key, base in bases.items():
        truth_members[base].add(key)
        if destinations[key]:
            published_members[destinations[key]].add(key)
    groups = group_counter(bases, destinations, accepted.items(), population)
    truth = {k for k in eligible if any(peer[0] != k[0] for peer in truth_members[bases[k]])}
    correct = {k for k in truth & accepted.keys()
               if all(bases[peer] == bases[k] for peer in published_members[accepted[k]])
               and any(peer[0] != k[0] for peer in published_members[accepted[k]])}
    misses = truth - correct
    tp = sum(g["TrueAccepted"] for g in groups)
    fp = sum(g["FalseAccepted"] for g in groups)
    require(tp + fp == len(accepted) and len(correct) <= tp and len(truth) == len(correct) + len(misses),
            "SOURCE_RECONCILIATION")
    return (dict(eligible=len(eligible), trueAccepted=tp, falseAccepted=fp, accepted=len(accepted),
                 observedFdr=fp / len(accepted) if accepted else None, withoutCrossManagerCounterpart=len(eligible-truth),
                 recallEligible=len(truth), linkedToTrueCounterpart=len(correct), falseNegatives=len(misses),
                 recall=len(correct)/len(truth) if truth else None), groups, misses, truth_members)


def evaluation_witness(bases, keys_by_id, witness, before, decisions, truth_members):
    prior = defaultdict(set)
    for i, target in before.items():
        prior[target.lower()].add(keys_by_id[i])
    gold = defaultdict(list)
    silver = defaultdict(list)
    candidate_ids = {row["source"]:{p.lower() for p in row["candidates"]} for row in witness["sources"]}
    for row in witness["gold"]:
        require(row["person"].lower() in candidate_ids[row["source"]], "B1_CANDIDATE_MEMBERSHIP")
        gold[row["source"]].append(row)
    for row in witness["silver"]:
        silver[row["source"]].append(row)
    evidence = {}
    for row in witness["sources"]:
        i = row["source"]
        key = keys_by_id[i]
        base = bases[key]
        available = {p for p in truth_members[base] if p[0] != key[0]}
        candidates = {p.lower() for p in row["candidates"]}
        found = {p for target in candidates for p in prior[target] if p in available}
        found.update(keys_by_id[e["target"]] for e in silver[i] if keys_by_id[e["target"]] in available)
        reason = decisions[key]["motivo"]
        # ResolveRankedCore leaves Motivo null for an accepted decision. Keep the
        # stored NULL in the decision digest; only the aggregate needs a label.
        if reason is None and decisions[key]["status"] == "RESOLVIDO":
            reason = "RESOLVIDO_SEM_MOTIVO_RAW"
        published = decisions[key]["motivo_publicacao"]
        require(all(isinstance(s, str) and re.fullmatch(r"[A-Z0-9_]{1,160}", s) for s in (reason, published)),
                "DECISION_REASON_CODE")
        scores = defaultdict(list)
        for tag, evidence_rows in (("gold", gold[i]), ("silver", silver[i])):
            for e in evidence_rows:
                peer = keys_by_id[e["record"] if tag == "gold" else e["target"]]
                is_true = bases[peer] == base and peer[0] != key[0]
                if e["odds"] is not None:
                    for field in ("odds","posterior"):
                        value = Decimal(e[field])
                        require(value.is_finite(), "NONFINITE_SCORE")
                        scores[f"{tag}-{'true' if is_true else 'other'}-{field}"].append(value)
        evidence[key] = dict(available=len(available), recovered=len(found), missed=len(available-found),
                             goldCandidates=len(candidates), silverCandidates=len(silver[i]), b1EvidenceRows=len(gold[i]),
                             rawReason=reason, publicationReason=published, publication=decisions[key]["resultado_publicacao"],
                             margin=decisions[key]["margem"], scoreRanges={field:[str(min(x)),str(max(x))]
                                                                       for field,x in scores.items()})
    return evidence


def loss_cause(key, latest_eval, by_key, destinations, by_origin):
    proof = latest_eval.get(key)
    if proof:
        if not proof["available"]:
            return "counterpartUnavailable"
        if not proof["recovered"]:
            return "blockingMiss"
        if proof["rawReason"] == "ABAIXO_T_LINKAGE":
            return "belowThreshold"
        if proof["rawReason"] == "MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE":
            return "margin"
        if proof["rawReason"].startswith("V9_R1_") and proof["publication"] == "INDEFINIDA":
            return "resolutionRule"
    if not destinations[key]:
        if any(k[2] > key[2] and destinations[k] for k in by_origin[key[:2]]):
            return "historicalPendingResolvedOrigin"
        return "pending"
    if proof is None or by_key[key]["metodo"] in {"CPF_DETERMINISTICO","UUID_JORNADA_RETROALIMENTACAO","CORRECAO_GOVERNADA"}:
        return "establishedReference"
    return "multipleOrUndetermined"


def loss_counts(misses, truth_members, latest_eval, by_key, destinations, expected_pair_fn):
    from itertools import combinations
    origins = defaultdict(list)
    for k in by_key:
        origins[k[:2]].append(k)
    causes = {k:loss_cause(k, latest_eval, by_key, destinations, origins) for k in by_key}
    source = Counter(causes[k] for k in misses)
    pair = Counter()
    for members in truth_members.values():
        for a,b in combinations(members, 2):
            if destinations[a] and destinations[a] == destinations[b]:
                continue
            # A pair has two endpoints. Keep ambiguity explicit when their observed loss stages differ.
            c = {causes[a], causes[b]}
            pair[next(iter(c)) if len(c)==1 else "multipleOrUndetermined"] += 1
    require(sum(source.values()) == len(misses) and sum(pair.values()) == expected_pair_fn, "FN_CAUSE_TOTAL")
    return {name:{cause:counts[cause] for cause in CAUSES} for name,counts in (("sources",source),("pairs",pair))}


def fusion_history(path, bases, by_key, destinations, protected, evidence, truth_members, rows, before, keys_by_id):
    # Keep a private per-base history even before the first observed fusion.
    # B/C must explain the same A population even if neither order ever fuses it.
    residents = defaultdict(set)
    for k, target in destinations.items():
        if target:
            residents[target].add(bases[k])
    prior_bases = defaultdict(set)
    for i, target in before.items():
        prior_bases[target.lower()].add(bases[keys_by_id[i]])
    intervals = defaultdict(Counter)
    for r in rows["index"]:
        bound = "closed" if r["vigencia_fim"] is not None else "open"
        start = "technical" if isinstance(r["vigencia_inicio"], dict) else "business"
        start_value = r["vigencia_inicio"]
        # Only temporal endpoints of synthetic intervals are published, grouped across all affected bases.
        if isinstance(start_value, dict):
            start_value = "cut-" + str(start_value["goldCut"]) + "-source-rank-" + str(start_value["sourceRank"])
        end_value = r["vigencia_fim"] or "current"
        intervals[r["personUuid"]][f"{r['semantica_temporal']}/{bound}/{start}/{start_value}/{end_value}"] += 1
    with path.open("x") as out:
        for base, keys in truth_members.items():
            targets = {destinations[k] for k in keys if destinations[k]}
            reasons = Counter()
            evaluated = Counter()
            mechanisms = Counter()
            for key in keys:
                target = destinations[key]
                if not target or len(residents[target]) <= 1:
                    continue
                previous = prior_bases[target.lower()]
                if len(previous) > 1:
                    mechanism = "alreadyImpureBeforeLinkage"
                elif key in evidence and previous and base not in previous:
                    mechanism = "publicationIntoDifferentBase"
                elif not previous:
                    mechanism = "impureNewDestination"
                elif base in previous:
                    mechanism = "residentOfContaminatedDestination"
                else:
                    mechanism = "establishedOutsideEvaluatedSources"
                mechanisms[mechanism] += 1
            score_ranges = defaultdict(list)
            for k in keys:
                if k not in evidence:
                    continue
                e = evidence[k]
                reasons["raw-" + e["rawReason"]] += 1
                reasons["publication-" + e["publicationReason"]] += 1
                for field in ("available","recovered","missed","goldCandidates","silverCandidates","b1EvidenceRows"):
                    evaluated[field] += e[field]
                for field, bounds in e["scoreRanges"].items():
                    score_ranges[field].extend(Decimal(x) for x in bounds)
                if e["margin"] is not None:
                    score_ranges["persisted-margin"].append(Decimal(str(e["margin"])))
            index = Counter()
            for target in targets:
                index.update(intervals[target])
            record = dict(base=base, versions=len(keys), references=len(targets),
                          fused=any(len(residents[t])>1 for t in targets),
                          protected=sum(by_key[k]["metodo"] in protected for k in keys),
                          reasons=reasons, retrieval=evaluated, intervals=index, mechanisms=mechanisms,
                          scores={f:[str(min(v)),str(max(v))] for f,v in score_ranges.items()})
            out.write(json.dumps(record, separators=(",",":")) + "\n")


def contrast_fusions(root, impacts):
    affected = {base for changed in impacts for cut in changed for base in cut["fused"]}
    report = []
    for number, order in enumerate("ABC",1):
        first = {}
        for ordinal in range(1,9):
            totals = Counter()
            data = {field:Counter() for field in ("reasons","retrieval","intervals","mechanisms")}
            scores = defaultdict(list)
            seen = set()
            with (root/f"round-{number}"/f"fusion-private-{ordinal}.jsonl").open() as stream:
                for line in stream:
                    row = json.loads(line)
                    base = row["base"]
                    if base not in affected:
                        continue
                    require(base not in seen, "FUSION_TRACE_DUPLICATE")
                    seen.add(base)
                    for field in ("versions","protected","references"):
                        totals[field] += row[field]
                    if row["fused"]:
                        first.setdefault(base, ordinal)
                        totals["fusedBases"] += 1
                    for field, counts in data.items():
                        counts.update(row[field])
                    for field, bounds in row["scores"].items():
                        scores[field].extend(Decimal(x) for x in bounds)
            require(totals["fusedBases"] == len(impacts[number-1][ordinal-1]["fused"]), "FUSION_TRACE_TOTAL")
            report.append(dict(order=order,cut=ordinal,affectedPopulation=len(affected),present=len(seen),
                               firstFusion=sum(c==ordinal for c in first.values()),**totals,**data,
                               scores={f:[str(min(v)),str(max(v))] for f,v in scores.items()}))
    return report
