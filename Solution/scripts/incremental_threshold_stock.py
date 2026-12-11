"""Aggregate a published stock against the private oracle after a cut."""
from incremental_order_census import metrics
from incremental_p5_measure import require


def stock_quality(cuts, rows):
    oracle = {}
    for cut in cuts:
        for code, base in cut["origins"].items():
            origin = (cut["manager"], code)
            require(oracle.setdefault(origin, base) == base, "CONTRAST_ORIGIN_TRUTH")
    assignments = {}
    pending = 0
    for row in rows["origins"]:
        origin = (row["gestor"], row["origem"])
        require(origin not in assignments, "CONTRAST_DUPLICATE_ORIGIN")
        assignments[origin] = row["canonicalUuid"] if row["estado"] == "REFERENCIA" else None
        require(row["estado"] != "REFERENCIA" or assignments[origin], "CONTRAST_REFERENCE")
        pending += row["estado"] == "INDEFINIDA"
    require(assignments.keys() == oracle.keys(), "CONTRAST_ORIGIN_COVERAGE")
    bases, targets = {}, {}
    for row in rows["versions"]:
        origin = (row["gestor"], row["origem"])
        version = (*origin, row["versao"])
        require(origin in oracle and version not in bases, "CONTRAST_VERSION_COVERAGE")
        bases[version] = oracle[origin]
        targets[version] = row["currentUuid"] if row["estado"] == "RESOLVIDO" else None
        require(row["estado"] != "RESOLVIDO" or targets[version], "CONTRAST_RESOLVED")
    require(len(bases) == sum(c["versions"] for c in cuts), "CONTRAST_VERSION_COUNT")
    origin_quality, _, _ = metrics(oracle, assignments)
    origin_quality["origins"] = origin_quality.pop("versions")
    version_quality, _, _ = metrics(bases, targets)
    return dict(originPairs=origin_quality, versionPairs=version_quality,
                pendingOrigins=pending, totalOrigins=len(oracle))


class StockHistory:
    """Keep individual event membership private and return aggregate counters."""
    def __init__(self, cuts):
        self.oracle = {(c["manager"], code): base for c in cuts for code, base in c["origins"].items()}
        self.events = {}
        self.origin_reference_before = {}
        self.first_admission = {}
        self.first_publication = {}
        self.prior = {}
        self.eligible = {}
        self.records = []

    def observe(self, cut, rows):
        from collections import defaultdict
        origin_bases = defaultdict(set)
        for origin, target in self.prior.items():
            if target:
                origin_bases[target].add(self.oracle[origin])
        represented = set().union(*origin_bases.values()) if origin_bases else set()
        for row in rows["versions"]:
            self.first_admission.setdefault(self.oracle[row["gestor"], row["origem"]], cut)
        current = {(r["gestor"], r["origem"]): r["canonicalUuid"] if r["estado"] == "REFERENCIA" else None
                   for r in rows["origins"]}
        for origin in current:
            self.origin_reference_before.setdefault(origin, (cut, self.oracle[origin] in represented))
        for row in rows["decisions"]:
            key = row["gestor"], row["origem"], row["versao"]
            self.eligible[key] = row
            if row["ordinal"] != cut or row["resultado_publicacao"] != "NOVA_IDENTIDADE":
                continue
            origin = key[:2]
            if origin in self.events:
                require(self.events[origin]["target"] == row["publishedUuid"], "CONTRAST_REPEATED_CREATION")
                continue
            self.events[origin] = dict(origin=origin, base=self.oracle[origin], cut=cut, target=row["publishedUuid"],
                                       immediate=self.oracle[origin] in represented,
                                       lower=row["motivo_publicacao"] == "NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO")
        members = defaultdict(set)
        truth = defaultdict(set)
        managers = defaultdict(set)
        for row in rows["versions"]:
            key = row["gestor"], row["origem"], row["versao"]
            base = self.oracle[key[:2]]
            truth[base].add(key)
            if row["estado"] == "RESOLVIDO" and row["currentUuid"]:
                members[row["currentUuid"]].add(base)
                managers[row["currentUuid"]].add(key[0])
        accepted = correct = recall_eligible = recalled = 0
        for key, row in self.eligible.items():
            base = self.oracle[key[:2]]
            has_peer = any(k[0] != key[0] for k in truth[base])
            recall_eligible += has_peer
            if row["resultado_publicacao"] == "INDEFINIDA":
                continue
            require(row["publishedUuid"] is not None, "CONTRAST_ACCEPTED_TARGET")
            accepted += 1
            pure = members[row["publishedUuid"]] == {base}
            correct += pure
            recalled += pure and has_peer and bool(managers[row["publishedUuid"]] - {key[0]})
        record = dict(cut=cut, eligible=len(self.eligible), accepted=accepted, trueAccepted=correct,
                      falseAccepted=accepted-correct, recallEligible=recall_eligible, recalled=recalled,
                      observedFdr=(accepted-correct)/accepted if accepted else None,
                      recall=recalled/recall_eligible if recall_eligible else None,
                      statisticalBarrier=dict(status="STATISTICALLY_INDETERMINATE",
                                              reason="DYNAMIC_DEPENDENT_TRAJECTORY"),
                      propagationVersions=sum(r["metodo"] == "PROPAGACAO_NA_ORIGEM" for r in rows["versions"]))
        self.records.append(record)
        for origin, target in current.items():
            if target:
                self.first_publication.setdefault(origin, cut)
        new_origins = {origin for origin, (_, was_represented) in self.origin_reference_before.items() if not was_represented}
        correct_new = sum(current[o] is not None and members[current[o]] == {self.oracle[o]} for o in new_origins)
        record["newOriginCoverage"] = dict(numerator=correct_new, denominator=len(new_origins),
            estimate=correct_new/len(new_origins) if new_origins else None)
        self.prior = current
        return record

    def creation_metrics(self, horizon):
        events = [e for e in self.events.values() if e["cut"] <= horizon]
        lower = [e for e in events if e["lower"]]
        def counts(values):
            return dict(created=len(values), immediateDuplicates=sum(e["immediate"] for e in values),
                        retrospectiveCounterpartPublications=sum(
                            not e["immediate"] and any(
                                peer != e["origin"] and self.oracle[peer] == e["base"]
                                and e["cut"] < admitted <= horizon
                                for peer, admitted in self.first_publication.items()) for e in values))
        admitted = [represented for first, represented in self.origin_reference_before.values() if first <= horizon]
        def ratio(n, d):
            return dict(numerator=n, denominator=d, observed=n/d if d else None,
                        upperBound=None, inference="DYNAMIC_DEPENDENT_TRAJECTORY")
        lower_counts = counts(lower)
        return dict(allCreations=counts(events), lowerCreations=lower_counts,
                    newOriginsAtFirstEvaluation=sum(not represented for represented in admitted),
                    representedOriginsAtFirstEvaluation=sum(admitted),
                    lowerImmediateFOR=ratio(lower_counts["immediateDuplicates"],len(lower)),
                    lowerRetrospectiveFOR=ratio(lower_counts["retrospectiveCounterpartPublications"],len(lower)),
                    immediateDuplication=ratio(counts(events)["immediateDuplicates"],sum(admitted)),
                    createdWithoutPriorReference=ratio(sum(not e["immediate"] for e in events),
                                                       sum(not represented for represented in admitted)))


def differences(reference, experimental):
    """Numeric comparisons retain the reference denominator and undefined zero ratios."""
    require(reference.keys() == experimental.keys(), "CONTRAST_METRIC_SCHEMA")
    result = {}
    for key, left in reference.items():
        right = experimental[key]
        if isinstance(left, dict) and isinstance(right, dict):
            if key == "phaseIntervalsMs":
                names = sorted(left.keys() | right.keys())
                result[key] = differences({name:left.get(name,0) for name in names},
                                          {name:right.get(name,0) for name in names})
            else:
                result[key] = differences(left, right)
        elif type(left) in (int, float) and type(right) in (int, float):
            result[key] = dict(reference=left, experimental=right, absolute=right-left,
                               relative=(right-left)/left if left else None)
        elif left is None or right is None:
            result[key] = dict(reference=left, experimental=right, absolute=None, relative=None)
    return result


def phase_intervals(phases, elapsed_ms):
    from collections import Counter
    require(type(elapsed_ms) is int and elapsed_ms >= 0, "CONTRAST_PHASE_DURATION")
    clock = 0
    phase = "prepare"
    durations = Counter()
    for event in phases:
        at = event["elapsedMs"]
        require(type(at) is int and clock <= at <= elapsed_ms, "CONTRAST_PHASE_ORDER")
        durations[phase] += at-clock
        phase, clock = event["phase"], at
    durations[phase] += elapsed_ms-clock
    require(sum(durations.values()) == elapsed_ms, "CONTRAST_PHASE_BALANCE")
    return dict(durations)
