"""Independently derive each published interval from projected Gold and Silver inputs."""
from collections import defaultdict
import gzip
import json
from incremental_order_census import require


def prove(folder, cut, rows, by_key, stable, destinations, names):
    with gzip.open(folder / f"projection-{cut}.json.gz","rt",encoding="utf-8") as stream:
        projection = json.load(stream)
    sources = {r[0]:r[1:] for r in projection["sources"]}
    gold = {r[0].lower():r[1:] for r in projection["gold"]}
    require(len(sources) == len(by_key) == len(projection["sources"]) and len(gold) == len(projection["gold"]),
            "CAUSAL_INDEX_SOURCES")
    timestamps = rows["causalIndexClocks"]
    require(set(gold) == {v["personUuid"].lower() for v in rows["gold"] if v["goldState"] == "REFERENCIA"},
            "CAUSAL_INDEX_GOLD")
    seeds = defaultdict(list)
    semantics = {}
    for key, record in by_key.items():
        person = destinations[key]
        source_keys = sources[record["probeId"]]
        if person is not None and person.lower() in gold:
            for feature,value,alias in source_keys:
                require(alias is True, "CAUSAL_INDEX_SOURCE_ALIAS")
                semantics[person.lower(),feature,value] = "VERSIONED_ALIAS"
                seeds[person.lower(),feature,value].append((record["sourceUtc"],stable[key]))
    for person, features in gold.items():
        for feature,value,alias in features:
            key = person,feature,value
            temporal = "VERSIONED_ALIAS" if alias else "STABLE_IDENTITY_DATUM"
            require(semantics.setdefault(key,temporal) == temporal, "CAUSAL_INDEX_SEMANTICS")
            seeds[person,feature,value].append((timestamps[person][0],None))
    actual = {(r[0].lower(),r[1],r[2]):r[3:] for r in rows["causalIndexIntervals"]}
    require(actual.keys() == seeds.keys() and len(actual) == len(rows["causalIndexIntervals"]), "CAUSAL_INDEX_KEYS")
    result = []
    public_names = {k.lower():v for k,v in names.items()}
    for (person,feature,value), items in seeds.items():
        method,normalization,fingerprint,start,end = actual[person,feature,value]
        current = any(k is None for _,k in items)
        lower = min(t for t,_ in items)
        upper = None if current else max(t for t,_ in items)
        require(method == semantics[person,feature,value] and normalization == projection["normalization"] and fingerprint == projection["fingerprint"]
                and (start,end) == (lower,upper), "CAUSAL_INDEX_INTERVAL")
        sources_used = sorted(k for _,k in items if k is not None)
        result.append((public_names[person],feature,value,method,normalization,fingerprint,sources_used,current,
                       timestamps[person][1] if current else None))
    return result


def explain(old, new, direct, gold):
    def facts(trace):
        return {tuple(r[:6]): (frozenset(map(tuple,r[6])),r[7],r[8]) for r in trace.get("indexWitness", [])}
    a,b = facts(old),facts(new)
    allowed = set()
    for key in a.keys() | b.keys():
        sources0, current0, clock0 = a.get(key,(set(),False,None))
        sources1, current1, clock1 = b.get(key,(set(),False,None))
        changed_sources = sources0 ^ sources1
        # Match the specific alias contributors. An unrelated link on the same person is insufficient.
        if not changed_sources <= direct:
            continue
        if current0 != current1 and key[0] not in gold:
            continue
        if current0 and current1 and clock0 != clock1 and key[0] not in gold:
            continue
        if changed_sources or (current0 != current1 and key[0] in gold):
            allowed.add(key)
    return allowed
