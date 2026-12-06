"""A single private factual fixture and a count-only cross-runtime receipt."""
import hashlib
import json
import os
from pathlib import Path

from incremental_rank_diagnostic import check, key

REFERENCE = "82cb7bc0bbf46104029c07f31731c4451c7b9573"
OPTIMIZED = "d5ac15e9c9be3f371246f65e2ea441448734d52d"


def enabled():
    return os.getenv("JORNADA_PAIRED_2011") == "true"


def processor_pair():
    return os.getenv("JORNADA_PAIRED_PROCESSOR") == "true"


def verify_builds(variants, sha):
    if processor_pair():
        check([v["commit"] for v in variants] == ["de571d975db03c079e0514f207a1e9d3a5dace9d", "0ddbd40dcbc45ced38e6e36ec68cd52376e0ae1f"]
              and [v["tree"] for v in variants] == ["8a04a4ce6c0ba5943344101a5ab0810c401c792e",
                                                     "4f0be7fc4c836867921b1966f17ca766514d805e"]
              and all(len(bytes.fromhex(v["operationalSql"])) == 32 for v in variants)
              and variants[0]["operationalSql"] != variants[1]["operationalSql"], "PAIRED_BUILD")
    else:
        check([v["commit"] for v in variants] == [REFERENCE, OPTIMIZED]
              and variants[0]["assembly"] != variants[1]["assembly"], "PAIRED_BUILD")


def seal(root, *, create=False):
    # Both rounds read, but never write, the fixture and sealed model selection.
    files = {}
    for subdir in ("fixture", "selection"):
        for path in sorted((root / subdir).rglob("*")):
            check(not path.is_symlink(), "PAIRED_SYMLINK")
            if path.is_file():
                files[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
    check("fixture/corpus/gabarito.json" in files and "selection/selection.json" in files, "PAIRED_INPUT")
    digest = hashlib.sha256(key(files).encode()).hexdigest()
    path = root / "paired-input.sha256"
    if create:
        with path.open("x") as out:
            out.write(digest)
    else:
        check(path.read_text() == digest, "PAIRED_INPUT_DRIFT")
    return digest


def additional_tables(tables, rows, witness, observation_ids, history, extra):
    by_id = dict(observation_ids)
    labels = history["labels"]

    def label(value):
        return None if value is None else labels[value.lower()]

    # Input is the exact candidate UUID union observed before publication.
    candidates = {p.lower() for row in witness["sources"] for p in row["candidates"]}
    check(set(extra) == candidates, "PAIRED_CANDIDATES")
    coverage = tables["provenanceCandidates"]
    evidence = tables["provenance"]
    ids = rows["pairedOrigins"]
    origin_by_id = {r["id"]: (r["gestor"], r["origem"]) for r in ids}
    check(len(origin_by_id) == len(ids) == len(set(origin_by_id.values())), "PAIRED_ORIGIN_MAP")
    for person, origins in extra.items():
        coverage[label(person)] = {"origins": len(origins)}
        for origin in origins:
            owner = origin_by_id[origin["OriginId"]]
            check(origin["PersonUuid"].lower() == person and origin["Observations"], "PAIRED_ORIGIN")
            flags = {k: origin[k] for k in ("State", "Version", "HasCpf", "HasGovernedCorrection",
                     "HasUuidFeedback", "HasConflictingProtectedLink", "HasPriorProbabilisticAssociation",
                     "HasPublishedFounderProof")}
            for record in origin["Observations"]:
                source = by_id[record["ObservationId"]]
                raw = record["Candidate"]
                check(record["OriginId"] == origin["OriginId"] and tuple(json.loads(source)[:2]) == owner
                      and raw["PersonUuid"].lower() == person, "PAIRED_RECORD_OWNER")
                k = key(label(person), *owner, source)
                check(k not in evidence, "PAIRED_DUPLICATE")
                evidence[k] = dict(flags, initial=label(origin["InitialUuid"]), canonical=label(origin["CanonicalUuid"]),
                                   fullName=raw["FullName"], mother=raw["MotherName"], birth=raw["BirthDate"])
    validity = tables["cadastralValidity"]
    for r in rows["pairedValidity"]:
        k = key(r["cut"], r["gestor"], r["origem"])
        check(k not in validity, "PAIRED_DUPLICATE")
        validity[k] = r

def factual_clocks(rows, ordinal, clocks):
    # These sixteen fixture records have one revision. Gold and Serving are
    # written with the same versionedAt in Materialization.cs. A closed end,
    # a changed raw instant at a later cut or a clock outside admission fails.
    for row in rows:
        alias = {"BENEFICIO": "bc", "SERVICO": "sp"}[row["natureza"]]
        fact = (row["gestor"], row["fato"], row["versao_interna"])
        start = row[alias + "_vigencia_versao_inicio"]
        admitted = row["admittedOrdinal"]
        check(start is not None and row["si_vigencia_versao_inicio"] == start
              and row[alias + "_vigencia_versao_fim"] is None and row["si_vigencia_versao_fim"] is None
              and row["clockInAdmission"] == 1 and row["versao_interna"] == 1, "PAIRED_FACT_CLOCK")
        if fact not in clocks:
            check(admitted == ordinal, "PAIRED_FACT_ADMISSION")
            clocks[fact] = (admitted, start)
        check(clocks[fact] == (admitted, start), "PAIRED_FACT_CLOCK_CHANGED")
        for prefix in (alias, "si"):
            row[prefix + "_vigencia_versao_inicio"] = {"admissionOrdinal": admitted}
