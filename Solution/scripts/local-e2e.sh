#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${JORNADA_LOCAL_ENV_FILE:-$ROOT/.env}"
EXAMPLE="$ROOT/.env.example"
API_URL="${JORNADA_E2E_API_URL:-http://127.0.0.1:5088}"
OUT="$ROOT/.local/e2e"
e2e_diagnostic_phase(){
  export JORNADA_E2E_PHASE="$1"
  if [[ "${JORNADA_E2E_DIAGNOSTICS:-false}" == true ]]; then printf 'E2E_HTTP_PHASE_V1|%s\n' "$1" >&2; fi
}
e2e_diagnostic_phase setup

need(){ command -v "$1" >/dev/null 2>&1 || { echo "ERRO: comando '$1' não encontrado." >&2; exit 2; }; }
for x in docker dotnet curl python3; do need "$x"; done
if [[ ! -f "$ENV_FILE" ]]; then
  [[ -z "${JORNADA_LOCAL_ENV_FILE:-}" ]] || { echo "ERRO: arquivo de ambiente explícito não existe." >&2; exit 2; }
  python3 "$ROOT/scripts/local_env_bootstrap.py" --check-docker-volume
fi
# shellcheck disable=SC1090
set -a; source "$ENV_FILE"; set +a
: "${JORNADA_SQL_SA_PASSWORD:?JORNADA_SQL_SA_PASSWORD não definido}"
PORT="${JORNADA_SQL_PORT:-14333}"; DB="JornadaE2E"
[[ -z "${JORNADA_SQL_DATABASE_OVERRIDE:-}" || "$JORNADA_SQL_DATABASE_OVERRIDE" == "$DB" ]] || { echo "ERRO: E2E só pode resetar JornadaE2E; perfil incompatível." >&2; exit 2; }
mkdir -p "$OUT"; rm -rf "$OUT/bronze" "$OUT/staging" "$OUT/packages"; mkdir -p "$OUT/bronze" "$OUT/staging" "$OUT/packages"

strict_chain="${JORNADA_E2E_CHAIN_ISOLATION:-false}"
if [[ "$strict_chain" == true ]]; then
  source "$ROOT/scripts/e2e-chain-isolation.sh"
  [[ "$API_URL" == http://127.0.0.1:5188 && "$JORNADA_SQL_CONTAINER_NAME" == "jornada-e2e-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT-sql" ]]
  chain_port_free 5188
  chain_ports=(5188)
fi
rm -f -- "$OUT/resultado-api-evidence.json"
e2e_diagnostic_phase database
JORNADA_SQL_DATABASE_OVERRIDE="$DB" "$ROOT/scripts/local-db.sh" reset >/dev/null
CONN="Server=localhost,$PORT;Database=$DB;User Id=sa;Password=$JORNADA_SQL_SA_PASSWORD;TrustServerCertificate=true;Encrypt=false"
export ConnectionStrings__Jornada="$CONN"
export ASPNETCORE_ENVIRONMENT=Development
export DOTNET_ENVIRONMENT=Development
export ASPNETCORE_URLS="$API_URL"
export BronzeStorage__Provider=FileSystem
export BronzeStorage__RootPath="$OUT/bronze"
export IngestionStaging__RootPath="$OUT/staging"
export Processor__PollingMilliseconds=100
rm -f -- "$OUT/semiblind-denials.json"
if [[ "${JORNADA_E2E_SEMIBLIND_DENIALS:-false}" == true ]]; then
  export SemiblindIdentitySearch__Enabled=false
fi

api_pid=''; worker_pid=''; resultado_pid=''; staged_sehab=''
cleanup(){
  # A configuração efetiva, mesmo DEV, não deve ser publicada no artefato E2E.
  [[ -z "$staged_sehab" ]] || rm -rf -- "$staged_sehab"
  if [[ "$strict_chain" == true ]]; then
    chain_stop || exit 32
  else
    if [[ -n "$resultado_pid" ]]; then
      kill "$resultado_pid" 2>/dev/null || true
      wait "$resultado_pid" 2>/dev/null || true
    fi
    [[ -z "$worker_pid" ]] || kill "$worker_pid" 2>/dev/null || true
    [[ -z "$api_pid" ]] || kill "$api_pid" 2>/dev/null || true
    wait "$worker_pid" 2>/dev/null || true; wait "$api_pid" 2>/dev/null || true
  fi
  # Raw IBGE synthetic ZIPs/truth never survive successful or failed harness cleanup.
  rm -rf -- "$OUT/ibge-1k" "$OUT/ibge-1k-v1"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# DEV sintético: o receptor usa somente fixtures externas de contrato para SEHAB,
# sem versionar esses schemas na configuração operacional do produto.
support_contracts="$ROOT/tests/fixtures/external-contracts/gestores/SEHAB"
sehab_contracts="$ROOT/config/contracts/gestores/SEHAB"
[[ -d "$support_contracts" ]] || { echo 'ERRO: contratos externos de teste não disponíveis.' >&2; exit 12; }
if [[ -e "$sehab_contracts" ]]; then
  diff -qr -- "$support_contracts" "$sehab_contracts" >/dev/null || { echo 'ERRO: cópia runtime SEHAB diverge da fixture externa.' >&2; exit 12; }
else
  cp -R -- "$support_contracts" "$sehab_contracts"
  staged_sehab="$sehab_contracts"
fi

e2e_diagnostic_phase build
# Compila uma vez para que API e Worker não disputem restore/build em paralelo.
# Em CI, os packages.lock.json vêm do job dependency-lock e o restore deve ser estritamente bloqueado.
if [[ "${JORNADA_E2E_LOCKED_RESTORE:-false}" == "true" ]]; then
  (cd "$ROOT" && dotnet restore Jornada.sln --locked-mode && dotnet build Jornada.sln --configuration Release --no-restore -warnaserror)
else
  (cd "$ROOT" && dotnet restore Jornada.sln --use-lock-file && python3 scripts/nuget-lock-gate.py --root . --summary .local/e2e/nuget-lock-summary.json && dotnet restore Jornada.sln --locked-mode && dotnet build Jornada.sln --configuration Release --no-restore -warnaserror)
fi
e2e_diagnostic_phase api
if [[ "$strict_chain" == true ]]; then
  chain_database http "$JORNADA_SQL_CONTAINER_NAME" "$DB" "$PORT"
  chain_start "$ROOT/src/Jornada.Api" "$OUT/api.log" dotnet bin/Release/net10.0/Jornada.Api.dll
  api_pid=$chain_pid
  chain_start "$ROOT/src/Jornada.Processor.Worker" "$OUT/processor.log" dotnet bin/Release/net10.0/Jornada.Processor.Worker.dll
  worker_pid=$chain_pid
else
  (cd "$ROOT" && dotnet run --no-build --configuration Release --no-launch-profile --project src/Jornada.Api >"$OUT/api.log" 2>&1) & api_pid=$!
  (cd "$ROOT" && dotnet run --no-build --configuration Release --project src/Jornada.Processor.Worker >"$OUT/processor.log" 2>&1) & worker_pid=$!
fi

for _ in $(seq 1 120); do
  code="$(curl -sS -o "$OUT/ready.json" -w '%{http_code}' "$API_URL/health/ready" || true)"
  [[ "$code" == 200 ]] && break
  sleep 1
done
[[ "${code:-}" == 200 ]] || { echo 'ERRO: API não ficou ready.' >&2; tail -100 "$OUT/api.log" >&2 || true; exit 3; }

if [[ "$strict_chain" == true ]]; then chain_listener "$api_pid" 5188; fi

# CI may use the actual Console HTTP ZIP path as E2E input, without changing
# legacy local harness behavior when the explicit flag is absent.
if [[ "${JORNADA_E2E_CONSOLE_ZIP:-false}" == "true" ]]; then
  package="$(JORNADA_E2E_BROWSER_INGESTION=true "$ROOT/.local/console-browser-venv/bin/python" "$ROOT/scripts/console-zip-e2e-source.py" \
    --fixture "$ROOT/tests/fixtures/ingestao/AA01_v2" \
    --output-dir "$OUT/packages" \
    --summary "$OUT/console-zip-source.json")"
  [[ -f "$OUT/console-zip-source.json" ]] || { echo 'ERRO: evidência de ZIP HTTP da Console ausente.' >&2; exit 13; }
else
  package="$(python3 "$ROOT/scripts/build-ingestion-fixture.py" --fixture "$ROOT/tests/fixtures/ingestao/AA01_v2" --gestor SEHAB --output-dir "$OUT/packages")"
fi
filename="$(basename "$package")"
access_key="$(python3 - "$ROOT/config/security/test-access-keys.json" SEHAB <<'PY'
import json,sys
entries=json.load(open(sys.argv[1],encoding='utf-8'))['credentials']
match=[x for x in entries if x.get('type')=='GESTOR' and x.get('gestorCodigo')==sys.argv[2]]
assert len(match)==1
print(match[0]['accessKey'])
PY
)"

# O curl recebe os mesmos argumentos em cada tentativa; o corpo usa o ZIP privado da execução.
quota_curl(){
  local report code retry wait total=0 attempt
  for attempt in 1 2 3 4; do
    report="$(curl -sS -w '%{http_code}:%header{retry-after}' "$@")" || return 1
    code="${report%%:*}"
    [[ "$attempt" != 1 || -z "${QUOTA_FIRST_CODE_FILE:-}" ]] || echo "$code" > "$QUOTA_FIRST_CODE_FILE"
    if [[ "$code" != 429 ]]; then printf '%s' "$code"; return 0; fi
    retry="${report#*:}"; retry="${retry:-60}"
    [[ "$retry" =~ ^[0-9]{1,9}$ ]] || break
    wait=$((10#$retry + 1 + RANDOM % 3))
    (( attempt < 4 && total + wait <= 180 )) || break
    sleep "$wait"
    total=$((total + wait))
  done
  printf '429'
}
post_delivery(){
  local idem="$1" body="$2" code_file="$3"
  quota_curl -o "$body" -X POST "$API_URL/api/v1/ingestao/entregas" \
    -H "X-Jornada-Gestor: SEHAB" -H "X-Jornada-Access-Key: $access_key" \
    -H "Idempotency-Key: $idem" -H 'Content-Type: application/zip' \
    -H "Content-Disposition: attachment; filename=$filename" --data-binary "@$package" > "$code_file"
}
json_get(){ python3 - "$1" "$2" <<'PY'
import json,sys
obj=json.load(open(sys.argv[1],encoding='utf-8'))
want=sys.argv[2].lower()
for k,v in obj.items():
    if k.lower()==want:
        print(v); break
else: raise SystemExit(f'campo {sys.argv[2]} ausente em {sys.argv[1]}')
PY
}
wait_processed(){
  local id="$1" out="$2" gestor="${3:-SEHAB}" key="${4:-$access_key}" status='' code=''
  local poll_seconds="${JORNADA_E2E_STATUS_POLL_SECONDS:-4}" deadline=$((SECONDS + 480))
  while (( SECONDS < deadline )); do
    code="$(quota_curl -o "$out" "$API_URL/api/v1/ingestao/entregas/$id" -H "X-Jornada-Gestor: $gestor" -H "X-Jornada-Access-Key: $key")" || return 1
    if [[ "$code" != 200 ]]; then
      echo "ERRO: consulta de status da Entrega $id retornou HTTP $code." >&2
      [[ -f "$out" ]] && cat "$out" >&2 || true
      return 1
    fi
    status="$(json_get "$out" status)"
    [[ "$status" == PROCESSADA ]] && return 0
    [[ "$status" == REJEITADA || "$status" == QUARENTENA ]] && { echo "ERRO: Entrega $id terminou $status" >&2; return 1; }
    sleep "$poll_seconds"
    poll_seconds=$((poll_seconds < 15 ? poll_seconds * 2 : 30))
  done
  echo "ERRO: timeout aguardando Entrega $id; último status=$status" >&2; return 1
}
compose_sql(){
  (cd "$ROOT" && SQLCMDPASSWORD="$JORNADA_SQL_SA_PASSWORD" docker compose --env-file "$ENV_FILE" exec -T -e SQLCMDPASSWORD sqlserver \
    /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -C -b -d "$DB" -W -h -1 -Q "$1") | tr -d '\r' | sed '/^[[:space:]]*$/d'
}
scalar(){ compose_sql "SET NOCOUNT ON; $1" | tail -1 | tr -d '[:space:]'; }
actual_aa01_hash="$(sha256sum "$ROOT/config/contracts/registros/AA01/v1/registro.schema.json" | awk '{print $1}')"
expected_aa01_hash="$(scalar "SELECT LOWER(CONVERT(varchar(64),trv.schema_registro_sha256,2)) FROM ref.tipo_registro tr JOIN ref.tipo_registro_versao trv ON trv.tipo_registro_id=tr.tipo_registro_id WHERE tr.codigo='AA01' AND trv.status='ATIVA';")"
echo "E2E CONTRACT DIGEST: AA01 source=$actual_aa01_hash catalog=$expected_aa01_hash"
actual_aa01_person_hash="$(sha256sum "$ROOT/config/contracts/registros/AA01/v1/pessoa.schema.json" | awk '{print $1}')"
expected_aa01_person_hash="$(scalar "SELECT LOWER(CONVERT(varchar(64),trv.schema_pessoa_sha256,2)) FROM ref.tipo_registro tr JOIN ref.tipo_registro_versao trv ON trv.tipo_registro_id=tr.tipo_registro_id WHERE tr.codigo='AA01' AND trv.status='ATIVA';")"
echo "E2E PERSON CONTRACT DIGEST: AA01 source=$actual_aa01_person_hash catalog=$expected_aa01_person_hash"
[[ -n "$expected_aa01_person_hash" && "$actual_aa01_person_hash" == "$expected_aa01_person_hash" ]] || { echo 'ERRO: digest de pessoa AA01 diverge entre arquivo e catálogo antes do Processor.' >&2; exit 11; }
[[ -n "$expected_aa01_hash" && "$actual_aa01_hash" == "$expected_aa01_hash" ]] || { echo 'ERRO: digest AA01 diverge entre arquivo e catálogo antes do Processor.' >&2; exit 10; }
active_sehab_person_schema_ref="$(scalar "SELECT gpv.pessoa_schema_ref FROM ref.gestor g JOIN ref.gestor_pessoa_versao gpv ON gpv.gestor_id=g.gestor_id WHERE g.codigo='SEHAB' AND gpv.status='ATIVA';")"
[[ -n "$active_sehab_person_schema_ref" && -f "$ROOT/$active_sehab_person_schema_ref" ]] || { echo "ERRO: schema cadastral SEHAB ativo não encontrado: $active_sehab_person_schema_ref" >&2; exit 12; }
actual_sehab_person_hash="$(sha256sum "$ROOT/$active_sehab_person_schema_ref" | awk '{print $1}')"
expected_sehab_person_hash="$(scalar "SELECT LOWER(CONVERT(varchar(64),gpv.pessoa_schema_sha256,2)) FROM ref.gestor g JOIN ref.gestor_pessoa_versao gpv ON gpv.gestor_id=g.gestor_id WHERE g.codigo='SEHAB' AND gpv.status='ATIVA';")"
echo "E2E GESTOR PERSON CONTRACT DIGEST: SEHAB schema=$active_sehab_person_schema_ref source=$actual_sehab_person_hash catalog=$expected_sehab_person_hash"
[[ -n "$expected_sehab_person_hash" && "$actual_sehab_person_hash" == "$expected_sehab_person_hash" ]] || { echo 'ERRO: digest cadastral SEHAB diverge entre arquivo e catálogo antes do Processor.' >&2; exit 12; }


e2e_diagnostic_phase authorization
# Negativas Gate 6: nenhuma requisição recusada cria Entrega ou arquivo Staging.
benefit_access_key="$(python3 - "$ROOT/config/security/test-access-keys.json" <<'PY'
import json,sys
entries=json.load(open(sys.argv[1],encoding='utf-8'))['credentials']
matches=[c for c in entries if c.get('type')=='BENEFICIO' and c.get('gestorCodigo')=='SEHAB' and c.get('tipoCodigo')=='AA01']
assert len(matches)==1 and 'jornada.ingestao.write' not in matches[0].get('scopes',[])
print(matches[0]['accessKey'])
PY
)"
read -r corr_missing corr_scope corr_checksum < <(python3 - <<'PY'
import uuid
print(' '.join(str(uuid.uuid4()) for _ in range(3)))
PY
)
missing_code="$(curl -sS -o "$OUT/negative-missing-auth.json" -w '%{http_code}' -X POST "$API_URL/api/v1/ingestao/entregas" \
 -H "X-Correlation-Id: $corr_missing" -H 'Idempotency-Key: gate06-deny-missing' \
 -H 'Content-Type: application/zip' -H "Content-Disposition: attachment; filename=$filename" \
 --data-binary "@$package")"
[[ "$missing_code" == 401 ]] || { echo "ERRO: ingestão sem credencial devolveu $missing_code, esperado 401." >&2; exit 22; }
scope_code="$(curl -sS -o "$OUT/negative-no-write-scope.json" -w '%{http_code}' -X POST "$API_URL/api/v1/ingestao/entregas" \
 -H "X-Correlation-Id: $corr_scope" -H 'X-Jornada-Beneficio: AA01' \
 -H "X-Jornada-Access-Key: $benefit_access_key" -H 'Idempotency-Key: gate06-deny-scope' \
 -H 'Content-Type: application/zip' -H "Content-Disposition: attachment; filename=$filename" \
 --data-binary "@$package")"
[[ "$scope_code" == 403 ]] || { echo "ERRO: credencial sem ingestao.write devolveu $scope_code, esperado 403." >&2; exit 22; }
bad_sha="$(printf '%064d' 0)"
bad_filename="ENTREGA_SEHAB_SEHAB_v2_"$bad_sha".zip"
checksum_code="$(curl -sS -o "$OUT/negative-invalid-hash.json" -w '%{http_code}' -X POST "$API_URL/api/v1/ingestao/entregas" \
 -H "X-Correlation-Id: $corr_checksum" -H 'X-Jornada-Gestor: SEHAB' \
 -H "X-Jornada-Access-Key: $access_key" -H 'Idempotency-Key: gate06-deny-checksum' \
 -H 'Content-Type: application/zip' -H "Content-Disposition: attachment; filename=$bad_filename" \
 --data-binary "@$package")"
[[ "$checksum_code" == 400 ]] || { echo "ERRO: SHA-256 nominal adulterado devolveu $checksum_code, esperado 400." >&2; exit 22; }

# #1854: valida somente as negativas reais de acesso da busca semicega DEV.
if [[ "${JORNADA_E2E_SEMIBLIND_DENIALS:-false}" == true ]]; then
  semiblind_route='/api/v1/identidade/candidatos'
  check_semiblind_denial(){
    local scenario="$1" expected="$2" correlation observed audited
    shift 2
    correlation="$(python3 -c 'import uuid; print(uuid.uuid4())')" || return 1
    observed="$(curl -sS --max-time 30 -o /dev/null -w '%{http_code}:%{size_download}' \
      "$API_URL$semiblind_route" -H 'Content-Type: application/json' \
      -H "X-Correlation-Id: $correlation" "$@" --data '{}')" || return 1
    [[ "$observed" == "$expected:0" ]] || {
      echo "ERRO: busca semicega ($scenario) retornou status:bytes=$observed; esperado $expected:0." >&2; return 1;
    }
    # O middleware persiste no finally. Aguarde o commit caso o HTTP já tenha terminado.
    audited="$(scalar "
      DECLARE @deadline datetime2 = DATEADD(second, 10, SYSUTCDATETIME());
      WHILE NOT EXISTS (SELECT 1 FROM controle.api_evento WHERE correlation_id='$correlation')
            AND SYSUTCDATETIME() < @deadline
        WAITFOR DELAY '00:00:00.250';
      SELECT CASE WHEN COUNT(*)=1 AND MAX(CASE WHEN rota='$semiblind_route' AND metodo='POST'
             AND status_http=$expected AND pessoa_uuid IS NULL THEN 1 ELSE 0 END)=1 THEN 1 ELSE 0 END
      FROM controle.api_evento WHERE correlation_id='$correlation';")" || return 1
    [[ "$audited" == 1 ]] || {
      echo "ERRO: auditoria da busca semicega incompatível ($scenario)." >&2; return 1;
    }
    echo "$correlation"
  }
  corr_no_key="$(check_semiblind_denial missing_auth 401)"
  corr_no_scope="$(check_semiblind_denial missing_scope 403 \
    -H 'X-Jornada-Beneficio: AA01' -H "X-Jornada-Access-Key: $benefit_access_key")"
  corr_disabled="$(check_semiblind_denial disabled 503 \
    -H 'X-Jornada-Gestor: SEHAB' -H "X-Jornada-Access-Key: $access_key")"
  semiblind_sha="$(git -C "$ROOT" rev-parse --verify HEAD)"
  python3 - "$OUT/semiblind-denials.json" "$semiblind_sha" "$corr_no_key" "$corr_no_scope" "$corr_disabled" "$api_pid" <<'PYTHON'
import json
import sys
from pathlib import Path

path, sha, *correlations, api_pid = sys.argv[1:]
# Read only the activation flag into the receipt. The process environment contains secrets.
flag = b"SemiblindIdentitySearch__Enabled=false"
if flag not in Path(f"/proc/{api_pid}/environ").read_bytes().split(b"\0"):
    raise SystemExit("SEMIBLIND_DISABLED_SETTING_UNVERIFIED")
cases = zip(("missing_auth", "missing_scope", "disabled"), (401, 403, 503), correlations)
receipt = {
    "scope": "SEMIBLIND_DEV_ACCESS_DENIALS",
    "processEnabled": False,
    "sha": sha,
    "cases": [
        {"case": name, "httpStatus": status, "responseBytes": 0, "auditEvents": 1, "correlationId": correlation}
        for name, status, correlation in cases
    ],
}
Path(path).write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
PYTHON
fi

# Auditoria central, sem copiar access keys aos artefatos.
for row in "$corr_missing:401:missing" "$corr_scope:403:scope" "$corr_checksum:400:checksum"; do
 IFS=: read -r correlation status case_name <<< "$row"
 count="$(scalar "SELECT COUNT(*) FROM controle.api_evento WHERE correlation_id='$correlation' AND rota='/api/v1/ingestao/entregas' AND metodo='POST' AND status_http=$status;")"
 [[ "$count" == 1 ]] || { echo "ERRO: auditoria $case_name não possui 1 evento ($count)." >&2; exit 23; }
done
[[ "$(scalar "SELECT COUNT(*) FROM ingestao.entrega WHERE idempotency_key LIKE 'gate06-deny-%';")" == 0 ]] || {
 echo 'ERRO: POST recusado criou Entrega.' >&2; exit 23;
}
[[ "$(find "$OUT/staging" -type f | wc -l | tr -d '[:space:]')" == 0 ]] || {
 echo 'ERRO: POST recusado deixou Staging residual.' >&2; exit 23;
}
for denied in "$OUT/negative-missing-auth.json" "$OUT/negative-no-write-scope.json" "$OUT/negative-invalid-hash.json"; do
 if grep -Eqi '70819234532|Maria da Silva|Ana de Souza' "$denied"; then
  echo 'ERRO: rejeição expôs dados pessoais do fixture sintético.' >&2; exit 23;
 fi
done
python3 - "$OUT/negative-security-evidence.json" "$corr_missing" "$corr_scope" "$corr_checksum" <<'PY'
import json,sys
with open(sys.argv[1],'w',encoding='utf-8') as output:
  json.dump({'status':'PASS','testData':'SYNTHETIC','createdDeliveries':0,
             'stagingResidualFiles':0,'controls':[
               {'case':case,'httpStatus':status,'auditEvents':1,'correlationId':correlation}
               for case,status,correlation in zip(
                 ['missing_access_key','credential_without_ingestion_scope','invalid_filename_sha256'],
                 [401,403,400],sys.argv[2:])]},output,ensure_ascii=False,indent=2)
PY
echo 'GATE06 NEGATIVE HTTP/AUDIT: PASS (401, 403, 400; no delivery or staging residue).'

if [[ "${JORNADA_E2E_CONSOLE_ZIP:-false}" == "true" ]]; then
  python3 - "$OUT/console-zip-source.json" "$OUT/post1.json" <<'PY'
import json,sys
evidence=json.load(open(sys.argv[1],encoding='utf-8'))
assert evidence.get('browserIngestion',{}).get('status')=='PASS', 'Chromium ingestion not proven'
json.dump({'entregaId':evidence['browserIngestion']['entregaId']},open(sys.argv[2],'w',encoding='utf-8'))
PY
  echo 202 > "$OUT/post1.code"
else
  post_delivery 'local-e2e-001' "$OUT/post1.json" "$OUT/post1.code"
fi
[[ "$(cat "$OUT/post1.code")" == 202 ]] || { echo "ERRO: POST inicial não retornou 202" >&2; cat "$OUT/post1.json" >&2; exit 4; }
id1="$(json_get "$OUT/post1.json" entregaId)"
if [[ "${JORNADA_E2E_CONSOLE_ZIP:-false}" == "true" ]]; then
  # TC-06: the same ZIP+key was already sent TWICE by Chromium's "Enviar
  # arquivo" button; a third, direct POST with same ZIP/key must
  # resolve to the SAME Entrega. This must be a real HTTP call rather
  # than a synthetic receipt copied from the browser report.
  post_delivery 'local-e2e-001' "$OUT/post1-ui-replay.json" "$OUT/post1-ui-replay.code"
  [[ "$(cat "$OUT/post1-ui-replay.code")" == 202 ]] || {
    echo 'ERRO: replay direto da Entrega iniciada pelo navegador falhou.' >&2
    exit 26
  }
  replay_id="$(json_get "$OUT/post1-ui-replay.json" entregaId)"
  [[ "$replay_id" == "$id1" ]] || {
    echo 'ERRO: replay direto duplicou Entrega iniciada pelo navegador.' >&2
    exit 26
  }
  python3 - "$OUT/console-zip-source.json" "$id1" <<'PY'
import json,sys
report=json.load(open(sys.argv[1],encoding='utf-8'))
ingest=report.get('browserIngestion') or {}
runs=ingest.get('runIds') or []
assert ingest.get('status')=='PASS' and ingest.get('attempts')==2, 'Browser did not finish two UI ingestion attempts'
assert len(runs)==2 and runs[0]!=runs[1], 'Browser ingestion retry reused a Console run ID'
assert ingest.get('browserRetrySameDelivery') is True, 'Browser replay did not preserve the Entrega ID'
assert ingest.get('entregaId')==sys.argv[2], 'Console UI receipt differs from direct idempotent API receipt'
print('CONSOLE BROWSER IDEMPOTENCY: PASS (2 browser sends, 1 direct replay, same Entrega ID).')
PY
fi
wait_processed "$id1" "$OUT/status1.json"

# Mesma Idempotency-Key + mesmos bytes deve devolver a mesma Entrega e não duplicar a borda.
post_delivery 'local-e2e-001' "$OUT/post-idempotent.json" "$OUT/post-idempotent.code"
[[ "$(cat "$OUT/post-idempotent.code")" == 202 ]] || exit 5
id_same="$(json_get "$OUT/post-idempotent.json" entregaId)"
[[ "$id_same" == "$id1" ]] || { echo 'ERRO: mesma Idempotency-Key criou outra Entrega.' >&2; exit 5; }
[[ "$(scalar "SELECT COUNT(*) FROM ingestao.entrega WHERE idempotency_key='local-e2e-001';")" == 1 ]] || { echo 'ERRO: borda idempotente duplicou Entrega.' >&2; exit 5; }

# Evidência das camadas após o caminho HTTP -> Bronze -> Processor -> Silver -> Gold -> Serving.
[[ "$(scalar "SELECT COUNT(*) FROM bronze.entrega_arquivo WHERE entrega_id='$id1';")" == 1 ]] || { echo 'ERRO: Bronze não materializada.' >&2; exit 6; }
[[ "$(scalar "SELECT COUNT(*) FROM silver.pessoa_observacao po JOIN ingestao.lote l ON l.lote_id=po.lote_id WHERE l.entrega_id='$id1';")" == 1 ]] || { echo 'ERRO: Silver não materializada.' >&2; exit 6; }
[[ "$(scalar "SELECT COUNT(*) FROM gold.pessoa WHERE cpf='70819234532';")" == 1 ]] || { echo 'ERRO: Gold Pessoa ausente.' >&2; exit 6; }
[[ "$(scalar "SELECT COUNT(*) FROM serving.v_beneficios_concedidos_pessoa WHERE codigo_registro_origem='E2E-AA01-2026-000001';")" == 1 ]] || { echo 'ERRO: Serving factual ausente.' >&2; exit 6; }

curl -sS -o "$OUT/resolve.json" -w '%{http_code}' -X POST "$API_URL/api/v1/identidade/resolver" \
  -H 'Content-Type: application/json' -H 'X-Jornada-Gestor: SEHAB' -H "X-Jornada-Access-Key: $access_key" \
  --data '{"cpf":"70819234532"}' > "$OUT/resolve.code"
[[ "$(cat "$OUT/resolve.code")" == 200 ]] || { echo 'ERRO: resolver API falhou.' >&2; exit 7; }
pessoa_uuid="$(json_get "$OUT/resolve.json" pessoaUuid)"
[[ -n "$pessoa_uuid" && "$pessoa_uuid" != None ]] || { echo 'ERRO: resolver não retornou UUID.' >&2; exit 7; }
curl -sS -o "$OUT/person.json" -w '%{http_code}' "$API_URL/api/v1/pessoas/$pessoa_uuid" -H 'X-Jornada-Gestor: SEHAB' -H "X-Jornada-Access-Key: $access_key" > "$OUT/person.code"
[[ "$(cat "$OUT/person.code")" == 200 ]] || { echo 'ERRO: retorno da Pessoa pela API falhou.' >&2; exit 7; }
curl -sS -o "$OUT/records.json" -w '%{http_code}' "$API_URL/api/v1/pessoas/$pessoa_uuid/registros" -H 'X-Jornada-Gestor: SEHAB' -H "X-Jornada-Access-Key: $access_key" > "$OUT/records.code"
[[ "$(cat "$OUT/records.code")" == 200 ]] || { echo 'ERRO: retorno genérico de Registros pela API falhou.' >&2; exit 7; }
grep -q '"codigo":"AA01"' "$OUT/records.json" || { echo 'ERRO: tipo AA01 esperado não voltou na projeção genérica.' >&2; exit 7; }
curl -sS -o "$OUT/benefits.json" -w '%{http_code}' "$API_URL/api/v1/pessoas/$pessoa_uuid/beneficios-concedidos" -H 'X-Jornada-Gestor: SEHAB' -H "X-Jornada-Access-Key: $access_key" > "$OUT/benefits.code"
[[ "$(cat "$OUT/benefits.code")" == 200 ]] || { echo 'ERRO: retorno especializado de Benefícios Concedidos falhou.' >&2; exit 7; }
grep -q 'E2E-AA01-2026-000001' "$OUT/benefits.json" || { echo 'ERRO: codigoRegistroOrigem esperado não voltou na projeção especializada.' >&2; exit 7; }

# D8 vincula outra chave ao recibo original, mesmo depois do processamento.
post_delivery 'local-e2e-002' "$OUT/post-d8.json" "$OUT/post-d8.code"
[[ "$(cat "$OUT/post-d8.code")" == 202 && "$(json_get "$OUT/post-d8.json" entregaId)" == "$id1" ]] || exit 8
[[ "$(json_get "$OUT/post-d8.json" status)" == PROCESSADA ]] || exit 8
[[ "$(scalar "SELECT COUNT(*) FROM ingestao.lote WHERE entrega_id='$id1';")" == 1 ]] || exit 8
# Um segundo envelope mantém todos os itens de negócio e exercita a retransmissão factual.
retransmission_package="$(python3 "$ROOT/scripts/e2e-item-retransmission-zip.py" "$package")"
retransmission_name="$(basename "$retransmission_package")"
package="$retransmission_package" filename="$retransmission_name" post_delivery 'local-e2e-itens' "$OUT/post2.json" "$OUT/post2.code"
[[ "$(cat "$OUT/post2.code")" == 202 ]] || exit 8
id2="$(json_get "$OUT/post2.json" entregaId)"; [[ "$id2" != "$id1" ]] || exit 8
wait_processed "$id2" "$OUT/status2.json"
retrans="$(scalar "SELECT COUNT(*) FROM ingestao.item_processado ip JOIN ingestao.lote l ON l.lote_id=ip.lote_id WHERE l.entrega_id='$id2' AND ip.resultado='RETRANSMITIDO';")"
fact_retrans="$(scalar "SELECT COUNT(*) FROM ingestao.item_processado ip JOIN ingestao.lote l ON l.lote_id=ip.lote_id WHERE l.entrega_id='$id2' AND ip.classe_item='REGISTRO' AND ip.codigo_origem='E2E-AA01-2026-000001' AND ip.resultado='RETRANSMITIDO';")"
[[ "$fact_retrans" == 1 ]] || { echo "ERRO: fato com chave persistente não foi reconhecido como retransmissão; fatos=$fact_retrans" >&2; exit 8; }
if [[ "${JORNADA_E2E_RESULTADO_API:-false}" == "true" ]]; then
  # Kestrel seleciona a porta. A origem vem do log deste processo, sem reutilizar um host preexistente.
  project="$ROOT/src/Jornada.Resultado.Api"
  if [[ "$strict_chain" == true ]]; then
    chain_start "$project" "$OUT/resultado-api.log" env ASPNETCORE_URLS=http://127.0.0.1:0 JornadaApiBaseUrl="$API_URL" dotnet bin/Release/net10.0/Jornada.Resultado.Api.dll
    resultado_pid=$chain_pid
  else
    (cd "$project" && exec env ASPNETCORE_URLS=http://127.0.0.1:0 JornadaApiBaseUrl="$API_URL" \
      dotnet bin/Release/net10.0/Jornada.Resultado.Api.dll) > "$OUT/resultado-api.log" 2>&1 &
    resultado_pid=$!
  fi
  resultado_url=''
  for _ in $(seq 1 60); do
    kill -0 "$resultado_pid" 2>/dev/null || { echo 'ERRO: Resultado.Api encerrou ao iniciar.' >&2; exit 31; }
    resultado_url="$(sed -nE 's/.*Now listening on: (http:\/\/127\.0\.0\.1:[0-9]+).*/\1/p' "$OUT/resultado-api.log" | head -1)"
    [[ -n "$resultado_url" ]] && break
    sleep 1
  done
  [[ -n "$resultado_url" ]] || { echo 'ERRO: Resultado.Api não abriu porta local.' >&2; exit 31; }
  if [[ "$strict_chain" == true ]]; then
    chain_ports+=("${resultado_url##*:}")
    chain_listener "$resultado_pid" "${resultado_url##*:}"
  fi
  # O probe recebe o arquivo concreto e mede os próprios bytes (SHA-256 + comprimento).
  python3 "$ROOT/scripts/e2e-resultado-entrega.py" "$resultado_url" "$retransmission_name" "$id2" "$OUT/resultado-api-evidence.json" "$retransmission_package"
fi
person_retrans="$(scalar "SELECT COUNT(*) FROM ingestao.item_processado ip JOIN ingestao.lote l ON l.lote_id=ip.lote_id JOIN silver.pessoa_origem o ON o.pessoa_origem_id=ip.pessoa_origem_id WHERE l.entrega_id='$id2' AND ip.classe_item='PESSOA' AND o.codigo_pessoa_origem='FONTE-ENG-AA01-0001' AND ip.resultado='RETRANSMITIDO';")"
[[ "$person_retrans" == 1 && "$retrans" == 2 ]] || { echo "ERRO: esperados a pessoa da origem persistente e o fato retransmitidos; pessoas=$person_retrans itens=$retrans." >&2; exit 8; }
[[ "$(scalar "SELECT COUNT(*) FROM gold.beneficio_concedido WHERE codigo_registro_origem='E2E-AA01-2026-000001' AND status_analitico='VIGENTE';")" == 1 ]] || { echo 'ERRO: retransmissão duplicou a versão Gold vigente.' >&2; exit 8; }

python3 - "$OUT/evidence.json" "$id1" "$id2" "$pessoa_uuid" "$retrans" <<'PY'
import json,sys,datetime
json.dump({
 'status':'OK','generatedAtUtc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'firstEntregaId':sys.argv[2],'retransmissionEntregaId':sys.argv[3],'pessoaUuid':sys.argv[4],
 'idempotencyKeyReplaySameEntrega':True,'sameManagerShaReplaySameEntrega':True,'retransmittedItems':int(sys.argv[5]),
 'layers':['HTTP','Bronze','Processor','Silver','Gold','Serving','HTTP-return']
},open(sys.argv[1],'w',encoding='utf-8'),ensure_ascii=False,indent=2)
PY
cat "$OUT/evidence.json"

# T0.1c: a Console não deve exigir fatos para aceitar uma Pessoa.
# Este teste somente roda no E2E de CI descartável explicitamente habilitado;
# a execução local tradicional continua sem este estágio adicional.
if [[ "${JORNADA_E2E_CONSOLE_ZIP:-false}" == "true" ]]; then
  only_fixture="$ROOT/tests/fixtures/ingestao/AA01_SEM_FATOS_v2"
  only_package="$(python3 "$ROOT/scripts/console-zip-e2e-source.py" \
    --fixture "$only_fixture" \
    --output-dir "$OUT/packages" \
    --summary "$OUT/console-person-only-zip-source.json")"
  only_name="$(basename "$only_package")"
  only_sha="$(sha256sum "$only_package" | awk '{print $1}')"
  [[ "$only_name" == *"_${only_sha}.zip" ]] || { echo 'ERRO: ZIP Pessoa-only sem SHA-256 de conteúdo.' >&2; exit 26; }

  # TC-06 negative: same idempotency key from the successful Console upload,
  # but a DIFFERENT, valid ZIP generated by the Console must be HTTP 409.
  # A conflict cannot create a new Entrega or a Bronze reference in SQL.
  [[ "$(sha256sum "$package" | awk '{print $1}')" != "$only_sha" ]] || {
    echo 'ERRO: fixture de conflito possui bytes iguais ao ZIP inicial.' >&2
    exit 28
  }
  conflict_code="$(curl -sS -o "$OUT/console-idempotency-conflict-response.json" -w '%{http_code}' \
    -X POST "$API_URL/api/v1/ingestao/entregas" \
    -H 'X-Jornada-Gestor: SEHAB' -H "X-Jornada-Access-Key: $access_key" \
    -H 'Idempotency-Key: local-e2e-001' \
    -H 'Content-Type: application/zip' \
    -H "Content-Disposition: attachment; filename=$only_name" \
    --data-binary "@$only_package")"
  [[ "$conflict_code" == 409 ]] || {
    echo "ERRO: mesmo Idempotency-Key com ZIP diferente retornou HTTP $conflict_code, esperado 409." >&2
    exit 28
  }
  python3 - "$OUT/console-idempotency-conflict-response.json" <<'PY'
import json,sys
response=json.load(open(sys.argv[1],encoding='utf-8'))
error=response.get('erro','') if isinstance(response,dict) else ''
assert 'Idempotency-Key' in error and 'diferente' in error, '409 did not explain conflicting Idempotency-Key'
assert 'entregaId' not in response, '409 response leaked an accepted delivery receipt'
PY
  conflict_rows="$(scalar "SELECT COUNT(*) FROM ingestao.entrega WHERE idempotency_key='local-e2e-001';")"
  original_id="$(scalar "SELECT CONVERT(varchar(36),entrega_id) FROM ingestao.entrega WHERE idempotency_key='local-e2e-001';")"
  conflict_bronze="$(scalar "SELECT COUNT(*) FROM bronze.entrega_arquivo WHERE payload_sha256='$only_sha';")"
  [[ "$conflict_rows" == 1 && "${original_id,,}" == "${id1,,}" && "$conflict_bronze" == 0 ]] || {
    echo 'ERRO: conflito de idempotência alterou Entrega/objeto Bronze lógico.' >&2
    exit 28
  }
  [[ "$(find "$OUT/staging" -type f | wc -l | tr -d '[:space:]')" == 0 ]] || {
    echo 'ERRO: conflito de idempotência deixou Staging residual.' >&2
    exit 28
  }
  python3 - "$OUT/console-idempotency-conflict-evidence.json" "$id1" "$only_sha" "$conflict_rows" "$conflict_bronze" <<'PY'
import json,sys
with open(sys.argv[1],'w',encoding='utf-8') as out:
    json.dump({'status':'PASS','testData':'SYNTHETIC',
               'case':'same_idempotency_key_different_console_zip',
               'httpStatus':409,'originalEntregaId':sys.argv[2],
               'rejectedZipSha256':sys.argv[3],
               'matchingDeliveryRows':int(sys.argv[4]),
               'matchingBronzeRowsForRejectedSha':int(sys.argv[5]),
               'stagingResidualFiles':0},out,ensure_ascii=False,indent=2)
PY
  echo 'CONSOLE IDEMPOTENCY CONFLICT: PASS (HTTP 409; original Entrega preserved, no Bronze metadata).'

  only_http="$(curl -sS -o "$OUT/console-person-only-post.json" -w '%{http_code}' \
    -X POST "$API_URL/api/v1/ingestao/entregas" \
    -H 'X-Jornada-Gestor: SEHAB' -H "X-Jornada-Access-Key: $access_key" \
    -H 'Idempotency-Key: local-e2e-console-person-only' \
    -H 'Content-Type: application/zip' \
    -H "Content-Disposition: attachment; filename=$only_name" \
    --data-binary "@$only_package")"
  [[ "$only_http" == 202 ]] || {
    echo "ERRO: API recusou ZIP Pessoa-only da Console: HTTP $only_http" >&2
    cat "$OUT/console-person-only-post.json" >&2
    exit 26
  }
  only_id="$(json_get "$OUT/console-person-only-post.json" entregaId)"
  wait_processed "$only_id" "$OUT/console-person-only-status.json"
  only_bronze="$(scalar "SELECT COUNT(*) FROM bronze.entrega_arquivo WHERE entrega_id='$only_id';")"
  only_silver="$(scalar "SELECT COUNT(*) FROM silver.pessoa_observacao po JOIN ingestao.lote l ON l.lote_id=po.lote_id WHERE l.entrega_id='$only_id';")"
  only_facts="$(scalar "SELECT COUNT(*) FROM silver.registro_observacao ro JOIN ingestao.lote l ON l.lote_id=ro.lote_id WHERE l.entrega_id='$only_id';")"
  only_gold="$(scalar "SELECT COUNT(*) FROM gold.pessoa WHERE cpf='11144477735';")"
  [[ "$only_bronze" == 1 && "$only_silver" == 1 && "$only_facts" == 0 && "$only_gold" == 1 ]] || {
    echo "ERRO: Pessoa-only Bronze=$only_bronze Silver=$only_silver Fatos=$only_facts Gold=$only_gold" >&2
    exit 27
  }
  python3 - "$OUT/console-person-only-evidence.json" "$only_id" "$only_sha" "$only_bronze" "$only_silver" "$only_facts" "$only_gold" <<'PY'
import json,sys
with open(sys.argv[1],'w',encoding='utf-8') as stream:
    json.dump({
        'status':'PASS','testData':'SYNTHETIC','fixture':'AA01_SEM_FATOS_v2',
        'source':'Console HTTP ZIP','receiptEntregaId':sys.argv[2],
        'zipSha256':sys.argv[3],'zipEntries':['manifest.json','pessoas.jsonl','registros.jsonl'],
        'lastZipEntryBytes':0,'bronzeFiles':int(sys.argv[4]),
        'silverPersons':int(sys.argv[5]),'silverRecords':int(sys.argv[6]),
        'goldPersonsForSyntheticCpf':int(sys.argv[7]),
        'path':['Console HTTP','ZIP','API','Bronze','Processor','Silver','Gold']
    },stream,ensure_ascii=False,indent=2)
PY
  echo 'CONSOLE PESSOA-ONLY E2E: PASS (Bronze=1, Silver=1, fatos=0, Gold=1).'
fi

# Gate 6: ensaio HTTP/SQL isolado dos demais Gestores, com o contrato Pessoa corrente
# preservado no receptor e chaves exclusivamente DEV.
for gestor in SMADS SMDET SMS; do
  case "$gestor" in
    SMADS) fixture="CRA1_v2"; expected_registros=1 ;;
    SMDET) fixture="CADASTRO_SMDET_v2"; expected_registros=0 ;;
    SMS) fixture="CADASTRO_SMS_v2"; expected_registros=0 ;;
  esac
  root_fixture="$ROOT/tests/fixtures/ingestao/$fixture"
  test -d "$root_fixture" || { echo "ERRO: fixture DEV ausente $fixture" >&2; exit 22; }
  manager_package="$(python3 "$ROOT/scripts/build-ingestion-fixture.py" \
    --fixture "$root_fixture" --gestor "$gestor" --output-dir "$OUT/packages")"
  manager_name="$(basename "$manager_package")"
  manager_sha="$(sha256sum "$manager_package" | awk '{print $1}')"
  manager_key="$(python3 - "$ROOT/config/security/test-access-keys.json" "$gestor" <<'PY'
import json,sys
entries=json.load(open(sys.argv[1],encoding='utf-8'))['credentials']
match=[x for x in entries if x.get('type')=='GESTOR' and x.get('gestorCodigo')==sys.argv[2]]
assert len(match)==1
print(match[0]['accessKey'])
PY
)"
  manager_response="$OUT/other-$gestor-receipt.json"
  manager_http="$(curl -sS -o "$manager_response" -w '%{http_code}' \
    -X POST "$API_URL/api/v1/ingestao/entregas" \
    -H "X-Jornada-Gestor: $gestor" -H "X-Jornada-Access-Key: $manager_key" \
    -H "Idempotency-Key: gate06-$gestor-$manager_sha" \
    -H 'Content-Type: application/zip' \
    -H "Content-Disposition: attachment; filename=$manager_name" \
    --data-binary "@$manager_package")"
  [[ "$manager_http" == 202 ]] || {
    echo "ERRO: $gestor recebimento HTTP=$manager_http" >&2
    cat "$manager_response" >&2; exit 23
  }
  manager_id="$(json_get "$manager_response" entregaId)"
  wait_processed "$manager_id" "$OUT/other-$gestor-status.json" "$gestor" "$manager_key"
  manager_bronze="$(scalar "SELECT COUNT(*) FROM bronze.entrega_arquivo WHERE entrega_id='$manager_id';")"
  manager_silver="$(scalar "SELECT COUNT(*) FROM silver.pessoa_observacao po JOIN ingestao.lote l ON l.lote_id=po.lote_id WHERE l.entrega_id='$manager_id';")"
  manager_registros="$(scalar "SELECT COUNT(*) FROM silver.registro_observacao ro JOIN ingestao.lote l ON l.lote_id=ro.lote_id WHERE l.entrega_id='$manager_id';")"
  [[ "$manager_bronze" == 1 && "$manager_silver" == 1 && "$manager_registros" == "$expected_registros" ]] || {
    echo "ERRO: $gestor Bronze=$manager_bronze Silver=$manager_silver Registros=$manager_registros" >&2
    exit 24
  }
  # Confirma o hash exato do schema Pessoa corrente carregado para cada gestor.
  manager_schema="$ROOT/config/contracts/gestores/$gestor/pessoa/v1/pessoa.schema.json"
  manager_source_hash="$(sha256sum "$manager_schema" | awk '{print $1}')"
  manager_db_hash="$(scalar "SELECT LOWER(CONVERT(varchar(64),gpv.pessoa_schema_sha256,2)) FROM ref.gestor g JOIN ref.gestor_pessoa_versao gpv ON gpv.gestor_id=g.gestor_id WHERE g.codigo='$gestor' AND gpv.versao=1;")"
  [[ "$manager_source_hash" == "$manager_db_hash" ]] || {
    echo "ERRO: $gestor schema Pessoa corrente divergiu do catálogo" >&2; exit 25;
  }
  python3 - "$OUT/other-contracts-e2e-evidence.json" "$gestor" "$manager_sha" "$manager_id" "$manager_bronze" "$manager_silver" "$manager_registros" "$manager_source_hash" <<'PY'
import datetime,json,pathlib,sys
path=pathlib.Path(sys.argv[1])
data=json.loads(path.read_text()) if path.exists() else {"status":"PASS","testData":"SYNTHETIC","results":[]}
data["results"].append({"gestor":sys.argv[2],"zipSha256":sys.argv[3],
                        "receiptEntregaId":sys.argv[4],"finalStatus":"PROCESSADA",
                        "bronzeFiles":int(sys.argv[5]),"silverObservations":int(sys.argv[6]),
                        "silverRecords":int(sys.argv[7]),"personSchemaSha256":sys.argv[8],
                        "verifiedAtUtc":datetime.datetime.now(datetime.timezone.utc).isoformat()})
path.write_text(json.dumps(data,indent=2)+"\n")
PY
  unset manager_key
done
cat "$OUT/other-contracts-e2e-evidence.json"


# Opt-in: first 1k-person HTTP→Bronze→Processor→Silver→Gold/Serving volume gate.
# Default remains OFF; no change to the existing small E2E acceptance.
e2e_diagnostic_phase volume
if [[ "${JORNADA_E2E_HTTP_VOLUME_COUNT:-0}" == 1000 ]]; then
  [[ "${JORNADA_E2E_HTTP_VOLUME_COUNT}" == 1000 ]] || {
    echo 'E2E HTTP volume: only the predeclared 1000-person phase is allowed.' >&2; exit 40;
  }
  rm -f -- "$OUT/volume-1k-replay-check" "$OUT/volume-1k-replay.code"
  volume_dir="$OUT/volume-1k-fixture"
  python3 "$ROOT/scripts/v9-http-volume-fixture.py" \
    --fixture "$ROOT/tests/fixtures/ingestao/AA01_v2" \
    --output-dir "$volume_dir" --count 1000 --seed 355 >/dev/null
  python3 "$ROOT/scripts/v9-http-volume-fixture-preflight.py" \
    --fixture-dir "$volume_dir" --count 1000 > "$OUT/volume-1k-fixture-integrity.json"
  package="$(python3 "$ROOT/scripts/build-ingestion-fixture.py" \
    --fixture "$volume_dir" --gestor SEHAB --output-dir "$OUT/packages")"
  filename="$(basename "$package")"
  volume_sha="$(sha256sum "$package" | awk '{print $1}')"
  [[ "$filename" == *"_${volume_sha}.zip" ]] || {
    echo 'E2E HTTP volume: ZIP hash mismatch' >&2; exit 41;
  }
  volume_key="v9-volume-1k-seed355"
  volume_start="$(date +%s%3N)"
  post_delivery "$volume_key" "$OUT/volume-1k-receipt.json" "$OUT/volume-1k-post.code"
  [[ "$(cat "$OUT/volume-1k-post.code")" == 202 ]] || {
    echo 'E2E HTTP volume: API did not accept 1k ZIP' >&2; exit 42;
  }
  volume_id="$(json_get "$OUT/volume-1k-receipt.json" entregaId)"
  [[ "$volume_id" =~ ^[0-9a-fA-F-]{36}$ ]] || { echo 'E2E HTTP volume: receipt id invalid' >&2; exit 42; }
  wait_processed "$volume_id" "$OUT/volume-1k-status.json"
  volume_elapsed="$(( $(date +%s%3N) - volume_start ))"
  volume_lot_count="$(scalar "SELECT COUNT_BIG(*) FROM ingestao.lote WHERE entrega_id='$volume_id';")"
  volume_lot_id="$(scalar "SELECT CONVERT(varchar(36),lote_id) FROM ingestao.lote WHERE entrega_id='$volume_id';")"
  [[ "$volume_lot_count" == 1 && "$volume_lot_id" =~ ^[0-9a-fA-F-]{36}$ ]] || {
    echo 'E2E HTTP volume: expected one isolated lot' >&2; exit 43;
  }
  volume_bronze="$(scalar "SELECT COUNT_BIG(*) FROM bronze.entrega_arquivo WHERE entrega_id='$volume_id';")"
  volume_silver="$(scalar "SELECT COUNT_BIG(*) FROM silver.pessoa_observacao WHERE lote_id='$volume_lot_id';")"
  volume_records="$(scalar "SELECT COUNT_BIG(*) FROM silver.registro_observacao WHERE lote_id='$volume_lot_id';")"
  volume_items="$(scalar "SELECT COUNT_BIG(*) FROM ingestao.item_processado WHERE lote_id='$volume_lot_id';")"
  volume_gold="$(scalar "SELECT COUNT_BIG(*) FROM gold.pessoa gp WHERE gp.cpf IN (SELECT po.cpf FROM silver.pessoa_observacao po WHERE po.lote_id='$volume_lot_id');")"
  volume_serving="$(scalar "SELECT COUNT_BIG(*) FROM serving.registro_integrado WHERE entrega_id='$volume_id';")"
  [[ "$volume_bronze" == 1 && "$volume_silver" == 1000 && "$volume_records" == 1000 &&
     "$volume_items" == 2000 && "$volume_gold" == 1000 && "$volume_serving" == 1000 ]] || {
    echo "E2E HTTP volume: cross-layer counts mismatch (bronze=$volume_bronze silver=$volume_silver records=$volume_records processed=$volume_items gold=$volume_gold serving=$volume_serving)" >&2
    exit 44
  }
  QUOTA_FIRST_CODE_FILE="$OUT/volume-1k-first-replay.code" post_delivery "$volume_key" "$OUT/volume-1k-replay.json" "$OUT/volume-1k-replay.code"
  replay_failure(){
    printf '%s\n' "$1" > "$OUT/volume-1k-replay-check"
    echo "E2E HTTP volume: replay failed at $1" >&2
    exit 45
  }
  [[ "$(cat "$OUT/volume-1k-replay.code")" == 202 ]] || replay_failure http
  [[ "$(json_get "$OUT/volume-1k-replay.json" entregaId)" == "$volume_id" ]] || replay_failure receipt
  [[ "$(scalar "SELECT COUNT_BIG(*) FROM ingestao.entrega WHERE idempotency_key='$volume_key';")" == 1 ]] || replay_failure deliveries
  [[ "$(scalar "SELECT COUNT_BIG(*) FROM silver.pessoa_observacao WHERE lote_id='$volume_lot_id';")" == 1000 ]] || replay_failure silver
  [[ "$(scalar "SELECT COUNT_BIG(*) FROM serving.registro_integrado WHERE entrega_id='$volume_id';")" == 1000 ]] || replay_failure serving
  python3 - "$OUT/http-volume-1k-summary.json" "$volume_elapsed" "$volume_bronze" "$volume_silver" "$volume_records" "$volume_items" "$volume_gold" "$volume_serving" "$volume_sha" <<'PYVOLUME'
import datetime,json,os,pathlib,sys
out,elapsed,bronze,silver,records,items,gold,serving,sha=sys.argv[1:]
duration=int(elapsed)
result={
  "status":"PASS",
  "methodVersion":"JORNADA_E2E_HTTP_VOLUME_1K_REAL_SQL_V1",
  "scope":"SYNTHETIC_DEV_DISPOSABLE_HTTP_TO_SERVING",
  "commitSha":os.getenv("GITHUB_SHA") or "",
  "personCount":1000,
  "seed":355,
  "httpAccepted":True,
  "processed":True,
  "httpIdempotencyReplaySameDelivery":True,
  "replayWaitedForIngestionWindow":pathlib.Path(out).with_name("volume-1k-first-replay.code").read_text().strip()=="429",
  "zipSha256":sha,
  "bronzeFiles":int(bronze),
  "silverPersons":int(silver),
  "silverRecords":int(records),
  "processedItems":int(items),
  "goldPersons":int(gold),
  "servingRecords":int(serving),
  "e2eElapsedMs":duration,
  "e2eThroughputPersonsPerSecond":round(1_000_000 / max(duration,1),3),
  "httpP95Ms":None,
  "httpP95Status":"NOT_MEASURED_SINGLE_BATCH",
  "scientificValidation":False,
  "activated":False,
  "generatedAtUtc":datetime.datetime.now(datetime.timezone.utc).isoformat()
}
pathlib.Path(out).write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
print("HTTP 1k real SQL E2E: PASS, no synthetic identity data in summary.")
PYVOLUME
fi

# Opt-in on the existing manual E2E workflow: reuse the C# IBGE-derived
# generator and bridge without replacing the original AA01 1k/Serving proof.
e2e_diagnostic_phase ibge
case "${JORNADA_E2E_IBGE_1K:-false}" in
  true) source "$ROOT/scripts/v9-e2e-ibge-http.sh" ;;
  false) : ;;
  *) echo 'ERRO: JORNADA_E2E_IBGE_1K exige true/false.' >&2; exit 51 ;;
esac

# Stage 2: ten distinct 1k ZIP deliveries = 10k people, with per-delivery
# SQL reconciliation and explicit multi-batch latency observations.
if [[ "${JORNADA_E2E_HTTP_VOLUME_COUNT:-0}" == 10000 ]]; then
  source "$ROOT/scripts/v9-http-volume-10k.sh"
elif [[ "${JORNADA_E2E_HTTP_VOLUME_COUNT:-0}" != 0 &&
        "${JORNADA_E2E_HTTP_VOLUME_COUNT:-0}" != 1000 ]]; then
  echo 'E2E HTTP volume: unsupported phase; only 0, 1000, 10000.' >&2
  exit 46
fi

e2e_diagnostic_phase apoio
if [[ "${JORNADA_E2E_APOIO_TIPO:-false}" == true ]]; then
  source "$ROOT/scripts/e2e-apoio-tipo.sh"
fi

echo 'LOCAL E2E: OK'
