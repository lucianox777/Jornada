"""Reconcile the private TRAIN observation, frame, and independent prepublication label."""
from decimal import Decimal
from incremental_p3_retrieval import reconcile
from incremental_p5_corpus import WINNER, aggregate_digest


def collect(cut, snapshot, rank, before, post, truth, system, namespace, admitted):
    if snapshot["cut"] != cut or rank["cut"] != cut or not namespace or not system:
        raise ValueError("LOWER38_FRAME_BINDING")
    frames = reconcile(snapshot, rank)
    passes = {s["id"]: bool(s["passes"]) for s in snapshot["sources"]}
    versions = {(v["gestor"], v["origem"], v["versao"]): v for v in post["versions"]}
    targets_before = {base for bases in before.values() for base in bases}
    record_scores = {}
    for r in rank["gold"]:
        if r["posterior"] is not None:
            key = (r["source"], r["person"].lower())
            posterior = Decimal(r["posterior"])
            if not posterior.is_finite() or not 0 <= posterior <= 1:
                raise ValueError("LOWER38_POSTERIOR")
            record_scores[key] = max(record_scores.get(key, Decimal(0)), posterior)
    rows = []
    newcomers = {(v["gestor"],v["origem"]) for v in post["versions"] if v["ordinal"] == cut} - admitted
    admissions = {origin: dict(origin=aggregate_digest([namespace, origin[0], system, origin[1]]),
                               base=aggregate_digest([namespace, truth[origin]]),
                               representedBefore=truth[origin] in targets_before)
                  for origin in sorted(newcomers)}
    sampled = set()
    for d in post["decisions"]:
        if d["ordinal"] != cut:
            continue
        origin = d["gestor"], d["origem"]
        v = versions[(*origin, d["versao"])]
        if origin not in newcomers or v["ordinal"] != cut:
            continue
        if origin in sampled:
            raise ValueError("LOWER38_MULTIPLE_FIRST_DECISIONS")
        sampled.add(origin)
        source = v["probeId"]
        frame = frames[source]
        best = d.get("firstUuid")
        score = Decimal(str(d.get("score_melhor") or 0))
        reason = d.get("motivo")
        if reason is None and d["status"] != "RESOLVIDO":
            raise ValueError("LOWER38_MISSING_REASON")
        if reason == "ABAIXO_T_LINKAGE":
            if d.get("score_melhor") is None or d.get("resolvedUuid") or d["status"] != "NAO_RESOLVIDO":
                raise ValueError("LOWER38_RAW_DECISION")
            if not best or best.lower() not in {u.lower() for u in frame} or not passes[source]:
                raise ValueError("LOWER38_REJECTED_WITHOUT_VERIFIED_CANDIDATE")
            candidates = {uid.lower() for uid in frame}
            if any((source, uid) not in record_scores for uid in candidates):
                raise ValueError("LOWER38_INCOMPLETE_SCORED_FRAME")
            exact = record_scores[source, best.lower()]
            if exact != score or exact < max(record_scores[source, uid] for uid in candidates) or exact >= Decimal("0.95"):
                raise ValueError("LOWER38_POSTERIOR")
            score = exact
        rows.append(dict(**admissions[origin],
                         status=d["status"], reason=reason, best=best, score=str(score),
                         second=d.get("secondUuid"), secondScore=d.get("score_segundo"),
                         margin=d.get("margem"), resolved=d.get("resolvedUuid"),
                         frameSha256=aggregate_digest([WINNER,rank["run"],source,sorted(frame.items())]),
                         count=len(frame), passAvailable=passes[source]))
    census = dict(newOrigins=len(newcomers), withDecision=len(rows),
                  representedBefore=sum(truth[o] in targets_before for o in newcomers))
    admitted.update(newcomers)
    return rows, census, list(admissions.values())
