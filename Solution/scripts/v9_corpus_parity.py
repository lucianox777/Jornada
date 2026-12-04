"""Compare private v1/v2 delivery ZIPs and emit only aggregate SHA-256 receipts."""
import hashlib
import json
import re
import zipfile
from decimal import Decimal
from itertools import zip_longest
from pathlib import Path


def require(condition, code):
    if not condition:
        raise ValueError("V9_CORPUS_PARITY_" + code)


def unique_object(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), "DUPLICATE_FIELD")
    return result


def parse(line):
    def reject_constant(_):
        raise ValueError("V9_CORPUS_PARITY_NONFINITE")

    return json.loads(line, object_pairs_hook=unique_object, parse_float=Decimal,
                      parse_constant=reject_constant)


def canonical(value):
    # Keep numeric precision, JSON types, array order and all nested fields.
    if isinstance(value, dict):
        return "{" + ",".join(json.dumps(key) + ":" + canonical(value[key]) for key in sorted(value)) + "}"
    if isinstance(value, list):
        return "[" + ",".join(canonical(item) for item in value) + "]"
    if isinstance(value, Decimal):
        return str(value)
    return json.dumps(value, allow_nan=False)


def compare_packages(v1, v2):
    """Both paths must already be admitted by the custody preflight for this wave and manager."""
    stamp = "dataReferenciaCadastral"
    people = [hashlib.sha256(), hashlib.sha256()]
    with zipfile.ZipFile(v1) as left, zipfile.ZipFile(v2) as right:
        names = ["manifest.json", "pessoas.jsonl", "registros.jsonl"]
        for archive in (left, right):
            require(sorted(archive.namelist()) == sorted(names), "MEMBERS")
        old = parse(left.read(names[0]))
        new = parse(right.read(names[0]))
        require(old.pop("pessoaSchemaVersao") == 1 and new.pop("pessoaSchemaVersao") == 7,
                "CONTRACT_VERSION")
        require(canonical(old) == canonical(new), "MANIFEST")
        package_stamp = old["dataReferencia"]
        require(isinstance(package_stamp, str) and re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,7})?(?:Z|[+-][0-9]{2}:[0-9]{2})",
            package_stamp), "PACKAGE_STAMP")
        count = 0
        with left.open(names[1]) as originals, right.open(names[1]) as candidates:
            for original, candidate in zip_longest(originals, candidates):
                require(original is not None and candidate is not None, "ROW_COUNT")
                a, b = parse(original), parse(candidate)
                require(isinstance(a, dict) and isinstance(b, dict) and stamp not in a
                        and stamp in b and b.pop(stamp) == package_stamp, "STAMP")
                for digest, row in zip(people, (a, b)):
                    digest.update(canonical(row).encode("utf-8") + b"\n")
                count += 1
        require(count > 0 and people[0].digest() == people[1].digest(), "OTHER_FIELDS")
        with left.open(names[2]) as a, right.open(names[2]) as b:
            records = hashlib.file_digest(a, "sha256").hexdigest()
            require(records == hashlib.file_digest(b, "sha256").hexdigest(), "RECORDS")
    return {"people": count, "peopleV1Sha256": people[0].hexdigest(),
            "peopleV2WithoutStampSha256": people[1].hexdigest(), "recordsSha256": records,
            "manifestWithoutSchemaVersionSha256": hashlib.sha256(canonical(old).encode()).hexdigest()}


def file_digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def compare_waves(v1, v2):
    """Use the same pseudonymization key in the two private materializations."""
    roots = (v1, v2)
    source_digests = {}
    def corpus_files(root):
        return {p.relative_to(root / "corpus").as_posix() for p in (root / "corpus").rglob("*") if p.is_file()}

    sources = corpus_files(v1)
    require(sources == corpus_files(v2) and {"gabarito.json", "observacoes.csv", "pessoas_verdade.csv"} <= sources,
            "CORPUS_FILES")
    for name in sorted(sources):
        before, after = (file_digest(root / "corpus" / name) for root in roots)
        require(before == after, "ORACLE_OR_SOURCE")
        source_digests[name] = before

    # Check all metadata, including previously unknown fields. Replace transport
    # references only after binding them to the actual archived bytes and package.
    plans = [parse((root / "ingestion/waves-manifest.json").read_bytes()) for root in roots]
    ordered = [plan.pop("waves") for plan in plans]
    require(canonical(plans[0]) == canonical(plans[1]), "SCENARIO")
    waves = ["wave-01", "wave-02"]
    for root, entries in zip(roots, ordered):
        require([entry["wave"] for entry in entries] == [1, 2] and
                sorted(p.name for p in (root / "ingestion").glob("wave-*") if p.is_dir()) == waves, "WAVES")
    packages = []
    truth = [hashlib.sha256(), hashlib.sha256()]
    metadata = hashlib.sha256()
    metadata.update(canonical(plans[0]).encode() + b"\n")
    for ordinal, wave in enumerate(waves):
        folders = [root / "ingestion" / wave for root in roots]
        entries = [entries[ordinal] for entries in ordered]
        headers = [parse((folder / "bridge-manifest.json").read_bytes()) for folder in folders]
        groups = []
        for folder, entry, header, digest, schema in zip(folders, entries, headers, truth, (1, 7)):
            require(entry.pop("manifestSha256").lower() == file_digest(folder / "bridge-manifest.json"), "WAVE_SHA")
            require(header.pop("pessoaSchemaVersao") == schema, "WAVE_SCHEMA")
            group = {}
            zip_digests = {}
            by_name = {}
            for item in header["packages"]:
                name = item["FileName"]
                manager = item["GestorCodigo"]
                require(manager not in group and name == Path(name).name and name not in by_name, "PACKAGE_ID")
                zip_digests[manager] = file_digest(folder / name)
                require(zip_digests[manager] == item["sha256"].lower(), "ZIP_DIGEST")
                require(item.pop("PessoaSchemaVersao") == schema, "PACKAGE_SCHEMA")
                del item["FileName"], item["sha256"]
                group[manager] = folder / name
                by_name[name] = manager
            groups.append(group)
            sidecar = folder / "bridge-truth.jsonl"
            seal = header["truthSidecar"]
            require(seal["path"] == sidecar.name and seal["allowedForScoring"] is False
                    and file_digest(sidecar) == seal["sha256"].lower(), "ORACLE_SEAL")
            require(entry.pop("truthSha256").lower() == seal.pop("sha256").lower(), "WAVE_ORACLE")
            linked = set()
            for item in entry["packages"]:
                manager = item["gestorCodigo"]
                require(manager in group and manager not in linked and item.pop("fileName") == group[manager].name
                        and item.pop("sha256").lower() == zip_digests[manager], "WAVE_PACKAGE")
                linked.add(manager)
            require(linked == set(group), "WAVE_PACKAGES")
            with sidecar.open("rb") as stream:
                for line in stream:
                    row = parse(line)
                    # The transport filename contains the hash of its version-specific ZIP.
                    # Bind the original pointer before replacing it with the common package identity.
                    name = row["PackageFileName"]
                    if name is not None:
                        require(name in by_name and by_name[name] == row["GestorCodigo"], "ORACLE_PACKAGE")
                        row["PackageFileName"] = [wave, by_name[name]]
                    digest.update(canonical(row).encode() + b"\n")
        for left, right in (headers, entries):
            encoded = canonical(left)
            require(encoded == canonical(right), "WAVE_METADATA")
            metadata.update(encoded.encode() + b"\n")
        require(groups[0].keys() == groups[1].keys() == {"SEHAB", "SMADS", "SMDET", "SMS"}, "MANAGERS")
        for manager in sorted(groups[0]):
            a, b = (group[manager] for group in groups)
            packages.append({"wave": wave, "manager": manager, "zipV1Sha256": file_digest(a),
                             "zipV2Sha256": file_digest(b), **compare_packages(a, b)})
    require(truth[0].digest() == truth[1].digest(), "ORACLE_ROWS")
    return {"schema": "V9_CORPUS_V2_PARITY_V2", "waveMetadataSha256": metadata.hexdigest(), "sourceSha256": source_digests,
            "truthRowsSha256": truth[0].hexdigest(), "packages": packages}


def admission_receipt(fixture, admitted, *, factual=False):
    """Bind the private preparation proof to the ZIPs actually admitted for this order."""
    path = fixture / ("corpus-v2-factual-parity.json" if factual else "corpus-v2-parity.json")
    receipt = parse(path.read_bytes())
    require(receipt["schema"] == ("V9_CORPUS_V2_FACTUAL_PARITY_V1" if factual else "V9_CORPUS_V2_PARITY_V2"), "SCHEMA")
    expected = {(wave, manager): sha.lower() for wave, manager, sha in admitted}
    slots = {(wave, manager) for wave in (1, 2) for manager in ("SEHAB", "SMADS", "SMDET", "SMS")}
    require(expected.keys() == slots and len(admitted) == len(slots), "ADMITTED_PACKAGES")
    packages = []
    seen = set()
    def digest(value):
        require(isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value), "DIGEST")
        return value
    for p in receipt["packages"]:
        wave, manager = p["wave"], p["manager"]
        require(wave in ("wave-01", "wave-02"), "WAVES")
        key = (int(wave[-2:]), manager)
        require(key in expected and key not in seen and expected[key] == digest(p["zipV2Sha256"]), "ZIP_BINDING")
        seen.add(key)
        require(type(p["people"]) is int and p["people"] > 0 and
                digest(p["peopleV1Sha256"]) == digest(p["peopleV2WithoutStampSha256"]), "OTHER_FIELDS")
        packages.append(dict(wave=key[0], manager=manager, versions=p["people"],
                             peopleWithoutStampSha256=p["peopleV1Sha256"],
                             originalZipSha256=digest(p["zipV1Sha256"]), zipSha256=p["zipV2Sha256"],
                             recordsSha256=digest(p["recordsSha256"]),
                             manifestWithoutSchemaVersionSha256=digest(p["manifestWithoutSchemaVersionSha256"])))
    require(seen == slots, "MISSING_PACKAGE")
    result = dict(schema=receipt["schema"], receiptSha256=file_digest(path),
                waveMetadataSha256=digest(receipt["waveMetadataSha256"]),
                truthRowsSha256=digest(receipt["truthRowsSha256"]),
                sourceInventorySha256=hashlib.sha256(canonical(receipt["sourceSha256"]).encode()).hexdigest(),
                packages=packages)
    if factual:
        result["scientificReceiptSha256"] = digest(receipt["scientificReceiptSha256"])
        require(result["scientificReceiptSha256"] == file_digest(fixture / "corpus-v2-parity.json"), "SCIENTIFIC_BINDING")
        result["factualTruthSha256"] = digest(receipt["factualTruthSha256"])
    return result


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("v1", type=Path)
    cli.add_argument("v2", type=Path)
    cli.add_argument("receipt", type=Path)
    args = cli.parse_args()
    try:
        receipt = compare_waves(args.v1, args.v2)
    except (KeyError, ValueError, OSError, zipfile.BadZipFile):
        raise SystemExit("V9_CORPUS_PARITY_REJECTED") from None
    with args.receipt.open("x") as output:
        json.dump(receipt, output, sort_keys=True)
        output.write("\n")
