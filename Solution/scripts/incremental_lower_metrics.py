"""Private evaluator. Call once per arm with origin-level admission and publication witnesses."""
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class OriginOutcome:
    origin: tuple[str, str, str]
    base: str
    cut: int
    reference_before: bool
    created_identity: str | None
    by_lower: bool
    later_counterpart: bool


def metrics(rows):
    origins, created = set(), set()
    counts = Counter()
    for row in rows:
        if row.origin in origins or not row.base or row.cut < 1:
            raise ValueError("Invalid or repeated origin")
        origins.add(row.origin)
        if row.by_lower and not row.created_identity:
            raise ValueError("Lower publication requires a created identity")
        if not row.reference_before and not row.later_counterpart:
            counts["newThroughHorizon"] += 1
        if row.created_identity:
            if row.created_identity in created:
                raise ValueError("Repeated creation event")
            created.add(row.created_identity)
        counts["represented" if row.reference_before else "newAtDecision"] += 1
        if row.created_identity:
            if row.reference_before:
                kind = "immediate"
            elif row.later_counterpart:
                kind = "retrospective"
            else:
                kind = "withoutObservedCounterpart"
            counts["created_" + kind] += 1
            if row.by_lower:
                counts["lowerCreates"] += 1
                counts["lower_" + kind] += 1

    def ratio(numerator, denominator):
        return {"numerator": numerator, "denominator": denominator,
                "estimate": numerator / denominator if denominator else None}

    n_new = len(created) - counts["created_immediate"]
    return {
        "origins": len(origins),
        "coverageAtDecision": ratio(n_new, counts["newAtDecision"]),
        "coverageThroughHorizon": ratio(counts["created_withoutObservedCounterpart"], counts["newThroughHorizon"]),
        "immediateDuplication": ratio(counts["created_immediate"], counts["represented"]),
        "retrospectiveAmongCreatedWithoutPriorReference": ratio(counts["created_retrospective"], n_new),
        "lowerImmediateFOR": ratio(counts["lower_immediate"], counts["lowerCreates"]),
        "lowerRetrospectiveFOR": ratio(counts["lower_retrospective"], counts["lowerCreates"]),
    }
