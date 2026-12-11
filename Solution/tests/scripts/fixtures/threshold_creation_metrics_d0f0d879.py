"""Frozen reference from d0f0d879, used only by regression and engineering benchmarks."""
class HistoricalCreationMetrics:
    def creation_metrics(self, horizon, group=None):
        events = [e for e in self.events.values() if e["cut"] <= horizon and
                  (group is None or self.groups[e["base"]] == group)]
        lower = [e for e in events if e["lower"]]
        def counts(values):
            return dict(created=len(values), immediateDuplicates=sum(e["immediate"] for e in values),
                        retrospectiveCounterpartPublications=sum(
                            not e["immediate"] and any(
                                peer != e["origin"] and self.oracle[peer] == e["base"]
                                and e["cut"] < admitted <= horizon
                                for peer, admitted in self.first_publication.items()) for e in values))
        admitted = [represented for origin, (first, represented) in self.origin_reference_before.items()
                    if first <= horizon and (group is None or self.groups[self.oracle[origin]] == group)]
        def ratio(n, d):
            return dict(numerator=n, denominator=d, observed=n/d if d else None,
                        upperBound=None, inference="DYNAMIC_DEPENDENT_TRAJECTORY")
        lower_counts = counts(lower)
        result = dict(allCreations=counts(events), lowerCreations=lower_counts,
                    newOriginsAtFirstEvaluation=sum(not represented for represented in admitted),
                    representedOriginsAtFirstEvaluation=sum(admitted),
                    lowerImmediateFOR=ratio(lower_counts["immediateDuplicates"],len(lower)),
                    lowerRetrospectiveFOR=ratio(lower_counts["retrospectiveCounterpartPublications"],len(lower)),
                    immediateDuplication=ratio(counts(events)["immediateDuplicates"],sum(admitted)),
                    createdWithoutPriorReference=ratio(sum(not e["immediate"] for e in events),
                                                       sum(not represented for represented in admitted)))
        if group is None:
            result["groups"] = {g:self.creation_metrics(horizon,g) for g in sorted(set(self.groups.values()))}
        return result

