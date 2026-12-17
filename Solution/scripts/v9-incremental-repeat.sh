#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ "$GITHUB_ACTIONS" == true && "$GITHUB_REF_PROTECTED" == true && "$GITHUB_REF" == refs/heads/master ]]
case "${JORNADA_INCREMENTAL_ORDER:-}" in
  "") [[ "$INCREMENTAL_ROUND" =~ ^[12]$ && "$JORNADA_E2E_HTTP_VOLUME_COUNT" == 1000 ]] ;;
  A|B|C) [[ "$JORNADA_E2E_HTTP_VOLUME_COUNT" == 10000 && "$JORNADA_INCREMENTAL_ORDER:$INCREMENTAL_ROUND" =~ ^(A:1|B:2|C:3)$ ]] ;;
  *) exit 2 ;;
esac
root="$JORNADA_V9_E2E_PRIVATE_ROOT"
round="$root/round-$INCREMENTAL_ROUND"
mkdir -m 700 "$round"
source scripts/e2e-chain-isolation.sh
port=$((5088 + INCREMENTAL_ROUND))
chain_ports=("$port")
factual=false
if [[ "${JORNADA_PAIRED_2011:-false}" != true && -z "${JORNADA_INCREMENTAL_ORDER:-}" && "$INCREMENTAL_ROUND" == 2 && "${JORNADA_RANK_DIAGNOSTIC:-false}" != true ]]; then
  factual=true
  chain_port_free 5096
  chain_ports+=(5096)
fi
chain_port_free "$port"
chain_database full "v9-probe-sql-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT" "$JORNADA_V9_DEV_ATTEMPT_DB" 1433
runner=src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll
catalog=--v9-dev-full-1k
if [[ -n "${JORNADA_INCREMENTAL_ORDER:-}" ]]; then catalog=--v9-dev-integral-http-10k; fi
dotnet "$runner" "$catalog" catalog >"$round/catalog.log" 2>&1
if [[ "${JORNADA_E2E_ACCEPTED_2099:-false}" == true ]]; then
  export JORNADA_ACCEPTED_2099_CHAIN_ACTIVE=true
  python3 scripts/e2e_accepted2099.py install
  source "$root/accepted-profile.env"
else
  dotnet "$runner" --v9-dev-incremental-queue install >"$round/install.log" 2>&1
fi
contracts=config/contracts/gestores/SEHAB
support=tests/fixtures/external-contracts/gestores/SEHAB
if [[ -e "$contracts" ]]; then diff -qr "$contracts" "$support" >/dev/null; else cp -R "$support" "$contracts"; fi
export ASPNETCORE_URLS="http://127.0.0.1:$port"
export BronzeStorage__Provider=FileSystem BronzeStorage__RootPath="$round/bronze" IngestionStaging__RootPath="$round/staging"
export Processor__PollingMilliseconds=100 SemiblindIdentitySearch__Enabled=false
trap 'result=$?; chain_stop || exit 32; exit "$result"' EXIT
chain_start "$PWD/src/Jornada.Api" "$round/api.log" dotnet bin/Release/net10.0/Jornada.Api.dll
api=$chain_pid
worker_env=()
if [[ "${JORNADA_E2E_ACCEPTED_2099:-false}" == true ]]; then worker_env=(env "ConnectionStrings__Jornada=$JORNADA_ACCEPTED_SERVICES_CONNECTION"); fi
if [[ "${JORNADA_PROCESSOR_PHASES:-false}" == true ]]; then
  [[ -n "${JORNADA_INCREMENTAL_ORDER:-}" && ( "${JORNADA_P3_TARGET_ORDER:-}" == vinculo-vigente || "${JORNADA_P3_TARGET_ORDER:-}" == cpf-vigente ) && "${JORNADA_RUNTIME_MODE:-}" == DEV ]]
  worker_env+=(env Logging__Console__FormatterName=json Logging__Console__FormatterOptions__UseUtcTimestamp=true
              Logging__Console__FormatterOptions__TimestampFormat=O)
fi
chain_start "$PWD/src/Jornada.Processor.Worker" "$round/processor.log" "${worker_env[@]}" dotnet bin/Release/net10.0/Jornada.Processor.Worker.dll
worker_pid=$chain_pid
for _ in {1..120}; do
  if curl --fail --silent --output "$round/ready.json" "$ASPNETCORE_URLS/health/ready"; then break; fi
  sleep 1
done
[[ -s "$round/ready.json" ]]
chain_listener "$api" "$port"
if [[ "$factual" == true ]]; then
  chain_start "$PWD/src/Jornada.Resultado.Api" "$round/resultado.log" env ASPNETCORE_URLS=http://127.0.0.1:5096 \
    JornadaApiBaseUrl="$ASPNETCORE_URLS" dotnet bin/Release/net10.0/Jornada.Resultado.Api.dll
  resultado=$chain_pid
  for _ in {1..60}; do
    if curl --fail --silent --output "$round/resultado-ready.json" http://127.0.0.1:5096/health; then break; fi
    sleep 1
  done
  [[ -s "$round/resultado-ready.json" ]]
  chain_listener "$resultado" 5096
fi
if [[ -n "${JORNADA_INCREMENTAL_ORDER:-}" ]]; then
  python3 scripts/v9-incremental-orders.py "$JORNADA_INCREMENTAL_ORDER"
else
  python3 scripts/v9-incremental-repeat.py measure
fi

if [[ "$factual" == true ]]; then
  # The two official Apoio deliveries follow the eight measured cuts.
  # Use distinct ordinals and retain the original repeat receipt unchanged.
  ROOT="$PWD"
  OUT="$round"
  DB="$JORNADA_V9_DEV_ATTEMPT_DB"
  PORT=1433
  strict_chain=true
  api_pid=$api
  JORNADA_SQL_CONTAINER_NAME="v9-probe-sql-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
  export JORNADA_E2E_CHAIN_ISOLATION=true JORNADA_APOIO_INCREMENTAL_PROOF=true
  compose_sql() {
    docker exec "$JORNADA_SQL_CONTAINER_NAME" sh -c 'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" exec /opt/mssql-tools18/bin/sqlcmd -I -C -b -S localhost -U sa -d "$1" -h -1 -W -Q "$2"' sql "$DB" "SET NOCOUNT ON; $1"
  }
  scalar() { compose_sql "$1" | tr -d '[:space:]'; }
  source scripts/e2e-apoio-tipo.sh
  [[ "$(scalar 'SELECT CONCAT(admitido,CHAR(124),concluido) FROM ingestao.v9_fila_cursor')" == '10|10' ]]
  python3 scripts/incremental_directed_fact.py "$round" 11
fi

if [[ "${JORNADA_E2E_ACCEPTED_2099:-false}" == true ]]; then python3 scripts/e2e_accepted2099.py report; fi
