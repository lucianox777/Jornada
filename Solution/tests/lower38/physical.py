"""Exercise the publication contract on a fresh networkless SQL Server with synthetic scores."""
from decimal import Decimal
import os
import re
import runpy
import secrets
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
from publication import publication_batch, native_publication_batch

HERE = Path(__file__).resolve().parent


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt-reader", action="store_true")
    parser.add_argument("--reject-fixture-native", action="store_true")
    parser.add_argument("--floor", choices=("0.10", "0.01"), default="0.10")
    args = parser.parse_args()
    native_control = args.reject_fixture_native
    floor = Decimal(args.floor)
    below = str(floor / 2)
    os.chdir(ROOT)
    local = runpy.run_path(str(SCRIPTS / "incremental-local-first-cut.py"))
    output = local["output"]
    if os.environ.get("DOCKER_HOST") or output("docker", "context", "inspect", "--format",
            "{{.Endpoints.docker.Host}}") != "unix:///var/run/docker.sock":
        raise RuntimeError("LOWER38_LOCAL_ENGINE")
    attempt = uuid.uuid4()
    db = "JornadaV9Dev_" + attempt.hex
    project = ROOT / "tests/Jornada.Integration.Tests/Jornada.Integration.Tests.csproj"
    subprocess.run(["dotnet", "build", str(project), "-c", "Release", "--no-restore", "-m:1",
                    "-p:Lower38PhysicalFixture=true", "--verbosity", "quiet"], check=True)
    binaries = project.parent / "bin/Release/net10.0"
    sdk = Path(shutil.which("dotnet")).resolve().parent
    # Only the ephemeral public certificate is used by the fixture client.
    start_sql = """
        set -eu
        umask 077
        openssl req -newkey rsa:2048 -nodes -x509 -sha256 -days 1 -subj /CN=lower38-fixture \
            -addext 'subjectAltName=IP:127.0.0.1' -addext 'extendedKeyUsage=serverAuth' \
            -addext 'keyUsage=digitalSignature,keyEncipherment' \
            -keyout /tmp/lower38.key -out /tmp/lower38.pem >/dev/null 2>&1
        printf '%s\\n' '[network]' 'tlscert = /tmp/lower38.pem' 'tlskey = /tmp/lower38.key' \
            'tlsprotocols = 1.2' 'forceencryption = 1' > /var/opt/mssql/mssql.conf
        exec /opt/mssql/bin/sqlservr
    """
    container = output("docker", "run", "--pull", "never", "-d", "--network", "none",
                       "--memory", "3072m", "--cpus", "2", "--name", "lower38-" + attempt.hex,
                       "--mount", f"type=bind,src={ROOT / 'database'},dst=/work/database,readonly",
                       "--mount", f"type=bind,src={binaries},dst=/probe,readonly",
                       "--mount", f"type=bind,src={sdk / 'dotnet'},dst=/dotnet/dotnet,readonly",
                       "--mount", f"type=bind,src={sdk / 'shared'},dst=/dotnet/shared,readonly",
                       "--mount", f"type=bind,src={sdk / 'host'},dst=/dotnet/host,readonly",
                       "-e", "ACCEPT_EULA=Y", "-e", "MSSQL_PID=Developer", "-e", "MSSQL_MEMORY_LIMIT_MB=2304",
                       "-e", "MSSQL_SA_PASSWORD", "--entrypoint", "/bin/bash", local["IMAGE"], "-c", start_sql,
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
        if args.receipt_reader:
            result = subprocess.run(["docker", "exec", "-e", f"LOWER38_FIXTURE={attempt}", container,
                "/dotnet/dotnet", "/probe/Jornada.Integration.Tests.dll", str(attempt), "receipt-reader"],
                text=True, capture_output=True)
            if result.returncode or result.stdout.strip() != "LOWER38_RECEIPT_READER_VERIFIED":
                raise ValueError("LOWER38_READER_SQL_NULL" if "SqlNullValueException" in result.stderr
                                 else "LOWER38_READER_FAILED")
            print(result.stdout.strip())
            return
        sql(db, ":r database/migrations/20261124_V9_Blocking_Chave_Isolada.sql")
        sql(db, ":r database/Jornada_Seed_Dev.sql")
        if native_control:
            sql(db, ":r database/migrations/20261113_V9_Operational_Frozen_Model_Conversion.sql")
        fixture = (HERE / "fixture.sql").read_text()
        sql(db, fixture)
        probe = (HERE / "probe.sql").read_text()
        for case, score, status, reason in (
                ("below", str(floor - Decimal("0.00000001")), "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE"),
                ("mixed", below, "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE"),
                ("all-below", below, "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE"),
                ("member-conflict", below, "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE"),
                ("member-mismatch", below, "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE"),
                ("member-no-evidence", below, "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE"),
                ("boundary", str(floor), "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE"),
                ("intermediate", ".50", "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE"),
                ("above", ".99", "RESOLVIDO", "ACEITO"),
                ("conflict", ".99", "CONFLITO", "MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE"),
                ("protected", below, "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE")):
            if native_control and case != "below":
                continue
            reference_input = None
            for arm in ("reference", "experimental"):
                invocation = native_publication_batch(arm) if native_control else publication_batch(arm)
                # A nested sp_executesql scopes DT-10's local temp tables just like a procedure.
                command = ("EXEC sys.sp_executesql N'" + invocation.replace("'", "''")
                           + "', N'@linkage_run_id uniqueidentifier,@observacao_escalar bigint',@run,NULL;")
                batch = probe.replace("/*PUBLICATION*/", command).replace("$(Attempt)", str(attempt))
                batch = batch.replace("$(Lower)", str(floor)).replace("$(Case)", case).replace("$(Arm)", arm).replace("$(Score)", score)
                batch = batch.replace("$(Status)", status).replace("$(Reason)", reason)
                if case == "below":
                    proposals = """DECLARE @run_id uniqueidentifier=@run, @pin binary(32)=@snapshot;
                        UPDATE identidade.linkage_resultado SET resultado_publicacao='INDEFINIDA',
                          pessoa_uuid_publicado=NULL,status_publicacao='NAO_RESOLVIDO',motivo_publicacao=@reason
                        WHERE linkage_run_id=@run;
                        """ + (HERE / "derive_proposal.sql").read_text()
                else:
                    proposals = """SELECT linkage_resultado_id,N'LIMIAR_INFERIOR_V9_GOVERNADO' AS motivo INTO #lower38_proposal
FROM identidade.linkage_resultado WHERE linkage_run_id=@run AND motivo_publicacao='NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO';"""
                batch = batch.replace("/*PROPOSALS*/", proposals)
                if native_control:
                    try:
                        sql(db, batch)
                    except ValueError as exc:
                        if "('51957'," not in str(exc):
                            raise
                    else:
                        raise RuntimeError("LOWER38_FIXTURE_ACCEPTED_AS_WINNER")
                    if sql(db, "SELECT COUNT(*) FROM identidade.linkage_run WHERE solicitado_por='LOWER38';") != "0":
                        raise RuntimeError("LOWER38_NEGATIVE_ROLLBACK")
                    print(f"{arm} fixture rejected by native binding 51957; rollback verified", flush=True)
                    continue
                try:
                    # In the index rehearsal the real writer owns the transaction and
                    # checks both the materialized rows and their physical rollback.
                    indexed = batch[:batch.index("ROLLBACK;")].replace("BEGIN TRANSACTION;", "")
                    indexed += "\nSELECT CONVERT(varchar(64),@paired,2);"
                    index = subprocess.run(["docker", "exec", "-i", "-e", f"LOWER38_FIXTURE={attempt}",
                        container, "/dotnet/dotnet", "/probe/Jornada.Integration.Tests.dll",
                        str(attempt),
                        "promoted" if arm == "experimental" and case in ("below", "all-below") else "unchanged"],
                        text=True, input=indexed, capture_output=True)
                    if index.returncode:
                        details = re.findall(r"LOWER38_[A-Z_]+|RUNNER_V9_[A-Z_]+|Error Number:\d+|FileNotFoundException|Permission denied|No such file or directory", index.stdout + index.stderr)
                        raise RuntimeError("LOWER38_INDEX_PROCESS " + repr(details))
                    result = index.stdout.strip().splitlines()[-1]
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
                        ("raw-immutable", "UPDATE identidade.linkage_resultado SET motivo=N'ALTERADO' WHERE linkage_run_id=@run;", 51822),
                        ("proposal-missing", "DELETE FROM #lower38_proposal;", 51965),
                        ("witness-missing", "DELETE FROM #lower38_evidence;", 51941),
                        ("score-mismatch", "UPDATE #lower38_evidence SET score=.1;", 51941),
                        ("different-attempt", "UPDATE #lower38_scope SET attempt=NEWID();", 51940),
                        ("missing-current-member", "DELETE FROM #lower38_members;", 51956),
                        ("incomplete-retrieval", "UPDATE #lower38_evidence SET complete_frame=0;", 51941),
                        ("divergent-snapshot", "UPDATE #lower38_policy SET snapshot_bytes=0x00;", 51830),
                    )
                    for name, change, expected_error in controls:
                        try:
                            invalid = (batch.replace("@reason,SYSDATETIMEOFFSET()",
                                                     "N'SEM_CANDIDATO_NO_RULESET_BLOCKING',SYSDATETIMEOFFSET()")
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
