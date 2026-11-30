#!/usr/bin/env bash
# C3.2d: real SQL-only acceptance in a unique GitHub-hosted ephemeral runner.
# Do not use or touch the ordinary JornadaLocal Compose, volumes or database.
set -euo pipefail
die() { echo "C3.2d SQL acceptance: $*" >&2; exit 2; }
[[ $# -eq 0 ]] || die 'unexpected arguments'
[[ "${GITHUB_ACTIONS:-}" == true && "${CI:-}" == true &&
   "${GITHUB_REPOSITORY:-}" == 'lucianox777/Jornada' &&
   "${JORNADA_WORKERS_E2E_RUNTIME_TEST:-}" == true ]] || die 'CI-only opt-in required'
[[ "${GITHUB_RUN_ID:-}" =~ ^[0-9]{6,16}$ &&
   "${GITHUB_RUN_ATTEMPT:-}" =~ ^[0-9]{1,3}$ ]] || die 'missing unique CI identity'
for tool in docker openssl python3; do command -v "$tool" >/dev/null || die "missing $tool"; done
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
python3 scripts/e2e-private-sql-runtime-preflight.py
export JORNADA_WORKERS_E2E_ID="ci${GITHUB_RUN_ID}${GITHUB_RUN_ATTEMPT}"
set +x
umask 077
export JORNADA_WORKERS_E2E_SQL_PASSWORD="Aa9!$(openssl rand -hex 24)"
printf '::add-mask::%s\n' "$JORNADA_WORKERS_E2E_SQL_PASSWORD"
printf '%s\n' "$JORNADA_WORKERS_E2E_SQL_PASSWORD" >> "$RUNNER_TEMP/jornada-ci-sql-markers"
PROJECT="jornada-workers-e2e-${JORNADA_WORKERS_E2E_ID}"
[[ "$JORNADA_WORKERS_E2E_ID" =~ ^[a-z0-9]{8,32}$ ]] || die 'invalid sandbox name'
COMPOSE="$ROOT/install/console-dev-e2e/docker-compose.workers.yml"
OUT="$ROOT/.local/e2e/c3-2d-sql-bootstrap"
mkdir -p "$OUT"
# Diagnostic-only, secret-free phase ledger. Never changes test semantics.
# Recorded under the existing E2E artifact; no database or Docker operations.
E2E_PHASE_LEDGER="$OUT/phase-timeline.jsonl"
E2E_PHASE_NAME=""
E2E_PHASE_START=0
phase_advance() {
  local next="$1"
  case "$next" in
    sql-bootstrap|api-start-readiness|console-off|worker-sigkill|ingestion-baseline|transaction-recovery|console-on|supervisor-toggle|three-worker-runonce|client-disconnect|individual-stop|audit-journal|summary) ;;
    *) die 'unexpected private E2E phase label' ;;
  esac
  local now utc duration
  now="$(date +%s)"
  utc="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  if [[ -n "$E2E_PHASE_NAME" ]]; then
    duration=$((now - E2E_PHASE_START))
    printf '{"phase":"%s","status":"PASS","seconds":%d,"utc":"%s"}\n' "$E2E_PHASE_NAME" "$duration" "$utc" >> "$E2E_PHASE_LEDGER"
    printf 'PRIVATE E2E phase PASS: %s (%ds)\n' "$E2E_PHASE_NAME" "$duration"
  fi
  E2E_PHASE_NAME="$next"
  E2E_PHASE_START="$now"
  printf '{"phase":"%s","status":"START","utc":"%s"}\n' "$next" "$utc" >> "$E2E_PHASE_LEDGER"
  printf 'PRIVATE E2E phase START: %s\n' "$next"
}
phase_exit() {
  local code="$1" state="PASS" now utc duration
  [[ "$code" -eq 0 ]] || state="FAIL"
  if [[ -n "$E2E_PHASE_NAME" ]]; then
    now="$(date +%s)"
    utc="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    duration=$((now - E2E_PHASE_START))
    printf '{"phase":"%s","status":"%s","seconds":%d,"utc":"%s"}\n' "$E2E_PHASE_NAME" "$state" "$duration" "$utc" >> "$E2E_PHASE_LEDGER"
    printf 'PRIVATE E2E phase %s: %s (%ds)\n' "$state" "$E2E_PHASE_NAME" "$duration"
  fi
}
trap 'phase_exit "$?"' EXIT
phase_advance sql-bootstrap

compose() { docker compose --env-file /dev/null -p "$PROJECT" -f "$COMPOSE" "$@"; }

# A pre-existing resource with this Compose label means a collision. Fail closed.
for kind in container volume network; do
  case "$kind" in
    container) found="$(docker ps -aq --filter "label=com.docker.compose.project=$PROJECT")" ;;
    volume) found="$(docker volume ls -q --filter "label=com.docker.compose.project=$PROJECT")" ;;
    network) found="$(docker network ls -q --filter "label=com.docker.compose.project=$PROJECT")" ;;
  esac
  [[ -z "$found" ]] || die "refusing existing project resources: $kind"
done

# ONLY SQL and its one-shot bootstrap; no app-image build or resident workers.
# No volume cleanup is attempted: the GitHub-hosted runner is ephemeral.
compose up -d --build sql-bootstrap > "$OUT/start.log" 2>&1 || {
  compose logs --no-color --tail 80 sqlserver sql-bootstrap > "$OUT/diagnostic.log" 2>&1 || true
  die 'private bootstrap did not start'
}
boot_cid="$(compose ps -aq sql-bootstrap)"
sql_cid="$(compose ps -q sqlserver)"
[[ -n "$boot_cid" && -n "$sql_cid" ]] || die 'private containers missing'
for pair in "$boot_cid:sql-bootstrap" "$sql_cid:sqlserver"; do
  cid="${pair%%:*}"; service="${pair##*:}"
  [[ "$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.project" }}' "$cid")" == "$PROJECT" &&
     "$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.service" }}' "$cid")" == "$service" ]] ||
    die 'container identity mismatch'
done

export SQLCMDPASSWORD="$JORNADA_WORKERS_E2E_SQL_PASSWORD"
sql() {
  docker exec -e SQLCMDPASSWORD "$sql_cid" /opt/mssql-tools18/bin/sqlcmd \
    -S localhost -U sa -C -b -I -l 10 -d JornadaE2E "$@"
}
state=''
for _ in $(seq 1 120); do
  state="$(docker inspect -f '{{.State.Status}}:{{.State.ExitCode}}' "$boot_cid")"
  case "$state" in
    exited:0) break ;;
    exited:*) compose logs --no-color --tail 80 sql-bootstrap > "$OUT/diagnostic.log" 2>&1 || true
              die "bootstrap process failed: $state" ;;
    created:*|running:*|restarting:*) sleep 5 ;;
    *) die "unexpected bootstrap state $state" ;;
  esac
done
[[ "$state" == exited:0 ]] || die 'bootstrap timed out'

sql -Q "SET NOCOUNT ON;
IF DB_NAME()<>N'JornadaE2E' THROW 51601, 'Wrong database', 1;
IF OBJECT_ID(N'ingestao.entrega', N'U') IS NULL THROW 51602,'No ingestao',1;
IF OBJECT_ID(N'silver.pessoa_observacao', N'U') IS NULL THROW 51603,'No Silver',1;
IF OBJECT_ID(N'ingestao.lote_heartbeat', N'U') IS NULL THROW 51604,'No heartbeat',1;
IF NOT EXISTS (SELECT 1 FROM ref.gestor WHERE codigo=N'SMS') THROW 51605,'No DEV seed',1;
IF NOT EXISTS (SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.EnvironmentProfile' AND CONVERT(NVARCHAR(100),value)=N'Development') THROW 51606,'No DEV marker',1;" > "$OUT/schema-validation.log"
before="$(sql -W -h -1 -Q 'SET NOCOUNT ON; SELECT COUNT_BIG(*) FROM ref.gestor;' | tr -d '[:space:]\r')"
[[ "$before" =~ ^[0-9]+$ && "$before" -gt 0 ]] || die 'bad seed count'
# The intentionally failed replay creates a one-off Compose container.
# Always --rm it even on non-zero exit: otherwise the new supervisor
# correctly refuses global ON, detecting a leftover oneoff=True container.
if compose run --rm --no-deps sql-bootstrap > "$OUT/replay-denial.log" 2>&1; then
  die 'second bootstrap unexpectedly succeeded'
fi
grep -F 'banco JornadaE2E já existe' "$OUT/replay-denial.log" >/dev/null ||
  die 'second bootstrap refused for unexpected reason'
after="$(sql -W -h -1 -Q 'SET NOCOUNT ON; SELECT COUNT_BIG(*) FROM ref.gestor;' | tr -d '[:space:]\r')"
[[ "$before" == "$after" ]] || die 'second bootstrap modified seed'

phase_advance api-start-readiness
# C3.2e: build only the app image from the canonical Dockerfile and start
# the TWO APIs in the SAME private E2E project. The three workers remain OFF.
# --no-deps is permitted because this script already checked SQL bootstrap.
# The public GitHub runner has intermittently failed to resolve Ubuntu APT
# inside Docker Build (verified by two CI artifacts, both after SQL PASS).
# Run the canonical build first. Retry once ONLY for the exact APT/DNS
# signature, using the same image/context/Dockerfile with BuildKit's explicit
# one-shot host-network build entitlement. Service networks, SQL isolation,
# worker supervisor and E2E checks stay unchanged.
if ! compose build api > "$OUT/api-image-build.log" 2>&1; then
  if ! python3 scripts/e2e-private-sql-api-dns-retry-gate.py "$OUT/api-image-build.log"; then
    die 'isolated API image build failed (not the narrowly allowlisted APT DNS case)'
  fi
  # The Compose build command does not expose BuildKit's --allow grant.
  # Use the EXACT canonical Compose image, context and Dockerfile with
  # buildx build. This requires an explicit network.host entitlement, ONLY
  # in this CI-only one-shot fallback, and --load for the following
  # Compose up --no-build. No other build args exist in the canonical API
  # service, so the built artifact is equivalent to the normal Compose image.
  # The later Compose up uses ONLY the original private runtime network.
  if ! docker buildx build --allow=network.host --network=host --load \
      -t "jornada-workers-e2e:${JORNADA_WORKERS_E2E_IMAGE_TAG:-test}" \
      -f "$ROOT/install/container-test/Dockerfile" "$ROOT" \
      > "$OUT/api-image-build-host-network.log" 2>&1; then
    die 'isolated API image build retry failed; E2E remains mandatory'
  fi
  printf '%s\n' 'C3.2d: one host-network BUILD retry after verified APT DNS failure; private runtime unchanged' \
    > "$OUT/api-image-build-dns-retry.txt"
fi
compose up -d --no-build --no-deps api resultado-api > "$OUT/api-start.log" 2>&1 ||
  die 'independent API services failed to start'

api_cid="$(compose ps -q api)"
resultado_cid="$(compose ps -q resultado-api)"
[[ -n "$api_cid" && -n "$resultado_cid" && "$api_cid" != "$resultado_cid" &&
   "$api_cid" != "$sql_cid" && "$resultado_cid" != "$sql_cid" ]] ||
  die 'API/ResultadoApi/SQL must be independent containers'
for pair in "$api_cid:api" "$resultado_cid:resultado-api"; do
  cid="${pair%%:*}"; service="${pair##*:}"
  [[ "$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.project" }}' "$cid")" == "$PROJECT" &&
     "$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.service" }}' "$cid")" == "$service" ]] ||
    die 'API container not part of the disposable sandbox'
done

# Liveness alone is insufficient: API readiness must prove SQL/schema access.
# Check both health endpoints INSIDE the private Docker network, no host ports.
ready=''
for _ in $(seq 1 90); do
  api_health="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$api_cid")"
  result_health="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$resultado_cid")"
  if [[ "$api_health" == healthy && "$result_health" == healthy ]] &&
     docker exec "$api_cid" curl --fail --silent --show-error        http://127.0.0.1:5080/health/ready > "$OUT/api-readiness.json" &&
     docker exec "$resultado_cid" curl --fail --silent --show-error        http://127.0.0.1:5081/health > "$OUT/resultado-health.json" &&
     docker exec "$resultado_cid" curl --fail --silent --show-error        http://api:5080/health/ready > "$OUT/resultado-to-api-readiness.json"; then
    ready=true
    break
  fi
  sleep 5
done
[[ "$ready" == true ]] || die 'independent API/ResultadoApi readiness or private DNS failed'
python3 - "$OUT/api-readiness.json" "$OUT/resultado-health.json"     "$OUT/resultado-to-api-readiness.json" <<'PY'
import json, sys
api = json.load(open(sys.argv[1], encoding='utf-8'))
resultado = json.load(open(sys.argv[2], encoding='utf-8'))
upstream = json.load(open(sys.argv[3], encoding='utf-8'))
assert api.get('status') == 'ready' and upstream.get('status') == 'ready', 'API SQL/schema not ready'
assert resultado.get('status') == 'ok', 'ResultadoApi not live'
PY

# Explicit OFF semantics: zero resident workers, independent APIs and SQL still alive.
for worker in processor operations-maintenance bronze-maintenance; do
  [[ -z "$(docker ps -aq --filter "label=com.docker.compose.project=$PROJECT" --filter "label=com.docker.compose.service=$worker")" ]] ||
    die "worker $worker exists in initial OFF mode"
done
for cid in "$sql_cid" "$api_cid" "$resultado_cid"; do
  [[ "$(docker inspect -f '{{.State.Running}}' "$cid")" == true ]] ||
    die 'SQL/API/Resultado unexpectedly stopped in OFF mode'
done
api_pid="$(docker inspect -f '{{.State.Pid}}' "$api_cid")"
resultado_pid="$(docker inspect -f '{{.State.Pid}}' "$resultado_cid")"
[[ "$api_pid" =~ ^[0-9]+$ && "$resultado_pid" =~ ^[0-9]+$ &&
   "$api_pid" != "$resultado_pid" && "$api_pid" -gt 1 && "$resultado_pid" -gt 1 ]] ||
  die 'independent resident API PID1 evidence missing'

phase_advance console-off
# C3.3a: initial OFF must be visible through the real DevConsole HTTP GET
# reading private Docker labels/PIDs, SQL heartbeat and API readiness.
# Starts only a short-lived local Console observer; no Docker build or mutation.
python3 scripts/e2e-console-worker-supervisor-status.py OFF

phase_advance worker-sigkill
# C3.2f1: after private SQL and two APIs are ready, exercise only
# the three independent resident workers; this is NOT the lot-recovery gate.
bash scripts/e2e-private-worker-restart-runtime.sh

phase_advance ingestion-baseline
# C3.2f2b: real API→Processor→SQL synthetic ZIP and idempotency baseline.
# No crash/transaction rollback exercised here: those require separate C3.2f2c.
bash scripts/e2e-private-api-ingestion-baseline-runtime.sh

phase_advance transaction-recovery
# C3.2f2c: actual interrupted SQL Serializable transaction/lease recovery,
# confined to THIS already validated disposable Compose project. No new build.
python3 scripts/e2e-private-recovery-runtime.py

phase_advance console-on
# The same read-only endpoint must report all three live workers after
# SIGKILL/restart/real rollback recovery without losing the APIs.
python3 scripts/e2e-console-worker-supervisor-status.py ON

phase_advance supervisor-toggle
# C3.3b1: ON→OFF→ON only through the loopback Console backend using the
# existing private Compose image/network. OFF DISARMS restart before stop;
# ON recreates only the three workers, SQL/2 APIs keep their PIDs.
python3 scripts/e2e-console-supervisor-global-toggle.py

phase_advance three-worker-runonce
# C3.3b2: with supervisor ON, verify all finite commands are rejected.
# Switch OFF, execute exactly one isolated job for each worker, confirm zero
# residents and independent SQL/APIs, then restore ON; no new build/container
# other than disposable oneoff worker jobs in this same private project.
python3 scripts/e2e-console-supervisor-three-runonce.py

phase_advance client-disconnect
# C3.3b3a: losing the browser TCP connection must NOT kill/untrack a
# live private oneoff. Observe actual oneoff=True then abort the HTTP
# client; ON must remain blocked until finite exit and --rm verified.
python3 scripts/e2e-console-runonce-disconnect-proof.py

phase_advance individual-stop
# C3.3c: reject stale/foreign identities; stop only one private resident.
# Runs LAST because it intentionally leaves Processor stopped.
python3 scripts/e2e-console-worker-stop-proof.py

phase_advance audit-journal
# C3.3d: multiple transient Console processes have exited. The independent,
# write-through append-only journal must retain each worker's real events.
# No arbitrary request payload, secret, CPF or SQL data is logged.
python3 - "$PROJECT" <<'PY'
import json, pathlib, sys
project=sys.argv[1]
journal=pathlib.Path(".local/e2e/c3-3d-private-worker-audit/events.jsonl")
assert journal.is_file(), "C3.3d audit journal missing after Console restarts"
events=[json.loads(line) for line in journal.read_text(encoding="utf-8").splitlines()]
assert len(events)>=1, "C3.3d audit journal empty"
assert all(e["project"]==project for e in events), "C3.3d foreign project in journal"
assert all(set(e)=={"timestampUtc","project","category","operation","outcome"} for e in events), "C3.3d unsafe journal fields"
allowed={"SUPERVISAO":{"ON","OFF"},"RUN_ONCE":{"processor","operations-maintenance","bronze-maintenance"},"PARAR_PROCESSO":{"processor","operations-maintenance","bronze-maintenance"}}
assert all(e["category"] in allowed and e["operation"] in allowed[e["category"]]
           and e["outcome"] in {"ADMITIDO","SUCESSO","ERRO"} for e in events)
success={(e["category"],e["operation"]) for e in events if e["outcome"]=="SUCESSO"}
required={("SUPERVISAO","ON"),("SUPERVISAO","OFF"),("RUN_ONCE","processor"),
          ("RUN_ONCE","operations-maintenance"),("RUN_ONCE","bronze-maintenance"),
          ("PARAR_PROCESSO","processor")}
missing=required-success
assert not missing, f"C3.3d missing real lifecycle successes: {sorted(missing)}; observed={sorted(success)}"
assert any(e["outcome"]=="ADMITIDO" for e in events), "C3.3d pre-mutation audit missing"
print("C3.3d: PASS private write-through journal survived Console processes; ON/OFF, 3 RunOnce and individual stop recorded")
PY

phase_advance summary
python3 - "$OUT/summary.json" "$PROJECT" "$before" <<'PY'
import json, pathlib, sys
output, project, seed_count = sys.argv[1:]
pathlib.Path(output).write_text(json.dumps({
  'status':'PASS', 'scenario':'C3.2d/E2E SQL bootstrap plus APIs, independent workers and synthetic ingestion',
  'project':project, 'database':'JornadaE2E',
  'seed_gestor_count':int(seed_count),
  'create_only_second_run':'REJECTED_EXISTING_DB',
  'api_ready':True, 'resultado_api_ready':True,
  'resultado_to_api_private_dns':'PASS', 'initial_off_worker_residents':0,
  'subsequent_synthetic_ingestion_baseline':'PASS',
  'real_crash_recovery_and_fencing':'PASS',
  'processing_recovery_verified':True,
  'real_console_global_on_off_on':'PASS',
  'real_three_worker_runonce':'PASS',
  'http_abort_does_not_orphan_runonce':'PASS'
}, indent=2) + '\n', encoding='utf-8')
PY
echo 'C3.2d SQL-only operational gate: PASS'
