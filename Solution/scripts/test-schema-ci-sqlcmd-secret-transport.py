#!/usr/bin/env python3
"""Source-only contract for the isolated schema 3.70 CI SQL commands."""
from __future__ import annotations

import re
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/schema-consolidation-370.yml"
WRAPPER = WORKFLOW.parents[2] / "Solution/scripts/schema-sqlcmd.sh"


def check(source: str) -> None:
    if "MSSQL_SA_PASSWORD:" in source or "JORNADA_TEST_SQL_PASSWORD:" in source or "services:" in source:
        raise AssertionError("Credential must be generated inside the job after checkout")
    generation = 'MSSQL_SA_PASSWORD="Aa1!$(openssl rand -hex 32)"'
    masking = """printf '::add-mask::%s\\n' "$MSSQL_SA_PASSWORD" """
    start = "docker run --detach --network none"
    if not all(item in source for item in (generation, masking.strip(), start)):
        raise AssertionError("Missing random generation, masking or isolated startup")
    if not source.index(generation) < source.index(masking.strip()) < source.index(start):
        raise AssertionError("Generate and mask before launching SQL")
    launch = source[source.index(start):source.index('cid=$(cat')]
    if source.count('--env MSSQL_SA_PASSWORD ') != 1 or re.search(r"\s(?:--publish(?:-all)?|-[pP])(?:\s|=)", launch):
        raise AssertionError("The disposable database must be isolated without published ports")
    if " -P " in source or "--env MSSQL_SA_PASSWORD=" in source or "set -x" in source:
        raise AssertionError("SQL credential may not appear in argv or shell tracing")
    permitted = {generation, masking.strip(), 'export MSSQL_SA_PASSWORD',
                 """printf '%s' "$MSSQL_SA_PASSWORD" > "$RUNNER_TEMP/schema-sql-password" """.strip()}
    sensitive = [line.strip() for line in source.splitlines()
                 if "$MSSQL_SA_PASSWORD" in line or line.strip().startswith("MSSQL_SA_PASSWORD=")]
    if set(sensitive) != permitted - {'export MSSQL_SA_PASSWORD'}:
        raise AssertionError("Unexpected use of the SQL password")
    if not all(item in source for item in ("umask 077", "test-schema-ci-sqlcmd-secret-transport.py --artifacts",
                        "steps.artifact_check.outcome == 'success'", "rm -f --", "schema-sqlcmd.sh")):
        raise AssertionError("Missing credential lifecycle or artifact check")
    if re.search(r"(?m)^\s*(?:env|printenv|export -p|set -o xtrace|docker (?:logs|inspect))\s*(?:$|[|>])", source):
        raise AssertionError("Environment and container dumps are not allowed")
    if "path: Solution/.local/schema" not in source or source.count("uses: actions/upload-artifact@") != 1:
        raise AssertionError("Only the inspected schema directory may be uploaded")
    sql_calls = re.findall(r"\bsqlcmd -S 127\.0\.0\.1\b", source)
    if len(sql_calls) != 19 or source.count("bash scripts/apply-migrations.sh") != 5:
        raise AssertionError("Schema SQL command or migration coverage changed")
    for required in (
        "database/Jornada_Dev_DdlFingerprint.sql",
        "database/baselines/Jornada_Fase1_v3.65.sql",
        "scripts/apply-migrations.sh",
        "checksum divergente para migração já aplicada",
    ):
        if required not in source:
            raise AssertionError(f"Lost schema-equivalence gate: {required}")


def check_wrapper(source: str) -> None:
    invocation = """sh -c 'export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"; exec /opt/mssql-tools18/bin/sqlcmd -U sa "$@"' sqlcmd "$@" """
    if (source.count("MSSQL_SA_PASSWORD") != 1 or invocation.strip() not in source
            or source.count("SQLCMDPASSWORD") != 1 or " -P " in source or "set -x" in source):
        raise AssertionError("Client must pass the credential only through the child environment")


def self_test(source: str) -> None:
    mutations = (
        ('openssl rand -hex 32', 'printf fake-marker'),
        ('::add-mask::', 'debug:'),
        ('--network none', '--network bridge'),
        ('--env MSSQL_SA_PASSWORD ', '--env MSSQL_SA_PASSWORD="$MSSQL_SA_PASSWORD" '),
        ('export MSSQL_SA_PASSWORD', 'export MSSQL_SA_PASSWORD\n          echo "$MSSQL_SA_PASSWORD"'),
        ("steps.artifact_check.outcome == 'success'", "always()"),
    )
    for original, replacement in mutations:
        changed = source.replace(original, replacement, 1)
        if changed == source:
            raise AssertionError(f"Source mutation anchor absent: {original}")
        try:
            check(changed)
        except AssertionError:
            continue
        raise AssertionError("Schema credential gate accepted an insecure mutation")


def check_artifacts(root: Path, marker: bytes) -> None:
    if not marker:
        raise AssertionError("Missing artifact inspection marker")
    if root.is_symlink():
        raise AssertionError("Invalid schema evidence directory")
    for path in root.rglob("*"):
        if path.is_symlink() or (not path.is_dir() and
                (not path.is_file() or marker in path.read_bytes())):
            raise AssertionError("Schema evidence rejected before upload")


if __name__ == "__main__":
    import os
    import sys
    import tempfile
    if sys.argv[1:] == ["--artifacts"]:
        marker_file = Path(os.environ["RUNNER_TEMP"]) / "schema-sql-password"
        if marker_file.exists():
            check_artifacts(WORKFLOW.parents[2] / "Solution/.local/schema", marker_file.read_bytes())
        else:
            raise SystemExit("No marker available to check schema evidence")
    elif not sys.argv[1:]:
        source = WORKFLOW.read_text(encoding="utf-8")
        check(source)
        wrapper = WRAPPER.read_text(encoding="utf-8")
        check_wrapper(wrapper)
        try:
            check_wrapper(wrapper.replace("sqlcmd -U sa", 'sqlcmd -P "$MSSQL_SA_PASSWORD" -U sa'))
        except AssertionError:
            pass
        else:
            raise AssertionError("Unsafe SQL client transport was accepted")
        self_test(source)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            candidate = root / "synthetic.txt"
            candidate.write_bytes(b"ordinary schema data")
            check_artifacts(root, b"test-only-marker")
            candidate.write_bytes(b"prefix test-only-marker suffix")
            try:
                check_artifacts(root, b"test-only-marker")
            except AssertionError:
                pass
            else:
                raise AssertionError("Synthetic disclosure was accepted")
    else:
        raise SystemExit("Unsupported arguments")
    print("Schema SQL credential checks passed")
