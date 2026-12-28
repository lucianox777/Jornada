#!/usr/bin/env python3
"""Exercise the operational order-A probe once in a new, offline SQL container.

Run from Solution after the same Release builds as the protected workflow.
Provide the original #38 operational ZIP. A temporary directory holds the
verified selection, generated 31709 fixture and private probe outputs.
Only the verified, aggregate first-cut receipt is printed.
"""
import argparse
from contextlib import ExitStack, contextmanager
import hashlib
import gzip
import json
import os
from pathlib import Path
import runpy
import secrets
import shutil
import subprocess
import sys
import time
import tempfile
import urllib.request
import uuid

IMAGE = "mcr.microsoft.com/mssql/server:2022-CU26-ubuntu-22.04@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89"
TREE = "cd15cda528ed329f150d79d92cc6aac750ebc265"
WINNER = "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee"
CATALOG = "3baf6aaf30079d56c0a8fc2b0681c6612f3fe01544b708507641d2b0497c4c44"
PRIVATE = Path("/private")
SOLUTION = Path(__file__).resolve().parents[1]


def require(ok, code):
    if not ok:
        raise ValueError(code)


def output(*cmd, **kwargs):
    return subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL, **kwargs).strip()


def wait(predicate, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            if predicate():
                return
        except (subprocess.CalledProcessError, OSError):
            pass
        time.sleep(2)
    raise TimeoutError("LOCAL_FIRST_CUT_TIMEOUT")


from incremental_order_census import ORDERS

# The local probe is bounded to the first ZIP and an offline corpus of seed 31709.
ORDER = os.environ.get("JORNADA_LOCAL_ORDER", "A")
require(ORDER in ORDERS, "LOCAL_ORDER")
ROUND_NUMBER = list(ORDERS).index(ORDER) + 1
ROUND = f"round-{ROUND_NUMBER}"
API_URL = f"http://127.0.0.1:{5088 + ROUND_NUMBER}"
MANAGER = ORDERS[ORDER][0][0]


def in_container():
    queue = os.environ.get("JORNADA_LOCAL_QUEUE_GATE") == "true"
    paired = os.environ.get("JORNADA_PAIRED_PROCESSOR") == "true"
    factual = paired or queue or os.environ.get("JORNADA_LOCAL_REPEAT_1K") == "true"
    require(list(Path("/sys/class/net").iterdir()) == [Path("/sys/class/net/lo")], "EXTERNAL_INTERFACE")
    runner = SOLUTION / "src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll"
    probe = SOLUTION / "tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll"
    require(runner.read_bytes() == (probe.parent / runner.name).read_bytes(), "PROBE_RUNTIME")
    subprocess.run(["dotnet", runner, "--v9-dev-incremental-queue", "install"], check=True)
    with ExitStack() as stack:
        for project in ("Jornada.Api", "Jornada.Processor.Worker"):
            folder = SOLUTION / "src" / project
            extra = {}
            if os.environ.get("JORNADA_PROCESSOR_PHASES") == "true" and project == "Jornada.Processor.Worker":
                extra["env"] = {**os.environ, "Logging__Console__FormatterName": "json",
                                "Logging__Console__FormatterOptions__UseUtcTimestamp": "true",
                                "Logging__Console__FormatterOptions__TimestampFormat": "O"}
                extra["stdout"] = stack.enter_context((PRIVATE / ROUND / "processor.log").open("xb"))
            proc = subprocess.Popen(["dotnet", folder / "bin/Release/net10.0" / (project + ".dll")], cwd=folder, **extra)
            stack.callback(proc.wait)
            stack.callback(proc.terminate)
        base = API_URL
        http = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        wait(lambda: http.open(base + "/health/ready", timeout=3).status == 200, 120)
        pre = json.loads((PRIVATE / "fixture/delivery-preflight-receipt.json").read_bytes())
        require((pre["seed"], pre["baseIdentities"], pre["sourceFingerprint"]) ==
                (31709, 1000 if factual else 10000, "7F1800AEECD7FB4F8305749B1D8E89B88FCF218EFC039C060DE233F0586CB80C"), "FIXTURE")
        pack, = [p for p in pre["packagesByWave"][0]["packages"] if p["manager"] == MANAGER]
        name = pack["fileName"]
        require(name == Path(name).name, "ZIP_NAME")
        payload = (PRIVATE / "fixture/ingestion/wave-01/delivery" / name).read_bytes()
        sha = hashlib.sha256(payload).hexdigest().upper()
        require(sha == pack["zipSha256"].upper(), "ZIP_DIGEST")
        creds = json.loads((SOLUTION / "config/security/test-access-keys.json").read_bytes())
        key, = [c["accessKey"] for c in creds["credentials"] if c["type"] == "GESTOR" and c.get("gestorCodigo") == MANAGER]
        headers = {"X-Jornada-Gestor": MANAGER, "X-Jornada-Access-Key": key, "Idempotency-Key": f"v9-1k-1-{MANAGER}-" + sha[:18],
                   "Content-Type": "application/zip", "Content-Disposition": "attachment; filename=" + name}
        endpoint = base + "/api/v1/ingestao/entregas"
        earliest_commit_ns = time.monotonic_ns()
        with http.open(urllib.request.Request(endpoint, data=payload, headers=headers), timeout=120) as response:
            require(response.status == 202, "HTTP_STATUS")
            delivery = str(uuid.UUID(json.load(response)["entregaId"]))
        def processed():
            nonlocal earliest_commit_ns
            poll_ns = time.monotonic_ns()
            with http.open(urllib.request.Request(endpoint + "/" + delivery, headers=headers), timeout=10) as response:
                if json.load(response)["status"] == "PROCESSADA":
                    if os.environ.get("JORNADA_PROCESSOR_PHASES") == "true":
                        observed = time.time_ns() // 1000
                        upper = (time.monotonic_ns() - earliest_commit_ns + 999) // 1000
                        (PRIVATE / ROUND / "processor-observed.json").write_text(json.dumps([observed, upper]))
                    return True
                earliest_commit_ns = poll_ns
                return False
        wait(processed, 300)
        if queue:
            subprocess.run(["dotnet", runner, "--v9-dev-incremental-queue", "drain"], check=True, timeout=600)
            (PRIVATE / ROUND / "head.json").write_text(json.dumps([delivery, sha, pack["versions"], None]))
            return
        controls = [
            ([delivery, "1"], {"JORNADA_HTTP_COHORT_SEED": "355"}, b"INCREMENTAL_LOCAL_REHEARSAL_SCOPE"),
            ([delivery, "2"], {}, b"INCREMENTAL_LOCAL_REHEARSAL_SCOPE"),
            ([delivery, "1", "source-fdr"], {}, b"INCREMENTAL_LOCAL_REHEARSAL_SCOPE"),
            ([delivery, "1"], {"JORNADA_PAIRED_2011": "false" if paired else "true"}, b"INCREMENTAL_LOCAL_REHEARSAL_SCOPE"),
            ([str(uuid.uuid4()), "1"], {}, b"INCREMENTAL_LOCAL_REHEARSAL_HEAD"),
        ]
        for arguments, overrides, expected in controls:
            negative = subprocess.run(["dotnet", probe, *arguments], capture_output=True, timeout=30,
                                      env={**os.environ, **overrides})
            require(negative.returncode != 0 and expected in negative.stderr, "NEGATIVE_SCOPE")
        subprocess.run(["dotnet", probe, delivery, "1"], check=True, timeout=600)
        rank = json.loads((PRIVATE / ROUND / "rank-1.json").read_bytes())
        require(rank["delivery"] == delivery and rank["cut"] == 1 and rank["sources"]
                and (PRIVATE / ROUND / "timing-1.json").is_file(), "PROBE_WITNESS")
        if paired:
            provenance = json.loads((PRIVATE / ROUND / "provenance-1.json").read_bytes())
            candidates = {uid.lower() for row in rank["sources"] for uid in row["candidates"]}
            require(set(k.lower() for k in provenance) == candidates, "PAIRED_PROVENANCE")
        (PRIVATE / ROUND / "head.json").write_text(json.dumps([delivery, sha, pack["versions"], rank["run"]]))


def local_trace(private, repeat, snapshot, reference):
    started = time.monotonic()
    from incremental_order_census import metrics
    from incremental_source_baseline import component_rows
    from incremental_p3_causal import build_trace
    folder = private / "fixture/ingestion/wave-01/delivery"
    raw = (folder / "bridge-truth.jsonl").read_bytes()
    seal = json.loads((folder / "bridge-manifest.json").read_bytes())["truthSidecar"]
    require(seal["allowedForScoring"] is False and hashlib.sha256(raw).hexdigest().upper() == seal["sha256"], "LOCAL_TRUTH")
    truth = {}
    for line in raw.splitlines():
        row = json.loads(line)
        k = row["GestorCodigo"], row["OpaquePersonId"]
        require(k not in truth, "LOCAL_TRUTH_DUPLICATE")
        truth[k] = row["BasePersonId"]
    by_key = {(r["gestor"], r["origem"], r["versao"]): r for r in snapshot["versions"]}
    bases = {k: truth[k[:2]] for k in by_key}
    stable = {k: (k[0], base, 1) for k, base in bases.items()}
    targets = {k: r["currentUuid"] if r["estado"] == "RESOLVIDO" else None for k,r in by_key.items()}
    pending = {k for k,r in by_key.items() if not r["hasCpf"] and (not targets[k] or r["metodo"] == "PENDENTE_PROBABILISTICO")}
    _, fused, split = metrics(bases, targets)
    names = {}
    repeat["temporal_state"](snapshot, {}, 1)
    rows = component_rows(snapshot, stable, by_key, targets, pending, fused, split, names)
    witness = json.loads((private / ROUND / "rank-1.json").read_bytes())
    require(not snapshot.get("propagationEvents"), "LOCAL_FIRST_CUT_PROPAGATION")
    scoped = None if reference else (set(), {k:1 for k,r in by_key.items() if not r["hasCpf"]})
    trace = build_trace("P1" if reference else "P3", ORDER, 1, witness, rows, snapshot, by_key, stable, targets, names, scoped)
    from incremental_p3_index import prove
    from incremental_p3_retrieval import decision_inputs, reconcile
    with gzip.open(private / ROUND / "pre-decision-1.json.gz", "rt", encoding="utf-8") as stream:
        pre = json.load(stream)
    stable_keys = {row["probeId"]: stable[key] for key, row in by_key.items()}
    named = {uid.lower(): name for uid, name in names.items()}
    trace["retrieval"] = decision_inputs(pre, reconcile(pre, witness), stable_keys, lambda uid: named[uid.lower()])
    trace["indexWitness"] = prove(private / ROUND, 1, snapshot, by_key, stable, targets, names)
    with gzip.open(private / "trace-31709.json.gz", "xt", compresslevel=1, encoding="utf-8") as f:
        json.dump(trace, f, separators=(",", ":"), allow_nan=False)
    profile_time("trace", started, "P1" if reference else "P3")


def profile_time(phase, started, variant):
    if os.environ.get("JORNADA_LOCAL_PROFILE") == "true":
        print(json.dumps(dict(seed=31709, order=ORDER, cut=1, variant=variant, phase=phase,
                              seconds=round(time.monotonic()-started, 3))), file=sys.stderr, flush=True)


def rehearse(private, *, reference=False, trace=False, paired=False, queue=False, repeat_1k=False, pilot=None):
    require(private.stat().st_uid == os.getuid() and private.stat().st_mode & 0o077 == 0, "PRIVATE_DIRECTORY")
    factual = paired or queue or repeat_1k
    tree = "aa914bf746628d14b55f3a9c6b49e6245697761b" if reference else TREE
    if paired and output("git", "rev-parse", "HEAD") == "de571d975db03c079e0514f207a1e9d3a5dace9d":
        tree = "8a04a4ce6c0ba5943344101a5ab0810c401c792e"
    if reference:
        require(output("git", "rev-parse", "HEAD") == "a3f2e8eca9578483bcf699ac943846e4881c6e44", "REFERENCE_SHA")
    require(output("git", "rev-parse", "HEAD:Solution/src") == tree, "RUNTIME_TREE")
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "src"], check=True)
    hosted = pilot is not None and pilot[0] in ("hosted", "contrast-hosted", "groups-hosted", "lower38-proof", "lower38-small", "lower38-train", "lower38-validation")
    with disposable_sql(private, reference=reference, hosted_pilot=hosted) as state:
        stack, name, sid, credential, database, attempt, sql = state
        if pilot is not None:
            from incremental_p5_measure import measure
            require(ORDER == "B" and not (reference or trace or paired or queue or repeat_1k), "P5_MODE")
            return measure(globals(), private, sid, credential, database, attempt, sql, pilot)
        target_order = os.environ.get("JORNADA_P3_TARGET_ORDER", "none")
        if trace:
            target_order = ORDER
        elif target_order not in ("vinculo-vigente", "cpf-vigente"):
            target_order = "none"
        env = dict(JORNADA_RUNTIME_MODE="DEV", DOTNET_ENVIRONMENT="Development", ASPNETCORE_ENVIRONMENT="Development",
                   JORNADA_LOCAL_REPEAT_1K="true" if repeat_1k else "false", JORNADA_LOCAL_QUEUE_GATE="true" if queue else "false", JORNADA_INCREMENTAL_RANK_WITNESS="false" if queue else "true", JORNADA_RANK_DIAGNOSTIC="false", JORNADA_ORDER_A_DIAGNOSTIC="false",
                   JORNADA_PAIRED_2011="true" if paired else "false", JORNADA_PAIRED_PROCESSOR="true" if paired else "false", JORNADA_LOCAL_ORDER=ORDER, JORNADA_P3_TARGET_ORDER=target_order,
                   JORNADA_P3_CAUSAL="true" if trace else "false", JORNADA_INCREMENTAL_ORDER=ORDER, INCREMENTAL_ROUND=str(ROUND_NUMBER), JORNADA_E2E_HTTP_VOLUME_COUNT="1000" if factual else "10000",
                   JORNADA_HTTP_COHORT_PROFILE="clean", JORNADA_HTTP_COHORT_SEED="31709", JORNADA_LOCAL_REHEARSAL_SEED="31709",
                   JORNADA_E2E_V9_DEV_FULL="true", JORNADA_E2E_IBGE_1K="true", JORNADA_V9_E2E_PRIVATE_ROOT=f"/private/{ROUND}",
                   Linkage__SelectedModelVersion="9", Linkage__V9SelectionFile="/private/selection/selection.json",
                   Linkage__V9BlockingMaintenance__Enabled="true", Linkage__V9BlockingMaintenance__DiagnosticLegacyFixture="false",
                   Linkage__V9BlockingMaintenance__DevAttempt=str(attempt), JORNADA_V9_DEV_ATTEMPT=str(attempt), JORNADA_V9_DEV_ATTEMPT_DB=database,
                   Linkage__V9DevDeliveryQueue="true", LinkageReplay__CaptureBronzeSources="false", Processor__PollingMilliseconds="100",
                   BronzeStorage__Provider="FileSystem", BronzeStorage__RootPath=f"/private/{ROUND}/bronze", IngestionStaging__RootPath=f"/private/{ROUND}/staging",
                   SemiblindIdentitySearch__Enabled="false", ASPNETCORE_URLS=API_URL, HOME="/tmp", DOTNET_ROOT="/dotnet",
                   PATH="/dotnet:/usr/local/bin:/usr/bin:/bin", ConnectionStrings__Jornada=f"Server=127.0.0.1,1433;Database={database};User Id=sa;Password={credential};Encrypt=Mandatory;ServerCertificate=/private/{ROUND}/sql-server.pem;Pooling=False")
        if os.environ.get("JORNADA_PROCESSOR_PHASES") == "true":
            env["JORNADA_PROCESSOR_PHASES"] = "true"
        sdk = Path(shutil.which("dotnet")).resolve().parent
        app_name = name + "-app"
        stack.callback(subprocess.run, ["docker", "rm", "-fv", app_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rehearsal_started = time.monotonic()
        with (private / ROUND / "diagnostic.log").open("x") as log:
            application = subprocess.run(["docker", "run", "--rm", "--name", app_name, "--network", "container:" + sid, "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                            "--user", f"{os.getuid()}:{os.getgid()}", "--mount", f"type=bind,src={SOLUTION},dst={SOLUTION},readonly",
                            "--mount", f"type=bind,src={private},dst=/private", "--mount", f"type=bind,src={sdk},dst=/dotnet,readonly",
                            *[arg for key in env for arg in ("-e", key)], "-w", str(SOLUTION), "--entrypoint", "/usr/bin/python3", IMAGE,
                            str(Path(__file__).resolve()), "--inside"], env={**os.environ, **env}, stdout=log, stderr=log, timeout=1100)
        if application.returncode:
            diagnostic = (private / ROUND / "diagnostic.log").read_bytes()
            for code in ("FIXTURE", "EXTERNAL_INTERFACE", "PROBE_RUNTIME", "INCREMENTAL_PROBE_ADMISSION", "INCREMENTAL_PROBE_COVERAGE", "PAIRED_PROVENANCE", "PAIRED_FIRST_CUT_FACTS", "NEGATIVE_SCOPE", "PROBE_WITNESS", "INCREMENTAL_LOCAL_REHEARSAL_SCOPE",
                         "INCREMENTAL_LOCAL_REHEARSAL_DATABASE", "INCREMENTAL_LOCAL_REHEARSAL_PACKAGE",
                         "INCREMENTAL_LOCAL_REHEARSAL_CORPUS", "INCREMENTAL_LOCAL_REHEARSAL_HEAD",
                         "INCREMENTAL_PROBE_PUBLICATION", "LOCAL_FIRST_CUT_TIMEOUT", "HTTP_STATUS", "ZIP_DIGEST"):
                if code.encode() in diagnostic:
                    raise ValueError(code)
            import re
            # Expose the failing instrument line and HTTP status without private exception messages.
            lines = re.findall(rb'incremental-local-first-cut\.py", line (\d+)', diagnostic)
            statuses = re.findall(rb'HTTP Error ([1-5][0-9]{2})', diagnostic)
            raise ValueError(f"LOCAL_FIRST_CUT_APPLICATION exit={application.returncode} line={lines[-1:]!r} http={statuses[-1:]!r}")
        delivery, sha, versions, run = json.loads((private / ROUND / "head.json").read_bytes())
        if os.environ.get("JORNADA_PROCESSOR_PHASES") == "true":
            from incremental_processor_timing import cut_measurements, read_lot_times, post_commit_events
            with (private / ROUND / "processor.log").open() as log:
                events = post_commit_events(log, delivery)
            observation = json.loads((private / ROUND / "processor-observed.json").read_bytes())
            times, query_window = read_lot_times(lambda query: sql(database, query).splitlines(), delivery)
            measures = cut_measurements(times, events, *observation, query_window)
            print(json.dumps({"seed": 31709, "localProcessorInternal": measures}), flush=True)
        repeat = runpy.run_path("scripts/v9-incremental-repeat.py")
        query = repeat["receipt_query"]
        require(sql(database, query(1, delivery, sha, WINNER)) == "1"
                and sql(database, "SELECT COUNT(*) FROM silver.pessoa_observacao;") == str(versions)
                and (queue or sql(database, "SELECT run_id FROM ingestao.v9_fila_entrega WHERE ordinal=1;").lower() == str(uuid.UUID(run))), "PUBLICATION_RECEIPT")
        if queue or os.environ.get("JORNADA_P3_TARGET_ORDER") in ("vinculo-vigente", "cpf-vigente"):
            sql(database, "EXEC identidade.sp_conferir_vinculo_vigente;")
        if os.environ.get("JORNADA_P3_TARGET_ORDER") in ("vinculo-vigente", "cpf-vigente") and not queue:
            timing = json.loads((private / ROUND / "runner-phase-1.json").read_bytes())
            # The probe's monotonic clock is nested in the physical drain.
            runpy.run_path("scripts/v9-incremental-orders.py")["verify_publication_timing"](timing, (time.monotonic() - rehearsal_started) * 1000)
        if os.environ.get("JORNADA_P3_TARGET_ORDER") == "cpf-vigente":
            from incremental_cpf_review import read_cut
            print(json.dumps(dict(cpfReview=read_cut(delivery, 1, lambda query: sql(database, query)))))
        if factual:
            require(sql(database, "SELECT COUNT_BIG(*) FROM silver.registro_observacao") == "4",
                    "PAIRED_FIRST_CUT_FACTS")
        if trace:
            snapshot_started = time.monotonic()
            rows = repeat["snapshot"](attempt, order_census=True, individual=True, p3_proof=not reference, causal=True,
                                      read_json=lambda statement: sql(database, statement, json_rows=True))
            profile_time("snapshot", snapshot_started, "P1" if reference else "P3")
            if not reference:
                repeat["publication_proof"](rows)
            local_trace(private, repeat, rows, reference)
    print(json.dumps(dict(schema="P3_LOCAL_FIRST_CUT_V1", sha=output("git", "rev-parse", "HEAD"), runtime=tree,
                          seed=31709, order=ORDER, cut=1, pairedProcessor=paired, versions=versions, published=True, rankWitness=not queue, operationalQueue=queue, acceptanceEvaluated=False)))





@contextmanager
def disposable_sql(private, *, reference=False, hosted_pilot=False, chain=None):
    require(private.stat().st_uid == os.getuid() and private.stat().st_mode & 0o077 == 0, "PRIVATE_DIRECTORY")
    require(output("docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}") == "unix:///var/run/docker.sock"
            and not os.environ.get("DOCKER_HOST"), "LOCAL_ENGINE")
    attempt = chain.attempt if chain else uuid.uuid4()
    database = "JornadaV9Dev_" + attempt.hex
    name = "jornada-rehearsal-" + attempt.hex
    credential = secrets.token_urlsafe(40) + "0!qQ"
    if hosted_pilot and os.environ.get("GITHUB_ACTIONS") == "true":
        print("::add-mask::" + credential, flush=True)
    (private / ROUND).mkdir(mode=0o700)
    catalog = private / "catalog-first-cut.sql"
    subprocess.run([sys.executable, "scripts/v9-e2e-1k-catalog-seed.py", "--seed", "database/Jornada_Seed_Dev.sql",
                    "--output", catalog], check=True, stdout=subprocess.DEVNULL)
    catalog_pin = "a976dfda5ef42e15120d1318f80fd3274f54c85310567e5081fab6f73126f728" if reference else CATALOG
    require(hashlib.sha256(catalog.read_bytes()).hexdigest() == catalog_pin, "CATALOG_DIGEST")
    # Create a unique server key inside the offline SQL container. Only its public
    # certificate is copied to the client, which pins the presented certificate.
    start_sql = """
        set -eu
        umask 077
        openssl req -newkey rsa:2048 -nodes -x509 -sha256 -days 1 -subj /CN=jornada-local-sql \
          -addext 'subjectAltName=IP:127.0.0.1' -addext 'extendedKeyUsage=serverAuth' \
          -addext 'keyUsage=digitalSignature,keyEncipherment' \
          -keyout /tmp/jornada.key -out /tmp/jornada.pem >/dev/null 2>&1
        printf '%s\\n' '[network]' 'tlscert = /tmp/jornada.pem' 'tlskey = /tmp/jornada.key' \
          'tlsprotocols = 1.2' 'forceencryption = 1' > /var/opt/mssql/mssql.conf
        exec /opt/mssql/bin/sqlservr
    """
    # On the hosted pilot use the runner's standard SQL allocation, as in the 10k.
    limits = [] if hosted_pilot else ["--memory", "3072m", "--cpus", "2", "-e", "MSSQL_MEMORY_LIMIT_MB=2304"]
    contrast_labels = []
    if hosted_pilot and os.environ.get("JORNADA_P3_TARGET_ORDER") in ("lower38-20k", "accepted-40k"):
        require(os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted", "CONTRAST_CLEANUP_SCOPE")
        label = os.environ["GITHUB_RUN_ID"] + "-" + os.environ["GITHUB_RUN_ATTEMPT"]
        require(all(c in "0123456789-" for c in label), "CONTRAST_CLEANUP_LABEL")
        contrast_labels = ["--label", "jornada.threshold-contrast=" + label]
    with ExitStack() as stack:
        sid = output("docker", "run", "-d", "--network", "none", "--name", name, *limits, *contrast_labels,
                     "--mount", f"type=bind,src={SOLUTION}/database,dst=/work/Solution/database,readonly",
                     "-e", "ACCEPT_EULA=Y", "-e", "MSSQL_PID=Developer", "-e", "MSSQL_SA_PASSWORD", "--entrypoint", "/bin/bash", IMAGE, "-c", start_sql,
                     env={**os.environ, "MSSQL_SA_PASSWORD": credential})
        stack.callback(output, "docker", "rm", "-fv", sid)
        require(output("docker", "inspect", "--format", "{{.HostConfig.NetworkMode}}", sid) == "none"
                and not output("docker", "port", sid), "SQL_ISOLATION")
        def sql(db, statement, *, json_rows=False, timeout=None):
            return output("docker", "exec", "-i", "-w", "/work/Solution", sid, "sh", "-c",
                          'db="$1"; shift; SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" exec /opt/mssql-tools18/bin/sqlcmd -C -b -I -l 5 -S tcp:127.0.0.1,1433 -U sa -d "$db" -i /dev/stdin "$@"',
                          "sql", db, *(("-t", str(timeout)) if timeout is not None else ()), *(("-y", "0", "-w", "65535") if json_rows else ("-h", "-1", "-W")), input="SET NOCOUNT ON;\n" + statement + "\n")
        wait(lambda: sql("master", "SELECT 1") == "1", 120)
        (private / ROUND / "sql-server.pem").write_text(output("docker", "exec", sid, "cat", "/tmp/jornada.pem") + "\n")
        if chain and chain.previous:
            chain.restore_sql(sid, database, sql)
            yield stack, name, sid, credential, database, attempt, sql
            return
        sql("master", f"CREATE DATABASE [{database}];")
        sql("master", f"ALTER DATABASE [{database}] SET ALLOW_SNAPSHOT_ISOLATION ON;")
        sql(database, ":r database/Jornada_Fase1_v3.70.sql\n:r database/migrations/20261113_V9_Operational_Frozen_Model_Conversion.sql\n:r database/migrations/20261124_V9_Blocking_Chave_Isolada.sql")
        sql(database, f"EXEC sys.sp_addextendedproperty @name=N'Jornada.EnvironmentProfile',@value=N'Development';\nEXEC sys.sp_addextendedproperty @name=N'Jornada.V9.DevAttempt',@value=N'{attempt}';\nGO\n:r database/Jornada_Dev_Incremental_Publicacao.sql")
        sql(database, f"DECLARE @attempt uniqueidentifier='{attempt}';\n" + catalog.read_text())
        yield stack, name, sid, credential, database, attempt, sql


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--winner-archive", type=Path)
    group.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    pair = parser.add_mutually_exclusive_group()
    pair.add_argument("--operational-1k", action="store_true", help="Publish the first factual package with the operational drain")
    pair.add_argument("--repeat-1k", action="store_true", help="Rehearse the factual class-D reproducibility probe on seed 31709")
    pair.add_argument("--reference-solution", type=Path)
    pair.add_argument("--processor-reference", type=Path, help="Rehearse the factual pair on synthetic seed 31709")
    pair.add_argument("--processor-input", type=Path, help=argparse.SUPPRESS)
    pair.add_argument("--p1-input", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    require(not args.inside or (not any((args.reference_solution, args.p1_input, args.processor_reference, args.processor_input))), "LOCAL_MODE")
    if args.inside:
        in_container()
    else:
        os.umask(0o077)
        os.chdir(SOLUTION)
        with tempfile.TemporaryDirectory(prefix="jornada-local-31709-") as tmp:
            private = Path(tmp)
            runpy.run_path("scripts/v9-e2e-1k-winner-pin.py")["verify"](args.winner_archive.resolve(strict=True), private / "selection")
            fixture = private / "fixture"
            queue = args.operational_1k
            paired = bool(args.processor_input or args.processor_reference)
            if args.repeat_1k:
                require(os.environ.get("JORNADA_P3_TARGET_ORDER") == "cpf-vigente" and ORDER == "A", "LOCAL_REPEAT_SCOPE")
            if paired:
                require(ORDER == "A", "LOCAL_FACTUAL_ORDER")
            if args.processor_input:
                require(output("git", "rev-parse", "HEAD") == "de571d975db03c079e0514f207a1e9d3a5dace9d", "REFERENCE_SHA")
                source = args.processor_input.resolve(strict=True)
                require(source.parent.stat().st_uid == os.getuid() and not source.parent.stat().st_mode & 0o077, "PRIVATE_DIRECTORY")
                shutil.copytree(source, fixture)
            elif args.p1_input:
                require(output("git", "rev-parse", "HEAD") == "a3f2e8eca9578483bcf699ac943846e4881c6e44", "REFERENCE_SHA")
                shutil.copytree(args.p1_input.resolve(strict=True), fixture)
            else:
                original = runpy.run_path("scripts/e2e-http-cohort-driver.py")["generate_waves"](private, 31709, people=1000 if paired or queue or args.repeat_1k else 10000)
                subprocess.run([sys.executable, "scripts/v9_prepare_cadastral_corpus.py", original, fixture], check=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if args.processor_reference or queue or args.repeat_1k:
                wave = runpy.run_path("scripts/v9-phase4-scale.py")["W"]
                wave.BRIDGE.SEED = 31709
                pre = wave.verify(fixture)
                metadata = json.loads((fixture / "corpus/generation-manifest.json").read_bytes())
                pre.update(seed=31709, sourceFingerprint=metadata["input_fingerprint_sha256"],
                           independentGeneration=True, campaign38PopulationUsed=False)
                (fixture / "wave-preflight-receipt.json").write_text(json.dumps(pre))
                runpy.run_path("scripts/v9-e2e-1k-factual.py")["prepare"](fixture)
            elif not paired:
                runpy.run_path("scripts/v9-phase4-scale.py")["preflight_inputs"](fixture, "http-cohort-10k", 10000, 31709, "clean")
            if paired:
                from incremental_paired_2011 import seal
                sealed = seal(private, create=True)
                if args.processor_input:
                    require(sealed == (source.parent / "paired-input.sha256").read_text(), "PAIRED_REFERENCE_INPUT")
            if args.processor_reference:
                reference = args.processor_reference.resolve(strict=True)
                require(output("git", "-C", reference, "rev-parse", "HEAD") == "de571d975db03c079e0514f207a1e9d3a5dace9d", "REFERENCE_SHA")
                subprocess.run([sys.executable, reference / "scripts/incremental-local-first-cut.py",
                                "--winner-archive", args.winner_archive.resolve(strict=True), "--processor-input", fixture], check=True)
            rehearse(private, reference=bool(args.p1_input), trace=bool(args.reference_solution or args.p1_input), paired=paired, queue=queue, repeat_1k=args.repeat_1k)
            if paired:
                require(seal(private) == sealed, "PAIRED_INPUT_DRIFT")
            if args.p1_input:
                from incremental_p3_causal import classify_rows
                from incremental_source_baseline import digest
                comparison_started = time.monotonic()
                traces = []
                for path in (private, args.p1_input.resolve(strict=True).parent):
                    require(path.stat().st_uid == os.getuid() and path.stat().st_mode & 0o077 == 0, "LOCAL_PAIR_CUSTODY")
                    with gzip.open(path / "trace-31709.json.gz", "rt", encoding="utf-8") as stream:
                        traces.append(json.load(stream))
                pins = [{k:digest(v) for k,v in trace["components"].items()} for trace in traces]
                proof = classify_rows(*traces, *pins, set(), private_chains=[])
                profile_time("comparison", comparison_started, "paired")
                require(pins[0] == pins[1] and not proof["changedRankingEvidence"] and not proof["changedGroup"]
                        and not proof["onlyP3"] and not proof["otherOnlyP1"], "LOCAL_PAIR_DIFFERENCE")
                print(json.dumps(dict(schema="P3_LOCAL_CAUSAL_PAIR_V1", seed=31709, cut=1, components=len(pins[0]),
                                      sharedSources=proof["sharedSources"], acceptanceEvaluated=False)))
            if args.reference_solution:
                reference = args.reference_solution.resolve(strict=True)
                require(output("git", "-C", reference, "rev-parse", "HEAD") ==
                        "a3f2e8eca9578483bcf699ac943846e4881c6e44", "REFERENCE_SHA")
                sys.stdout.flush()
                subprocess.run([sys.executable, reference / "scripts/incremental-local-first-cut.py",
                                "--winner-archive", args.winner_archive.resolve(strict=True), "--p1-input", original],
                               cwd=reference, check=True)
