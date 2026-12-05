"""Evidence for individual Gold changes. No document values leave the private trace."""
from collections import defaultdict
from incremental_order_census import require

FIELDS = {"NOME_COMPLETO":"nome_completo","NOME_MAE":"nome_mae","DATA_NASCIMENTO":"data_nascimento"}


def capture(rows, by_id, by_key, stable):
    if "causalDocuments" not in rows:
        return {}
    docs = []
    verified = []
    for r in rows["causalDocuments"]:
        if r["field"] in FIELDS:
            key = by_id[r["observation"]]
            docs.append([stable[key],FIELDS[r["field"]],r["evidenceClass"],r["evidenceDate"],
                         r["original"],r["sourceBase"],r["occurrence"]])
    for r in rows["causalVerified"]:
        if r["field"] in FIELDS:
            verified.append([stable[by_id[r["observation"]]],FIELDS[r["field"]],r["verified"]])
    observations = [[stable[k],r["probeId"],r["causalName"],r["causalMother"],r["causalBirth"],r["sourceUtc"],
                     r["causalCmp"],r["causalMotherCmp"]] for k,r in by_key.items()]
    return dict(documents=docs, verified=verified, observations=observations)


def expectation(trace):
    links = {tuple(k): person for k,person in trace["components"]["identityPartitions"]}
    origins = {tuple(r[0]):r for r in trace["components"]["decisionsByOrigin"] if len(r)==5}
    data = trace["goldWitness"]
    memberships = defaultdict(set)
    eligible = {}
    records = {}
    for source,identifier,name,mother,birth,stamp,cmp_name,cmp_mother in data["observations"]:
        k = tuple(source)
        owner,_,state,initial,canonical = origins[k[:2]]
        candidates = {links[k]}
        if state == "REFERENCIA":
            candidates.add(canonical)
        if state in ("PROVISORIA","INDEFINIDA"):
            candidates.add(initial)
        candidates.discard(None)
        for person in candidates:
            memberships[person].add(k)
        if len(candidates) == 1:
            eligible[k] = next(iter(candidates))
        records[k] = dict(nome_completo=name,nome_mae=mother,data_nascimento=birth,stamp=stamp,id=identifier,
                          cmpName=cmp_name,cmpMother=cmp_mother)
    checks = {(tuple(k),field):time for k,field,time in data["verified"]}
    documents = defaultdict(list)
    for source,field,kind,day,value,base,occurrence in data["documents"]:
        if tuple(source) in eligible:
            documents[eligible[tuple(source)],field].append((kind,day,value,base,occurrence,tuple(source)))
    projections = {}
    for person, keys in memberships.items():
        values = {}
        chosen = {}
        for field in FIELDS.values():
            available = [k for k in keys if records[k][field] is not None]
            winner = max(available, default=None, key=lambda k: (
                (k,field) in checks,checks.get((k,field)) or "",records[k]["stamp"],records[k]["id"]))
            values[field] = records[winner][field] if winner else None
            docs = documents[person,field]
            if docs and trace["variant"] == "P3":
                tier = [d for d in docs if d[0] == "DOCUMENTO"] or docs
                if all(d[1] is not None for d in tier):
                    day = max(d[1] for d in tier)
                    top = [d for d in tier if d[1] == day]
                    distinct = {d[2] for d in top}
                    if len(distinct) == 1:
                        value = next(iter(distinct))
                        if field == "data_nascimento":
                            import datetime
                            try:
                                if datetime.date.fromisoformat(value).isoformat() != value:
                                    continue
                            except (TypeError, ValueError):
                                continue
                        elif len(value.encode("utf-16-le")) > 1000:
                            continue
                        values[field] = value
                        chosen[field] = min(top,key=lambda d:(d[3],d[4]))[-1]
        values["fontes_distintas"] = len({k[0] for k in keys})
        different = any(len({records[k][f] for k in keys if records[k][f] is not None}) > 1
                        for f in ("cmpName","cmpMother","data_nascimento"))
        values["estado_concordancia"] = ("DIVERGENTE" if different else
            "CORROBORADO" if values["fontes_distintas"] > 1 else "BASELINE_FONTE_UNICA")
        values["completude_nucleo"] = "COMPLETO" if all(values[f] is not None for f in FIELDS.values()) else "PARCIAL"
        projections[person] = keys, values, chosen
    return projections


def proven_publications(old, new, directly_bound):
    if not all(s.get("goldWitness") for s in (old,new)):
        return set()
    from incremental_source_baseline import digest
    data = [s["goldWitness"] for s in (old,new)]
    # A document can have a different destination under D4. Its original
    # admissible occurrence and verification must still be the same input.
    if any(digest(data[0][key]) != digest(data[1][key]) for key in ("documents","verified")):
        return set()
    if digest([r[:1]+r[2:] for r in data[0]["observations"]]) != digest(
            [r[:1]+r[2:] for r in data[1]["observations"]]):
        return set()
    ordered = [{tuple(r[0]): r[1] for r in d["observations"]} for d in data]
    projections = [expectation(s) for s in (old,new)]
    gold = [{row[0]:row[1] for row in s["components"]["publishedEffects"] if len(row)==2} for s in (old,new)]
    origins = [{tuple(r[0]):r for r in t["components"]["decisionsByOrigin"] if len(r)==5} for t in (old,new)]
    proven = set()
    for person in gold[0].keys() & gold[1].keys():
        left,right = [v[person] for v in gold]
        if left == right or any(person not in p for p in projections):
            continue
        a,b = [p[person] for p in projections]
        shared = a[0] & b[0]
        if sorted(shared,key=ordered[0].get) != sorted(shared,key=ordered[1].get):
            continue
        changed = {field for field in left if left[field] != right[field]}
        membership = a[0] ^ b[0]
        if not membership <= directly_bound or any(origins[0].get(k[:2]) != origins[1].get(k[:2]) for k in membership):
            continue
        # Only proven source-membership changes or a selected document may explain a field.
        if not membership and not changed <= (set(b[2]) | {"completude_nucleo"}):
            continue
        if not membership and not (changed & set(b[2])):
            continue
        if all(field in a[1] and field in b[1] and left[field] == a[1][field] and right[field] == b[1][field]
               for field in changed):
            proven.add(person)
    return proven
