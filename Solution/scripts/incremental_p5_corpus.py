"""Construct and seal the four successive cohorts before admitting the first ZIP."""
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

from incremental_order_census import ORDERS
from v9_corpus_parity import file_digest, require


POPULATION = 40_000
SEED = 41709
REHEARSAL = 31709
RUNTIME = "cd15cda528ed329f150d79d92cc6aac750ebc265"
WINNER = "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee"
ORDER = ORDERS["B"][0]


def aggregate_digest(rows):
    return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def write_zip(directory, manager, manifest, rows):
    require(0 < len(rows) <= 10_000, "P5_PACKAGE_VOLUME")
    content = io.BytesIO()
    with zipfile.ZipFile(content, "w") as archive:
        for name, data in (("manifest.json", manifest), ("pessoas.jsonl", b"".join(rows)), ("registros.jsonl", b"")):
            archive.writestr(zipfile.ZipInfo(name, (2026, 11, 22, 0, 0, 0)), data, compress_type=zipfile.ZIP_DEFLATED)
    raw = content.getvalue()
    require(len(raw) <= 250 * 1024**2, "P5_PACKAGE_BYTES")
    sha = hashlib.sha256(raw).hexdigest()
    header = json.loads(manifest)
    system = header["codigoSistemaOrigem"]
    require(re.fullmatch(r"[A-Za-z0-9_-]+", system) and header["pessoaSchemaVersao"] == 7, "P5_MANIFEST")
    filename = f"ENTREGA_{manager}_{system}_v{header['formatoVersao']}_{sha}.zip"
    with (directory / filename).open("xb") as output:
        output.write(raw)
    return dict(file=filename, sha=sha, versions=len(rows), bytes=len(raw))


def annotate_stocks(cuts, people, group_size=10_000):
    expected = Counter(base for cut in cuts for base in cut["origins"].values())
    require(expected.keys() == people, "P5_FINAL_STOCK")
    admitted = Counter()
    for cut in cuts:
        admitted.update(cut["origins"].values())
        cut["stock"] = len(admitted)
        cut["completePeople"] = sum(n == expected[base] for base, n in admitted.items())
        if cut["ordinal"] % 8 == 0:
            require(cut["completePeople"] == cut["stock"] == group_size * cut["block"], "P5_STOCK")


def prepare(fixture, packages, seed):
    require(seed in (SEED, REHEARSAL), "P5_SEED")
    return _packages(fixture, packages, seed, POPULATION, 10_000)


def prepare_two_small_groups(fixture, packages):
    return _packages(fixture, packages, REHEARSAL, 160, 80)


def prepare_local_diagnostic(fixture, packages, population):
    require(population in (160, 1000), "P5_SMALL_LOCAL_POPULATION")
    return _packages(fixture, packages, REHEARSAL, population, population)


def _packages(fixture, packages, seed, population, group_size):
    corpus = fixture / "corpus"
    truth = json.loads((corpus / "gabarito.json").read_bytes())
    require((truth["people"], truth["seed"], truth["error_profile"]) == (population, seed, "clean"), "P5_TRUTH")
    with (corpus / "pessoas_verdade.csv").open() as stream:
        people = [row["base_person_id"] for row in csv.DictReader(stream)]
    require(len(people) == len(set(people)) == population, "P5_BASES")
    block = {base: i // group_size for i, base in enumerate(sorted(people))}
    with (corpus / "observacoes.csv").open() as stream:
        independent = {row["observacao_id"]: row["base_person_id"] for row in csv.DictReader(stream)}
    require(len(independent) == truth["observations"], "P5_OBSERVATIONS")
    packages.mkdir(mode=0o700)
    cuts = {}
    all_origins = {}
    full_source = set()
    for wave in (1, 2):
        folder = fixture / "ingestion" / f"wave-{wave:02}"
        header = json.loads((folder / "bridge-manifest.json").read_bytes())
        sidecar = folder / "bridge-truth.jsonl"
        require(file_digest(sidecar) == header["truthSidecar"]["sha256"].lower()
                and header["truthSidecar"]["allowedForScoring"] is False, "P5_SEAL")
        oracle = {}
        source_versions = set()
        with sidecar.open() as stream:
            for line in stream:
                row = json.loads(line)
                key = row["GestorCodigo"], row["OpaquePersonId"]
                base = row["BasePersonId"]
                original, suffix, version = row["ObservationId"].rpartition("-W")
                require(suffix and version == str(wave) and row["Status"] == "MATERIALIZADA" and independent[original] == base
                        and base in block and key not in oracle and all_origins.get(key, base) == base, "P5_ORIGIN")
                require(original not in source_versions, "P5_DUPLICATE_SOURCE")
                source_versions.add(original)
                oracle[key] = base
                all_origins[key] = base
        full_source.update(source_versions)
        require(len(header["packages"]) == 4 and {p["GestorCodigo"] for p in header["packages"]} == set(ORDER), "P5_MANAGERS")
        for item in header["packages"]:
            manager, name = item["GestorCodigo"], item["FileName"]
            require(name == Path(name).name and file_digest(folder / name) == item["sha256"].lower(), "P5_ZIP_PIN")
            with zipfile.ZipFile(folder / name) as archive:
                require(sorted(archive.namelist()) == ["manifest.json", "pessoas.jsonl", "registros.jsonl"]
                        and not archive.read("registros.jsonl"), "P5_CADASTRAL")
                manifest = archive.read("manifest.json")
                parts = [[] for _ in range(population // group_size)]
                identities = [dict() for _ in parts]
                profiles = [dict(cpfPresent=0, motherPresent=0, birthPresent=0) for _ in parts]
                with archive.open("pessoas.jsonl") as source:
                    for line in source:
                        person = json.loads(line)
                        code = person["codigoPessoaOrigem"]
                        base = oracle.pop((manager, code))
                        idx = block[base]
                        require(person["dataReferenciaCadastral"] == header["dataReferencia"], "P5_STAMP")
                        for field, name in (("cpf","cpfPresent"), ("nomeMae","motherPresent"), ("dataNascimento","birthPresent")):
                            profiles[idx][name] += int(bool(person.get(field)))
                        parts[idx].append(line)
                        identities[idx][code] = base
                require(sum(map(len, parts)) == item["PeopleCount"], "P5_COUNT")
            for idx, rows in enumerate(parts):
                ordinal = 8*idx + 4*(wave-1) + ORDER.index(manager) + 1
                cuts[ordinal] = dict(ordinal=ordinal, block=idx+1, wave=wave, manager=manager,
                                     role="prova" if ordinal % 8 == 0 else "formação",
                                     origins=identities[idx], profile=profiles[idx], **write_zip(packages, manager, manifest, rows))
        require(not oracle, "P5_MISSING_VERSION")
    require(full_source == set(independent), "P5_FINAL_OBSERVATIONS")
    trajectory = [cuts[i] for i in range(1, 8 * (population // group_size) + 1)]
    annotate_stocks(trajectory, set(people), group_size)
    return trajectory
