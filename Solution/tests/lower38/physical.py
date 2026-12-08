"""Exercise the publication contract on a fresh networkless SQL Server with synthetic scores."""
import os
import re
import runpy
import secrets
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
from publication import publication_batch

HERE = Path(__file__).resolve().parent


def main():
    os.chdir(ROOT)
    local = runpy.run_path(str(SCRIPTS / "incremental-local-first-cut.py"))
    output = local["output"]
    if os.environ.get("DOCKER_HOST") or output("docker", "context", "inspect", "--format",
            "{{.Endpoints.docker.Host}}") != "unix:///var/run/docker.sock":
        raise RuntimeError("LOWER38_LOCAL_ENGINE")
    attempt = uuid.uuid4()
    db = "JornadaV9Dev_" + attempt.hex
    container = output("docker", "run", "--pull", "never", "-d", "--network", "none",
                       "--memory", "3072m", "--cpus", "2", "--name", "lower38-" + attempt.hex,
                       "--mount", f"type=bind,src={ROOT / 'database'},dst=/work/database,readonly",
                       "-e", "ACCEPT_EULA=Y", "-e", "MSSQL_PID=Developer", "-e", "MSSQL_MEMORY_LIMIT_MB=2304",
                       "-e", "MSSQL_SA_PASSWORD", local["IMAGE"],
                       env={**os.environ, "MSSQL_SA_PASSWORD": secrets.token_urlsafe(40) + "!2qQ"})

    def sql(database, batch):
        p = subprocess.run(["docker", "exec", "-i", "-w", "/work", container, "sh", "-c",
            'export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"; exec /opt/mssql-tools18/bin/sqlcmd -I -C -b -l 4 -S tcp:127.0.0.1,1433 -U sa -d "$1" -h -1 -W -i /dev/stdin',
            "sql", database], input="SET NOCOUNT ON;\n" + batch + "\n", text=True, capture_output=True)
        if p.returncode:
            # Report SQL error number and line only, never input rows or credentials.
            errors = re.findall(r"Msg (\d+), Level \d+, State \d+[^\n]*?Line (\d+)", p.stdout + p.stderr)
            raise ValueError("LOWER38_SQL " + repr(errors))
        return p.stdout.strip()

    try:
        if output("docker", "inspect", "--format", "{{.HostConfig.NetworkMode}}", container) != "none" or output("docker", "port", container):
            raise RuntimeError("LOWER38_NETWORK")
        def ready():
            try:
                return sql("master", "SELECT 1") == "1"
            except ValueError:
                return False
        local["wait"](ready, 120)
        sql("master", f"CREATE DATABASE [{db}];")
        sql(db, ":r database/Jornada_Fase1_v3.70.sql")
        sql(db, f"EXEC sys.sp_addextendedproperty N'Jornada.EnvironmentProfile',N'Development';\n"
                f"EXEC sys.sp_addextendedproperty N'Jornada.V9.DevAttempt',N'{attempt}';")
        sql(db, ":r database/Jornada_Seed_Dev.sql")
        fixture = (HERE / "fixture.sql").read_text()
        sql(db, fixture)
        probe = (HERE / "probe.sql").read_text()
        for case, score, status, reason in (
                ("below", ".09999999", "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE"),
                ("boundary", ".10000000", "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE"),
                ("intermediate", ".50", "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE"),
                ("above", ".99", "RESOLVIDO", "ACEITO"),
                ("conflict", ".99", "CONFLITO", "MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE"),
                ("protected", ".04", "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE")):
            reference_input = None
            for arm in ("reference", "experimental"):
                invocation = publication_batch(arm)
                # A nested sp_executesql scopes DT-10's local temp tables just like a procedure.
                command = ("EXEC sys.sp_executesql N'" + invocation.replace("'", "''")
                           + "', N'@linkage_run_id uniqueidentifier,@observacao_escalar bigint',@run,NULL;")
                batch = probe.replace("/*PUBLICATION*/", command).replace("$(Attempt)", str(attempt))
                batch = batch.replace("$(Case)", case).replace("$(Arm)", arm).replace("$(Score)", score)
                batch = batch.replace("$(Status)", status).replace("$(Reason)", reason)
                try:
                    result = sql(db, batch).splitlines()[-1].strip()
                    sealed = re.fullmatch(r"LOWER38_OK ([A-F0-9]{64})", result)
                    if not sealed:
                        raise ValueError("LOWER38_MISSING_RECEIPT")
                    if arm == "reference":
                        reference_input = sealed[1]
                    elif sealed[1] != reference_input:
                        raise ValueError("LOWER38_PAIRED_INPUT")
                except Exception as exc:
                    raise RuntimeError(f"LOWER38_{case}_{arm}: {exc}") from None
                print(f"{case} {arm} PASS", flush=True)
                if case == "below" and arm == "experimental":
                    controls = (
                        ("absence-with-candidate", None, 51835),
                        ("witness-missing", "DELETE FROM #lower38_evidence;", 51941),
                        ("score-mismatch", "UPDATE #lower38_evidence SET score=.1;", 51941),
                        ("different-attempt", "UPDATE #lower38_scope SET attempt=NEWID();", 51940),
                        ("incomplete-retrieval", "UPDATE #lower38_evidence SET complete_frame=0;", 51941),
                        ("divergent-snapshot", "UPDATE #lower38_policy SET snapshot_bytes=0x00;", 51830),
                    )
                    for name, change, expected_error in controls:
                        try:
                            invalid = (batch.replace("IIF(@promote=1,N'LIMIAR_INFERIOR_V9_GOVERNADO',@reason)",
                                                     "N'SEM_CANDIDATO_NO_RULESET_BLOCKING'")
                                       if change is None else batch.replace("/*NEGATIVE_CONTROL*/", change))
                            sql(db, invalid)
                        except ValueError as exc:
                            if f"('{expected_error}'," not in str(exc):
                                raise RuntimeError(f"LOWER38_{name}: {exc}") from None
                        else:
                            raise RuntimeError(f"LOWER38_{name}_ACCEPTED")
                        if sql(db, "SELECT COUNT(*) FROM identidade.linkage_run WHERE solicitado_por='LOWER38';") != "0":
                            raise RuntimeError("LOWER38_NEGATIVE_ROLLBACK")
                        print(f"{name} rejected {expected_error}", flush=True)
    finally:
        output("docker", "rm", "-fv", container)


if __name__ == "__main__":
    main()
