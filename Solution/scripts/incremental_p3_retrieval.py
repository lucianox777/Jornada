"""Reconstruct the pre-decision candidate union inside custody."""
from collections import defaultdict
from decimal import Decimal
from incremental_order_census import require


def reconcile(snapshot, ranking):
    require((snapshot["cut"], snapshot["run"]) == (ranking["cut"], ranking["run"]), "CAUSAL_PRE_RUN")
    index = defaultdict(set)
    for row in snapshot["keys"]:
        index[row["feature"], row["value"]].add(row["person"])
    expected = {row["source"]: row["candidates"] for row in ranking["sources"]}
    require(len(expected) == len(ranking["sources"]), "CAUSAL_PRE_SOURCE")
    witnesses = {}
    for source in snapshot["sources"]:
        identifier = source["id"]
        require(identifier in expected and identifier not in witnesses, "CAUSAL_PRE_SOURCE")
        matches = defaultdict(list)
        for rule in source["passes"]:
            clauses = []
            for clause in rule["Clauses"]:
                feature = clause["Feature"]
                hits = {value: index.get((feature, value), set()) for value in clause["Values"]}
                clauses.append((feature, hits))
            require(bool(clauses) and all(hits for _, hits in clauses), "CAUSAL_PRE_PASS")
            people = set.intersection(*(set.union(*hits.values()) for _, hits in clauses))
            for person in people:
                keys = [[feature, sorted(v for v, owners in hits.items() if person in owners)]
                        for feature, hits in clauses]
                matches[person].append([rule["PassId"], keys])
        require(set(matches) == set(expected[identifier]) and len(matches) == len(expected[identifier]),
                "CAUSAL_PRE_CANDIDATES")
        witnesses[identifier] = dict(matches)
    require(witnesses.keys() == expected.keys(), "CAUSAL_PRE_SOURCE")
    for score in ranking["gold"]:
        origins = snapshot["origins"][score["person"]]
        require(score["person"] in witnesses[score["source"]]
                and any(r["ObservationId"] == score["record"] for origin in origins for r in origin["Observations"]),
                "CAUSAL_PRE_SCORED_ORIGIN")
    return witnesses


def decision_inputs(snapshot, matches, stable_keys, person_name):
    """Join pre-decision witnesses to stable source keys inside the private trace."""
    ledger = defaultdict(list)
    for origin, revision, event, state, result, canonical, target, complete, phase in snapshot["events"]:
        ledger[origin].append([revision, event, state, result, person_name(canonical) if canonical else None,
                               person_name(target) if target else None, complete, phase])
    persons = {}
    for uid in snapshot["origins"]:
        evidence = []
        for origin in snapshot["origins"][uid]:
            members = sorted(stable_keys[o["ObservationId"]] for o in origin["Observations"])
            require(members and all(m[:2] == members[0][:2] for m in members), "CAUSAL_PRE_ORIGIN")
            revision = origin["Version"]
            events = sorted(ledger[origin["OriginId"]], key=lambda e: e[0])
            require(len(events) == len({e[0] for e in events}), "CAUSAL_PRE_EVENT")
            flags = [origin[k] for k in ("HasCpf", "HasGovernedCorrection", "HasUuidFeedback",
                                         "HasConflictingProtectedLink", "HasPriorProbabilisticAssociation",
                                         "HasPublishedFounderProof")]
            evidence.append([members[0][:2], revision, origin["State"], members, flags, events])
        persons[person_name(uid)] = sorted(evidence)
    # Index row multiplicities are retained by observation. A current Gold
    # contribution cannot be silently replaced by a propagated Silver alias.
    contributors = defaultdict(lambda: defaultdict(list))
    for category in ("aliasKeys", "goldKeys"):
        for record in snapshot[category]:
            for key in record["keys"]:
                contributors[record["person"], key["Feature"], key["Value"]][category].append(
                    [stable_keys[record["observation"]], record["method"]] if category == "aliasKeys" else True)
    admissible = {(row["person"], row["feature"], row["value"]) for row in snapshot["keys"]}
    require(contributors.keys() == admissible, "CAUSAL_PRE_CONTRIBUTORS")
    key_proofs = [[person_name(uid), feature, value, contributors[uid, feature, value]]
                  for uid, feature, value in sorted(admissible)]
    return dict(keys=key_proofs, sources=[[stable_keys[source], {person_name(uid): rows for uid, rows in hits.items()}]
                         for source, hits in matches.items()], origins=persons)


def compare_inputs(old, new, decisions, evidence, publications):
    """Keep an individual chain private, publishing only counts by proof status."""
    from collections import Counter
    sides = [trace["retrieval"] for trace in (old, new)]
    candidates = [{tuple(source): hits for source, hits in side["sources"]} for side in sides]
    supports = [{(uid, feature, value): contributors for uid, feature, value, contributors in side["keys"]}
                for side in sides]
    d4 = {tuple(source): uid for source, uid, _ in new["events"]}
    established = set()
    for person, origins in sides[1]["origins"].items():
        for owner, revision, state, members, _, events in origins:
            if state == "REFERENCIA" and any(e[0] == revision and e[2] == state and e[4] == person
                                             and e[6] is True and e[7] in ("INGESTAO", "PUBLICADO") for e in events):
                established.update((tuple(obs), person) for obs in members if obs[:2] == owner)
    chains = []
    shared = candidates[0].keys() & candidates[1].keys()
    counters = Counter(added=0, removed=0, provedByD4=0, withoutIndividualProof=0,
                       verifiedSources=len(shared), reviewedDecisions=0, candidatesOnSourcesOnlyP1=0, candidatesOnSourcesOnlyP3=0)
    for source in sorted(candidates[0].keys() & candidates[1].keys()):
        before, after = [side[source] for side in candidates]
        if decisions[0][source] != decisions[1][source]:
            counters["reviewedDecisions"] += 1
            chains.append(dict(source=source, decisions=[s[source] for s in decisions],
                               scored=[s[source] for s in evidence], publications=[s[source] for s in publications],
                               before=before, after=after))
        for person in sorted(before.keys() ^ after.keys()):
            gained = person in after
            side = int(gained)
            passes = (after if gained else before)[person]
            reasons = []
            key_changes = []
            for name, clauses in passes:
                # Every match of one mandatory clause must be newly made
                # possible by a verified D4 alias. Check all passing paths.
                explained_pass = False
                for feature, values in clauses:
                    caused = []
                    for value in values:
                        key = person, feature, value
                        support = supports[side][key]
                        key_changes.append([name, feature, value, supports[0].get(key), supports[1].get(key)])
                        aliases = support.get("aliasKeys", [])
                        def verified_move(obs, method):
                            observation = tuple(obs)
                            target = d4.get(observation)
                            if target is None or (observation, target) not in established:
                                return False
                            if gained:
                                return method == "PROPAGACAO_NA_ORIGEM" and target == person
                            moved = supports[1].get((target, feature, value), {}).get("aliasKeys", [])
                            return (method == "LINKAGE_PROBABILISTICO" and target != person
                                    and [obs, "PROPAGACAO_NA_ORIGEM"] in moved)
                        caused.append(key not in supports[1-side] and not support.get("goldKeys")
                                      and bool(aliases) and all(verified_move(obs, method) for obs, method in aliases))
                    explained_pass |= bool(caused) and all(caused)
                reasons.append([name, explained_pass])
            # A completely new or renamed Gold identity requires separate evidence.
            proven = (person in sides[0]["origins"] and person in sides[1]["origins"]
                      and all(ok for _, ok in reasons))
            chains.append(dict(source=source, candidate=person, gained=gained, passes=passes,
                               reasons=reasons, keyChanges=key_changes, directlyExplained=proven,
                               originEvidence=[s["origins"].get(person, []) for s in sides],
                               scored=[s[source] for s in evidence],
                               decisions=[s[source] for s in decisions],
                               publications=[s[source] for s in publications]))
            counters["added" if gained else "removed"] += 1
            counters["provedByD4" if proven else "withoutIndividualProof"] += 1
    # A source that leaves r1 no longer issues a candidate query at all.
    # Record this separately from a changed result on a shared source.
    for side, other in ((0, 1), (1, 0)):
        for source in sorted(candidates[side].keys() - candidates[other].keys()):
            for person, passes in candidates[side][source].items():
                chains.append(dict(source=source, admissionSide=side, person=person, passes=passes,
                                   decision=decisions[side][source], publication=publications[side][source],
                                   propagation=d4.get(source)))
                counters["candidatesOnSourcesOnlyP1" if side == 0 else "candidatesOnSourcesOnlyP3"] += 1
    return chains, dict(counters)


def order_disposition(coverage, comparisons, cuts):
    require(len(coverage) == len(comparisons) == len(cuts) == 8, "CAUSAL_EXTENDED_CUTS")
    require(all(row["incompatible"] == 0 for row in coverage), "CAUSAL_INCOMPATIBLE")
    for detail, cut in zip(comparisons, cuts):
        witness = detail["retrievalProof"]
        require(set(witness) == {"verifiedSources", "reviewedDecisions", "added", "removed",
                                 "provedByD4", "withoutIndividualProof", "candidatesOnSourcesOnlyP1", "candidatesOnSourcesOnlyP3"}
                and all(type(n) is int and n >= 0 for n in witness.values())
                and witness.get("verifiedSources") == detail["sharedSources"]
                and witness["reviewedDecisions"] == detail["changedOwnDecisions"]
                and witness["added"] + witness["removed"] ==
                    witness["provedByD4"] + witness["withoutIndividualProof"]
                and cut["p3Comparison"]["sourceFdrWithinLimit"] is True, "CAUSAL_EXTENDED_WITNESS")
    if all(row["unexplained"] == 0 for row in coverage):
        return "ORDINARY"
    final = cuts[-1]["p3Comparison"]
    require("identityPartitions" not in final["differentComponents"]
            and all(delta == 0 for delta in final["pairDifferences"].values()), "CAUSAL_FINAL_PARTITIONS_PAIRS")
    return "RESIDUAL_REVIEW"


def cascaded_bindings(chains, groups, evidence, publications, pre, protected):
    """Restrict attribution to a singleton whose new published winner was admitted by D4."""
    by_source = defaultdict(list)
    for entry in chains:
        if "candidate" in entry:
            by_source[tuple(entry["source"])].append(entry)
    proven = set()
    for source, entries in by_source.items():
        if groups[0][source] != groups[1][source] or len(groups[0][source]) != 1:
            continue
        if not all(e["gained"] and e["directlyExplained"] for e in entries):
            continue
        before, after = [side[source] for side in publications]
        gained = {e["candidate"] for e in entries}
        if (before[3] is not None or after[3] not in gained or before[2] in protected
                or after[1:3] != ["RESOLVIDO", "LINKAGE_PROBABILISTICO"]):
            continue
        a, b = [s[source] for s in evidence]
        if a["gold"] != [r for r in b["gold"] if r[0] not in gained]:
            continue
        if b["silver"] != [r for r in a["silver"] if tuple(r[0]) not in pre]:
            continue
        old, new = entries[0]["decisions"]
        if old[2] != "INDEFINIDA" or new[2] != "ASSOCIACAO_EXISTENTE" or new[4] != after[3]:
            continue
        # Demand a unique winner in the exact scorer evidence and a complete
        # competitive universe. A tie or missing score leaves the chain open.
        best = {}
        for person, _, odds, posterior in b["gold"]:
            if odds is not None and posterior is not None:
                pair = Decimal(odds), Decimal(posterior)
                best[person] = max(best.get(person, pair), pair)
        if best.keys() != set(b["candidates"]) or after[3] not in best:
            continue
        odds, posterior = best[after[3]]
        if posterior >= Decimal("0.95") and all(odds - score >= Decimal("0.5")
                                                for person, (score, _) in best.items() if person != after[3]):
            proven.add(source)
    return proven


def historical_changes(traces, previous):
    """Track exact changed rows with multiplicity; persistence alone conveys no attribution."""
    from collections import Counter
    from incremental_p3_causal import row_string
    by_side = {}
    counters = {}
    for key in ("decisionsByOrigin", "publishedEffects", "identityPartitions"):
        left, right = [Counter(map(row_string, trace["components"][key])) for trace in traces]
        for side, changes in (("removed", left-right), ("added", right-left)):
            label = key + "." + side
            old = Counter(previous.get(label, {}))
            retained = old & changes
            counters[label] = dict(carried=retained.total(), newlyChanged=(changes-retained).total(),
                                   noLongerChanged=(old-retained).total())
            by_side[label] = changes
    return by_side, counters
