#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ "$GITHUB_ACTIONS" == true && "$RUNNER_ENVIRONMENT" == github-hosted ]]
[[ "$GITHUB_EVENT_NAME" == pull_request || ( "$GITHUB_EVENT_NAME" == push && "$GITHUB_REF" == refs/heads/master && "$GITHUB_REF_PROTECTED" == true ) ]]
[[ "$GITHUB_WORKFLOW" == 'Jornada V9 DEV 1k physical INCREMENTAL' && "$GITHUB_REPOSITORY" == 'lucianox777/Jornada' ]]
[[ "$GITHUB_ACTOR" == "$GITHUB_REPOSITORY_OWNER" && "$GITHUB_TRIGGERING_ACTOR" == "$GITHUB_REPOSITORY_OWNER" ]]
private="$JORNADA_V9_E2E_PRIVATE_ROOT/directed-preflight"
mkdir -m 700 "$private"
source scripts/e2e-chain-isolation.sh
chain_port_free 5094
chain_ports=(5094)
chain_database full "v9-probe-sql-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT" "$JORNADA_V9_DEV_ATTEMPT_DB" 1433
runner=src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll
dotnet "$runner" --v9-dev-full-1k catalog >"$private/catalog.log" 2>&1
dotnet "$runner" --v9-dev-incremental-queue install >"$private/install.log" 2>&1
export ASPNETCORE_URLS=http://127.0.0.1:5094 BronzeStorage__Provider=FileSystem
export BronzeStorage__RootPath="$private/bronze" IngestionStaging__RootPath="$private/staging"
export Processor__MaxProcessingAttempts=2 Processor__RetryBaseSeconds=1 Processor__RetryMaxSeconds=1
export Processor__PollingMilliseconds=100 SemiblindIdentitySearch__Enabled=false
trap 'result=$?; chain_stop || exit 32; exit "$result"' EXIT
chain_start "$PWD/src/Jornada.Api" "$private/api.log" dotnet bin/Release/net10.0/Jornada.Api.dll
api=$chain_pid
chain_start "$PWD/src/Jornada.Processor.Worker" "$private/processor.log" dotnet bin/Release/net10.0/Jornada.Processor.Worker.dll
for _ in {1..120}; do
  if curl --fail --silent --output "$private/ready.json" "$ASPNETCORE_URLS/health/ready"; then break; fi
  sleep 1
done
[[ -s "$private/ready.json" ]]
chain_listener "$api" 5094
python3 scripts/incremental_directed_fact.py "$private" 1 --recover-poison
cp "$private/directed-fact.json" "$RUNNER_TEMP/v9-e2e-1k-aggregate/directed-preflight.json"
