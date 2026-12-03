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
chain_port_free "$port"
chain_database full "v9-probe-sql-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT" "$JORNADA_V9_DEV_ATTEMPT_DB" 1433
runner=src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll
catalog=--v9-dev-full-1k
if [[ -n "${JORNADA_INCREMENTAL_ORDER:-}" ]]; then catalog=--v9-dev-integral-http-10k; fi
dotnet "$runner" "$catalog" catalog >"$round/catalog.log" 2>&1
dotnet "$runner" --v9-dev-incremental-queue install >"$round/install.log" 2>&1
contracts=config/contracts/gestores/SEHAB
support=tests/fixtures/external-contracts/gestores/SEHAB
if [[ -e "$contracts" ]]; then diff -qr "$contracts" "$support" >/dev/null; else cp -R "$support" "$contracts"; fi
export ASPNETCORE_URLS="http://127.0.0.1:$port"
export BronzeStorage__Provider=FileSystem BronzeStorage__RootPath="$round/bronze" IngestionStaging__RootPath="$round/staging"
export Processor__PollingMilliseconds=100 SemiblindIdentitySearch__Enabled=false
trap 'result=$?; chain_stop || exit 32; exit "$result"' EXIT
chain_start "$PWD/src/Jornada.Api" "$round/api.log" dotnet bin/Release/net10.0/Jornada.Api.dll
api=$chain_pid
chain_start "$PWD/src/Jornada.Processor.Worker" "$round/processor.log" dotnet bin/Release/net10.0/Jornada.Processor.Worker.dll
for _ in {1..120}; do
  if curl --fail --silent --output "$round/ready.json" "$ASPNETCORE_URLS/health/ready"; then break; fi
  sleep 1
done
[[ -s "$round/ready.json" ]]
chain_listener "$api" "$port"
if [[ -n "${JORNADA_INCREMENTAL_ORDER:-}" ]]; then
  python3 scripts/v9-incremental-orders.py "$JORNADA_INCREMENTAL_ORDER"
else
  python3 scripts/v9-incremental-repeat.py measure
fi
