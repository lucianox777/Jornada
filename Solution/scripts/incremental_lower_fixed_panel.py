"""Prepare the private fixed-stock panel before any outcome is read."""
import csv
import hashlib
import json
import subprocess
import uuid
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from incremental_p5_corpus import ORDER, _packages, aggregate_digest, write_zip
from v9_corpus_parity import require


def prepare(fixture, private, *, seed, partition, small, probe):
    require(partition in {"TRAIN", "VALIDATION"} and private.stat().st_mode & 0o077 == 0,
            "LOWER38_PANEL_SCOPE")
    population, stock_group, half = (160, 32, 8) if small else (80_000, 10_000, 6_000)
    corpus = fixture / "corpus"
    with (corpus / "pessoas_verdade.csv").open() as stream:
        # The scorer has no mount of the roster or truth. TEST contributes no donors or stock.
        people = {r["base_person_id"]: r for r in csv.DictReader(stream) if r["particao"] != "TEST"}
    def priority(base):
        return hashlib.sha256(f"LOWER38_ROSTER_V1|{seed}|{base}".encode()).digest()
    candidates = sorted((b for b, p in people.items() if p["particao"] == partition), key=priority)
    focal = candidates[:2 * half]
    require(len(focal) == 2 * half, "LOWER38_PANEL_SIZE")
    focal_set = set(focal)
    background = sorted((b for b, p in people.items() if p["particao"] == "TRAIN" and b not in focal_set),
                        key=priority)
    require(len(background) >= 2 * stock_group - half, "LOWER38_PANEL_BACKGROUND")
    first = set(background[:stock_group])
    resident_panel = set(focal[:half])
    second = resident_panel | set(background[stock_group:2 * stock_group - half])
    # In the scientific panel the background receives the *complete* two
    # natural second-group packages. The small engineering recipe remains
    # comparable to its receipt. Exclude origins already in that fixed stock.
    admitted_managers = {ORDER[0]} if small else set(ORDER[:2])
    draws = defaultdict(list)
    prior_slots = Counter()
    cuts = []
    transport = private / "packages"
    transport.mkdir(mode=0o700)
    with TemporaryDirectory(dir=private) as tmp:
        verified = Path(tmp) / "verified"
        plan = _packages(fixture, verified, seed, population, 40 if small else stock_group)
        for ordinal in range(1, 11):
            manager = ORDER[(ordinal - 1) % 4]
            wave = 2 if 5 <= ordinal <= 8 else 1
            rows, origins, profile = [], {}, Counter()
            manifest = None
            for part in (c for c in plan if c["manager"] == manager and c["wave"] == wave):
                with zipfile.ZipFile(verified / part["file"]) as z:
                    header = z.read("manifest.json")
                    require(manifest in (None, header), "LOWER38_PANEL_CONTRACT")
                    manifest = header
                    with z.open("pessoas.jsonl") as stream:
                        for line in stream:
                            r = json.loads(line)
                            code = r["codigoPessoaOrigem"]
                            base = part["origins"][code]
                            if ordinal <= 4 and base in focal_set:
                                if base in resident_panel and manager in admitted_managers:
                                    prior_slots[manager] += 1
                                else:
                                    draws[base].append(dict(token=str(uuid.uuid4()), manager=manager, cut=10))
                            if base not in (first if ordinal <= 8 else second) or small and ordinal == 10 and base in resident_panel:
                                continue
                            require(code not in origins, "LOWER38_PANEL_DUPLICATE_ORIGIN")
                            origins[code] = base
                            rows.append(line)
                            for key, field in (("cpfPresent","cpf"),("motherPresent","nomeMae"),("birthPresent","dataNascimento")):
                                profile[key] += int(bool(r.get(field)))
            require(rows and manifest, "LOWER38_PANEL_EMPTY_STOCK_PACKAGE")
            cuts.append(dict(ordinal=ordinal, block=1 if ordinal <= 8 else 2, role="formação", wave=wave,
                             manager=manager, origins=origins, profile=dict(profile),
                             **write_zip(transport, manager, manifest, rows)))
    expected = Counter(base for c in cuts for base in c["origins"].values())
    arrivals = Counter()
    for cut in cuts:
        arrivals.update(cut["origins"].values())
        cut["stock"] = len(arrivals)
        cut["completePeople"] = sum(n == expected[base] for base, n in arrivals.items())
    prior = {(c["manager"], base) for c in cuts for base in c["origins"].values()}
    roster, labels = [], {}
    for base in focal:
        p = people[base]
        origins = draws[base]
        require(len(origins) <= 4 and all((o["manager"], base) not in prior for o in origins),
                "LOWER38_PANEL_NOT_FIRST_ADMISSION")
        roster.append(dict(person=dict(basePersonId=base, partition=partition, name=p["nome"],
                        motherName=p["nome_mae"], birthDate=p["data_nascimento"], sex=p["sexo"],
                        cpf=p["cpf"] or None, cns=p["cns"] or None, evaluationWeight=float(p["evaluation_weight"])),
                           origins=origins))
        for o in origins:
            require(o["token"] not in labels, "LOWER38_PANEL_TOKEN")
            labels[o["token"]] = base
    evaluator = private / "panel-evaluator"
    evaluator.mkdir(mode=0o700)
    (evaluator/"roster.json").write_text(json.dumps(roster, allow_nan=False))
    subprocess.run(["dotnet", str(probe), partition, str(evaluator)], check=True, stdout=subprocess.DEVNULL)
    queries = json.loads((evaluator/"queries.json").read_bytes())
    require(len(queries) == len(labels) and {q["token"] for q in queries} == labels.keys()
            and all(set(q) == {"token","manager","cut","name","mother","birth","hasCpf"} for q in queries),
            "LOWER38_PANEL_QUERY_BINDING")
    profile = dict(bases=len(focal), origins=len(labels), anchoredInputs=sum(q["hasCpf"] for q in queries),
                   originsPerBase=dict(Counter(len(draws[b]) for b in focal)),
                   originsPerManager=dict(Counter(q["manager"] for q in queries)),
                   alreadyAdmittedPerManager=dict(prior_slots), potentialOrigins=len(labels)+sum(prior_slots.values()))
    seal = aggregate_digest(dict(inputs=queries, bases=focal, labels=labels,
                                 stock=[c["sha"] for c in cuts], seeds=json.loads((evaluator/"streams.json").read_bytes())))
    return cuts, focal, labels, profile, seal


def reconcile(private, cuts, bases, labels, profile):
    """Join truth after the frozen scorer finished. Keep the joined frame private."""
    evaluator = private / "panel-evaluator"
    folder = private / "round-2"
    result = json.loads((folder / "lower38-results.json").read_bytes(), parse_float=str)
    run = json.loads((folder / "p5-runner-10.json").read_bytes())
    from incremental_p5_corpus import WINNER
    require(result["winner"] == WINNER and result["run"] == run["run"] and run["cut"] == 10,
            "LOWER38_PANEL_RESULT_BINDING")
    sealed = (evaluator / "queries.json").read_bytes()
    require(result["inputSha256"] == hashlib.sha256(sealed).hexdigest()
            and sealed == (folder / "lower38-inputs.json").read_bytes(), "LOWER38_PANEL_INPUT_DRIFT")
    queries = json.loads(sealed)
    anchored = {q["token"] for q in queries if q["hasCpf"]}
    decisions = {r["token"]: r for r in result["decisions"]}
    require(len(decisions) == len(result["decisions"]) and decisions.keys() == labels.keys() - anchored,
            "LOWER38_PANEL_ORIGIN_CENSUS")
    prelinks = json.loads((evaluator / "prelinks.json").read_bytes())
    represented = {b for members in prelinks.values() for b in members}
    require(represented <= {b for cut in cuts for b in cut["origins"].values()}, "LOWER38_PANEL_PRELINK")
    namespace = ["LOWER38_FIXED", result["run"]]
    admissions, rows = [], []
    for token, base in sorted(labels.items()):
        admission = dict(origin=aggregate_digest([namespace, token]), base=aggregate_digest([namespace, base]),
                         representedBefore=base in represented)
        admissions.append(admission)
        if token in decisions:
            r = decisions[token]
            require(len(r["evidenceSha256"]) == 64 and all(c in "0123456789abcdefABCDEF" for c in r["evidenceSha256"]),
                    "LOWER38_PANEL_EVIDENCE")
            rows.append(dict(**admission, **{k: r[k] for k in ("status", "reason", "best", "score", "second",
                "secondScore", "margin", "resolved", "frameSha256", "count", "passAvailable")}))
    census = dict(newOrigins=len(admissions), withDecision=len(rows),
                  representedBefore=sum(a["representedBefore"] for a in admissions))
    frame = dict(rows=rows, admissions=admissions, census=[census],
                 bases=sorted(aggregate_digest([namespace, b]) for b in bases))
    require(profile["bases"] == len(frame["bases"]) and profile["origins"] == len(rows) + len(anchored)
            and result["cost"]["queries"] == len(rows) and len(set(bases)) == len(bases),
            "LOWER38_PANEL_DENOMINATOR")
    with (evaluator / "frame.json").open("x") as stream:
        json.dump(frame, stream, allow_nan=False)
    costs = {k: float(result["cost"][k]) for k in ("graphSeconds","goldSeconds","isolatedSeconds","fullSeconds")}
    costs.update({k: int(result["cost"][k]) for k in ("contextRows","queries","fullBatches","physicalEdges",
                                                      "isolatedRows","isolatedEdges")})
    by_manager = {}
    for manager in sorted({q["manager"] for q in queries}):
        members = [q for q in queries if q["manager"] == manager]
        by_manager[manager] = dict(origins=len(members), anchoredInput=sum(q["hasCpf"] for q in members),
            representedBefore=sum(labels[q["token"]] in represented for q in members),
            representedWithoutCpf=sum(not q["hasCpf"] and labels[q["token"]] in represented for q in members),
            withMother=sum(bool(q["mother"]) for q in members), withBirth=sum(bool(q["birth"]) for q in members))
    require(sum(m["representedBefore"] for m in by_manager.values()) == census["representedBefore"],
            "LOWER38_STRATUM_TOTAL")
    return dict(census=census, cost=costs, profile=profile, byManager=by_manager)


def first_admission_profile(directory, cut, prior_origins, published):
    """Census at the native prepublication epoch, restricted to first admissions."""
    from v9_corpus_parity import file_digest
    package = directory / cut["file"]
    require(package.parent == directory and file_digest(package) == cut["sha"], "LOWER38_CENSUS_PACKAGE")
    manager = cut["manager"]
    counts = Counter()
    observed = set()
    with zipfile.ZipFile(package) as archive, archive.open("pessoas.jsonl") as stream:
        for line in stream:
            row = json.loads(line)
            origin = row["codigoPessoaOrigem"]
            require(origin not in observed and origin in cut["origins"], "LOWER38_CENSUS_ORIGIN")
            observed.add(origin)
            if (manager, origin) in prior_origins:
                continue
            cpf = bool(row.get("cpf"))
            represented = cut["origins"][origin] in published
            counts["origins"] += 1
            counts["anchoredInput"] += cpf
            counts["representedBefore"] += represented
            counts["representedWithoutCpf"] += represented and not cpf
            counts["withMother"] += bool(row.get("nomeMae"))
            counts["withBirth"] += bool(row.get("dataNascimento"))
    require(observed == cut["origins"].keys(), "LOWER38_CENSUS_INCOMPLETE")
    return dict(ordinal=cut["ordinal"], manager=manager, **{k: counts[k] for k in (
        "origins","anchoredInput","representedBefore","representedWithoutCpf","withMother","withBirth")})
