"""#1931. Private stock differences, aggregated only after the publication checks."""
from collections import Counter, defaultdict
from itertools import combinations, product
from math import log
from incremental_p5_measure import require


def key(r):
    return r["gestor"], r["origem"], r["versao"]


def target(r):
    return r["currentUuid"].lower() if r["estado"] == "RESOLVIDO" else None


def unique(rows, field):
    result = {r[field]: r for r in rows}
    require(len(result) == len(rows), "FUSION1931_DUPLICATE")
    return result


def band(odds):
    if odds is None:
        return "NA"
    # logit(.95) and logit(.99) are reporting boundaries only.
    return "BELOW" if odds < log(19) else "NEAR" if odds < log(99) else "HIGH"


def profile(witness, decision, edge=None):
    raw = decision["Raw"]
    best = raw["MelhorCandidatoUuid"]
    gap = raw["Margem"] if best else None
    odds = witness.get("odds")
    if best and odds is None:
        # CPF preserves the posterior, not individual b1 scores. Monotone bands
        # avoid inverting a rounded probability at 0 or 1.
        p = float(raw["MelhorScore"])
        level = "BELOW" if p < .95 else "NEAR" if p < .99 else "HIGH"
    else:
        level = band(odds)
    tf = [witness["bands"]]
    if witness.get("targetBands"):
        tf.append(witness["targetBands"])
    tf.extend(witness.get("rosterBands", []))
    passes = witness["passes"]
    if edge is not None:
        tf = [witness["bands"], edge["bands"]]
        passes = edge["passes"]
        level, gap = band(edge["odds"]), None
    require(all(type(n) is int and n > 0 for n in passes), "FUSION1931_PASS")
    candidates = decision["Census"]["CandidatePeople"]
    require(type(candidates) is int and candidates >= 0, "FUSION1931_CENSUS")
    result = dict(logOdds=level, margin="NA" if gap is None else
                  "BELOW" if gap < .5 else "NEAR" if gap < 1 else "HIGH",
                  goldCandidates=candidates, blocking="+".join(map(str, sorted(set(passes)))) or "NA")
    if edge is not None:
        result["silverNeighbors"] = witness["neighbors"]
    for pos, unit in enumerate(("first", "surname")):
        for j, names in enumerate(tf):
            value = names[pos]
            require(value in ("MISSING", "INACTIVE", "UNPUBLISHED", "LT_1E4", "LT_1E3",
                              "LT_1E2", "GE_1E2"), "FUSION1931_TF")
            result.setdefault(("source" if not j else "destination")+unit, []).append(value)
    return result


def add_active_profile(histogram, flow, coverage, opened, is_new, incoming_group, profiles):
    """Count each live episode at its original exposure, including coentrants."""
    if incoming_group is not None:
        histogram["incomingGroup"][incoming_group] += 1
    for counter in (coverage, opened) if is_new else (coverage,):
        counter["profiled"] += len(profiles)
        counter["withPass"] += sum(p["blocking"] != "NA" for p in profiles)
        counter["withoutComparableWinner"] += int(not profiles)
    if not profiles:
        # A deterministic or unattributable episode has no comparable winner.
        flow["unprofiledActive"] += 1
        for field in ("logOdds","margin"):
            histogram[field]["NA"] += 1
    for values in profiles:
        flow["activeProfiles"] += 1
        for field,val in values.items():
            histogram[field].update(val if isinstance(val,list) else [val])


class FusionHistory:
    """Episode = destination × unordered pair of distinct true bases, continuous across cuts."""
    def __init__(self, cuts, blocks=4):
        self.oracle = {(c["manager"], code): b for c in cuts for code,b in c["origins"].items()}
        self.group = {b: c.get("block", 1) for c in cuts for b in c["origins"].values()}
        require(all(type(g) is int and 1 <= g <= blocks for g in self.group.values()), "FUSION1931_GROUP")
        self.cut = 0
        self.prior = {}
        self.active = {}
        self.foundations = {}
        self.total = 0
        self.twins = None
        self.seen_twin_pairs = set()
        self.twin_starts = 0

    def twin_exposure(self, active):
        if self.twins is None:
            return {}
        twin_keys = {e for e in active if e[1:] in self.twins}
        pairs = {pair for e in twin_keys for pair in active[e][1]}
        new = len(pairs - self.seen_twin_pairs)
        starts = len(twin_keys - self.active.keys())
        self.twin_starts += starts
        self.seen_twin_pairs.update(pairs)
        return dict(twins=dict(activeEpisodes=len(twin_keys), activeFP=len(pairs),
                    started=starts, firstSeenFP=new, cumulativeEpisodes=self.twin_starts,
                    cumulativeDistinctFP=len(self.seen_twin_pairs)))

    def observe(self, cut, rows, presence, receipt, cpf, side, quality):
        require(cut == self.cut+1, "FUSION1931_SEQUENCE")
        ids = {key(r):r["probeId"] for r in presence}
        versions = {key(r):r for r in rows["versions"]}
        require(len(ids) == len(presence) == len(set(ids.values())) == len(rows["versions"])
                and ids.keys() == versions.keys(), "FUSION1931_VERSIONS")
        id_key = {v:k for k,v in ids.items()}
        obs = unique(receipt["observations"], "ObservationId")
        probes = unique(receipt["fusionRows"], "id")
        anchors = unique([r for r in cpf["decisions"] if r["proposed"]], "observation")
        cpf_probes = unique(side, "id")
        require(obs.keys() == probes.keys() and anchors.keys() == cpf_probes.keys()
                and (obs.keys() | anchors.keys()) <= set(ids.values()), "FUSION1931_WITNESSES")
        decisions = {key(r):r for r in rows["decisions"] if r["ordinal"] == cut}
        members = defaultdict(lambda: defaultdict(set))
        before = defaultdict(set)
        for k,d in self.prior.items():
            if d:
                before[d].add(self.oracle[k[:2]])
        current = {k:target(v) for k,v in versions.items()}
        causes = defaultdict(list)
        anchor_origins = {(id_key[oid][:2],row["proposed"].lower()) for oid,row in anchors.items()}
        for k,d in current.items():
            if not d:
                continue
            b = self.oracle[k[:2]]
            members[d][b].add(k)
            if self.prior.get(k) == d:
                continue
            oid = ids[k]
            sql = decisions.get(k)
            method = versions[k]["metodo"]
            if oid in anchors and anchors[oid]["proposed"].lower() == d:
                cause = "CPF_FIRST"
            elif method == "CPF_DETERMINISTICO":
                cause = "CPF_DETERMINISTIC"
            elif sql and (sql["publishedUuid"] or "").lower() == d:
                cause = {"NOVA_IDENTIDADE_ESTOQUE_2097_ISOLADO":"D1",
                         "NOVA_IDENTIDADE_ESTOQUE_2097_GRUPO_COESO":"D2"}.get(sql["motivo_publicacao"])
                if cause:
                    self.foundations[d] = cause
                elif (sql["resolvedUuid"] or "").lower() == d and (sql["firstUuid"] or "").lower() == d:
                    cause = "PROBABILISTIC"
                else:
                    cause = "OTHER"
            else:
                cause = "OTHER"
            causes[d,b].append((cause,oid))

        hist = defaultdict(lambda: defaultdict(Counter))
        counts = defaultdict(Counter)
        active = {}
        self.openers = {}
        mixed_bases = set()
        mixed = fp = cross = new_mixed = 0
        # A destination with three bases gives three episodes but one mixed destination.
        coverage = Counter(profiled=0, withPass=0, withoutComparableWinner=0)
        opened = coverage.copy()
        for d, by_base in members.items():
            if len(by_base) < 2:
                continue
            mixed += 1
            new_mixed += int(len(before[d]) < 2)
            mixed_bases.update(by_base)
            for a,b in combinations(sorted(by_base),2):
                episode = d,a,b
                pairs = set(product(by_base[a],by_base[b]))
                fp += len(pairs)
                cross += len(pairs) if self.group[a] != self.group[b] else 0
                if episode not in self.active:
                    incoming = [x for x in (a,b) if x not in before[d]]
                    # Processor precedes Runner. Within one publication there is no
                    # inferred order between concurrent decisions on two new entrants.
                    events = [event for x in incoming for event in causes[d,x]]
                    direct = [(c,i) for c,i in events if c != "OTHER"]
                    if len(incoming) == 2 and any(c == "PROBABILISTIC" for c,_ in direct):
                        direct = [(c,i) for c,i in direct if not c.startswith("CPF")]
                    self.openers[episode] = direct
                    kinds = {c for c,_ in direct}
                    reason = next(iter(kinds)) if len(kinds)==1 else "OTHER"
                    groups = tuple(sorted((self.group[a],self.group[b])))
                    label = (cut,groups,reason,len(before[d])>1,self.foundations.get(d,"OTHER"))
                    count = counts[label]
                    count["started"] += 1
                    count["initialFP"] += len(pairs)
                    count["coArrival"] += int(len(incoming)==2)
                    incoming_group = self.group[incoming[0]] if len(incoming) == 1 else None
                    episode_profiles = []
                    for cause,oid in direct:
                        if cause == "CPF_FIRST":
                            profiles = [profile(cpf_probes[oid],anchors[oid]["evidence"]["assessment"])]
                        elif cause == "D2":
                            endpoints = {ids[k] for x in (a,b) for k in by_base[x]}
                            profiles = [profile(probes[oid], obs[oid], e)
                                        for e in probes[oid]["silver"] if e["target"] in endpoints
                                        and self.oracle[id_key[e["target"]][:2]] != self.oracle[id_key[oid][:2]]]
                        elif cause in ("D1", "PROBABILISTIC"):
                            profiles = [profile(probes[oid],obs[oid])]
                        else:
                            profiles = []
                        episode_profiles.extend(profiles)
                    count["profiledDecisionsOrDirections"] += len(episode_profiles)
                else:
                    label, previous, incoming_group, episode_profiles = self.active[episode]
                    count = counts[label]
                    count["removedFP"] += len(previous-pairs)
                    for pair in pairs-previous:
                        cause = "laterCpfFP" if any((k[:2],d) in anchor_origins for k in pair) else (
                            "laterNewVersionFP" if any(versions[k]["ordinal"] == cut for k in pair)
                            else "laterReassignedFP")
                        count[cause] += 1
                # Retain only the opening bands of this episode, never a UUID in
                # the exported histogram. Rebuild the stock after retractions.
                active[episode] = label,pairs,incoming_group,episode_profiles
                add_active_profile(hist[label], count, coverage, opened, label[0] == cut,
                                   incoming_group, episode_profiles)
                count["active"] += 1
                count["activeFP"] += len(pairs)
        for episode,(label,pairs,_,_) in self.active.items():
            if episode not in active:
                counts[label]["ended"] += 1
                counts[label]["removedFP"] += len(pairs)
        truth = quality["versionPairs"]
        require((fp,mixed,len(mixed_bases)) == (truth["fp"],truth["fusedGold"],truth["fusedBases"])
                and 2*cross == sum(g["crossGroupIncidentFalseVersionPairs"] for g in quality["groups"].values()),
                "FUSION1931_ORACLE_BALANCE")
        delta = sum(sum(c[n] for n in ("initialFP","laterCpfFP","laterNewVersionFP","laterReassignedFP"))
                    - c["removedFP"] for c in counts.values())
        require(self.total+delta == fp, "FUSION1931_FLOW")
        require(coverage["profiled"] == sum(c["activeProfiles"] for c in counts.values())
                and coverage["withoutComparableWinner"] == sum(c["unprofiledActive"] for c in counts.values())
                and opened["profiled"] == sum(c["profiledDecisionsOrDirections"] for c in counts.values())
                and all(sum(hist[label][field].values()) == c["activeProfiles"] + c["unprofiledActive"]
                        >= c["active"] for label,c in counts.items() for field in ("logOdds","margin")),
                "FUSION1931_PROFILE_BALANCE")
        twin_stats = self.twin_exposure(active)
        self.active,self.prior,self.cut,self.total = active,current,cut,fp
        return dict(schema="FUSION1931_V2",cut=cut, falsePairs=fp, crossGroupFP=cross,
                    withinGroupFP=fp-cross, **twin_stats, activeEpisodes=len(active), newMixedDestinations=new_mixed,
                    profileCoverage=dict(coverage), newProfileCoverage=dict(opened), buckets=[
                    dict(start=label[0], groups=label[1], cause=label[2], previouslyMixed=label[3],
                         foundation=label[4], flow=dict(counts[label]), histograms=dict(hist[label]))
                    for label in sorted(counts)])
