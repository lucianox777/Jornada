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


def collect_trajectory(private, cuts, partition_by_base, namespace):
    """Read an already sealed, TRAIN-only trajectory inside custody."""
    import json
    import zipfile

    from incremental_p5_diagnostic import load
    from v9_corpus_parity import file_digest

    sampled_bases = {base for base, partition in partition_by_base.items() if partition == "TRAIN"}
    if not sampled_bases or not cuts or [c["ordinal"] for c in cuts] != list(range(1, len(cuts) + 1)):
        raise ValueError("LOWER38_TRAIN_PLAN")
    seen = {}
    admitted = set()
    systems = {}
    rows, admissions, census = [], [], []
    for cut in cuts:
        ordinal, manager = cut["ordinal"], cut["manager"]
        package = private / "packages" / cut["file"]
        if package.parent != private / "packages" or file_digest(package) != cut["sha"]:
            raise ValueError("LOWER38_TRAIN_PACKAGE")
        with zipfile.ZipFile(package) as archive:
            system = json.loads(archive.read("manifest.json"))["codigoSistemaOrigem"]
        if not system or systems.setdefault(manager, system) != system:
            raise ValueError("LOWER38_TRAIN_SYSTEM")
        for origin, base in cut["origins"].items():
            if base not in sampled_bases or seen.setdefault((manager, origin), base) != base:
                raise ValueError("LOWER38_TRAIN_POPULATION")

        folder = private / "round-2"
        rank = load(folder / f"rank-{ordinal}.json")
        pre = load(folder / f"pre-decision-{ordinal}.json.gz")
        runner = load(folder / f"p5-runner-{ordinal}.json")
        post = load(private / f"post-{ordinal}.json.gz")
        if (runner["cut"] != ordinal or rank["run"] != runner["run"]
                or rank["delivery"] != runner["delivery"]):
            raise ValueError("LOWER38_TRAIN_RUN")
        sources, counts, arrivals = collect(ordinal, pre, rank, post["prelinks"], post["rows"],
                                            seen, system, namespace, admitted)
        if counts["newOrigins"] != len(arrivals) or counts["withDecision"] != len(sources):
            raise ValueError("LOWER38_TRAIN_CENSUS")
        rows.extend(sources)
        admissions.extend(arrivals)
        census.append(counts)
    if admitted != set(seen) or set(seen.values()) != sampled_bases:
        raise ValueError("LOWER38_TRAIN_COVERAGE")
    return dict(rows=rows, admissions=admissions, census=census,
                bases=sorted(aggregate_digest([namespace, base]) for base in sampled_bases))
