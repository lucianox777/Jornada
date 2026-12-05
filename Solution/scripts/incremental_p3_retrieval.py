"""Reconstruct the pre-decision candidate union inside custody."""
from collections import defaultdict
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
