import gzip
import io
import tarfile
import importlib.util
import os
import re
import sys
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
spec = importlib.util.spec_from_file_location("evidence", SCRIPTS / "ci-check-sql-evidence.py")
evidence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evidence)


class SqlCredentialTests(unittest.TestCase):
    def test_startup_creates_distinct_credentials_masks_first_and_uses_environment(self):
        values = []
        for _ in range(2):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                docker = root / "docker"
                docker.write_text("""#!/bin/bash
set -eu
if [[ "$1" == run ]]; then
  [[ "$*" != *"$MSSQL_SA_PASSWORD"* && "$*" == *"--env MSSQL_SA_PASSWORD "* ]]
  printf '%064d' 1 > "$RUNNER_TEMP/jornada-ci-sql.cid"
else
  [[ "$1" == exec && "$*" != *"$MSSQL_SA_PASSWORD"* ]]
fi
""")
                docker.chmod(0o700)
                env_file = root / "env"
                env = dict(os.environ, PATH=f"{root}:{os.environ['PATH']}", GITHUB_ACTIONS="true",
                           RUNNER_ENVIRONMENT="github-hosted", RUNNER_TEMP=tmp, GITHUB_ENV=str(env_file))
                result = subprocess.run(["bash", str(SCRIPTS / "local-ci-start-sql.sh"), "integration-sql"],
                                        env=env, capture_output=True, text=True, check=True)
                value = (root / "jornada-ci-sql-markers").read_text().strip()
                values.append(value)
                self.assertTrue(len(value) >= 64 and value in env_file.read_text())
                masks = result.stdout.splitlines()
                self.assertTrue(len(masks) == 2 and masks[0] == "::add-mask::" + value
                                and masks[1].startswith("::add-mask::") and value in masks[1])
                self.assertFalse(value in result.stderr)
        self.assertTrue(values[0] != values[1])

    def test_verbose_bootstrap_suite_keeps_generated_values_private(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, GITHUB_ACTIONS="true", RUNNER_TEMP=tmp)
            result = subprocess.run([sys.executable, str(SCRIPTS / "test_local_env_bootstrap.py"), "-v"],
                                    capture_output=True, env=env)
            self.assertEqual(result.returncode, 0, "Bootstrap suite failed")
            output = result.stdout + result.stderr
            self.assertFalse(bool(re.search(rb"Jd!A9_[a-f0-9]{48}", output)),
                             "Bootstrap fixture wrote a generated value to the test transcript")
            self.assertFalse((Path(tmp) / "jornada-ci-sql-markers").exists(),
                             "Bootstrap fixture registered values in the enclosing job")

    def test_restore_seed_objects_are_fully_scanned_raw_inside_bronze_backup(self):
        for suffix in (b"", b"SEHAB", b"SMADS"):
            blob = b"PK\x03\x04" + suffix
            backup = io.BytesIO()
            with tarfile.open(fileobj=backup, mode="w:gz") as tar:
                entry = tarfile.TarInfo("bronze/seed.zip")
                entry.size = len(blob)
                tar.addfile(entry, io.BytesIO(blob))
            for data in (blob, backup.getvalue()):
                evidence.check_content(io.BytesIO(data), {b"synthetic-test-marker"})
                with self.assertRaisesRegex(ValueError, "SQL credential"):
                    evidence.check_content(io.BytesIO(data), {blob})
            with self.assertRaises(zipfile.BadZipFile):
                evidence.check_content(io.BytesIO(blob + b"x"), {b"synthetic-test-marker"})

    def test_evidence_rejects_markers_in_raw_and_compressed_content(self):
        marker = b"synthetic-ci-marker"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "evidence").mkdir()
            file = root / "evidence/sample"
            file.write_bytes(b"ordinary receipt")
            evidence.check_paths(root, "evidence", [marker])
            file.write_bytes(b"a" * (1024 * 1024 - 4) + marker)
            with self.assertRaises(ValueError):
                evidence.check_paths(root, "evidence", [marker])
            with zipfile.ZipFile(file, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("receipt.gz", gzip.compress(marker))
            with self.assertRaises(ValueError):
                evidence.check_paths(root, "evidence", [marker])
            file.unlink()
            named = root / "evidence" / marker.decode()
            named.touch()
            with self.assertRaises(ValueError):
                evidence.check_paths(root, "evidence", [marker])
            named.unlink()
            file.symlink_to(root.parent)
            with self.assertRaises(ValueError):
                evidence.check_paths(root, "evidence", [marker])
