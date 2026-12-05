"""P3 source denominators. All sets of versions and all destinations stay in custody."""
from incremental_order_census import require
from incremental_source_baseline import source_metrics, unprotected_sources


PROPAGATION = "PROPAGACAO_NA_ORIGEM"


def propagation_keys(versions, destinations, events):
    """Join the complete SQL event to the individual observation, origin and actual target."""
    by_id = {v["probeId"]: k for k, v in versions.items()}
    seen = set()
    proven = set()
    for event in events:
        k = by_id.get(event["observation"])
        require(k is not None and k not in seen, "DUPLICATE_OR_UNKNOWN_PROPAGATION")
        seen.add(k)
        if (k[:2] == (event["gestor"], event["origem"]) and versions[k]["metodo"] == PROPAGATION
                and versions[k]["estado"] == "RESOLVIDO" and destinations[k] is not None
                and destinations[k] == event["person"] and type(event["withPublishedRun"]) is bool):
            proven.add(k)
    return proven


def unexplained_sources(versions, destinations, previously_propagated, eligible, latest, proven, protected):
    missing = (unprotected_sources(versions, protected) | eligible) - latest.keys()
    early = {k for k in proven - eligible
             if previously_propagated.get(versions[k]["probeId"]) == destinations[k].lower()}
    return missing - early, early


def measure(ordinal, bases, destinations, first, current, latest, proven, early, population, group_counter):
    eligible = set(first)
    require(eligible == latest.keys() and current <= eligible, "ELIGIBLE_WITHOUT_DECISION")
    require(proven == early | (proven & eligible), "PROPAGATION_CHRONOLOGY")
    primary_targets = {k: r["publishedUuid"] for k, r in latest.items()
                       if r["resultado_publicacao"] != "INDEFINIDA"}
    require(all(v is not None for v in primary_targets.values()), "ACCEPTED_DESTINATION")
    primary, groups, misses, truth = source_metrics(bases, destinations, eligible, primary_targets, population, group_counter)
    # An INDEFINIDA remains an abstention on the primary ruler even when D4 subsequently links the version.
    operational = eligible | early
    current_targets = {k: destinations[k] for k in operational if destinations[k] is not None}

    def published(keys):
        return source_metrics(bases, destinations, keys, {k: current_targets[k] for k in keys if k in current_targets},
                              population, group_counter)[0]

    prior = {k for k, cut in first.items() if cut < ordinal}
    result = dict(currentlyEligible=len(current), previouslyEligible=len(prior), reevaluated=len(current & prior),
                  beforeFirstEligibility=len(early), afterEligibility=len(proven & eligible),
                  withOwnAbstention=sum(k in proven and k not in primary_targets for k in eligible),
                  propagationWithoutOwnDecision=published(early), allCurrentPropagations=published(proven),
                  expanded=published(operational))
    validate(primary, result, len(proven))
    return primary, groups, misses, truth, result


def validate(primary, report, propagated):
    for row in (primary, report["propagationWithoutOwnDecision"], report["allCurrentPropagations"], report["expanded"]):
        counts = ("eligible", "accepted", "trueAccepted", "falseAccepted", "withoutCrossManagerCounterpart",
                  "recallEligible", "linkedToTrueCounterpart", "falseNegatives")
        require(all(type(row[k]) is int and row[k] >= 0 for k in counts)
                and row["trueAccepted"] + row["falseAccepted"] == row["accepted"] <= row["eligible"]
                and row["linkedToTrueCounterpart"] <= row["trueAccepted"]
                and row["linkedToTrueCounterpart"] + row["falseNegatives"] == row["recallEligible"]
                and row["recallEligible"] + row["withoutCrossManagerCounterpart"] == row["eligible"]
                and row["observedFdr"] == (row["falseAccepted"] / row["accepted"] if row["accepted"] else None)
                and row["recall"] == (row["linkedToTrueCounterpart"] / row["recallEligible"] if row["recallEligible"] else None),
                "SOURCE_RULER_COUNTS")
    current, prior, overlap, early, late, abstentions = (report[k] for k in (
        "currentlyEligible", "previouslyEligible", "reevaluated", "beforeFirstEligibility", "afterEligibility", "withOwnAbstention"))
    pre = report["propagationWithoutOwnDecision"]
    prop = report["allCurrentPropagations"]
    require(all(type(n) is int and n >= 0 for n in (current, prior, overlap, early, late, abstentions))
            and overlap <= min(current, prior) and current + prior - overlap == primary["eligible"]
            and early == pre["eligible"] == pre["accepted"] and late <= primary["eligible"] and abstentions <= late
            and early + late == propagated == prop["eligible"] == prop["accepted"]
            and early + primary["eligible"] == report["expanded"]["eligible"], "SOURCE_RULER_OVERLAP")
