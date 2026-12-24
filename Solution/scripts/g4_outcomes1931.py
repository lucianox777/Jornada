"""Post-publication only. Pair authenticated synthetic cuts without comparing UUIDs between jobs."""
from collections import Counter, defaultdict

from decision_aggregate1931 import check, classify
from scale_fusions import target


def identity(version):
    return version["base"], version["ordinal"]


def stock(data):
    versions = {}
    members = defaultdict(set)
    for v in data["versions"].values():
        key = identity(v)
        check(key not in versions)
        dest = target(v)
        versions[key] = dest
        if dest:
            members[dest].add(key[0])
    return versions, members


def destination(key, versions, members, brother):
    dest = versions[key]
    if dest is None:
        return "pending"
    others = members[dest] - {key[0]}
    if not others:
        return "ownPure"
    return "stillWithTwin" if brother.get(key[0]) in others else "other"


def associations(data, route, brother):
    versions = data["versions"]
    origins = data["origins"]
    true, twins = set(), set()
    for row in data[route]:
        link = row["Links"][0]
        if link is None:
            continue
        key = identity(versions[str(row["Id"])])
        targets = {owner: {versions[str(i)]["base"] if route == "silver" else origins[str(i)] for i in ids}
                   for owner, ids in zip(row["People"], row["Membership"], strict=True)}
        if classify(key[0], targets, link) == "true":
            true.add(key)
        if brother.get(key[0]) in targets[link]:
            twins.add(key)
    return true, twins


def compare(baseline, arm):
    """One cut, after artifact authentication and logical corpus checks by the caller."""
    check(arm["g4"] and not baseline.get("g4") and arm["cut"] == baseline["cut"])
    for field in ("seed", "order", "decisionProfile", "parent", "child", "configuration", "runtime"):
        check(baseline["header"][field] == arm["header"][field])
    brother = {a:b for x,y in arm["twins"] for a,b in ((x,y),(y,x))}
    check(len(brother) == 2 * len(arm["twins"]))
    versions, members = stock(arm)
    check(all(identity(v) in versions for v in baseline["versions"].values()))
    def outcomes(keys):
        counts = Counter(destination(k, versions, members, brother) for k in keys)
        check(sum(counts.values()) == len(keys))
        return dict(counts)
    report = {}
    exposed = set()
    for route in ("runner", "cpf", "silver"):
        prior, twins = associations(baseline, route, brother)
        now, _ = associations(arm, route, brother)
        exposed.update(twins)
        report[route] = dict(trueBefore=len(prior), trueAfter=len(now), trueAbsent=len(prior-now),
                             trueAdded=len(now-prior), absentDestinations=outcomes(prior-now),
                             twinLinks=len(twins), destinations=outcomes(twins))
    return dict(routes=report, twinVersions=len(exposed), destinations=outcomes(exposed))


def pair_bounds(before, after):
    """No individual assignments survive for the control. Bound gross losses of TP."""
    check(before["truePairs"] == after["truePairs"])
    a, b, total = before["tp"], after["tp"], before["truePairs"]
    check(0 <= a <= total and 0 <= b <= total)
    return dict(netLoss=a-b, minimum=max(0, a-b), maximum=min(a, total-b))
