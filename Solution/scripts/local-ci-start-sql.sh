#!/usr/bin/env bash
# SQL service for GitHub-hosted Actions jobs. Every job has its own runner.
set -euo pipefail
set +x
umask 077
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]
case "$1" in
  integration-sql) database=JornadaE2E; connection_var=JORNADA_TEST_SQL_CONNECTION ;;
  dt10-evidence) database=JornadaSyntheticDev; connection_var=JORNADA_TEST_SQL_CONNECTION ;;
  harness-smoke) database=JornadaHarness; connection_var=ConnectionStrings__Jornada ;;
  rc-evidence|semiblind-sql-synthetic) database=; connection_var= ;;
  *) exit 2 ;;
esac
MSSQL_SA_PASSWORD="Ci9!$(openssl rand -hex 32)"
printf '::add-mask::%s\n' "$MSSQL_SA_PASSWORD"
printf '%s\n' "$MSSQL_SA_PASSWORD" >> "$RUNNER_TEMP/jornada-ci-sql-markers"
export MSSQL_SA_PASSWORD
cidfile="$RUNNER_TEMP/jornada-ci-sql.cid"
docker run --detach --rm --cidfile "$cidfile" --publish 127.0.0.1:1433:1433 \
  --env ACCEPT_EULA=Y --env MSSQL_PID=Developer --env MSSQL_SA_PASSWORD \
  mcr.microsoft.com/mssql/server:2022-CU26-ubuntu-22.04@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89 >/dev/null
cid=$(cat "$cidfile")
[[ "$cid" =~ ^[a-f0-9]{64}$ ]]
for ((i=0; i<60; i++)); do
  if docker exec "$cid" sh -c 'export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"; exec /opt/mssql-tools18/bin/sqlcmd -I -S 127.0.0.1 -l 2 -U sa -C -b -Q "SELECT 1"' >/dev/null 2>&1; then
    printf 'JORNADA_SQL_SA_PASSWORD=%s\n' "$MSSQL_SA_PASSWORD" >> "$GITHUB_ENV"
    if [[ "$1" == rc-evidence ]]; then
      printf 'JORNADA_RC_SQL_PASSWORD=%s\n' "$MSSQL_SA_PASSWORD" >> "$GITHUB_ENV"
    fi
    if [[ -n "$database" ]]; then
      conn="Server=localhost,1433;Database=$database;User Id=sa;Password=$MSSQL_SA_PASSWORD;TrustServerCertificate=true;Encrypt=false"
      printf '::add-mask::%s\n' "$conn"
      printf '%s=%s\n' "$connection_var" "$conn" >> "$GITHUB_ENV"
    fi
    exit 0
  fi
  sleep 2
done
echo 'SQL service did not become ready' >&2
exit 1
