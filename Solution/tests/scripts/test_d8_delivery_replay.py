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

    def exercise_post(self, tmp, reports, *, bridge=False, valid_id=True):
        local = (SCRIPTS / "local-e2e.sh").read_text()
        common = local[local.index("quota_curl(){"):local.index("json_get(){")]
        source = (SCRIPTS / "v9-e2e-ibge-http.sh").read_text()
        if bridge:
            fn = source[source.index("post_ibge_delivery(){"):source.index("while IFS=" , source.index("post_ibge_delivery(){"))]
            start = source.index('  http="$(post_ibge_delivery)"')
            action = fn + source[start:source.index("  wait_processed", start)]
        else:
            start = local.index('  QUOTA_FIRST_CODE_FILE="$OUT/volume-1k-first-replay.code"')
            action = local[start:local.index("  replay_failure(){", start)]
        setup = """
        API_URL=http://localhost gestor=SEHAB manager_key=fixture access_key=fixture
        volume_key=fixture-key filename=fixture.zip package="$OUT/fixture.zip" response="$OUT/rsp"
        zip_digest=0000000000000000000000000000000000000000000000000000000000000000
        json_get(){ echo "$ID"; }
        curl(){
            printf '%s\\n' "$*" >> "$OUT/calls"
            local n; n=$(wc -l < "$OUT/calls")
            sed -n "${n}p" "$OUT/responses"
        }
        sleep(){ echo "$1" >> "$OUT/waits"; }
        """
        root = Path(tmp)
        (root / "responses").write_text("\n".join(reports) + "\n")
        (root / "fixture.zip").write_bytes(b"synthetic")
        result = subprocess.run(["bash", "-eu", "-c", setup + common + action], capture_output=True,
                                env=dict(os.environ, OUT=tmp, ID="11111111-1111-1111-1111-111111111111" if valid_id else "invalid"))
        calls = (root / "calls").read_text().splitlines()
        self.assertEqual(len(set(calls)), 1)
        self.assertIn("--data-binary @" + str(root / "fixture.zip"), calls[0])
        self.assertIn("Idempotency-Key: " + ("e2e-ibge-v1-SEHAB-" if bridge else "fixture-key"), calls[0])
        waits = root / "waits"
        return result.returncode, len(calls), list(map(int, waits.read_text().splitlines())) if waits.exists() else []

    def test_volume_replay_obeys_header_fallback_and_both_budgets(self):
        for reports, code, delays in (
            (["202:"], 202, []), (["403:"], 403, []), (["503:"], 503, []),
            (["429:", "202:"], 202, [60]), (["429:7", "202:"], 202, [7]),
            (["429:181"], 429, []), (["429:1"] * 4, 429, [1, 1, 1]),
            (["429:"] * 3, 429, [60, 60]),
        ):
            with self.subTest(reports=reports), tempfile.TemporaryDirectory() as tmp:
                exit_code, calls, waits = self.exercise_post(tmp, reports)
                self.assertEqual((exit_code, calls, len(waits)), (0, len(reports), len(delays)))
                self.assertTrue(all(minimum <= wait <= minimum + 3 for minimum, wait in zip(delays, waits)))
                self.assertLessEqual(sum(waits), 180)
                self.assertEqual(int(Path(tmp, "volume-1k-replay.code").read_text()), code)
                self.assertEqual(Path(tmp, "volume-1k-first-replay.code").read_text().strip(), reports[0].split(":")[0])

    def test_bridge_bounds_retries_and_only_exports_a_known_failure(self):
        diagnose = module("e2e-integral-dev-evidence").ibge_post_failure
        for reports, valid_id, expected in ((["202:"], True, 0), (["429:9", "202:"], True, 0),
                                           (["429:1"]*4, True, 49), (["403:"], True, 49),
                                           (["202:"], False, 49)):
            with self.subTest(reports=reports, valid_id=valid_id), tempfile.TemporaryDirectory() as tmp:
                exit_code, calls, waits = self.exercise_post(tmp, reports, bridge=True, valid_id=valid_id)
                self.assertEqual((exit_code, calls), (expected, len(reports)))
                self.assertEqual(len(waits), calls-1)
                self.assertTrue(all(wait >= int(report.split(":")[1]) for wait, report in zip(waits, reports)))
                self.assertEqual(diagnose(Path(tmp)), {} if expected == 0 else {
                    "manager": "SEHAB", "condition": "http" if valid_id else "receipt",
                    "httpStatus": int(reports[-1].split(":")[0])})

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
