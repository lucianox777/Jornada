# Linux disposable DEV runners. Each server is a direct child and session leader.
chain_groups=()
chain_ports=()
chain_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

chain_start() {
  local project="$1" log="$2"
  shift 2
  (cd "$project" && exec setsid "$@") >"$log" 2>&1 &
  chain_pid=$!
  chain_groups+=("$chain_pid")
}

chain_port_free() {
  python3 "$chain_dir/e2e-chain-listener.py" free "$1"
}

chain_listener() {
  python3 "$chain_dir/e2e-chain-listener.py" owner "$2" "$1"
}

chain_stop() {
  local group port failed=0
  for group in "${chain_groups[@]}"; do
    # Only signal session leaders launched by this shell and their own groups.
    kill -TERM -- "-$group" 2>/dev/null || true
  done
  for group in "${chain_groups[@]}"; do
    for _ in {1..40}; do
      if ! pgrep -g "$group" -r D,R,S,T,t,I >/dev/null; then break; fi
      sleep .1
    done
    if pgrep -g "$group" -r D,R,S,T,t,I >/dev/null; then kill -KILL -- "-$group" || failed=1; fi
    wait "$group" 2>/dev/null || true
    if pgrep -g "$group" -r D,R,S,T,t,I >/dev/null; then failed=1; fi
  done
  for port in "${chain_ports[@]}"; do chain_port_free "$port" || failed=1; done
  chain_groups=()
  return "$failed"
}

chain_database() {
  local phase="$1" container="$2" database="$3" port="$4" query mapping project
  [[ "$GITHUB_RUN_ID" =~ ^[0-9]+$ && "$GITHUB_RUN_ATTEMPT" =~ ^[0-9]+$ && "$port" =~ ^[0-9]+$ ]] || return 1
  query="IF DB_NAME() <> N'$database' OR NOT EXISTS (SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.EnvironmentProfile' AND CONVERT(nvarchar(32),value)=N'Development') THROW 52990,'E2E_CHAIN_DATABASE',1;"
  case "$phase" in
    http)
      project="jornada-e2e-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
      [[ "$container" == "$project-sql" && "$database" == JornadaE2E ]] || return 1
      [[ "$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project"}}' "$container")" == "$project" ]] || return 1
      [[ "$ConnectionStrings__Jornada" == "Server=localhost,$port;Database=JornadaE2E;"* ]] || return 1
      ;;
    full)
      [[ "$container" == "v9-probe-sql-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT" && "$JORNADA_V9_DEV_ATTEMPT" =~ ^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$ ]] || return 1
      [[ "$database" == "JornadaV9Dev_${JORNADA_V9_DEV_ATTEMPT//-/}" && "$ConnectionStrings__Jornada" == "Server=127.0.0.1,$port;Database=$database;"* ]] || return 1
      query+=" IF NOT EXISTS (SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.V9.DevAttempt' AND CONVERT(nvarchar(36),value)=N'$JORNADA_V9_DEV_ATTEMPT') THROW 52990,'E2E_CHAIN_ATTEMPT',1;"
      ;;
    *) return 1 ;;
  esac
  mapping="$(docker port "$container" 1433/tcp)" || return 1
  grep -Eq "^(127[.]0[.]0[.]1|0[.]0[.]0[.]0):$port$" <<<"$mapping" || return 1
  docker exec "$container" sh -c 'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -b -S localhost -C -U sa -d "$1" -Q "$2"' sh "$database" "$query" >/dev/null
}
