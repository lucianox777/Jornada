#!/usr/bin/env bash
# Client for the disposable, network-isolated SQL Server used by schema CI.
set -euo pipefail
exec docker exec --workdir "$GITHUB_WORKSPACE/Solution" "$(cat "$RUNNER_TEMP/schema-sql.cid")" \
  sh -c 'export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"; exec /opt/mssql-tools18/bin/sqlcmd -U sa "$@"' sqlcmd "$@"
