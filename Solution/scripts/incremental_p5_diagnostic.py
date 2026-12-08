"""Private diagnostic reads. All published counts must be computed after the decision."""
from collections import Counter, defaultdict
import csv
import gzip
import json

from incremental_order_census import metrics
from incremental_p5_corpus import aggregate_digest
from incremental_p5_measure import require


def predecision_links(sql, prefix):
    seen = {(c["manager"], code): base for c in prefix for code, base in c["origins"].items()}
    rows = sql("""SELECT CONCAT(g.codigo,'|',p.codigo_pessoa_origem,'|',v.pessoa_uuid)
        FROM identidade.v_vinculo_corrente v JOIN silver.pessoa_observacao p
        ON p.pessoa_observacao_id=v.pessoa_observacao_id JOIN gold.pessoa destino
        ON destino.pessoa_uuid=v.pessoa_uuid AND destino.estado_identidade='REFERENCIA' JOIN ref.gestor g ON g.gestor_id=p.gestor_id
        WHERE v.status='RESOLVIDO' AND v.pessoa_uuid IS NOT NULL;""")
    by_target = defaultdict(set)
    for row in rows.splitlines():
        manager, code, target = row.split("|")
        by_target[target.lower()].add(seen[manager, code])
    return {target: sorted(bases) for target, bases in by_target.items()}


def load(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt") as stream:
            return json.load(stream)
    return json.loads(path.read_bytes())


def cohort_flows(before, after, admissions, evaluated, cut):
    counts = []
    for cohort in sorted(set(admissions.values())):
        members = {version for version, admitted in admissions.items() if admitted == cohort}
        old, new, visited = before & members, after & members, evaluated & members
        counts.append(dict(cohort=cohort, age=cut-cohort, observed=len(members), prior=len(old),
                           entered=len(new-old), exited=len(old-new), persisted=len(old & new), pending=len(new),
                           reevaluatedPending=len(old & visited), exitedAfterReevaluation=len((old-new) & visited)))
    return counts


def mixture_transitions(before, after, bases):
    """First observable mixed state at cut boundaries, including simultaneous entrants."""
    def memberships(assignments):
        members = defaultdict(set)
        for origin, target in assignments.items():
            if target is not None:
                members[target].add(origin)
        return members
    old, new = memberships(before), memberships(after)
    def mixed(groups):
        return {u for u, group in groups.items() if len({bases[k] for k in group}) > 1}
    prior, current = mixed(old), mixed(new)
    formed = current - prior
    entrants = [new[u] - old[u] for u in formed]
    return dict(prior=len(prior), formed=len(formed), cleared=len(prior-current), retained=len(prior & current),
                current=len(current), singleEntrant=sum(len(e)==1 for e in entrants),
                multipleEntrants=sum(len(e)>1 for e in entrants),
                addedToPreviouslyMixed=sum(len(new[u]-old[u]) for u in prior & current))


def scored_neighborhoods(rank):
    """Retrospective work witness. Equal score inputs are not a prospective skip rule."""
    groups = defaultdict(list)
    gold = defaultdict(list)
    silver = defaultdict(list)
    for row in rank["sources"]:
        groups[row["group"]].append(row["source"])
    for row in rank["gold"]:
        gold[row["source"]].append((row["record"], row["person"], row["odds"], row["posterior"]))
    for row in rank["silver"]:
        silver[row["source"]].append((row["target"], row["odds"], row["posterior"]))
    return {r["source"]: aggregate_digest([sorted(groups[r["group"]]), sorted(r["candidates"]),
                                           sorted(gold[r["source"]]), sorted(silver[r["source"]])])
            for r in rank["sources"]}


def anchored_errors(previous, current, bases, previous_anchors, anchors):
    """Compare transfers with the independent anchors verified at the two cut boundaries."""
    wrong = {k for k,u in current.items() if u in anchors and bases[k] != anchors[u]}
    retained = {k for k in wrong if previous.get(k) == current[k] and previous_anchors.get(current[k]) == anchors[current[k]]}
    entering = {k for k in wrong-retained if previous.get(k) != current[k]
                and previous_anchors.get(current[k]) == anchors[current[k]]}
    return dict(wrongAtCut=len(wrong), unchangedWrong=len(retained), enteredKnownWrong=len(entering),
                chronologyIndeterminate=len(wrong-retained-entering))


def analyze(private, cuts, *, fixture=None, group_study=None):
    before = set()
    previous = {}
    earlier_origins = {}
    prior_scores = {}
    prior_anchors = {}
    with ((fixture or private.parent/"fixture")/"corpus/pessoas_verdade.csv").open() as stream:
        true_cpf = defaultdict(set)
        for person in csv.DictReader(stream):
            if person["cpf"]:
                true_cpf[person["cpf"]].add(person["base_person_id"])
    result = []
    seen = {}
    for c in cuts:
        i = c["ordinal"]
        seen.update({(c["manager"], code): base for code, base in c["origins"].items()})
        raw = load(private / f"post-{i}.json.gz")
        data, counterpart = raw["rows"], raw["prelinks"]
        rank = load(private / "round-2" / f"rank-{i}.json")
        pre = load(private / "round-2" / f"pre-decision-{i}.json.gz")
        binding = load(private / "round-2" / f"p5-runner-{i}.json")
        require(rank["run"] == pre["run"] == binding["run"] and rank["cut"] == pre["cut"] == binding["cut"] == i
                and rank["delivery"] == binding["delivery"], "DIAGNOSTIC_BINDING")
        def key(row):
            return row["gestor"], row["origem"], row["versao"]
        ids = {r["probeId"]: key(r) for r in data["versions"]}
        by_key = {key(r): r for r in data["versions"]}
        decisions = {key(r): r for r in data["decisions"] if r["ordinal"] == i}
        candidates = {ids[r["source"]]: set(r["candidates"]) for r in rank["sources"]}
        require(len(rank["sources"]) == len(candidates) and candidates.keys() == decisions.keys()
                and {r["id"] for r in pre["sources"]} == {r["source"] for r in rank["sources"]}, "DIAGNOSTIC_SOURCES")
        bases = {k: seen[k[:2]] for k in by_key}
        targets = {k: r["currentUuid"] if r["estado"] == "RESOLVIDO" else None for k,r in by_key.items()}
        after = {k for k,r in by_key.items() if not r["hasCpf"] and (not targets[k] or r["metodo"] == "PENDENTE_PROBABILISTICO")}
        admissions = {k:r["ordinal"] for k,r in by_key.items()}
        pure_targets = defaultdict(set)
        resident_bases = set()
        for target, group in counterpart.items():
            resident_bases.update(group)
            if len(group) == 1:
                pure_targets[group[0]].add(target)
        primary = Counter()
        causes_by_cohort = defaultdict(Counter)
        reasons = Counter()
        for k in after:
            if k not in decisions:
                primary["withoutOwnDecisionInCut"] += 1
                causes_by_cohort[admissions[k]]["withoutOwnDecisionInCut"] += 1
                continue
            true_targets = pure_targets[bases[k]]
            actual = {u.lower() for u in candidates[k]}
            present = bases[k] in resident_bases
            category = ("noPublishedCounterpart" if not present else "counterpartOnlyInImpureDestinations" if not true_targets else
                        "noPureCounterpartAmongGoldCandidates" if not actual & true_targets else
                        "pureGoldCandidateAndStillPending")
            primary[category] += 1
            causes_by_cohort[admissions[k]][category] += 1
            reason = decisions[k]["motivo"]
            codes = {"ABAIXO_T_LINKAGE", "EVIDENCIA_INSUFICIENTE_PARA_BLOCKING",
                     "MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE", "SEM_CANDIDATO_NO_RULESET_BLOCKING",
                     "V9_R1_INDEFINIDO_CANDIDATO_FRACO", "V9_R1_SILVER_CANDIDATO_NAO_RESOLVIDO",
                     "DOIS_CANDIDATOS_ACIMA_T_LINKAGE"}
            reasons[reason if reason in codes else "OUTRA_OU_INDETERMINADA"] += 1
        require(sum(primary.values()) == len(after), "DIAGNOSTIC_BALANCE")
        origins = {(r["gestor"],r["origem"]):r["canonicalUuid"] if r["estado"]=="REFERENCIA" else None
                   for r in data["origins"]}
        require(origins.keys()==seen.keys(), "DIAGNOSTIC_ORIGINS")
        origin_quality, affected, _ = metrics(seen, origins)
        origin_quality["origins"] = origin_quality.pop("versions")
        version_quality, _, _ = metrics(bases, targets)
        by_dest = defaultdict(set)
        for k,v in origins.items():
            if v:
                by_dest[v].add(seen[k])
        mixed = {u for u,group in by_dest.items() if len(group)>1}
        mixed_origins = sum(v in mixed for v in origins.values())
        # An unchanged Gold candidate set alone says nothing about unchanged evidence or competitors.
        comparable = before & decisions.keys() & previous.keys()
        mixtures = mixture_transitions(earlier_origins, origins, seen)
        require(mixtures["current"] == len(mixed), "MIXTURE_BALANCE")
        anchors = {r["personUuid"]: next(iter(true_cpf[r["cpf"]])) for r in data["gold"]
                   if r["cpf"] and len(true_cpf[r["cpf"]]) == 1}
        errors = anchored_errors(earlier_origins, origins, seen, prior_anchors, anchors)
        prior_anchors = anchors
        earlier_origins = origins
        scores = {ids[k]:v for k,v in scored_neighborhoods(rank).items()}
        old_scores = {k for k in comparable if scores[k] == prior_scores[k]}
        workload = {}
        for label, source_ids in (("fresh", {n for n,k in ids.items() if admissions[k]==i}),
                                  ("prior", {n for n,k in ids.items() if admissions[k]<i})):
            selected = [x for x in rank["sources"] if x["source"] in source_ids]
            workload[label] = dict(evaluated=len(selected), goldCandidates=sum(len(x["candidates"]) for x in selected),
                                   goldScores=sum(x["source"] in source_ids for x in rank["gold"]),
                                   silverScores=sum(x["source"] in source_ids for x in rank["silver"]))
        require(sum(w["evaluated"] for w in workload.values()) == len(decisions), "WORKLOAD_BALANCE")
        prior_scores = scores
        proven = {(ids[e["observation"]], e["person"]) for e in data["propagationEvents"]}
        exits = defaultdict(Counter)
        for k in before - after:
            target = targets[k]
            if target and by_key[k]["metodo"] == "PROPAGACAO_NA_ORIGEM" and (k, target) in proven:
                channel = "verifiedPropagation"
            elif target and by_key[k]["metodo"] == "CPF_DETERMINISTICO":
                channel = "deterministicCpf"
            elif target and decisions.get(k, {}).get("publishedUuid") == target:
                channel = "ownDecisionAtPublishedTarget"
            else:
                channel = "undetermined"
            exits[admissions[k]][channel] += 1
        new_refs = {u for k,values in candidates.items() if admissions[k]==i for u in values}
        old_refs = {u for k,values in candidates.items() if admissions[k]<i for u in values}
        reference_load = dict(freshOnly=len(new_refs-old_refs), priorOnly=len(old_refs-new_refs),
                              shared=len(new_refs & old_refs), total=len(new_refs | old_refs))
        flows = cohort_flows(before,after,admissions,set(decisions),i)
        for flow in flows:
            flow["exitChannels"] = dict(exits[flow["cohort"]])
            require(sum(flow["exitChannels"].values()) == flow["exited"], "EXIT_BALANCE")
            flow["pendingPrimary"] = dict(causes_by_cohort[flow["cohort"]])
            require(sum(flow["pendingPrimary"].values()) == flow["pending"], "COHORT_BALANCE")
        result.append(dict(cut=i, origins=len(origins), versions=len(bases), pendingOrigins=sum(r["estado"]=="INDEFINIDA" for r in data["origins"]),
                           provisionalOrigins=sum(r["estado"]=="PROVISORIA" for r in data["origins"]),
                           pendingVersions=len(after), priorEvaluated=sum(admissions[k]<i for k in decisions),
                           cohorts=flows,
                           mixtures=mixtures, anchoredErrors=errors, primary=dict(primary), storedReasons=dict(reasons), mixedDestinations=len(mixed),
                           affectedBases=len(affected), originsInMixed=mixed_origins, originPairs=origin_quality,
                           versionPairs=version_quality, previousCandidatesComparable=len(comparable),
                           workload=workload, distinctGoldReferences=reference_load, sameScoredNeighborhood=len(old_scores),
                           sameNeighborhoodStillPending=len(old_scores & after),
                           unchangedGoldCandidateSets=sum(previous[k]==candidates[k] for k in comparable),
                           scorer=load(private/"round-2"/f"timing-{i}.json")))
        if group_study is not None:
            group_study.observe(i,raw,rank,pre,ids,decisions,scores,old_scores,after,candidates,by_key)
        previous = candidates
        before = after
    return result

def publication_digests(private, cuts):
    """Check the effect of attaching observers. Keep all persisted SQL ranks in this control."""
    import runpy
    from pathlib import Path
    from incremental_rank_diagnostic import labels
    repeat = runpy.run_path(str(Path(__file__).with_name("v9-incremental-repeat.py")))
    clocks = {}
    names = {}
    result = []
    for cut in cuts:
        rows = load(private / f"post-{cut['ordinal']}.json.gz")["rows"]
        names.update(labels(rows))
        repeat["temporal_state"](rows, clocks, cut["ordinal"])
        snapshot = {}
        for dataset in repeat["TABLES"]:
            records = []
            for row in rows[dataset]:
                normalized = {k: names[v.lower()] if k.endswith("Uuid") and v is not None else v
                              for k,v in row.items()}
                records.append(aggregate_digest(normalized))
            snapshot[dataset] = aggregate_digest(sorted(records))
        result.append(snapshot)
    return result
