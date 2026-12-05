"""Individual P1/P3 comparison inside custody. Only counts from the closed vocabulary leave the job."""
from collections import Counter, defaultdict
import gzip
import json
import os
from pathlib import Path

from incremental_order_census import metrics, require


def write_trace(components, rows, by_key, stable, destinations, names, propagation_scope):
    variant = os.environ.get("JORNADA_P3_CAUSAL_VARIANT")
    if not variant:
        return
    require(variant in ("P1", "P3"), "CAUSAL_VARIANT")
    ordinal = len(rows["deliveries"])
    root = Path(os.environ["JORNADA_V9_E2E_PRIVATE_ROOT"])
    folder = root / ("round-" + os.environ["INCREMENTAL_ROUND"])
    require(root.resolve() == root and root.parent == Path(os.environ["RUNNER_TEMP"])
            and root.name.startswith("winner38.") and folder.is_dir() and not folder.is_symlink(),
            "CAUSAL_CUSTODY")
    witness = json.loads((folder / f"rank-{ordinal}.json").read_bytes())
    trace = build_trace(variant, os.environ["JORNADA_INCREMENTAL_ORDER"], ordinal, witness, components,
                        rows, by_key, stable, destinations, names, propagation_scope)
    if os.environ.get("JORNADA_P3_TARGET_ORDER") == trace["order"]:
        from incremental_p3_retrieval import decision_inputs, reconcile
        with gzip.open(folder / f"pre-decision-{ordinal}.json.gz", "rt", encoding="utf-8") as stream:
            pre_decision = json.load(stream)
        matches = reconcile(pre_decision, witness)
        stable_keys = {row["probeId"]: stable[key] for key, row in by_key.items()}
        named = {uid.lower(): name for uid, name in names.items()}
        trace["retrieval"] = decision_inputs(pre_decision, matches, stable_keys, lambda uid: named[uid.lower()])
        from incremental_p3_index import prove
        trace["indexWitness"] = prove(folder, ordinal, rows, by_key, stable, destinations, names)
    with gzip.open(folder / f"causal-{ordinal}.json.gz", "xt", compresslevel=1, encoding="utf-8") as out:
        json.dump(trace, out, separators=(",", ":"), allow_nan=False)


def build_trace(variant, order, ordinal, witness, components, rows, by_key, stable, destinations, names, propagation_scope):
    by_id = {v["probeId"]: k for k, v in by_key.items()}
    require(witness["cut"] == ordinal and len(by_id) == len(by_key), "CAUSAL_WITNESS")
    keys = {i: stable[k] for i, k in by_id.items()}
    public_names = {i.lower(): n for i, n in names.items()}
    def person(uid):
        return public_names[uid.lower()]
    evidence = {}
    for r in witness["sources"]:
        k = keys[r["source"]]
        require(k not in evidence, "CAUSAL_DUPLICATE_SOURCE")
        evidence[k] = dict(candidates=sorted(person(i) for i in r["candidates"]), gold=[], silver=[])
    for r in witness["gold"]:
        evidence[keys[r["source"]]]["gold"].append(
            (person(r["person"]), keys[r["record"]], r["odds"], r["posterior"]))
    for r in witness["silver"]:
        evidence[keys[r["source"]]]["silver"].append((keys[r["target"]], r["odds"], r["posterior"]))
    for e in evidence.values():
        for section in ("gold", "silver"):
            e[section].sort(key=lambda row: json.dumps(row, separators=(",", ":")))
    require((propagation_scope is not None) == (variant == "P3"), "CAUSAL_PROPAGATION_SCOPE")
    early, first = propagation_scope or (set(), {})
    events = []
    current_origin = {(r["gestor"],r["origem"]):r for r in rows["origins"]}
    revisions = {(r["gestor"],r["origem"],r["versao"]):r for r in rows["causalEvents"]}
    for e in rows.get("propagationEvents", []):
        k = by_id[e["observation"]]
        require(k[:2] == (e["gestor"], e["origem"]) and destinations[k] == e["person"]
                and by_key[k]["metodo"] == "PROPAGACAO_NA_ORIGEM", "CAUSAL_EVENT")
        origin = current_origin[k[:2]]
        revision = revisions[k[:2] + (origin["versao"],)]
        require(origin["estado"] == revision["estado"] == "REFERENCIA"
                and origin["canonicalUuid"] == revision["person"] == e["person"]
                and revision["completo"] and (revision["cut"] is not None) == e["withPublishedRun"]
                and (revision["cut"] is None or 1 <= revision["cut"] <= ordinal), "CAUSAL_ESTABLISHED_REFERENCE")
        require((k in early) != (k in first), "CAUSAL_ELIGIBILITY_HISTORY")
        events.append((stable[k], person(e["person"]), first.get(k)))
    origin_keys = {k[:2]: stable[k][:2] for k in by_key}
    ledger = []
    for e in rows["causalEvents"]:
        ledger.append((origin_keys[e["gestor"], e["origem"]], e["versao"], e["tipo"], e["estado"], e["resultado"],
                       person(e["person"]) if e["person"] else None, person(e["target"]) if e["target"] else None,
                       e["completo"], e["cut"]))
    fields = [(stable[k], v["hasCpf"], v["causalName"], v["causalMother"], v["causalBirth"], v["sourceUtc"], v["ordinal"])
              for k, v in by_key.items()]
    from incremental_p3_gold import capture as capture_gold
    from incremental_p3_validity import capture
    validity = capture(rows, by_id, by_key, stable, ordinal)
    return dict(goldWitness=capture_gold(rows, by_id, by_key, stable), validityWitness=validity, variant=variant, cut=ordinal, order=order, components=components, events=events,
                evidence=sorted(evidence.items()), groups=_groups(witness["sources"], keys), ledger=ledger, sourceFields=fields)


def _groups(sources, keys):
    groups = {}
    for row in sources:
        groups.setdefault(row["group"], []).append(keys[row["source"]])
    return sorted(sorted(members) for members in groups.values())


def row_string(row):
    return json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _partition_impacts(partitions, pre):
    old, new = partitions
    truth = {k:k[1] for k in old}
    scores = [metrics(truth, side)[0] for side in partitions]
    intersection = {k: (old[k], new[k]) if old[k] is not None and new[k] is not None else None for k in old}
    common, _, _ = metrics(truth, intersection)
    impure = []
    for side in partitions:
        bases = defaultdict(set)
        for k, person in side.items():
            if person is not None:
                bases[person].add(truth[k])
        impure.append({k for k, person in side.items() if person is not None and len(bases[person]) > 1})
    added = impure[1] - impure[0]
    return dict(introducedFalsePairs=scores[1]["fp"]-common["fp"], removedFalsePairs=scores[0]["fp"]-common["fp"],
                introducedTruePairs=scores[1]["tp"]-common["tp"], removedTruePairs=scores[0]["tp"]-common["tp"],
                newlyImpureVersions=len(added), noLongerImpureVersions=len(impure[0]-impure[1]),
                basesWithNewlyImpureVersions=len({truth[k] for k in added}),
                newlyImpureUnchangedBinding=sum(old[k] == new[k] for k in added),
                newlyImpurePropagatedBeforeEligibility=len(added & pre))


def classify_rows(old, new, expected_old, expected_new, explained, *, private_chains=None):
    from incremental_source_baseline import digest
    require(old["variant"] == "P1" and new["variant"] == "P3"
            and (old["order"], old["cut"]) == (new["order"], new["cut"]), "CAUSAL_ALIGNMENT")
    left, right = old["components"], new["components"]
    require(left.keys() == right.keys() == expected_old.keys() == expected_new.keys(), "CAUSAL_COMPONENTS")
    for name in left:
        require(digest(left[name]) == expected_old[name] and digest(right[name]) == expected_new[name],
                "CAUSAL_HISTORICAL_REPRODUCTION")
    require(digest(old["sourceFields"]) == digest(new["sourceFields"]), "CAUSAL_SOURCE_FIELDS")
    ledgers = [{(tuple(row[0]), row[1]): row[2:] for row in t["ledger"]} for t in (old, new)]
    require(all(len(m) == len(t["ledger"]) for m,t in zip(ledgers, (old, new))), "CAUSAL_DUPLICATE_LEDGER")
    ledger_changes = {k for k in ledgers[0].keys() | ledgers[1].keys() if ledgers[0].get(k) != ledgers[1].get(k)}
    evidence = [{tuple(k): v for k, v in trace["evidence"]} for trace in (old, new)]
    groups = [{k: members for g in trace["groups"] for members in [frozenset(map(tuple, g))] for k in members}
              for trace in (old, new)]
    require(all(g.keys() == e.keys() for g, e in zip(groups, evidence)), "CAUSAL_GROUPS")
    events = {tuple(k): person for k, person, first in new["events"]}
    early = {tuple(k) for k, _, first in new["events"] if first is None}
    require(len(events) == len(new["events"]) and not old["events"], "CAUSAL_EVENT_CENSUS")
    # Source + ordinal identify a raw probabilistic decision. A previous exemption only
    # applies to the exact same historical row at later cuts.
    pre = early & (evidence[0].keys() - evidence[1].keys())
    event_origins = {k[:2] for k in events}
    ledger_counts = dict(changed=len(ledger_changes), changedOrigins=len({k[0] for k in ledger_changes}),
                         onPropagatedOrigins=sum(k[0] in event_origins for k in ledger_changes),
                         outsidePropagatedOrigins=sum(k[0] not in event_origins for k in ledger_changes))

    # Compare private bindings and independently recompute the people affected by fusion and split.
    # A partition delta is attributed directly only for the version with a verified D4 event.
    partitions = [{tuple(k): target for k, target in side["identityPartitions"]} for side in (left, right)]
    require(partitions[0].keys() == partitions[1].keys(), "CAUSAL_VERSION_UNIVERSE")
    different = {k for k in partitions[0] if partitions[0][k] != partitions[1][k]}
    direct = {k for k in different if partitions[0][k] is None and k in events and partitions[1][k] == events[k] and k not in evidence[1]}
    changed_people = {v[k] for k in direct for v in partitions if v[k] is not None}
    for side, bindings in zip((left, right), partitions):
        _, fused, split = metrics({k:k[1] for k in bindings}, bindings)
        require(set(side["fusedBases"]) == fused and set(side["splitBases"]) == split, "CAUSAL_BASE_IMPACTS")
    gold_rows = [{row[0]:row[1] for row in side["publishedEffects"] if len(row) == 2} for side in (left, right)]
    changed_gold = Counter()
    fields = {"goldState", "servingState", "cpf", "status_cpf", "nome_completo", "nome_mae", "data_nascimento",
              "fontes_distintas", "estado_concordancia", "completude_nucleo"}
    for target in gold_rows[0].keys() & gold_rows[1].keys():
        a,b = (g[target] for g in gold_rows)
        require(a.keys() == b.keys() and a.keys() <= fields, "CAUSAL_GOLD_FIELDS")
        for field in a:
            if a[field] != b[field]:
                changed_gold[field] += 1
    # An unchanged key with a different boundary is distinct from a new or removed blocking value.
    index_rows = []
    for side in (left, right):
        index = defaultdict(Counter)
        for row in (side["validity"] if expected_old["validity"] != expected_new["validity"] else ()):
            if len(row) == 8:
                index[tuple(row[:6])][row_string(row[6:])] += 1
        index_rows.append(index)
    index_counts = dict(addedKeys=len(index_rows[1].keys()-index_rows[0].keys()),
                        removedKeys=len(index_rows[0].keys()-index_rows[1].keys()),
                        changedIntervalsOnSameKeys=sum(index_rows[0][k] != index_rows[1][k]
                            for k in index_rows[0].keys() & index_rows[1].keys()))
    protected = {"CPF_DETERMINISTICO", "UUID_JORNADA_RETROALIMENTACAO", "CORRECAO_GOVERNADA", "CONFLITO_GOVERNADO"}
    links = [{tuple(row[0]): row for row in side["publishedEffects"] if len(row) == 4}
             for side in (left, right)]
    require(all(m.keys() == partitions[0].keys() for m in links), "CAUSAL_LINK_CENSUS")
    broken = {k for k, before in links[0].items() if before[2] in protected and links[1][k][1:] != before[1:]}
    direct -= broken
    raw = [{tuple(row[0]):row[2:] for row in side["decisionsByOrigin"]
            if len(row) == 10 and row[1] == new["cut"]} for side in (left, right)]
    cascade = set()
    retrieval_proof = {}
    if private_chains is not None:
        from incremental_p3_retrieval import cascaded_bindings, compare_inputs
        chains, retrieval_proof = compare_inputs(old, new, raw, evidence, links)
        private_chains.extend(chains)
        cascade = cascaded_bindings(chains, groups, evidence, links, pre, protected)
    # An unrelated unexplained binding must not mask a provable fusion elsewhere,
    # and a fusion on the same destination must not be attributed to propagation alone.
    unresolved_bindings = different - direct - cascade
    unresolved_people = {m[k] for k in unresolved_bindings for m in partitions if m[k] is not None}
    uncertain_fusions = {k[1] for k in unresolved_bindings}
    for side in partitions:
        uncertain_fusions.update(k[1] for k, target in side.items() if target in unresolved_people)
    uncertain_splits = {k[1] for k in unresolved_bindings}
    from incremental_p3_validity import publication_changes
    temporal_pairs = publication_changes(old, new, groups, evidence, ledgers,
        {k for side in links for k, v in side.items() if v[2] in protected}, explained)
    temporal = [set(values) for values in zip(*temporal_pairs)] if temporal_pairs else [set(), set()]
    from incremental_p3_gold import proven_publications
    proven_gold = proven_publications(old, new, direct | cascade)
    from incremental_p3_index import explain
    valid_index = explain(old, new, direct | cascade, proven_gold)
    classifications = {}
    correlated = Counter()

    for name in left:
        if expected_old[name] == expected_new[name]:
            classifications[name] = dict(removed=0, added=0, directD4Removed=0, directD4Added=0,
                                         unexplainedRemoved=0, unexplainedAdded=0)
            continue
        a, b = (Counter(map(row_string, side[name])) for side in (left, right))
        removed, added = a-b, b-a
        direct_old = direct_new = 0
        invalid_old = invalid_new = 0
        projected_old = projected_new = 0
        if name == "publishedEffects":
            projected_old, projected_new = [
                sum(changes[row_string([person, values[person]])] for person in proven_gold)
                for changes, values in zip((removed, added), gold_rows)]
        index_old = index_new = 0
        if name == "validity":
            def proven_index(row):
                data = json.loads(row)
                return len(data) == 8 and tuple(data[:6]) in valid_index
            index_old,index_new = [sum(n for row,n in changes.items() if proven_index(row)) for changes in (removed,added)]
        temporal_old = temporal_new = 0
        if name == "decisionsByOrigin":
            temporal_old = sum(removed[r] for r in temporal[0])
            temporal_new = sum(added[r] for r in temporal[1])
            for encoded, n in removed.items():
                row = json.loads(encoded)
                if len(row) == 10:
                    key, cut = tuple(row[0]), row[1]
                    if cut == new["cut"] and key in pre:
                        explained.add(encoded)
                    if encoded in explained:
                        direct_old += n
        if name in ("identityPartitions", "pendingVersions"):
            def from_proven_version(encoded):
                value = json.loads(encoded)
                return tuple(value[0] if name == "identityPartitions" else value) in direct
            direct_old = sum(n for row, n in removed.items() if from_proven_version(row))
            direct_new = sum(n for row, n in added.items() if from_proven_version(row))
        if name in ("fusedBases", "splitBases"):
            uncertain = uncertain_fusions if name == "fusedBases" else uncertain_splits
            direct_old, direct_new = [sum(n for r,n in changes.items() if json.loads(r) not in uncertain)
                                      for changes in (removed,added)]
        if name == "publishedEffects":
            old_links = {tuple(row[0]): row for row in left[name] if len(row) == 4 and isinstance(row[0], list)}
            for encoded, n in added.items():
                row = json.loads(encoded)
                if len(row) == 2 and row[0] in changed_people:
                    correlated["changedGoldRowsOnAffectedDestinations"] += n
                if len(row) != 4 or not isinstance(row[0], list):
                    continue
                source, status, method, target = row
                key = tuple(source)
                if status != "RESOLVIDO" or method != "PROPAGACAO_NA_ORIGEM" or events.get(key) != target:
                    continue
                former = old_links[key]
                require(former[3] == partitions[0][key], "CAUSAL_P1_LINK")
                if (key in broken or former[2] not in ("LINKAGE_PROBABILISTICO", "PENDENTE_PROBABILISTICO")
                        or former[3] not in (None, target)):

                    continue
                matched = min(n, removed[row_string(former)])
                direct_old += matched
                direct_new += matched
        if name == "validity":
            for values, label in ((removed, "indexRowsRemovedOnAffectedDestinations"),
                                  (added, "indexRowsAddedOnAffectedDestinations")):
                for row, n in values.items():
                    value = json.loads(row)
                    if len(value) == 8 and value[0] in changed_people:
                        correlated[label] += n
        if name == "publishedEffects":
            for side, rows in zip(links, (removed, added)):
                count = sum(rows[row_string(side[k])] for k in broken)
                if rows is removed:
                    invalid_old = count
                else:
                    invalid_new = count
        cascaded = [0, 0]
        if private_chains is not None and name in ("publishedEffects", "identityPartitions", "pendingVersions", "decisionsByOrigin"):
            for side, changes in enumerate((removed, added)):
                for encoded, n in changes.items():
                    row = json.loads(encoded)
                    if name == "decisionsByOrigin":
                        if len(row) == 10 and row[1] == new["cut"] and tuple(row[0]) in cascade:
                            explained.add(("cascade", side, encoded))
                        matched = ("cascade", side, encoded) in explained
                    elif name == "pendingVersions":
                        matched = tuple(row) in cascade
                    else:
                        matched = isinstance(row[0], list) and tuple(row[0]) in cascade
                    if matched:
                        cascaded[side] += n
        classifications[name] = dict(removed=removed.total(), added=added.total(), directD4Removed=direct_old,
                                     directD4Added=direct_new, temporalRemoved=temporal_old, temporalAdded=temporal_new,
                                     goldRemoved=projected_old, goldAdded=projected_new, indexRemoved=index_old, indexAdded=index_new, incompatibleRemoved=invalid_old, incompatibleAdded=invalid_new,
                                     unexplainedRemoved=removed.total()-cascaded[0]-direct_old-invalid_old-temporal_old-projected_old-index_old,
                                     unexplainedAdded=added.total()-cascaded[1]-direct_new-invalid_new-temporal_new-projected_new-index_new)
        if private_chains is not None:
            classifications[name].update(cascadeRemoved=cascaded[0], cascadeAdded=cascaded[1])
    shared = evidence[0].keys() & evidence[1].keys()
    changed = {k for k in shared if evidence[0][k] != evidence[1][k]}
    group_changes = {k for k in shared if groups[0][k] != groups[1][k]}
    previous_only = evidence[0].keys() - evidence[1].keys()
    require(all(e.keys() == decisions.keys() for e, decisions in zip(evidence, raw)), "CAUSAL_SCORER_DECISIONS")
    changed_decision = {k for k in shared if raw[0][k] != raw[1][k]}
    only_group_loss = {k for k in group_changes if groups[0][k] > groups[1][k]
                       and groups[0][k] - groups[1][k] <= pre}
    details = Counter()
    for key in changed_decision:
        old_raw, new_raw = raw[0][key], raw[1][key]
        if old_raw[:2] + old_raw[5:] != new_raw[:2] + new_raw[5:]:
            details["changedRawOrScores"] += 1
        if old_raw[2:5] != new_raw[2:5]:
            details["changedPublication"] += 1
        if old_raw[2] == "INDEFINIDA" and new_raw[2] != "INDEFINIDA":
            details["abstentionToAcceptance"] += 1
        if old_raw[2] != "INDEFINIDA" and new_raw[2] == "INDEFINIDA":
            details["acceptanceToAbstention"] += 1
        a, b = (e[key] for e in evidence)
        if a["candidates"] != b["candidates"]:
            details["differentCandidateSet"] += 1
        for field, index in (("gold", 1), ("silver", 0)):
            before_rows, after_rows = (Counter(map(row_string, rows[field])) for rows in (a, b))
            changed_rows = (before_rows-after_rows).keys() | (after_rows-before_rows).keys()
            if changed_rows:
                details[field + "EvidenceChanged"] += 1
                if all(tuple(json.loads(encoded)[index]) in early for encoded in changed_rows):
                    details[field + "EvidenceChangesOnlyPropagatedVersions"] += 1
        if key in group_changes:
            details["differentGroup"] += 1
        if key in only_group_loss:
            details["groupLostOnlyPropagatedVersions"] += 1
    coverage = Counter(compared=0, compatible=0, incompatible=0, unexplained=0)
    for counts in classifications.values():
        for side in ("Removed", "Added"):
            total = counts[side.lower()]
            attributed = counts.get("cascade" + side, 0) + counts["directD4" + side] + counts.get("temporal" + side, 0) + counts.get("gold" + side, 0) + counts.get("index" + side, 0)
            invalid = counts.get("incompatible" + side, 0)
            unknown = counts["unexplained" + side]
            require(min(attributed, invalid, unknown) >= 0 and total == attributed + invalid + unknown,
                    "CAUSAL_COVERAGE")
            coverage.update(compared=total, compatible=attributed, incompatible=invalid, unexplained=unknown)
    return dict(retrievalProof=retrieval_proof, coverage=dict(coverage), components=classifications, sharedSources=len(shared), changedBindings=len(different),
                directlyPropagatedChangedBindings=len(direct), changedBindingsSharedScorer=len(different & shared),
                previouslyUnassignedNowPropagated=sum(partitions[0][k] is None for k in direct),
                priorAbstentionsAmongOmitted=sum(raw[0][k][2] == "INDEFINIDA" for k in pre),
                changedOwnDecisions=len(changed_decision), changedOwnDecisionsWithIdenticalWitness=len(
                    changed_decision - changed - group_changes), groupChangesOnlyLossOfPropagated=len(only_group_loss),
                ledgerChanges=ledger_counts, changedGoldFields=changed_gold, indexDifferences=index_counts, decisionDetails=details,
                downstream=correlated, partitionImpact=_partition_impacts(partitions, early), missingBecausePropagated=len(pre),
                otherOnlyP1=len(previous_only-pre),
                onlyP3=len(evidence[1].keys()-evidence[0].keys()), changedRankingEvidence=len(changed),
                changedGroup=len(group_changes))
