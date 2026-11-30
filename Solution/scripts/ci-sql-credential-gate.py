#!/usr/bin/env python3
"""Check SQL credential provisioning in Actions without printing matched source."""
from pathlib import Path
import re
import sys

import yaml

ROOT = Path(__file__).resolve().parents[2]
VARIABLE = r"(?:[A-Za-z_0-9]*(?:PASSWORD|PASSWD)|(?:DB|SQL|MSSQL)_PASS|ConnectionStrings__Jornada|JORNADA_[A-Z_]*SQL_CONNECTION)"
SECRET = re.compile(VARIABLE, re.I)
PUBLIC = re.compile(r'github\.(?:run_|sha|ref|actor)|\bGITHUB_(?:RUN_|SHA|REF|ACTOR)', re.I)
ASSIGN = re.compile(rf"^\s*(?:export\s+)?({VARIABLE})\s*([:=])\s*(.*)", re.I)
GENERATOR = re.compile(r'openssl rand -hex (?:24|32)\b|secrets\.token_hex\((?:24|32)\)')
MASK = "::add-mask::"
HELPERS = ("local-ci-start-sql.sh", "e2e-private-sql-bootstrap-runtime.sh",
           "v9-tf-start-disposable-sql.sh", "schema-sqlcmd.sh", "local-semiblind-sql-pr.sh")
PRIVATE = re.compile(r'\s>{1,2}\s*(?:"\$(?:GITHUB_ENV|secret_file|sql_env_file)"|"\$RUNNER_TEMP/(?:schema-sql-password|jornada-ci-sql-markers)"|\.env)(?:\s|$)')


def violations(source):
    problems = []
    lines = source.splitlines()
    for i, line in enumerate(lines):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        reason = None
        assign = ASSIGN.match(s)
        if assign:
            name, op, value = assign.groups()
            if op == ":":
                reason = "SQL credential configured before the job can mask it"
            elif PUBLIC.search(value) or (name.upper().endswith("PASSWORD") and "$" not in value and not GENERATOR.search(value)):
                reason = "SQL credential requires a private random source"
            elif "$(" in value.split(" docker exec")[0] and not GENERATOR.search(value) and not value.startswith('"$(awk -F='):
                reason = "unrecognized SQL credential generator"
            elif GENERATOR.search(value):
                following = next((l.strip() for l in lines[i+1:] if l.strip() and not l.strip().startswith("#")), "")
                if MASK not in following or name not in following:
                    reason = "mask the generated SQL credential before first use"
            elif (not GENERATOR.search(value) and name.upper().endswith(("PASSWORD", "PASSWD", "_PASS"))
                  and name.upper() != "SQLCMDPASSWORD"):
                inherited = re.fullmatch(r'["\x27]?\$\{?(?:JORNADA_SQL_SA_PASSWORD|MSSQL_SA_PASSWORD)\}?["\x27]?\s*(?:\\)?', value)
                private_env = value.startswith('"$(awk -F=') and 'JORNADA_SQL_SA_PASSWORD' in value and '.env)' in value
                if not inherited and not private_env:
                    reason = "unknown origin for SQL credential"
        if PUBLIC.search(s) and re.search(r'(?:Password|Pwd)=[^;]+(?:github\.|GITHUB_)', s, re.I):
            reason = "public value in a connection string"
        if re.search(r'^\s*set\s+(?:-[a-zA-Z]*x[a-zA-Z]*|-o\s+xtrace)\b', s) and SECRET.search(source):
            reason = "shell tracing in SQL credential context"
        if re.search(r'(?:^|[;&|]\s*)(?:printenv|env|export -p)(?:$|\s*[>|])', s) or (
                "docker inspect" in s and ".Config.Env" in s) or "tojson(env)" in s.lower():
            reason = "environment dumps can expose credentials"
        if re.search(r'(?:cp|copy-item)\s+\.env\.example\s+\.env\b', s, re.I):
            reason = "public example copied into runtime environment"
        if SECRET.search(s) and re.search(r'(?:\s-P\s+|(?:--env|-e)\s+["\x27]?\w*PASSWORD=["\x27]?\$)', s):
            reason = "credential passed as a process argument"
        if (SECRET.search(s) and re.search(r'(?:^|[;&|]\s*)(?:echo|printf|Write-Host|Write-Output)\s', s, re.I)
                and MASK not in s and not PRIVATE.search(s)):
            # An explicitly redirected command group is an Actions environment file.
            group_env = (s.startswith("printf ") and i > 0 and
                         any(l.strip() == "{" for l in lines[max(0,i-3):i]) and
                         any(l.strip() == '} >> "$GITHUB_ENV"' for l in lines[i+1:i+4]))
            if not group_env and re.search(r'\$\{?(?:env:)?\w*(?:password|connection)', s, re.I):
                reason = "credential written to output"
        if reason:
            problems.append((i + 1, reason))
    return problems


def main():
    for example in (
        "      MSSQL_SA_PASSWORD: sample",
        'sql_password="ci-${GITHUB_RUN_ID}"',
        'seed="$GITHUB_SHA"\nsql_password="fake$seed"',
        'set -eux\nsql_password="$(openssl rand -hex 32)"\nprintf "::add-mask::%s" "$sql_password"',
        'sql_password="$(openssl rand -hex 32)"\necho "$sql_password"',
        'printf "%s" "$SQLCMDPASSWORD" >> "$GITHUB_STEP_SUMMARY"',
        'docker run --env MSSQL_SA_PASSWORD="$sql_password" image',
    ):
        if not violations(example):
            raise RuntimeError("Synthetic negative control was accepted")
    findings = []
    for file in sorted((ROOT / ".github/workflows").iterdir()):
        if file.suffix not in (".yml", ".yaml"):
            continue
        workflow = yaml.load(file.read_text(), Loader=yaml.BaseLoader)
        for job_name, job in workflow.get("jobs", {}).items():
            if "local-ci-start-sql.sh" in str(job):
                if job.get("runs-on") not in {"ubuntu-latest", "ubuntu-24.04"}:
                    findings.append((file.name, job_name, "SQL service requires a hosted runner"))
                if any("actions/upload-artifact@" in step.get("uses", "") for step in job["steps"]):
                    findings.append((file.name, job_name, "SQL service evidence must be inspected before upload"))
            for scope in (workflow, job, *job.get("services", {}).values(), *job.get("steps", [])):
                for key, value in scope.get("env", {}).items():
                    if SECRET.fullmatch(key):
                        findings.append((file.name, job_name, "credential declared before masking"))
            for step in job.get("steps", []):
                for key, value in step.get("with", {}).items():
                    if key == "path" and "upload" in step.get("uses", "") and any(
                            name.strip().endswith(("/.env", "jornada-ci-sql-markers", "schema-sql-password"))
                            or name.strip() == ".env" for name in str(value).splitlines()):
                        findings.append((file.name, job_name, "credential file in upload paths"))
                for n, why in violations(step.get("run", "")):
                    findings.append((file.name, job_name, f"step line {n}: {why}"))
    # These executable steps moved from the physical workflow to its shared action.
    action = ROOT / ".github/actions/v9-dev-full-1k/action.yml"
    for step in yaml.load(action.read_text(), Loader=yaml.BaseLoader)["runs"]["steps"]:
        for key in step.get("env", {}):
            if SECRET.fullmatch(key):
                findings.append((action.name, step["name"], "credential declared before masking"))
        for line, why in violations(step.get("run", "")):
            findings.append((action.name, step["name"], f"step line {line}: {why}"))
    for name in HELPERS:
        for n, why in violations((ROOT / "Solution/scripts" / name).read_text()):
            findings.append((name, n, why))
    for name, n, reason in findings:
        print(f"{name}:{n}: {reason}", file=sys.stderr)
    return int(bool(findings))


if __name__ == "__main__":
    sys.exit(main())
