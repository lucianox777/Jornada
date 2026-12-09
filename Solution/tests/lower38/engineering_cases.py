"""Predeclared, unlabelled transport for the physical proof only (never used in 20k)."""
from collections import Counter, defaultdict
import hashlib
import json
from zipfile import ZipFile

from incremental_p5_corpus import aggregate_digest, write_zip

FIELDS = ("nomeCompleto", "nomeMae", "dataNascimento")
TWIN = ("MARIANA RIBEIRO DA COSTA", "TERESA RIBEIRO DA COSTA", "1971-03-10")
SINGLE = ("BEATRIZ ALMEIDA FERREIRA", "HELENA PEREIRA SANTOS", "1982-05-21")
# Identical identifying fields with two independent CPF anchors provide the margin control.
# The second template has just one anchor. Other queries retain different combinations of
# full names, blocking prefixes, parent names and birth dates. No score selects a case.
QUERIES = (
    TWIN, SINGLE,
    ("BEATRIZ ALMEIDA FERREIRA", "INES MENDES LIMA", "1960-02-11"),
    ("BEATRIZ MENDES LIMA", "HELENA PEREIRA SANTOS", "1982-05-21"),
    ("BEATRIZ MENDES LIMA", "INES MENDES LIMA", "1982-05-21"),
    ("BEATRIZ ALMEIDA FERREIRA", "INES MENDES LIMA", "1982-05-21"),
    ("BEATRIZ ALMEIDA FERREIRA", "HELENA PEREIRA SANTOS", "1960-02-11"),
    ("BEATRIZ MENDES LIMA", "HELENA RIBEIRO DA COSTA", "1982-08-11"),
    ("BEATRIZ ROCHA", "HELENA NUNES", "1964-02-14"),
    ("BEATRIZ ALMEIDA FERREIRA", "HELENA PEREIRA SOUZA", "1985-05-21"),
    ("BEATRIZ ALMEIDA SOUZA", "MARTA NUNES", "1982-05-22"),
    ("MARTA NUNES", "HELENA PEREIRA SANTOS", "1982-05-21"),
    ("BEATRIZ ALMEIDA", "HELENA PEREIRA", "1980-01-12"),
    ("BEATRIZ ROCHA", "HELENA NUNES", "1982-05-21"),
    ("MARIANA MORAES", "TERESA DIAS", "1971-12-08"),
    ("MARIANA RIBEIRO DA COSTA", "TERESA DIAS", "1971-12-08"),
)


def engineering_plan(root, cuts, source_seal):
    if len(cuts) != 16 or cuts[-1]["completePeople"] != 160 or [c["ordinal"] for c in cuts] != list(range(1,17)):
        raise ValueError("LOWER38_ENGINEERING_SCOPE")
    if [c["sha"] for c in cuts] != source_seal["orderedPackages"]:
        raise ValueError("LOWER38_ORDERED_SOURCE_SEAL")
    source = root / "packages"
    target = root / "proof-packages"
    target.mkdir(mode=0o700)
    frames = []
    history = defaultdict(list)
    for cut in cuts:
        archive = source / cut["file"]
        if hashlib.sha256(archive.read_bytes()).hexdigest() != cut["sha"]:
            raise ValueError("LOWER38_SOURCE_SEAL")
        with ZipFile(archive) as z:
            if set(z.namelist()) != {"manifest.json", "pessoas.jsonl", "registros.jsonl"} or z.read("registros.jsonl"):
                raise ValueError("LOWER38_ENGINEERING_CONTRACT")
            rows = [json.loads(line) for line in z.open("pessoas.jsonl")]
            frames.append((z.read("manifest.json"), rows))
        for row in rows:
            base = cut["origins"][row["codigoPessoaOrigem"]]
            history[base].append((cut["ordinal"],row.get("cpf")))
    # Independent synthetic base IDs are visible to preparation alone. Selection is fixed
    # by first admission and CPF availability before scoring, independently of opaque codes.
    if len(history) != 160:
        raise ValueError("LOWER38_BASE_CENSUS")
    anchored = sorted(b for b,h in history.items() if h[0][0] == 1 and h[0][1])
    queries = sorted(b for b,h in history.items() if h[0][0] == 2 and not any(cpf for _,cpf in h))
    if len(anchored) < 3 or len({history[b][0][1] for b in anchored[:3]}) != 3 or len(queries) < len(QUERIES):
        raise ValueError("LOWER38_ENGINEERING_SUPPORT")
    assignments = dict(zip(anchored[:3], (TWIN,TWIN,SINGLE), strict=True))
    assignments.update(zip(queries[:len(QUERIES)], QUERIES, strict=True))
    plan = []
    for cut,(manifest,rows) in zip(cuts,frames,strict=True):
        encoded = []
        profile = Counter()
        for row in rows:
            base = cut["origins"][row["codigoPessoaOrigem"]]
            item = dict(row)
            if base in assignments:
                item.update(zip(FIELDS, assignments[base], strict=True))
            if {k:v for k,v in item.items() if k not in FIELDS} != {k:v for k,v in row.items() if k not in FIELDS}:
                raise ValueError("LOWER38_ENGINEERING_FIELD_CHANGE")
            for key, name in (("cpf","cpfPresent"), ("nomeMae","motherPresent"), ("dataNascimento","birthPresent")):
                profile[name] += int(bool(item.get(key)))
            encoded.append(json.dumps(item, ensure_ascii=False, separators=(",",":")).encode() + b"\n")
        plan.append({**cut, "profile":dict(profile), **write_zip(target,cut["manager"],manifest,encoded)})
    source.rename(root/"engineering-source-packages")
    target.rename(source)
    return plan, dict(schema="LOWER38_ENGINEERING_INPUT_V1", seed=31709, source=aggregate_digest(source_seal),
                      layout=aggregate_digest([TWIN,SINGLE,QUERIES]), changedBases=len(assignments),
                      orderedPackages=[c["sha"] for c in plan])


def logical_digest(root, cuts):
    """Bind all functional package fields before scoring, independently of the transport HMAC."""
    logical = []
    for cut in cuts:
        package = root / "packages" / cut["file"]
        if hashlib.sha256(package.read_bytes()).hexdigest() != cut["sha"]:
            raise ValueError("LOWER38_TRANSPORT_DIGEST")
        with ZipFile(package) as archive:
            if archive.read("registros.jsonl"):
                raise ValueError("LOWER38_ENGINEERING_CONTRACT")
            rows = []
            sources = set()
            deliveries = set()
            for raw in archive.open("pessoas.jsonl"):
                row = json.loads(raw)
                source = row.pop("codigoPessoaOrigem")
                delivery = row.pop("idPessoaEntrega")
                if source in sources or delivery in deliveries or not delivery:
                    raise ValueError("LOWER38_ENGINEERING_IDENTIFIERS")
                sources.add(source)
                deliveries.add(delivery)
                rows.append([cut["origins"][source], row])
            if sources != set(cut["origins"]):
                raise ValueError("LOWER38_ENGINEERING_IDENTIFIERS")
            logical.append([cut["ordinal"], cut["manager"], cut["wave"], json.loads(archive.read("manifest.json")),
                            sorted(rows, key=lambda item: json.dumps(item, sort_keys=True))])
    return aggregate_digest(logical)
