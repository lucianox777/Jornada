"""Materialize corpus v2 from admitted v1 inputs without changing the historical generator."""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

from v9_corpus_parity import canonical, compare_waves, file_digest, parse, require


def write_json(path, data):
    path.write_text(canonical(data) + "\n", encoding="utf-8")


def stamp_package(original, target, manager, reference):
    # The immutable generator writes one compact object per line. Keep all original
    # bytes before its closing brace, including the spelling of numbers and escapes.
    with zipfile.ZipFile(original) as source, zipfile.ZipFile(target, "x") as output:
        manifest = parse(source.read("manifest.json"))
        require(manifest["pessoaSchemaVersao"] == 1 and manifest["dataReferencia"] == reference, "V1_MANIFEST")
        require(source.namelist() == ["manifest.json", "pessoas.jsonl", "registros.jsonl"], "MEMBERS")
        manifest["pessoaSchemaVersao"] = 7
        suffix = b',"dataReferenciaCadastral":' + json.dumps(reference).encode() + b'}\n'
        for member in source.infolist():
            if member.filename == "manifest.json":
                output.writestr(member, json.dumps(manifest, separators=(",", ":")).encode())
            elif member.filename == "pessoas.jsonl":
                with source.open(member.filename) as inp, output.open(member, "w") as out:
                    for raw in inp:
                        row = raw.rstrip(b"\r\n")
                        require(row.endswith(b"}") and "dataReferenciaCadastral" not in parse(row), "V1_PERSON")
                        out.write(row[:-1] + suffix)
            elif member.filename == "registros.jsonl":
                output.writestr(member, source.read(member.filename))
            else:
                raise ValueError("V9_CORPUS_PARITY_MEMBERS")
    sha = file_digest(target)
    name = f"ENTREGA_{manager}_{manifest['codigoSistemaOrigem']}_v{manifest['formatoVersao']}_{sha}.zip"
    require(name == Path(name).name, "PACKAGE_ID")
    target.rename(target.with_name(name))
    return name, sha.upper()


def materialize(v1, v2):
    require(not v2.exists() and not v2.is_symlink(), "DESTINATION_EXISTS")
    with tempfile.TemporaryDirectory(dir=v2.parent) as work:
        staging = Path(work) / "v2"
        staging.mkdir(mode=0o700)
        shutil.copytree(v1 / "corpus", staging / "corpus")
        waves = parse((v1 / "ingestion/waves-manifest.json").read_bytes())
        for wave in waves["waves"]:
            index = wave["wave"]
            old = v1 / "ingestion" / f"wave-{index:02}"
            new = staging / "ingestion" / old.name
            new.mkdir(mode=0o700, parents=True)
            header = parse((old / "bridge-manifest.json").read_bytes())
            require(file_digest(old / "bridge-manifest.json") == wave["manifestSha256"].lower(), "V1_WAVE_SHA")
            require(header["pessoaSchemaVersao"] == 1, "V1_VERSION")
            header["pessoaSchemaVersao"] = 7
            transport = {}
            for item in header["packages"]:
                name = item["FileName"]
                require(name == Path(name).name and name not in transport, "PACKAGE_ID")
                require(file_digest(old / name) == item["sha256"].lower(), "ZIP_DIGEST")
                current, sha = stamp_package(old / name, new / "candidate.zip", item["GestorCodigo"],
                                             header["dataReferencia"])
                transport[name] = (current, sha)
                item.update(FileName=current, sha256=sha, PessoaSchemaVersao=7)
            with (old / "bridge-truth.jsonl").open("rb") as original, (new / "bridge-truth.jsonl").open("xb") as target:
                for line in original:
                    row = parse(line)
                    if row["PackageFileName"] is not None:
                        row["PackageFileName"] = transport[row["PackageFileName"]][0]
                    target.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode() + b"\n")
            truth_sha = file_digest(new / "bridge-truth.jsonl").upper()
            header["truthSidecar"]["sha256"] = truth_sha
            write_json(new / "bridge-manifest.json", header)
            wave.update(manifestSha256=file_digest(new / "bridge-manifest.json").upper(), truthSha256=truth_sha)
            for item in wave["packages"]:
                item["fileName"], item["sha256"] = transport[item["fileName"]]
        write_json(staging / "ingestion/waves-manifest.json", waves)
        receipt = compare_waves(v1, staging)
        write_json(staging / "corpus-v2-parity.json", receipt)
        staging.rename(v2)
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("v1", type=Path)
    parser.add_argument("v2", type=Path)
    args = parser.parse_args()
    try:
        materialize(args.v1, args.v2)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        raise SystemExit("V9_CORPUS_V2_MATERIALIZATION_FAILED") from None
