import hashlib
import importlib.util
import json
import os
import subprocess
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

    def test_volume_replay_waits_one_window_only_on_429(self):
        script = (SCRIPTS / "local-e2e.sh").read_text()
        start = script.index('  post_delivery "$volume_key" "$OUT/volume-1k-replay.json"')
        replay = script[start:script.index("  replay_failure(){", start)]
        mocks = """
        volume_key=fixture-key
        post_delivery(){
          test "$1" = fixture-key
          test "$2" = "$OUT/volume-1k-replay.json"
          test "$3" = "$OUT/volume-1k-replay.code"
          if [[ -f "$OUT/calls" ]]; then echo "$SECOND" > "$3"; else echo "$FIRST" > "$3"; fi
          echo post >> "$OUT/calls"
        }
        sleep(){ echo "wait $1" >> "$OUT/calls"; }
        """
        for first, second, expected in ((202, 500, 202), (403, 202, 403), (503, 202, 503),
                                        (429, 202, 202), (429, 429, 429)):
            with self.subTest(first=first, second=second), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                subprocess.run(["bash", "-eu", "-c", mocks + replay], check=True,
                               env=dict(os.environ, OUT=tmp, FIRST=str(first), SECOND=str(second)))
                self.assertEqual((root / "calls").read_text().splitlines(),
                                 ["post", "wait 60", "post"] if first == 429 else ["post"])
                self.assertEqual(int((root / "volume-1k-replay.code").read_text()), expected)

    def test_bridge_bounds_retries_and_only_exports_a_known_failure(self):
        source = (SCRIPTS / "v9-e2e-ibge-http.sh").read_text()
        first = source.index('  http="$(post_ibge_delivery)"')
        code = source[first:source.index("  wait_processed", first)]
        mocks = """
        gestor=SEHAB response=fixture
        post_ibge_delivery(){
            if [[ -f "$OUT/calls" ]]; then echo "$SECOND"; else echo "$FIRST"; fi
            echo post >> "$OUT/calls"
        }
        sleep(){ echo "wait $1" >> "$OUT/calls"; }
        json_get(){ echo "$ID"; }
        """
        diagnose = module("e2e-integral-dev-evidence").ibge_post_failure
        for first, second, valid_id, expected in ((202, 500, True, 0), (429, 202, True, 0),
                                                  (429, 429, True, 49), (403, 202, True, 49),
                                                  (202, 202, False, 49)):
            with self.subTest(first=first, second=second, valid_id=valid_id), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                env = dict(os.environ, OUT=tmp, FIRST=str(first), SECOND=str(second),
                           ID="11111111-1111-1111-1111-111111111111" if valid_id else "invalid")
                run = subprocess.run(["bash", "-eu", "-c", mocks + code], env=env, capture_output=True)
                self.assertEqual(run.returncode, expected)
                self.assertEqual((root / "calls").read_text().splitlines(),
                                 ["post", "wait 60", "post"] if first == 429 else ["post"])
                diagnostic = diagnose(root)
                self.assertEqual(diagnostic, {} if expected == 0 else {
                    "manager": "SEHAB", "condition": "http" if valid_id else "receipt",
                    "httpStatus": second if first == 429 else first})

    def test_single_full_receipt_is_bound_to_sha_attempt_and_pinned_runner(self):
        verify = module("e2e-integral-dev-evidence").single_full_summary
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sha = "a" * 40
            custody = module("v9-winner38-custody")
            model = custody.pin.WINNER_SHA
            def write(name, **values):
                (root / name).write_text(json.dumps(values))
            write("nucleus-receipt.json", schema="V9_E2E_PHASE3_NUCLEUS_V1", commit=sha,
                  scope="DEV_1K_SINGLE_PHYSICAL_FULL_NUCLEUS", E2E_NUCLEO_PASS=True,
                  E2E_INTEGRAL_PASS=False, runId="fixture")
            write("runner-receipt.json", runId="fixture", mode="FULL", status="PUBLICADO", winnerSha256=model)
            write("winner-pin-receipt.json", custodyArtifactId=custody.CUSTODY_ID, winnerSha256=model,
                  custodyEnvelopeSha256=custody.CUSTODY_ENVELOPE_SHA, zipSha256=custody.pin.ZIP_SHA)
            write("http-lineage.json", deliveries=8, sameKeyReplayDeliveries=8, recoveredPoisonAttempts=2, sourceVersions=2349)
            (root / "github-attempt.txt").write_text("123\n1\n")
            self.assertEqual(verify(root, sha, "123", "1")["physicalFulls"], 1)
            self.assertEqual(verify(root, sha, "123", "2"), {})
            self.assertEqual(verify(root, "c" * 40, "123", "1"), {})
            write("winner-pin-receipt.json", custodyArtifactId=15076996165, winnerSha256="c" * 64)
            self.assertEqual(verify(root, sha, "123", "1"), {})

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
