"""Seal logical P5 inputs in custody before either variant sees a package."""
import csv
import json
from pathlib import Path
import zipfile

from incremental_p5_corpus import ORDER, aggregate_digest
from v9_corpus_parity import file_digest, require


def witness(fixture: Path, prefix: int, *, offset=0):
    corpus = fixture / "corpus"
    with (corpus / "pessoas_verdade.csv").open() as stream:
        people = [r["base_person_id"] for r in csv.DictReader(stream)]
    require(len(set(people)) == len(people) and 0 < prefix and 0 <= offset <= len(people)-prefix, "P5_PREFIX")
    selected = set(sorted(people)[offset:offset+prefix])
    with (corpus / "observacoes.csv").open() as stream:
        observations = {}
        all_people = set(people)
        for r in csv.DictReader(stream):
            require(r["observacao_id"] not in observations and r["base_person_id"] in all_people, "P5_SOURCE_CSV")
            observations[r["observacao_id"]] = r["base_person_id"]
    deliveries = []
    covered = set()
    stable_codes = {}
    stable_bases = {}
    for wave in (1, 2):
        folder = fixture / "ingestion" / f"wave-{wave:02}"
        header = json.loads((folder / "bridge-manifest.json").read_bytes())
        truth = folder / "bridge-truth.jsonl"
        require(file_digest(truth) == header["truthSidecar"]["sha256"].lower()
                and header["truthSidecar"]["allowedForScoring"] is False, "P5_SIDECAR")
        sources = {}
        with truth.open() as stream:
            for line in stream:
                r = json.loads(line)
                original, suffix, number = r["ObservationId"].rpartition("-W")
                key = r["GestorCodigo"], r["OpaquePersonId"]
                require(key not in sources and suffix and number == str(wave)
                        and observations[original] == r["BasePersonId"] and r["Status"] == "MATERIALIZADA", "P5_SOURCE")
                logical = (r["GestorCodigo"], r["BasePersonId"])
                require(stable_codes.setdefault(logical, key) == key and stable_bases.setdefault(key, logical) == logical,
                        "P5_ORIGIN_CONTINUITY")
                sources[key] = (original, r["BasePersonId"])
        packages = {p["GestorCodigo"]: p for p in header["packages"]}
        require(len(header["packages"]) == len(packages) == 4 and set(packages) == set(ORDER), "P5_ROUTES")
        for manager in ORDER:
            pkg = packages[manager]
            filename = pkg["FileName"]
            require(Path(filename).name == filename and file_digest(folder / filename) == pkg["sha256"].lower(), "P5_PACKAGE")
            with zipfile.ZipFile(folder / filename) as z:
                require(not z.read("registros.jsonl"), "P5_FACT_PROFILE")
                manifest = json.loads(z.read("manifest.json"))
                ordered = []
                versions = set()
                delivery_ids = set()
                with z.open("pessoas.jsonl") as rows:
                    for line in rows:
                        person = json.loads(line)
                        origin = person.pop("codigoPessoaOrigem")
                        delivery_id = person.pop("idPessoaEntrega")
                        require(delivery_id and delivery_id not in delivery_ids, "P5_DELIVERY_ID")
                        delivery_ids.add(delivery_id)
                        observation, base = sources.pop((manager, origin))
                        require(observation not in versions, "P5_REPEATED_OBSERVATION")
                        versions.add(observation)
                        if base in selected:
                            covered.add(observation)
                            ordered.append(aggregate_digest([wave, manager, observation, base, person]))
                require(len(versions) == pkg["PeopleCount"], "P5_VOLUME")
                deliveries.append(dict(wave=wave, manager=manager, versions=len(ordered),
                                       manifest=aggregate_digest(manifest), content=aggregate_digest(sorted(ordered)),
                                       rowOrder=aggregate_digest(ordered)))
        require(not sources, "P5_TRUTH_REMAINDER")
    require(covered == {o for o, base in observations.items() if base in selected}
            and selected == {observations[o] for o in covered}, "P5_PREFIX_MEMBERSHIP")
    return dict(bases=prefix, observations=len(covered), truth=file_digest(corpus / "gabarito.json"),
                sourceFiles={n: file_digest(corpus / n) for n in ("observacoes.csv", "pessoas_verdade.csv")},
                deliveries=deliveries)

def compare_witnesses(reference, candidate):
    require(all(reference[k] == candidate[k] for k in ("bases", "observations", "sourceFiles", "truth")),
            "P5_LOGICAL_SOURCE")
    require(len(reference["deliveries"]) == len(candidate["deliveries"]) == 8, "P5_LOGICAL_CUTS")
    for left, right in zip(reference["deliveries"], candidate["deliveries"]):
        require(all(left[k] == right[k] for k in ("wave", "manager", "versions", "manifest", "content")),
                "P5_LOGICAL_PACKAGE")
        require(left["rowOrder"] == right["rowOrder"], "P5_LOGICAL_ORDER")
