"""Aggregate the stopped cut without altering source eligibility or its acceptance gate."""
from collections import defaultdict

from incremental_order_census import require


# This is the entire public vocabulary. Origin, observation and person keys stay private.
CATEGORIES = ("referenceWithPublishedRun", "referenceWithoutRun", "unexplained")
COUNTS = ("versions", "eligibleBeforeThisRun", "residentBeforeThisRun", "inCurrentWitness",
          "pureDestination", "impureDestination", "unassigned")


def diagnose(ordinal, missing, versions, bases, destinations, before, eligible_ids, witness_ids, events):
    by_id = {}
    for event in events:
        obs = event["observation"]
        require(obs not in by_id, "DUPLICATE_PROPAGATION_WITNESS")
        by_id[obs] = event
    membership = defaultdict(set)
    for key, person in destinations.items():
        if person is not None:
            membership[person].add(bases[key])
    counts = {name: dict.fromkeys(COUNTS, 0) for name in CATEGORIES}
    for key in missing:
        version = versions[key]
        obs = version["probeId"]
        person = destinations[key]
        event = by_id.get(obs)
        group = "unexplained"
        if (version["metodo"] == "PROPAGACAO_NA_ORIGEM" and version["estado"] == "RESOLVIDO" and person is not None
                and event and (event["gestor"], event["origem"]) == key[:2] and event["person"] == person):
            group = "referenceWithPublishedRun" if event["withPublishedRun"] else "referenceWithoutRun"
        row = counts[group]
        row["versions"] += 1
        row["eligibleBeforeThisRun"] += obs in eligible_ids
        row["residentBeforeThisRun"] += obs in before
        row["inCurrentWitness"] += obs in witness_ids
        outcome = "unassigned" if person is None else (
            "pureDestination" if membership[person] == {bases[key]} else "impureDestination")
        row[outcome] += 1
    return {"cut": ordinal, "missingIndividualDecisions": len(missing), "groups": counts}


def public_receipt(data, cut):
    require(type(data) is dict and set(data) == {"cut", "missingIndividualDecisions", "groups"}
            and type(data["cut"]) is int and data["cut"] == cut and 1 <= cut <= 8
            and type(data["missingIndividualDecisions"]) is int and data["missingIndividualDecisions"] > 0
            and type(data["groups"]) is dict and set(data["groups"]) == set(CATEGORIES), "SOURCE_GAP_SCHEMA")
    for row in data["groups"].values():
        require(type(row) is dict and set(row) == set(COUNTS) and all(type(n) is int and n >= 0 for n in row.values())
                and all(n <= row["versions"] for n in row.values())
                and row["versions"] == row["pureDestination"] + row["impureDestination"] + row["unassigned"],
                "SOURCE_GAP_COUNTS")
    require(sum(row["versions"] for row in data["groups"].values()) == data["missingIndividualDecisions"],
            "SOURCE_GAP_POPULATION")
    return data
