#!/usr/bin/env python3
"""Fail-closed contract for SQL credential transport in the two CI SQL jobs.

The integration and harness jobs themselves exercise real ephemeral SQL Server.
This regression test inspects their commands, never touches Docker or a database.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"
SQLCMD = "/opt/mssql-tools18/bin/sqlcmd"
START = ROOT / "Solution/scripts/local-ci-start-sql.sh"


def job_body(source: str, name: str) -> str:
    match = re.search(rf"(?m)^  {re.escape(name)}:\n", source)
    if match is None:
        raise AssertionError(f"Missing CI job: {name}")
    rest = source[match.end():]
    next_job = re.search(r"(?m)^  [a-z0-9-]+:\n", rest)
    return rest[: next_job.start()] if next_job else rest


def check_job(source: str, name: str, expected_calls: int) -> None:
    body = job_body(source, name)
    if f'local-ci-start-sql.sh" {name}' not in body or "    services:" in body:
        raise AssertionError(f"{name}: missing privately provisioned SQL service")

    sql_lines = [
        line.strip()
        for line in body.splitlines()
        if "docker exec" in line and SQLCMD in line
    ]
    if len(sql_lines) != expected_calls:
        raise AssertionError(
            f"{name}: expected {expected_calls} real Docker/sqlcmd calls, got {len(sql_lines)}"
        )
    for line in sql_lines:
        if 'SQLCMDPASSWORD="$JORNADA_SQL_SA_PASSWORD" docker exec' not in line:
            raise AssertionError(f"{name}: temporary SQLCMDPASSWORD assignment missing")
        if not re.search(
            r'docker exec\b.*?\s-e SQLCMDPASSWORD "\$CID"\s+' + re.escape(SQLCMD),
            line,
        ):
            raise AssertionError(f"{name}: Docker must receive only -e SQLCMDPASSWORD")
        if "-P " in line or "-e SQLCMDPASSWORD=" in line:
            raise AssertionError(f"{name}: a SQL password was embedded in process argv")
    if any("-P " in line for line in body.splitlines()):
        raise AssertionError(f"{name}: no sqlcmd -P permitted within protected job")


def check(source: str) -> None:
    check_job(source, "integration-sql", 10)
    check_job(source, "harness-smoke", 15)


def self_test(source: str) -> None:
    mutants = (
        (
            '-e SQLCMDPASSWORD "$CID"',
            '-e "SQLCMDPASSWORD=$JORNADA_SQL_SA_PASSWORD" "$CID"',
        ),
        ('local-ci-start-sql.sh" integration-sql', 'local-ci-start-sql.sh" wrong-job'),
    )
    for original, replacement in mutants:
        changed = source.replace(original, replacement, 1)
        if changed == source:
            raise AssertionError(f"Source mutation anchor disappeared: {original}")
        try:
            check(changed)
        except AssertionError:
            continue
        raise AssertionError("Credential checker accepted a deliberately unsafe CI mutation")


if __name__ == "__main__":
    source = WORKFLOW.read_text(encoding="utf-8")
    check(source)
    self_test(source)
    boot = START.read_text()
    health = [line for line in boot.splitlines() if "sqlcmd " in line]
    assert len(health) == 1 and 'export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"' in health[0]
    assert "-P " not in health[0] and "-Q " in health[0]
    print("CI SQLCMD CREDENTIAL TRANSPORT: OK (25 SQL calls and shared readiness check)")
