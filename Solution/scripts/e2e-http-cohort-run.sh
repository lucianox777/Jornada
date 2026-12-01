#!/usr/bin/env bash
set -euo pipefail
umask 077
python3 -c 'import os,sys;sys.path.insert(0,"scripts");from e2e_http_admission import admit_dispatch;admit_dispatch(os.environ)'
[[ "$(git rev-parse HEAD)" == "$GITHUB_SHA" ]]
source scripts/e2e-chain-isolation.sh
container="v9-probe-sql-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
chain_database full "$container" "$JORNADA_V9_DEV_ATTEMPT_DB" 1433
for port in 5088 5089 5098; do chain_port_free "$port"; done
chain_ports=(5098)
prior="$JORNADA_V9_E2E_PRIVATE_ROOT"
[[ -s "$prior/repeat-receipt.json" && -s "$prior/fixture/factual-receipt.json" ]]
root="$prior/http-cohort"
mkdir -m 700 "$root"
cp -r "$prior/selection" "$root/selection"
export JORNADA_V9_E2E_PRIVATE_ROOT="$root" Linkage__V9SelectionFile="$root/selection/selection.json"
old_db="$JORNADA_V9_DEV_ATTEMPT_DB"
export JORNADA_V9_DEV_ATTEMPT
JORNADA_V9_DEV_ATTEMPT="$(python3 -c 'import uuid;print(uuid.uuid4())')"
db="JornadaV9Dev_${JORNADA_V9_DEV_ATTEMPT//-/}"
export JORNADA_V9_DEV_ATTEMPT_DB="$db" Linkage__V9BlockingMaintenance__DevAttempt="$JORNADA_V9_DEV_ATTEMPT"
export ConnectionStrings__Jornada="${ConnectionStrings__Jornada/Database=$old_db;/Database=$db;}"
printf '::add-mask::%s\n' "$ConnectionStrings__Jornada"
driver() { python3 scripts/e2e-http-cohort-driver.py "$@"; }
driver generation
sql() { docker exec "$container" sh -c 'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -I -S localhost -U sa -C -b -d "$1" -Q "$2"' sh "$1" "$2"; }
run_sql() { docker exec "$container" sh -c 'cd /work/Solution && SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -I -S localhost -U sa -C -b -d "$1" -i "$2"' sh "$db" "$1"; }
{
  sql master "IF DB_ID(N'$db') IS NOT NULL THROW 52990,'E2E_ATTEMPT_REUSE',1; CREATE DATABASE [$db];"
  sql master "ALTER DATABASE [$db] SET ALLOW_SNAPSHOT_ISOLATION ON;"
  run_sql database/Jornada_Fase1_v3.70.sql
  run_sql database/migrations/20261113_V9_Operational_Frozen_Model_Conversion.sql
  run_sql database/migrations/20261124_V9_Blocking_Chave_Isolada.sql
  sql "$db" "EXEC sys.sp_addextendedproperty @name=N'Jornada.EnvironmentProfile',@value=N'Development'; EXEC sys.sp_addextendedproperty @name=N'Jornada.V9.DevAttempt',@value=N'$JORNADA_V9_DEV_ATTEMPT';"
} >"$root/schema.log" 2>&1
chain_database full "$container" "$db" 1433
cp "$prior/catalog.sql" "$root/catalog.sql"
cp scripts/v9-phase4-identity-census.sql "$root/scale-census.sql"
dotnet src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll --v9-dev-integral-http-10k catalog >"$root/catalog.log" 2>&1
export ASPNETCORE_URLS=http://127.0.0.1:5098
export BronzeStorage__Provider=FileSystem BronzeStorage__RootPath="$root/bronze" IngestionStaging__RootPath="$root/staging"
export SemiblindIdentitySearch__Enabled=false
trap 'result=$?; chain_stop || exit 32; exit "$result"' EXIT
chain_start "$PWD/src/Jornada.Api" "$root/api.log" dotnet bin/Release/net10.0/Jornada.Api.dll
api=$chain_pid
chain_start "$PWD/src/Jornada.Processor.Worker" "$root/processor.log" dotnet bin/Release/net10.0/Jornada.Processor.Worker.dll
ready=false
for _ in {1..120}; do
  if curl -fsS http://127.0.0.1:5098/health/ready -o /dev/null 2>/dev/null; then ready=true; break; fi
  sleep 1
done
[[ "$ready" == true ]] || { echo HTTP_COHORT_API_READINESS_FAILED; exit 1; }
chain_listener "$api" 5098
chain_database full "$container" "$db" 1433
python3 scripts/v9-e2e-1k-http.py cohort-ingest --root "$root/fixture"
cp "$root/fixture/http-lineage.json" "$root/http-lineage.json"
driver full
driver oracle
driver serving
chain_stop
trap - EXIT
printf '["%s","closed"]\n' "$JORNADA_V9_DEV_ATTEMPT" >"$root/chain-isolation.json"
driver receipt
