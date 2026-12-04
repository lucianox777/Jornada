"""Compare private v1/v2 delivery ZIPs and emit only aggregate SHA-256 receipts."""
import hashlib
import json
import re
import zipfile
from decimal import Decimal
from itertools import zip_longest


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
    from pathlib import Path
    roots = (v1, v2)
    source_digests = {}
    for name in ("gabarito.json", "observacoes.csv", "pessoas_verdade.csv"):
        before, after = (file_digest(root / "corpus" / name) for root in roots)
        require(before == after, "ORACLE_OR_SOURCE")
        source_digests[name] = before

    waves = [sorted(p.name for p in (root / "ingestion").glob("wave-*") if p.is_dir()) for root in roots]
    require(waves[0] == waves[1] == ["wave-01", "wave-02"], "WAVES")
    packages = []
    truth = [hashlib.sha256(), hashlib.sha256()]
    for wave in waves[0]:
        folders = [root / "ingestion" / wave for root in roots]
        headers = [parse((folder / "bridge-manifest.json").read_bytes()) for folder in folders]
        for field in ("dataReferencia", "routes", "corpusInputFingerprintSha256", "pseudonymizationKeySha256",
                      "sourceObservationCount", "materializedObservationCount", "excludedObservationCount"):
            require(headers[0][field] == headers[1][field], "WAVE_HEADER")
        groups = []
        for folder, header, digest in zip(folders, headers, truth):
            group = {}
            by_name = {}
            for item in header["packages"]:
                name = item["FileName"]
                manager = item["GestorCodigo"]
                require(manager not in group and name == Path(name).name and name not in by_name, "PACKAGE_ID")
                require(file_digest(folder / name) == item["sha256"].lower(), "ZIP_DIGEST")
                group[manager] = folder / name
                by_name[name] = manager
            groups.append(group)
            sidecar = folder / "bridge-truth.jsonl"
            seal = header["truthSidecar"]
            require(seal["path"] == sidecar.name and seal["allowedForScoring"] is False
                    and file_digest(sidecar) == seal["sha256"].lower(), "ORACLE_SEAL")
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
        require(groups[0].keys() == groups[1].keys() == {"SEHAB", "SMADS", "SMDET", "SMS"}, "MANAGERS")
        for manager in sorted(groups[0]):
            a, b = (group[manager] for group in groups)
            packages.append({"wave": wave, "manager": manager, "zipV1Sha256": file_digest(a),
                             "zipV2Sha256": file_digest(b), **compare_packages(a, b)})
    require(truth[0].digest() == truth[1].digest(), "ORACLE_ROWS")
    return {"schema": "V9_CORPUS_V2_PARITY_V1", "sourceSha256": source_digests,
            "truthRowsSha256": truth[0].hexdigest(), "packages": packages}


if __name__ == "__main__":
    import argparse
    from pathlib import Path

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
