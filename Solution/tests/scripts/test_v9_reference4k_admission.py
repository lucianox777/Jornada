import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests.scripts.test_v9_phase4_scale import S


class ReferenceAdmissionTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.fixture = self.root/"fixture"
        (self.fixture/"corpus").mkdir(parents=True)
        self.event = dict(number=1940, action="synchronize", before=S.REFERENCE4K_BEFORE, after="a"*40,
                          pull_request=dict(head=dict(sha="a"*40, repo=dict(full_name="lucianox777/Jornada"))))
        self.event_path = self.root/"event.json"
        self.event_path.write_text(json.dumps(self.event))
        self.env = dict(GITHUB_ACTIONS="true", GITHUB_REPOSITORY="lucianox777/Jornada",
                        GITHUB_EVENT_NAME="pull_request", GITHUB_RUN_ATTEMPT="1", GITHUB_EVENT_PATH=str(self.event_path),
                        JORNADA_RUNTIME_MODE="DEV",JORNADA_V9_FULL_DIAGNOSTIC="true",JORNADA_V9_PHASE4_MATRIX="true",
                        JORNADA_V9_PHASE4_SCALE="optimized4k",JORNADA_E2E_HTTP_VOLUME_COUNT="4000",
                        SCALE_ERROR="clean", SCALE_SEED="85229684",JORNADA_E2E_EXACT_SHA=S.REFERENCE4K_OPERATIONAL,
                        JORNADA_V9_DEV_ATTEMPT="11111111-1111-4111-8111-111111111111",
                        JORNADA_V9_REFERENCE_CONTROL_SHA=self.event["after"],
                        JORNADA_V9_REFERENCE_4K="GOV-V9-REFERENCIA-4K-85229684-20261129")
        patcher = patch.dict(os.environ,self.env,clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.manifest = dict(seed=85229684,error_profile="clean",input_fingerprint_sha256=S.REFERENCE4K_FINGERPRINT)
        self.manifest_path = self.fixture/"corpus/generation-manifest.json"
        self.manifest_path.write_text(json.dumps(self.manifest))
        self.pre=dict(schema="V9_E2E_1K_WAVE_PREFLIGHT_V1",status="PASS",baseIdentities=4000,sourceVersions=9313,
                      nonCpfVersions=8214,cpfVersions=1099,persistentOrigins=7756,waveCount=2,packagesByWave=[])
        for wave,sizes in enumerate(((1956,1921,1917,1962),(388,389,398,382)),1):
            folder=self.fixture/"ingestion"/f"wave-{wave:02}"
            folder.mkdir(parents=True)
            packages=[dict(manager=m,versions=n,fileName=m+".zip") for m,n in zip(("SEHAB","SMADS","SMDET","SMS"),sizes)]
            for name in ("bridge-manifest.json","bridge-truth.jsonl",*(p["fileName"] for p in packages)):
                (folder/name).touch()
            self.pre["packagesByWave"].append(dict(wave=wave,packages=packages))

    def preflight(self):
        # Wave-content verification has its own physical fixture. Exercise real profile selection,
        # manifest seed validation, package staging, and preflight receipt emission here.
        with patch.object(S.W,"verify",return_value=self.pre):
            S.preflight(self.fixture)

    def test_profile_manifest_http_boundary_probes_and_receipt(self):
        self.preflight()
        with patch.object(sys,"argv",["scale","ingest","--root",str(self.fixture)]), \
             patch.object(S.H,"sql_scalar",side_effect=RuntimeError("HTTP_HANDOFF")):
            with self.assertRaisesRegex(RuntimeError,"HTTP_HANDOFF"):
                S.main()
        command = """set -eu
root="$1"; export JORNADA_V9_E2E_PRIVATE_ROOT="$root"
source scripts/v9-phase4-scale-execute.sh
sql_name=fixture
verify_pair_database() { :; }
docker() { echo "$*"; }
run_cli() { [[ "$1" == full ]] || exit 8; exit 73; }
status=0
( run_full ) || status=$?
test "$status" = 73
grep -q V9_Full_Sql_Probe_Start "$root/sql-probe-start.log"
full_sql_probe Finish optimized4k | grep -q V9_Full_Sql_Probe_Finish
if full_sql_probe Finish arbitrary; then exit 7; fi
"""
        proc=subprocess.run(["bash","-c",command,"bash",str(self.root)],
            cwd=Path(__file__).resolve().parents[2],capture_output=True,text=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        receipt=dict(profile="optimized4k",population=4000,seed=85229684)
        S.write_diagnostic_receipt(self.root,receipt)
        self.assertEqual(json.loads((self.root/"diagnostic-receipt.json").read_bytes()),receipt)

    def test_reject_wrong_manifest_receipt_event_and_profile(self):
        for change in (dict(SCALE_SEED="355"),dict(SCALE_SEED="7"),dict(JORNADA_V9_PHASE4_SCALE="diagnostic4k"),
                       dict(JORNADA_E2E_HTTP_VOLUME_COUNT="10000"),dict(GITHUB_RUN_ATTEMPT="2"),
                       dict(JORNADA_E2E_EXACT_SHA="f"*40),dict(JORNADA_V9_REFERENCE_4K=""),
                       dict(JORNADA_V9_REFERENCE_CONTROL_SHA="e"*40),dict(SCALE_ERROR="challenge")):
            with self.subTest(change=change),patch.dict(os.environ,change),self.assertRaises(ValueError):
                S.profile()
        self.event_path.write_text(json.dumps(dict(self.event,before="f"*40)))
        with self.assertRaises(ValueError): S.profile()
        self.event_path.write_text(json.dumps(self.event))
        self.manifest_path.write_text(json.dumps(dict(self.manifest,seed=355)))
        with self.assertRaisesRegex(ValueError,"SCALE_GENERATION_PROFILE"): self.preflight()
        self.manifest_path.write_text(json.dumps(self.manifest))
        self.preflight()
        with self.assertRaisesRegex(ValueError,"SCALE_RECEIPT_PROFILE"):
            S.write_diagnostic_receipt(self.root,dict(profile="optimized4k",population=4000,seed=355))
        self.manifest_path.write_text(json.dumps(dict(self.manifest,seed=355)))
        with self.assertRaisesRegex(ValueError,"SCALE_REFERENCE_INPUT"):
            S.write_diagnostic_receipt(self.root,dict(profile="optimized4k",population=4000,seed=85229684))
        self.assertFalse((self.root/"diagnostic-receipt.json").exists())
