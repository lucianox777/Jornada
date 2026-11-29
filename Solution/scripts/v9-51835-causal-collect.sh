#!/usr/bin/env bash
# Prepared collector entry point. It is intentionally not wired to a workflow:
# GOV-V9-51835-INVESTIGACAO-CAUSAL-20261128 requires a new PO decision first.
set -euo pipefail
umask 077

fail() { echo V9_51835_CAUSAL_COLLECTOR_REJECTED >&2; exit 1; }

[[ "${GITHUB_ACTIONS:-}" == true && "${GITHUB_REPOSITORY:-}" == lucianox777/Jornada &&
   "${GITHUB_EVENT_NAME:-}" == pull_request && "${GITHUB_RUN_ATTEMPT:-}" == 1 &&
   "${JORNADA_V9_PHASE4_SCALE:-}" == diagnostic51835-10k &&
   "${JORNADA_E2E_HTTP_VOLUME_COUNT:-}" == 10000 && "${SCALE_SEED:-}" == 85229684 &&
   "${JORNADA_V9_51835_DIAGNOSTIC:-}" == GOV-V9-51835-DIAGNOSTIC-20261128 ]] || fail

attempt="${JORNADA_V9_DEV_ATTEMPT:-}"
database="${JORNADA_V9_DEV_ATTEMPT_DB:-}"
private_root="${JORNADA_V9_E2E_PRIVATE_ROOT:-}"
sql_container="v9-probe-sql-${GITHUB_RUN_ID:-}-${GITHUB_RUN_ATTEMPT:-}"
[[ "$attempt" =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ &&
   "$database" == "JornadaV9Dev_${attempt//-/}" &&
   "$private_root" == "${RUNNER_TEMP:-}/jornada-v9-e2e-$attempt" &&
   -d "$private_root" && ! -L "$private_root" ]] || fail

run="$({ docker exec "$sql_container" sh -c \
  'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -I -S localhost -U sa -C -b -d "$1" -h -1 -W -Q "$2"' \
  sh "$database" "SET NOCOUNT ON; SELECT LOWER(CONVERT(nvarchar(36),linkage_run_id)) FROM identidade.linkage_run WHERE solicitado_por=N'V9_DEV_E2E_FULL_DIAGNOSTIC';"; \
  } 2>/dev/null | tr -d '\r' | sed -n '/^[0-9a-f-]\{36\}$/p')"
[[ "$run" =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]] || fail

private_sql="$private_root/v9-51835-causal-sql-private.jsonl"
private_enriched="$private_root/v9-51835-causal-enriched-private.json"
public_output="${RUNNER_TEMP}/v9-51835-causal-public.json"
[[ ! -e "$private_sql" && ! -L "$private_sql" && ! -e "$private_enriched" &&
   ! -L "$private_enriched" && ! -e "$public_output" && ! -L "$public_output" ]] || fail

docker exec "$sql_container" sh -c \
  'cd /work/Solution && SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -I -S localhost -U sa -C -b -t 120 -d "$1" -h -1 -W -w 65535 -y 0 -i "$2" -v Attempt="$3" Run="$4"' \
  sh "$database" database/tests/20261128_V9_51835_Causal_ReadOnly_Collector.sql \
  "$attempt" "$run" >"$private_sql" || fail
chmod 600 "$private_sql"

python3 scripts/v9-51835-causal-collector.py \
  --private-root "$private_root" --private-sql "$private_sql" \
  --private-output "$private_enriched" --public-output "$public_output" || fail

echo V9_51835_CAUSAL_COLLECTOR_PREPARED_PATH_EXECUTED
