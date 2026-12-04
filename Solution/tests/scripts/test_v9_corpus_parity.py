import io
import json
from pathlib import Path
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from v9_corpus_parity import compare_packages

STAMP = "2026-11-23T00:00:00+00:00"


def package(version, rows, facts=b"", system="SMADS"):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("manifest.json", json.dumps(dict(pessoaSchemaVersao=version,
                         codigoSistemaOrigem=system, dataReferencia=STAMP)))
        archive.writestr("pessoas.jsonl", "\n".join(rows) + "\n")
        archive.writestr("registros.jsonl", facts)
    output.seek(0)
    return output


class ParityTests(unittest.TestCase):
    def test_only_root_stamp_is_excluded(self):
        rows = ['{"idPessoaEntrega":"a","nested":{"dataReferenciaCadastral":1.1234567890123456781}}',
                '{"idPessoaEntrega":"b","items":[1,2]}']
        stamped = [row[:-1] + ',"dataReferenciaCadastral":"' + STAMP + '"}' for row in rows]
        result = compare_packages(package(1, rows), package(7, stamped))
        self.assertEqual(result["people"], 2)
        self.assertEqual(result["peopleV1Sha256"], result["peopleV2WithoutStampSha256"])
        for candidate in (stamped[::-1], stamped[:1], [stamped[0].replace('81}', '82}'), stamped[1]],
                          [stamped[0], stamped[1].replace('"b"', '"c"')],
                          [stamped[0], stamped[1].replace('[1,2]', '[2,1]')],
                          [stamped[0], rows[1]], [stamped[0], stamped[1].replace(STAMP, STAMP[:10])]):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                compare_packages(package(1, rows), package(7, candidate))
        for candidate in (package(7, stamped, facts=b'{}'), package(7, stamped, system="SMS")):
            with self.assertRaises(ValueError):
                compare_packages(package(1, rows), candidate)

    def test_wave_metadata_and_external_corpus_files_are_covered(self):
        from tempfile import TemporaryDirectory
        from v9_corpus_parity import admission_receipt, compare_waves, file_digest
        from v9_prepare_cadastral_corpus import materialize

        with TemporaryDirectory() as directory:
            v1, v2 = (Path(directory) / name for name in ("v1", "v2"))
            corpus = v1 / "corpus"
            corpus.mkdir(parents=True)
            for name in ("gabarito.json", "observacoes.csv", "pessoas_verdade.csv", "generation-manifest.json"):
                (corpus / name).write_text("{}")
            entries = []
            for wave in (1, 2):
                folder = v1 / "ingestion" / f"wave-{wave:02}"
                folder.mkdir(parents=True)
                people = []
                bridge = []
                packages = []
                for manager in ("SEHAB", "SMADS", "SMDET", "SMS"):
                    path = folder / f"{manager}.zip"
                    with zipfile.ZipFile(path, "w") as z:
                        z.writestr("manifest.json", json.dumps(dict(pessoaSchemaVersao=1, dataReferencia=STAMP,
                                   codigoSistemaOrigem=manager, formatoVersao=2)))
                        z.writestr("pessoas.jsonl", '{"codigo":"a"}\n')
                        z.writestr("registros.jsonl", "")
                    digest = file_digest(path)
                    people.append(json.dumps(dict(PackageFileName=path.name, GestorCodigo=manager)))
                    bridge.append(dict(GestorCodigo=manager, FileName=path.name, sha256=digest, PessoaSchemaVersao=1))
                    packages.append(dict(gestorCodigo=manager, fileName=path.name, sha256=digest))
                truth = folder / "bridge-truth.jsonl"
                truth.write_text("\n".join(people) + "\n")
                header = folder / "bridge-manifest.json"
                header.write_text(json.dumps(dict(pessoaSchemaVersao=1, dataReferencia=STAMP, packages=bridge,
                                  truthSidecar=dict(path=truth.name, sha256=file_digest(truth), allowedForScoring=False))))
                entries.append(dict(wave=wave, packages=packages, manifestSha256=file_digest(header),
                                    truthSha256=file_digest(truth)))
            (v1 / "ingestion/waves-manifest.json").write_text(json.dumps(dict(waves=entries)))
            receipt = materialize(v1, v2)
            proof = json.loads((v2 / "corpus-v2-parity.json").read_bytes())
            admitted = [(int(p["wave"][-2:]), p["manager"], p["zipV2Sha256"]) for p in proof["packages"]]
            self.assertEqual(admission_receipt(v2, admitted)["receiptSha256"], file_digest(v2 / "corpus-v2-parity.json"))
            enriched = dict(proof, schema="V9_CORPUS_V2_FACTUAL_PARITY_V1",
                            scientificReceiptSha256=file_digest(v2/"corpus-v2-parity.json"),
                            factualTruthSha256="e"*64, packages=[dict(item) for item in proof["packages"]])
            enriched["packages"][0]["zipV2Sha256"] = "1"*64
            factual_path = v2/"corpus-v2-factual-parity.json"
            factual_path.write_text(json.dumps(enriched))
            final = [(admitted[0][0],admitted[0][1],"1"*64), *admitted[1:]]
            self.assertEqual(admission_receipt(v2,final,factual=True)["factualTruthSha256"],"e"*64)
            with self.assertRaisesRegex(ValueError,"ZIP_BINDING"):
                admission_receipt(v2,admitted,factual=True)
            enriched["scientificReceiptSha256"]="f"*64
            factual_path.write_text(json.dumps(enriched))
            with self.assertRaisesRegex(ValueError,"SCIENTIFIC_BINDING"):
                admission_receipt(v2,final,factual=True)
            for wrong in (admitted[:-1], admitted + admitted[:1], [(1, "SEHAB", "0" * 64)] + admitted[1:]):
                with self.assertRaises(ValueError):
                    admission_receipt(v2, wrong)
            self.assertEqual(len(receipt["waveMetadataSha256"]), 64)
            self.assertIn("generation-manifest.json", receipt["sourceSha256"])
            (v2 / "corpus/generation-manifest.json").write_text('{"change":true}')
            with self.assertRaisesRegex(ValueError, "ORACLE_OR_SOURCE"):
                compare_waves(v1, v2)
            (v2 / "corpus/generation-manifest.json").write_text("{}")
            header = v2 / "ingestion/wave-01/bridge-manifest.json"
            plan = v2 / "ingestion/waves-manifest.json"
            original = json.loads(header.read_bytes())
            for alter in ("new_field", "package_order"):
                changed = dict(original)
                if alter == "new_field":
                    changed["newField"] = True
                else:
                    changed["packages"] = list(reversed(changed["packages"]))
                header.write_text(json.dumps(changed))
                outer = json.loads(plan.read_bytes())
                outer["waves"][0]["manifestSha256"] = file_digest(header)
                plan.write_text(json.dumps(outer))
                with self.subTest(alter=alter), self.assertRaisesRegex(ValueError, "WAVE_METADATA"):
                    compare_waves(v1, v2)
