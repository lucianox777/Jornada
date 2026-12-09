"""Seal only TRAIN admissions using the verified P5 bridge and its independent sidecar."""
import csv
import json
from tempfile import TemporaryDirectory
from pathlib import Path
import zipfile

from incremental_p5_corpus import _packages, annotate_stocks, write_zip
from v9_corpus_parity import require


def prepare(fixture, destination, seed):
    corpus = fixture / "corpus"
    with (corpus / "pessoas_verdade.csv").open() as stream:
        partitions = {r["base_person_id"]: r["particao"] for r in csv.DictReader(stream)}
    with (corpus / "observacoes.csv").open() as stream:
        require(all(r["particao"] == partitions[r["base_person_id"]] for r in csv.DictReader(stream)),
                "LOWER38_SPLIT")
    require(set(partitions.values()) <= {"TRAIN", "VALIDATION", "TEST"}, "LOWER38_ROSTER")
    bases = {base for base, partition in partitions.items() if partition == "TRAIN"}
    destination.mkdir(mode=0o700)
    selected = []
    with TemporaryDirectory(dir=destination.parent) as tmp:
        verified = Path(tmp) / "verified"
        plan = _packages(fixture, verified, seed, len(partitions), len(partitions))
        for cut in plan:
            origins = {code: base for code, base in cut["origins"].items() if base in bases}
            profile = dict(cpfPresent=0, motherPresent=0, birthPresent=0)
            rows = []
            with zipfile.ZipFile(verified / cut["file"]) as archive:
                manifest = archive.read("manifest.json")
                with archive.open("pessoas.jsonl") as stream:
                    for raw in stream:
                        person = json.loads(raw)
                        if person["codigoPessoaOrigem"] in origins:
                            rows.append(raw)
                            for field, name in (("cpf", "cpfPresent"), ("nomeMae", "motherPresent"),
                                                ("dataNascimento", "birthPresent")):
                                profile[name] += int(bool(person.get(field)))
            require(len(rows) == len(origins), "LOWER38_TRAIN_PACKAGE")
            selected.append({**cut, **write_zip(destination, cut["manager"], manifest, rows),
                             "origins": origins, "profile": profile})
    annotate_stocks(selected, bases, len(bases))
    return selected, partitions
