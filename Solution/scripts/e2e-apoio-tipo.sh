# Sourced as the final measurement of the integral workflow's disposable HTTP chain.
[[ "$strict_chain" == true && "$GITHUB_ACTIONS" == true && "$GITHUB_WORKFLOW" == 'Jornada E2E integral V9 DEV' ]]
chain_database http "$JORNADA_SQL_CONTAINER_NAME" "$DB" "$PORT"
chain_listener "$api_pid" 5188
kill -0 "$worker_pid"
for p in 5291 5292 5293; do chain_port_free "$p"; done
chain_ports+=(5291 5292 5293)
apoio_private="$(mktemp -d "$RUNNER_TEMP/apoio-tipo.XXXXXXXX")"
chmod 700 "$apoio_private"
python3 - "$ROOT/config/security/test-access-keys.json" "$apoio_private/keys.json" <<'PY'
import json, sys
from pathlib import Path
model = json.loads(Path(sys.argv[1]).read_text())
selected = [r for r in model['credentials'] if (r['type'], r['publicCode']) in {('BENEFICIO','AA01'),('SERVICO','CRA1')}]
if len(selected) != 2:
    raise SystemExit('APOIO_CREDENTIAL_COUNT')
for r in selected:
    r['scopes'] += ['jornada.ingestao.write', 'jornada.ingestao.status']
Path(sys.argv[2]).write_text(json.dumps(model))
PY
compose_sql "SET NOCOUNT ON;
UPDATE controle.credencial_api SET scopes=CONCAT(scopes,' jornada.ingestao.write jornada.ingestao.status')
WHERE ativo=1 AND ((tipo_credencial='BENEFICIO' AND codigo_publico='AA01') OR (tipo_credencial='SERVICO' AND codigo_publico='CRA1'));
IF @@ROWCOUNT<>2 THROW 52991,'APOIO_CATALOG',1;" >/dev/null
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj '/CN=localhost' -addext 'subjectAltName=IP:127.0.0.1' \
  -keyout "$apoio_private/key.pem" -out "$apoio_private/cert.pem" >/dev/null 2>&1
chain_start "$ROOT/src/Jornada.Api" "$apoio_private/api.log" env \
  'ASPNETCORE_URLS=http://127.0.0.1:5291;https://127.0.0.1:5292' \
  DevelopmentSecurity__KeysFile="$apoio_private/keys.json" Kestrel__Certificates__Default__Path="$apoio_private/cert.pem" \
  Kestrel__Certificates__Default__KeyPath="$apoio_private/key.pem" dotnet bin/Release/net10.0/Jornada.Api.dll
apoio_pid=$chain_pid
chain_start "$ROOT/src/Jornada.Resultado.Api" "$apoio_private/resultado.log" env \
  ASPNETCORE_URLS=http://127.0.0.1:5293 JornadaApiBaseUrl=http://127.0.0.1:5291 dotnet bin/Release/net10.0/Jornada.Resultado.Api.dll
apoio_resultado_pid=$chain_pid
for _ in {1..60}; do
  if curl -fsS --cacert "$apoio_private/cert.pem" https://127.0.0.1:5292/health >/dev/null 2>&1 &&
     curl -fsS http://127.0.0.1:5293/health >/dev/null 2>&1; then break; fi
  sleep 1
done
chain_listener "$apoio_pid" 5291
chain_listener "$apoio_pid" 5292
chain_listener "$apoio_resultado_pid" 5293
SSL_CERT_FILE="$apoio_private/cert.pem" "$RUNNER_TEMP/apoio-venv/bin/python" "$ROOT/scripts/e2e-apoio-tipo.py" "$apoio_private"
while IFS=$'\t' read -r code delivery digest; do
  [[ "$delivery" =~ ^[0-9a-f-]{36}$ && "$digest" =~ ^[0-9a-f]{64}$ ]]
  case "$code" in
    AA01) fact=beneficio_concedido; projection=v_beneficios_concedidos_pessoa ;;
    CRA1) fact=servico_prestado; projection=v_servicos_prestados_pessoa ;;
    *) exit 54 ;;
  esac
  object="$BronzeStorage__RootPath/sha256/${digest:0:2}/${digest:2:2}/$digest.zip"
  [[ "$(sha256sum "$object" | cut -d' ' -f1)" == "$digest" ]]
  [[ "$(scalar "SELECT COUNT_BIG(*) FROM ingestao.entrega e
    JOIN bronze.entrega_arquivo b ON b.entrega_id=e.entrega_id
    JOIN ingestao.lote l ON l.entrega_id=e.entrega_id
    JOIN silver.registro_observacao r ON r.lote_id=l.lote_id
    JOIN gold.$fact f ON f.entrega_id=e.entrega_id AND f.codigo_registro_origem=r.codigo_registro_origem
    JOIN serving.$projection v ON v.${fact}_id=f.${fact}_id
    WHERE e.entrega_id='$delivery' AND e.status='PROCESSADA' AND e.payload_sha256='$digest'
      AND r.codigo_registro_origem=N'APOIO-1194-$code';")" == 1 ]]
done < "$apoio_private/lineage.tsv"
python3 - "$apoio_private/lineage.tsv" "$OUT/apoio-tipo.json" <<'PY'
import json, os, sys
from pathlib import Path
rows = [line.split('\t') for line in Path(sys.argv[1]).read_text().splitlines()]
if [r[0] for r in rows] != ['AA01','CRA1'] or len({r[1] for r in rows}) != 2 or len({r[2] for r in rows}) != 2:
    raise SystemExit('APOIO_LINEAGE')
Path(sys.argv[2]).write_text(json.dumps(dict(schema='APOIO_TIPO_HTTP_V1',sha=os.environ['GITHUB_SHA'],
    run=os.environ['GITHUB_RUN_ID'],attempt=os.environ['GITHUB_RUN_ATTEMPT'],resources=[r[0] for r in rows],
    bronzeSilverGoldServing=2,identicalReplays=2,processedStatuses=2,authorizedResults=2,scopedDenials=4)))
PY
