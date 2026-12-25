"""Post-publication synthetic diagnostics only. Never used to rank a candidate."""
from collections import Counter, defaultdict
from decision_aggregate1931 import check, veto
from scale_fusions import target


def emptied(row):
    records = row["Records"]
    return bool(records) and all(map(veto, records))


def exposures(data):
    """One incidence per source evaluation, not one per evidence record."""
    check(data["g4"])
    twins = {a:b for x,y in data["twins"] for a,b in ((x,y),(y,x))}
    vs = data["versions"]
    for route in ("runner","cpf","silver"):
        for row in data[route]:
            if not emptied(row):
                continue
            check(not row["TieGroups"] and row["Decisions"][0]["MelhorCandidatoUuid"] is None)
            source = vs[str(row["Id"])]
            base = source["base"]
            owners = {r["Owner"] for r in row["Records"]}
            members = {vs[str(i)]["base"] if route=="silver" else data["origins"][str(i)]
                       for owner,ids in zip(row["People"],row["Membership"],strict=True) if owner in owners for i in ids}
            check(bool(members))
            category = "self" if base in members else "twin" if twins.get(base) in members else "other"
            levels = sorted({(r["Person"],r["Mother"],r["Mask"]) for r in row["Records"]})
            yield route, category, (base,source["ordinal"]), tuple(levels), len(members)>1


def creations(data):
    """Direct exposure to an emptied ranking. Count distinct destinations, not witnesses."""
    check(data["g4c"] and data["g4"])
    versions = {str(i):v for i,v in data["versions"].items()}
    dests = defaultdict(set)
    for item in versions.values():
        if d := target(item):
            dests[item["base"]].add(d)
    units = defaultdict(set)
    counts = Counter()
    for route in ("runner","silver","cpf"):
        for row in data[route]:
            if not emptied(row):
                continue
            counts[route] += 1
            if route == "cpf":  # ordinary CPF handling, never an r1 proposal
                continue
            item = versions[str(row["Id"])]
            pub = item.get("publication")
            if pub and pub["resultado_publicacao"] == "NOVA_IDENTIDADE":
                dest = pub["publishedUuid"].lower()
                units[dest].add(item["base"])
    split = {d for d,bases in units.items() if any(dests[b]-{d} for b in bases)}
    return dict(emptiedByRoute=dict(counts), created=len(units), splitAtCut=len(split))
