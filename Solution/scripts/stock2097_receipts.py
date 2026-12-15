"""Reconcile individual private D7/census/proposal rows; emit aggregates only."""
from collections import Counter, defaultdict

KINDS = ("ESTOQUE_2097_ISOLADO", "ESTOQUE_2097_GRUPO_COESO")


def _require(ok, code):
    if not ok:
        raise ValueError("STOCK2097_" + code)


def _count(value):
    _require(type(value) is int and value >= 0, "INVALID_COUNT")
    return value


def summarize(private, published, cap):
    """Published is a separately read SQL mapping id -> persisted creation kind."""
    _require(private["stock2097"] is True and type(cap) is int and cap >= 2, "RECEIPT_MODE")
    observations = private["observations"]
    ids = {r["ObservationId"] for r in observations}
    _require(len(ids) == len(observations) == private["result"]["Avaliados"], "OBSERVATION_COVERAGE")
    evidence = private["stockEvidence"]
    _require({int(k) for k in evidence} == ids and len(evidence) == len(ids), "D7_COVERAGE")
    totals, candidates, origins = Counter(), Counter(), Counter()
    for row in observations:
        receipt = evidence[str(row["ObservationId"])]
        census = row["Census"]
        for field in ("CandidatePeople", "SecureRecords", "ComparedRecords", "ScoreableRecords", "PeopleWithoutScoreableEvidence"):
            _count(census[field])
        for field in ("CandidateIncidences", "WithoutOrigins", "WithoutSecureRecords", "WithSecureRecords",
                      "AllSecureRecordsAbstained", "SecureRecords", "ComparedRecords", "ScoreableRecords"):
            totals[field] += _count(receipt[field])
        _require(type(receipt["ExplicitLimit"]) is bool, "D7_LIMIT_TYPE")
        _require(receipt["CandidateIncidences"] == census["CandidatePeople"]
                 == receipt["WithoutSecureRecords"] + receipt["WithSecureRecords"]
                 and receipt["WithoutOrigins"] <= receipt["WithoutSecureRecords"], "D7_BALANCE")
        for field in ("SecureRecords", "ComparedRecords", "ScoreableRecords"):
            _require(receipt[field] == census[field], "D7_RECORD_BALANCE")
        _require(receipt["ScoreableRecords"] <= receipt["ComparedRecords"] <= receipt["SecureRecords"], "D7_RECORD_ORDER")
        counts = {k: _count(v) for k, v in receipt["CandidateReasons"].items()}
        _require(sum(counts.values()) == receipt["WithoutSecureRecords"], "D7_REASON_BALANCE")
        _require(receipt["ExplicitLimit"] or receipt["AllSecureRecordsAbstained"]
                 + receipt["WithoutSecureRecords"] == census["PeopleWithoutScoreableEvidence"], "D7_ABSTENTION_BALANCE")
        candidates.update(counts)
        origins.update({k: _count(v) for k, v in receipt["ExcludedOriginReasons"].items()})
        totals["ExplicitLimitObservations"] += receipt["ExplicitLimit"]
    proposals = private["stockProposals"]
    by_id = {p["id"]: p for p in proposals}
    _require(len(by_id) == len(proposals) and set(by_id) <= ids and set(published) <= set(by_id), "PROPOSAL_COVERAGE")
    groups = defaultdict(list)
    for p in proposals:
        _require(p["kind"] in KINDS and type(p["size"]) is int and 1 <= p["size"] <= cap,
                 "PROPOSAL_KIND_SIZE")
        _require(p["id"] not in published or published[p["id"]] == p["kind"], "PUBLISHED_KIND")
        groups[p["group"]].append(p)
    sizes = Counter()
    created_groups = 0
    for members in groups.values():
        _require(all(p["size"] == len(members) and p["leader"] == min(q["id"] for q in members)
                     and p["kind"] == members[0]["kind"] for p in members), "GROUP_BALANCE")
        if members[0]["kind"] == KINDS[1] and any(p["id"] in published for p in members):
            created_groups += 1
            sizes[str(len(members))] += 1
    return dict(schema="STOCK2097_CUT_V1", candidateIncidences=dict(totals),
                zeroSecureRecordCandidateReasons=dict(candidates), excludedOriginReasons=dict(origins),
                units=dict(candidateReasons="CANDIDATE_PERSON_INCIDENCES_PER_QUERY",
                           originReasons="EXCLUDED_ORIGIN_INCIDENCES_PER_CANDIDATE_PER_QUERY"),
                proposedObservations=len(proposals), publishedObservations=len(published),
                publishedByKind=dict(Counter(published.values())), cohesiveGroupsCreated=created_groups,
                cohesiveGroupSizes=dict(sizes), frozenMaximumObservationsPerIdentity=cap)
