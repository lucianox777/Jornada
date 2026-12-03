"""Private reconciliation of an incremental package against its independent oracle."""
from collections import Counter, defaultdict
from math import comb


ORDERS = {
    "A": (("SEHAB", "SMADS", "SMDET", "SMS"), ("SEHAB", "SMADS", "SMDET", "SMS")),
    "B": (("SMS", "SMDET", "SMADS", "SEHAB"), ("SMS", "SMDET", "SMADS", "SEHAB")),
    "C": (("SMADS", "SMS", "SEHAB", "SMDET"), ("SMDET", "SEHAB", "SMS", "SMADS")),
}


def require(condition, code):
    if not condition:
        raise ValueError("INCREMENTAL_ORDER_" + code)


def pairs(sizes):
    return sum(comb(n, 2) for n in sizes)


def metrics(bases, destinations):
    """Keys are physical source versions. Unresolved versions predict no pair."""
    require(bases.keys() == destinations.keys(), "ORACLE_COVERAGE")
    actual = Counter(bases.values())
    joint = Counter((bases[v], target) for v, target in destinations.items() if target is not None)
    predicted = Counter()
    residents = defaultdict(set)
    by_base = defaultdict(set)
    for (base, target), count in joint.items():
        predicted[target] += count
        residents[target].add(base)
        by_base[base].add(target)
    fused = {base for people in residents.values() if len(people) > 1 for base in people}
    split = {base for base, targets in by_base.items() if len(targets) > 1}
    tp, predicted_pairs, true_pairs = pairs(joint.values()), pairs(predicted.values()), pairs(actual.values())
    return dict(versions=len(bases), people=len(actual), resolved=sum(predicted.values()), truePairs=true_pairs,
                predictedPairs=predicted_pairs, tp=tp, fp=predicted_pairs-tp, fn=true_pairs-tp,
                recall=tp/true_pairs if true_pairs else None,
                fdr=(predicted_pairs-tp)/predicted_pairs if predicted_pairs else None,
                fusedGold=sum(len(group)>1 for group in residents.values()), fusedBases=len(fused),
                splitBases=len(split)), fused, split


def pending_census(ordinal, admitted_at, decisions, pending, active_groups, before):
    # Preserve admission age across re-evaluation. A newly resolved version leaves the pending set.
    require(set(decisions) == set(active_groups), "GROUP_COVERAGE")
    old = set(before)
    fresh = {v for v in decisions if admitted_at[v] == ordinal}
    revisited = set(decisions) - fresh
    require((set(pending) | old | set(decisions)) <= set(admitted_at), "UNKNOWN_VERSION")
    fresh_versions = {v for v in admitted_at if admitted_at[v] == ordinal}
    groups = defaultdict(set)
    for v, group in active_groups.items():
        groups[group].add(v)
    mixed = [members for members in groups.values() if members & fresh and members & revisited]
    return dict(prior=len(old), entered=len(pending-old), exited=len(old-pending), balance=len(pending),
                freshEligible=len(fresh), priorReevaluated=len(revisited), priorPendingReevaluated=len(revisited & old),
                returnedToPending=len(pending - old - fresh_versions), priorResolved=len(revisited-pending),
                oldestAgePackages=max((ordinal-admitted_at[v] for v in pending),default=None),
                groupsNewOnly=sum(members <= fresh for members in groups.values()),
                groupsPriorOnly=sum(members <= revisited for members in groups.values()), mixedGroups=len(mixed),
                mixedAcrossManagers=sum(len({v[0] for v in members})>1 for members in mixed))
