import hashlib
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def module(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


class DeliveryReplayTests(unittest.TestCase):
    def test_distinct_envelope_keeps_every_original_member_and_original_zip(self):
        build = module("e2e-item-retransmission-zip").build
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            archive = directory / "source.zip"
            with zipfile.ZipFile(archive, "w") as output:
                output.writestr("manifest.json", b"{}")
                output.writestr("registros.jsonl", b'{"codigo":"AA01"}\n')
            original = archive.read_bytes()
            digest = hashlib.sha256(original).hexdigest()
            source = archive.rename(directory / f"ENTREGA_SEHAB_SEHAB_v2_{digest}.zip")
            candidate = build(source)
            self.assertEqual(source.read_bytes(), original)
            self.assertNotEqual(candidate, source)
            self.assertEqual(candidate.stem.split("_")[-1], hashlib.sha256(candidate.read_bytes()).hexdigest())
            self.assertEqual(build(source), candidate)
            with zipfile.ZipFile(source) as first, zipfile.ZipFile(candidate) as second:
                self.assertEqual(first.namelist(), second.namelist())
                for name in first.namelist():
                    self.assertEqual(first.read(name), second.read(name))

    def test_volume_replay_diagnostic_publishes_only_known_conditions(self):
        diagnose = module("e2e-integral-dev-evidence").volume_replay_diagnostic
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.assertEqual(diagnose(directory), {})
            checkpoint = directory / "volume-1k-replay-check"
            status = directory / "volume-1k-replay.code"
            checkpoint.write_text("http")
            status.write_text("429")
            self.assertEqual(diagnose(directory), {"lastCheck": "http", "httpStatus": 429})
            checkpoint.write_text("silver")
            status.write_text("private fixture text")
            self.assertEqual(diagnose(directory), {"lastCheck": "silver"})
            checkpoint.write_text("unexpected content")
            self.assertEqual(diagnose(directory), {})

    def test_receipt_binds_alternate_key_and_retransmitted_rows_to_distinct_envelopes(self):
        verify = module("e2e-integral-dev-evidence").verify_delivery_replays
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first = {"entregaId": "id-1", "payloadSha256": "a" * 64}
            second = {"entregaId": "id-2", "payloadSha256": "b" * 64}
            def write(name, receipt):
                (directory / f"{name}.json").write_text(json.dumps(receipt))
            write("post1", first)
            write("post-idempotent", first)
            write("post2", second)
            write("evidence", {"firstEntregaId": "id-1", "retransmissionEntregaId": "id-2",
                               "sameManagerShaReplaySameEntrega": True})
            valid = dict(first, status="PROCESSADA")
            write("post-d8", valid)
            self.assertTrue(verify(directory, second))
            for key, value in (("status", "RECEBIDA"), ("entregaId", "id-3"), ("payloadSha256", "f" * 64)):
                with self.subTest(key=key):
                    write("post-d8", dict(valid, **{key: value}))
                    self.assertFalse(verify(directory, second))
            write("post-d8", valid)
            write("post2", dict(second, payloadSha256=first["payloadSha256"]))
            self.assertFalse(verify(directory, second))


if __name__ == "__main__":
    unittest.main()
