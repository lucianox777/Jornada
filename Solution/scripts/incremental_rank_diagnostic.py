"""Private row alignment for the two incremental runs. Export counts only."""
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import json


def check(value, code):
    if not value:
        raise ValueError("INCREMENTAL_DIAGNOSTIC_" + code)


def key(*values):
    return json.dumps(values, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def source(row):
    return key(row["gestor"], row["origem"], row["versao"])


def labels(rows):
    # Prefer the stable initial origin(s) that name an identity, even when a
    # later publication changes its members. A reference without a founder in
    # this view is named by its published members. No rank is an anchor.
    founders = defaultdict(set)
    members = defaultdict(set)
    for row in rows["origins"]:
        for field, anchors in (("initialUuid", founders), ("canonicalUuid", members)):
            if row[field]:
                anchors[row[field].lower()].add(key("origin", row["gestor"], row["origem"]))
    for row in rows["versions"]:
        if row["currentUuid"]:
            members[row["currentUuid"].lower()].add(key("version", source(row)))
    result = {}
    for person in founders.keys() | members.keys():
        anchor = key("founder", sorted(founders[person])) if person in founders else key("members", sorted(members[person]))
        result[person] = sha256(anchor.encode()).hexdigest()
    check(len(set(result.values())) == len(result), "AMBIGUOUS_LABEL")
    return result


def normalize_cut(rows, witness, observation_ids, ordinal, historical, *, g4=False):
    names = historical.setdefault("labels", {})
    names.update(labels(rows))
    pairs = historical.setdefault("persistedPairs", {})

    def name(person):
        if person is None:
            return None
        check(person.lower() in names, "UNANCHORED_PERSON")
        return names[person.lower()]

    def named(row):
        return {f: name(v) if f.endswith("Uuid") else v for f, v in row.items()}

    tables = defaultdict(dict)

    def put(dataset, k, row):
        check(k not in tables[dataset], "DUPLICATE_KEY")
        tables[dataset][k] = row

    by_id = {int(i): s for i, s in observation_ids}
    check(len(by_id) == len(rows["versions"]) == len(set(by_id.values())), "OBSERVATION_MAP")
    this_cut = {}
    for r in rows["versions"]:
        k = source(r)
        put("versions", k, named(r))
        put("links", k, {"person": name(r["currentUuid"]), "method": r["metodo"], "status": r["estado"]})
    for r in rows["origins"]:
        put("origins", source(r), named(r))
    partitions = defaultdict(list)
    for k, v in tables["links"].items():
        if v["person"] is not None:
            partitions[v["person"]].append(k)
    for k, v in partitions.items():
        put("partitions", k, {"members": sorted(v)})
    for r in rows["decisions"]:
        k = key(r["ordinal"], source(r))
        fields = named(r)
        fields.pop("firstUuid")
        fields.pop("secondUuid")
        put("decisions", k, fields)
        raw = [r["firstUuid"], r["secondUuid"]]
        if r["ordinal"] == ordinal:
            check(source(r) not in this_cut, "DUPLICATE_DECISION")
            this_cut[source(r)] = raw
            pairs[k] = raw
        else:
            check(k in pairs and raw == pairs[k], "HISTORICAL_RANK_CHANGED")
    for r in rows["deliveries"]:
        put("deliveries", key(r["ordinal"]), r)
    for r in rows["gold"]:
        put("gold", name(r["personUuid"]), named(r))
    for r in rows["facts"]:
        put("facts", key(r["gestor"], r["fato"], r["versao_interna"]), named(r))
    # Multiple physical intervals for a key remain distinct. Compare singleton
    # values by field and the complete ordered multiset in the general case.
    intervals = defaultdict(list)
    for r in rows["index"]:
        k = key(name(r["personUuid"]), r["atributo"], r["valor_normalizado"], r["normalizacao_versao"],
                r["projection_fingerprint_sha256"])
        intervals[k].append(named(r))
    for k, v in intervals.items():
        put("index", k, v[0] if len(v) == 1 else {"intervals": sorted(map(lambda x: key(x), v))})

    check(witness["cut"] == ordinal, "WRONG_CUT")
    sources = {r["source"]: r for r in witness["sources"]}
    check(len(sources) == len(witness["sources"]) and {by_id[i] for i in sources} == set(this_cut), "SCORE_CENSUS")
    groups = defaultdict(list)
    for i, r in sources.items():
        groups[r["group"]].append(by_id[i])
    for i, r in sources.items():
        put("silverGroups", by_id[i], {"members": sorted(groups[r["group"]])})
    for e in witness["silver"]:
        check(e["source"] in sources and e["target"] in sources, "SILVER_EDGE")
        put("silverScores", key(by_id[e["source"]], by_id[e["target"]]), {"odds": e["odds"], "posterior": e["posterior"]})

    best = defaultdict(dict)
    candidates = {i: {p.lower() for p in r["candidates"]} for i, r in sources.items()}
    for e in witness["gold"]:
        i, p = e["source"], e["person"].lower()
        check(p in candidates[i] and (e["odds"] is None) == (e["posterior"] is None), "GOLD_EVIDENCE")
        raw = {"odds": e["odds"], "posterior": e["posterior"]}
        check(("excludedByG4" in e) == g4 and type(e.get("excludedByG4", False)) is bool, "G4_WITNESS")
        if g4:
            raw["excludedByG4"] = e["excludedByG4"]
        put("goldRecordScores", key(by_id[i], name(p), by_id[e["record"]]), raw)
        if e["odds"] is not None:
            odds = Decimal(e["odds"])
            check(odds.is_finite(), "EXACT_SCORE")
            if g4 and e["excludedByG4"]:
                continue
            if p not in best[i] or odds > best[i][p]:
                best[i][p] = odds
    for i, candidates_at_source in candidates.items():
        k = by_id[i]
        put("candidates", k, {"members": sorted(name(p) for p in candidates_at_source)})
        # Within equal scores the admitted C# ranking uses Guid.CompareTo.
        # Canonical D-format hex compares in the same unsigned field order.
        ranking = sorted(sorted(best[i]), key=best[i].__getitem__, reverse=True)
        sql_pair = [p.lower() for p in this_cut[k] if p is not None]
        aligned = sql_pair == ranking[:2] and (this_cut[k][0] is not None or this_cut[k][1] is None)
        buckets = defaultdict(list)
        for p in ranking:
            buckets[best[i][p]].append(name(p))
        put("rank", k, {"groups": [(str(score), sorted(group)) for score, group in buckets.items()]})
        put("rawRank", k, {"order": [name(p) for p in ranking], "publishedTopTwo": [name(p) for p in sql_pair], "aligned": aligned})
    return tables


def compare_cut(left, right, ordinal):
    changes = {}
    changed = {}
    for table in sorted(left.keys() | right.keys()):
        a, b = left.get(table, {}), right.get(table, {})
        only_a, only_b = a.keys() - b.keys(), b.keys() - a.keys()
        fields = Counter()
        keys = set(only_a | only_b)
        for k in a.keys() & b.keys():
            if a[k] != b[k]:
                keys.add(k)
                fields.update(f for f in a[k].keys() | b[k].keys() if f not in a[k] or f not in b[k] or a[k][f] != b[k][f])
        changes[table] = dict(rowsA=len(a), rowsB=len(b), onlyA=len(only_a), onlyB=len(only_b),
                              different=len(keys), fields=dict(fields))
        changed[table] = keys
    raw_a, raw_b = left.get("rawRank", {}), right.get("rawRank", {})
    unaligned_a = {k for k, v in raw_a.items() if not v["aligned"]}
    unaligned_b = {k for k, v in raw_b.items() if not v["aligned"]}
    tied = (changed.get("rawRank", set()) - changed.get("rank", set()) - changed.get("candidates", set()) - unaligned_a - unaligned_b
            - {k for k in changed.get("rawRank", set()) if k not in left.get("rank", {}) or k not in right.get("rank", {})})
    decision = changed.get("decisions", set())
    links = changed.get("links", set())
    affected_members = set()
    for identity in changed.get("partitions", set()):
        for tables in (left, right):
            affected_members.update(tables.get("partitions", {}).get(identity, {}).get("members", []))
    return dict(cut=ordinal, tables=changes, unverifiedRanksA=len(unaligned_a), unverifiedRanksB=len(unaligned_b), exactTieOrderChanges=len(tied),
                exactTieTopTwoChanges=sum(raw_a[k]["publishedTopTwo"] != raw_b[k]["publishedTopTwo"] for k in tied),
                exactTieWithDecisionChange=sum(key(ordinal, k) in decision for k in tied),
                exactTieWithLinkChange=len(tied & links), exactTieInChangedPartition=len(tied & affected_members),
                changedPartitionMembers=len(affected_members),
                equivalent=not unaligned_a and not unaligned_b and all(not v for k, v in changed.items() if k != "rawRank")
                           and changed.get("rawRank", set()) == tied)
