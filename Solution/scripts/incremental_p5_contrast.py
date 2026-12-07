"""Private comparisons on the exact sealed transport. Only aggregates leave custody."""
from collections import Counter, defaultdict
from decimal import Decimal
import json
import zipfile

from incremental_order_census import metrics
from incremental_p5_corpus import WINNER, file_digest
from incremental_p5_measure import require


def sealed_projection(packages, cuts):
    rows, keys = [], []
    for cut in cuts:
        path = packages / cut["file"]
        require(file_digest(path) == cut["sha"], "INPUT_DIGEST")
        with zipfile.ZipFile(path) as z, z.open("pessoas.jsonl") as stream:
            codes = set()
            for line in stream:
                source = json.loads(line)
                code = source["codigoPessoaOrigem"]
                require(code not in codes, "DUPLICATE_TRANSPORT")
                codes.add(code)
                keys.append((cut["ordinal"], cut["manager"], code))
                rows.append(dict(Cut=cut["ordinal"], Position=len(rows)+1, Manager=cut["manager"],
                                 Name=source["nomeCompleto"], Mother=source.get("nomeMae"), Birth=source.get("dataNascimento")))
            require(codes == cut["origins"].keys() and len(codes) == cut["versions"], "TRANSPORT_COVERAGE")
    return rows, keys


def groups(assignments):
    members = defaultdict(set)
    for index, group in assignments.items():
        if group is not None:
            members[group].add(index)
    return {g: frozenset(v) for g,v in members.items()}


def tie_counts(edges):
    by_strength = Counter()
    incident = Counter()
    for (a,b), value in edges.items():
        if a >= b:
            continue
        require((b,a) in edges and (edges[b,a] is None) == (value is None), "DIRECTION")
        if value is not None:
            strength = min(value, edges[b,a])
            by_strength[strength] += 1
            incident[a,strength] += 1
            incident[b,strength] += 1
    return dict(scoredEdges=sum(by_strength.values()), tiedEdges=sum(n for n in by_strength.values() if n>1),
                tiedStrengths=sum(n>1 for n in by_strength.values()),
                observationsWithIncidentTie=len({a for (a,_),n in incident.items() if n>1}))


def compare(folder, cuts, keys, publications):
    n = len(keys)
    expected = set(range(1,n+1))
    truth = {i:cuts[k[0]-1]["origins"][k[2]] for i,k in enumerate(keys,1)}
    published = {i:publications[k] for i,k in enumerate(keys,1)}
    require(len(publications) == n and set(publications) == set(keys), "PUBLICATION_SCOPE")
    def arm(name):
        raw = json.loads((folder / name).read_bytes(), parse_float=Decimal)
        decisions = {x["position"]:x for x in raw["decisions"]}
        edges = {(x["source"],x["target"]):x["odds"] for x in raw["directions"]}
        require(raw["model"] == WINNER and decisions.keys()==expected and len(raw["decisions"])==n
                and len(raw["directions"])==len(edges)==2*raw["edges"]
                and all(a in expected and b in expected and a!=b and (b,a) in edges for a,b in edges), "BATCH_COVERAGE")
        membership = {i:x["group"] for i,x in decisions.items()}
        partition = groups(membership)
        require(all(min(group)==key for key,group in partition.items()), "GROUP_LABEL")
        targets = {i:x["target"] for i,x in decisions.items()}
        require(all(t is None or t in partition for t in targets.values()), "BATCH_TARGET")
        return decisions, edges, membership, partition, targets, raw["minimumOdds"]
    a,edges,members,parts,targets,minimum = arm("batch-sealed.json")
    b,control_edges,other_members,other_parts,other_targets,control_minimum = arm("batch-reversed.json")
    require(minimum == control_minimum and edges == control_edges, "ORDER_CHANGED_GRAPH_OR_SCORE")
    ties = tie_counts(edges)
    strong = {k:v for k,v in edges.items() if v is not None and min(v,edges[k[1],k[0]])>=minimum}
    strong_ties = tie_counts(strong)
    changed = {i for i in expected if parts[members[i]] != other_parts[other_members[i]]}
    require(not changed or strong_ties["tiedEdges"] > 0, "ORDER_UNEXPLAINED")
    changed_targets = {i for i in expected if parts.get(targets[i]) != other_parts.get(other_targets[i])}
    mixed = {i for group in parts.values() if len({truth[i] for i in group})>1 for i in group}
    other_mixed = {i for group in other_parts.values() if len({truth[i] for i in group})>1 for i in group}
    def mixed_assignments(values):
        return {i for group in groups(values).values() if len({truth[i] for i in group})>1 for i in group}
    mixed_targets = mixed_assignments(targets)
    reversed_mixed_targets = mixed_assignments(other_targets)
    def measures(values):
        return metrics(truth, values)[0]
    overlap = {i for i in expected if targets[i] is not None and published[i] is not None}
    common_truth = {i:truth[i] for i in overlap}
    inc = metrics(common_truth, {i:published[i] for i in overlap})[0]
    batch = metrics(common_truth, {i:targets[i] for i in overlap})[0]
    shared = metrics(common_truth, {i:(published[i],targets[i]) for i in overlap})[0]
    strands = defaultdict(list)
    for i,(_,manager,code) in enumerate(keys,1):
        strands[manager,code].append(i)
    def origin_result(destinations):
        assignments = {}
        discordant = partial = 0
        for origin, positions in strands.items():
            present = {destinations[i] for i in positions if destinations[i] is not None}
            partial += int(bool(present) and any(destinations[i] is None for i in positions))
            discordant += int(len(present)>1)
            assignments[origin] = next(iter(present)) if len(present)==1 and all(destinations[i] is not None for i in positions) else None
        by_origin = {o:truth[pos[0]] for o,pos in strands.items()}
        require(all(truth[i]==by_origin[o] for o,pos in strands.items() for i in pos), "ORIGIN_TRUTH")
        result=metrics(by_origin,assignments)[0]
        result["origins"]=result.pop("versions")
        return dict(fullyConcordant=result, partiallyAssigned=partial, divergentDestinations=discordant)
    return dict(versions=n, bases=len(set(truth.values())), graphEdges=len(edges)//2, ties=ties, strongTies=strong_ties,
                changedGroupMembers=len(changed), changedDecisionTargets=len(changed_targets),
                changedDecisionStatus=sum(a[i]["status"] != b[i]["status"] for i in expected),
                newlyInMixedGroup=len(other_mixed-mixed), noLongerInMixedGroup=len(mixed-other_mixed),
                changedMembersInMixedGroups=len(changed & (mixed | other_mixed)),
                assignedNewlyInMixedDestination=len(reversed_mixed_targets-mixed_targets),
                assignedNoLongerInMixedDestination=len(mixed_targets-reversed_mixed_targets),
                changedTargetsInMixedDestination=len(changed_targets & (mixed_targets | reversed_mixed_targets)),
                partition=measures(members), reversedPartition=measures(other_members),
                batchDecisions=measures(targets), reversedDecisions=measures(other_targets),
                incrementalPublished=measures(published), bothResolved=len(overlap),
                batchOnly=sum(targets[i] is not None and published[i] is None for i in expected),
                incrementalOnly=sum(targets[i] is None and published[i] is not None for i in expected),
                commonBatch=batch, commonIncremental=inc, sharedPairs=shared["predictedPairs"],
                falsePairsOnlyBatch=batch["fp"]-shared["fp"], falsePairsOnlyIncremental=inc["fp"]-shared["fp"],
                truePairsOnlyBatch=batch["tp"]-shared["tp"], truePairsOnlyIncremental=inc["tp"]-shared["tp"],
                originBatch=origin_result(targets), originIncremental=origin_result(published))
