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
