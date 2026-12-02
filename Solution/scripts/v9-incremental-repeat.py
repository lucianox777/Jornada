#!/usr/bin/env python3
"""Compare two isolated executions using source-keyed, private observations at each cut."""
from collections import defaultdict
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

spec = importlib.util.spec_from_file_location("delivery", Path(__file__).with_name("v9-e2e-1k-http.py"))
http = importlib.util.module_from_spec(spec)
spec.loader.exec_module(http)
require = http.require

# Only identity references carry the suffix Uuid. Everything else, including source
# timestamps, scores, ranks and the ordinal that published a result, remains literal.
TABLES = {
    "versions": ("""g.codigo gestor,p.codigo_pessoa_origem origem,p.versao_interna versao,
        p.conteudo_hash conteudo,p.source_as_of referencia,q.ordinal,
        v.pessoa_uuid currentUuid,v.metodo_resolucao metodo,v.status estado""",
        """silver.pessoa_observacao p JOIN ref.gestor g ON g.gestor_id=p.gestor_id
        JOIN ingestao.lote l ON l.lote_id=p.lote_id JOIN ingestao.v9_fila_entrega q ON q.entrega_id=l.entrega_id
        LEFT JOIN identidade.v_vinculo_corrente v ON v.pessoa_observacao_id=p.pessoa_observacao_id"""),
    "origins": ("""p.gestor_codigo gestor,p.codigo_pessoa_origem origem,p.versao,p.estado,
        p.initial_uuid initialUuid,p.canonical_uuid canonicalUuid""", "serving.v_identidade_origem_progressiva p"),
    "decisions": ("""q.ordinal,g.codigo gestor,p.codigo_pessoa_origem origem,p.versao_interna versao,
        r.status,r.motivo,r.resultado_publicacao,r.motivo_publicacao,r.score_melhor,r.score_segundo,r.margem,
        r.pessoa_uuid_resolvido resolvedUuid,r.melhor_candidato_uuid firstUuid,r.segundo_candidato_uuid secondUuid,
        r.pessoa_uuid_publicado publishedUuid""",
        """identidade.linkage_resultado r JOIN ingestao.v9_fila_entrega q ON q.run_id=r.linkage_run_id
        JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=r.pessoa_observacao_id
        JOIN ref.gestor g ON g.gestor_id=p.gestor_id"""),
    "gold": ("g.pessoa_uuid personUuid,g.estado_identidade goldState,s.estado_identidade servingState",
             "gold.pessoa g LEFT JOIN serving.v_pessoa s ON s.pessoa_uuid=g.pessoa_uuid"),
    "index": ("""b.pessoa_uuid personUuid,b.atributo,b.valor_normalizado,b.semantica_temporal,
        b.normalizacao_versao,b.projection_fingerprint_sha256,b.vigencia_inicio,b.vigencia_fim""",
        "identidade.blocking_chave_v9 b"),
    "facts": ("""g.codigo gestor,r.codigo_registro_origem fato,r.versao_interna,r.conteudo_hash,r.source_as_of,
        p.codigo_pessoa_origem origem,p.versao_interna versao,r.natureza,bc.pessoa_uuid benefitUuid,
        sp.pessoa_uuid serviceUuid,si.pessoa_uuid servingUuid,bc.status_analitico beneficio,sp.status_analitico servico,
        si.entrega_completa,situacaoServing=si.situacao""",
        """silver.registro_observacao r JOIN ref.gestor g ON g.gestor_id=r.gestor_id
        JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=r.pessoa_observacao_id
        LEFT JOIN gold.beneficio_concedido bc ON bc.registro_observacao_id=r.registro_observacao_id
        LEFT JOIN gold.servico_prestado sp ON sp.registro_observacao_id=r.registro_observacao_id
        LEFT JOIN serving.registro_integrado si ON si.registro_observacao_id=r.registro_observacao_id"""),
}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def snapshot(attempt):
    # sqlcmd must neither truncate nor wrap an individual JSON row.
    queries = ["SET NOCOUNT ON;"]
    for name, (columns, source) in TABLES.items():
        queries.append(f"SELECT (SELECT '{name}' AS dataset,{columns} FOR JSON PATH,INCLUDE_NULL_VALUES,WITHOUT_ARRAY_WRAPPER) FROM {source};")
    container = f"v9-probe-sql-{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}"
    result = subprocess.run(["docker","exec","-i",container,"sh","-c",
        'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -I -S localhost -U sa -C -b -y 0 -w 65535 -d "$1" -i /dev/stdin',
        "sh", "JornadaV9Dev_"+attempt.hex], input="\n".join(queries), capture_output=True, text=True, timeout=120)
    require(result.returncode == 0, "INCREMENTAL_SQL_SNAPSHOT_FAILED")
    rows = {name: [] for name in TABLES}
    for line in result.stdout.splitlines():
        if line.strip():
            row = json.loads(line)
            rows[row.pop("dataset")].append(row)
    return rows


def canonical(rows):
    roles = defaultdict(list)
    for dataset in ("versions", "origins", "decisions"):
        for row in rows[dataset]:
            key = [dataset,row["gestor"],row["origem"],row["versao"],row.get("ordinal")]
            for field, value in row.items():
                if field.endswith("Uuid") and value is not None:
                    roles[value].append(digest([key,field]))
    labels = {identity: digest(sorted(members)) for identity,members in roles.items()}
    sealed = {}
    for dataset, entries in rows.items():
        encoded = []
        for row in entries:
            item = dict(row)
            for field, value in row.items():
                if field.endswith("Uuid") and value is not None:
                    require(value in labels, "INCREMENTAL_IDENTITY_WITHOUT_SOURCE")
                    item[field] = labels[value]
            encoded.append(digest(item))
        sealed[dataset] = {"rows":len(entries), "sha256":digest(sorted(encoded))}
    return sealed


def write(path, data):
    with path.open("x") as output:
        json.dump(data, output, sort_keys=True)


def measure(root):
    attempt = uuid.UUID(os.environ["JORNADA_V9_DEV_ATTEMPT"])
    number = int(os.environ["INCREMENTAL_ROUND"])
    http.API = f"http://127.0.0.1:{5088+number}"
    require(number in (1,2) and http.API == os.environ["ASPNETCORE_URLS"], "INCREMENTAL_LISTENER")
    dest = root/f"round-{number}"
    fixture = root/"fixture"
    pre = http.get_json(fixture/"delivery-preflight-receipt.json")
    require(pre["baseIdentities"] == 1000 and pre["waveCount"] == 2, "INCREMENTAL_CORPUS")
    input_pins = {
        "observacoes.csv":"b33bf38a3baf18e298d2c335c3b032d30642432fde87616f103ef05883932d72",
        "pessoas_verdade.csv":"c4aa0d6c257835ce7fb750f320e9c0383e7f15c0b9e886ac87d06a5a4a498d8f",
        "gabarito.json":"55a3dd551b179db1140f8899aa3ebaf2dc4a85da21fde0f976a3c7697cdfcbb1",
    }
    for name, expected in input_pins.items():
        require(hashlib.sha256((fixture/"corpus"/name).read_bytes()).hexdigest()==expected,"INCREMENTAL_CORPUS_PIN")
    sources = {}
    oracles = []
    for group in pre["packagesByWave"]:
        group["packages"].sort(key=lambda p:p["manager"])
        require([p["manager"] for p in group["packages"]] == sorted(http.MANAGERS), "INCREMENTAL_MANAGERS")
        directory = fixture/"ingestion"/f"wave-{group['wave']:02}"/"delivery"
        raw = (directory/"bridge-truth.jsonl").read_bytes()
        seal = http.get_json(directory/"bridge-manifest.json")["truthSidecar"]
        require(seal["allowedForScoring"] is False and hashlib.sha256(raw).hexdigest().upper()==seal["sha256"], "INCREMENTAL_ORACLE")
        oracles.append(seal["sha256"])
        for line in raw.splitlines():
            row = json.loads(line)
            sources.setdefault((group["wave"],row["GestorCodigo"]),[]).append(row["OpaquePersonId"])
    initial = canonical(snapshot(attempt))
    require(all(v["rows"]==0 for v in initial.values()) and http.sql_scalar(
        "SELECT CONCAT(admitido,'|',concluido) FROM ingestao.v9_fila_cursor",attempt)=="0|0","INCREMENTAL_INITIAL_STATE")
    order = [(group["wave"],item["manager"],item["zipSha256"]) for group in pre["packagesByWave"] for item in group["packages"]]
    require(len(order)==8,"INCREMENTAL_ORDER")
    plan = {"commit":os.environ["GITHUB_SHA"],"inputPins":input_pins,"corpus":digest(order),"truth":oracles,"initial":initial,
            "winner":"6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee"}
    write(dest/"before-ingestion.json",plan)
    if number == 2:
        require(plan == http.get_json(root/"round-1/before-ingestion.json"), "INCREMENTAL_ROUND_INPUT_DRIFT")
    cuts = []
    started = time.monotonic()
    truth_versions = []
    def published(ordinal, wave, item, observed):
        manager = item["manager"]
        require((wave,manager,item["zipSha256"])==order[ordinal-1],"INCREMENTAL_ORDINAL")
        with (dest/f"drain-{ordinal}.log").open("xb") as log:
            result = subprocess.run(["dotnet","src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll",
                "--v9-dev-incremental-queue","drain"],env={**os.environ,"JORNADA_V9_E2E_PRIVATE_ROOT":str(dest)},stdout=log,stderr=subprocess.STDOUT,timeout=3600)
        require(result.returncode==0,"INCREMENTAL_DRAIN_FAILED")
        require(http.sql_scalar(f"""SELECT COUNT(*) FROM ingestao.v9_fila_cursor c
            JOIN ingestao.v9_fila_entrega q ON q.ordinal=c.concluido JOIN identidade.linkage_run r ON r.linkage_run_id=q.run_id
            JOIN identidade.modelo_linkage m ON m.modelo_id=r.modelo_id
            JOIN identidade.blocking_chave_v9_cobertura b ON b.conteudo_sha256=q.indice_sha256
            WHERE c.admitido={ordinal} AND c.concluido={ordinal} AND q.entrega_id='{uuid.UUID(item["deliveryId"])}'
            AND q.pacote_sha256='{item["zipSha256"]}' AND r.publicado_em=q.publicado_em AND r.tipo_run='INCREMENTAL'
            AND r.modelo_versao=9 AND r.status='PUBLICADO' AND r.avaliados=r.registros_elegiveis
            AND m.snapshot_referencia='{plan["winner"]}';""",attempt)=="1","INCREMENTAL_RECEIPT_FAILED")
        rows = snapshot(attempt)
        truth_versions.extend((ordinal,manager,opaque) for opaque in sources[wave,manager])
        require(len(truth_versions)==observed and sorted(truth_versions)==sorted(
            (x["ordinal"],x["gestor"],x["origem"]) for x in rows["versions"]), "INCREMENTAL_VERSION_CENSUS")
        require(rows["origins"] and rows["gold"] and all(x["goldState"]==x["servingState"] for x in rows["gold"]), "INCREMENTAL_GOLD_SERVING")
        cuts.append({"ordinal":ordinal,"wave":wave,"manager":manager,"zipSha256":item["zipSha256"],
                     "sourcesSha256":item["sourceSetSha256Utf16le"],"state":canonical(rows),
                     "elapsedSeconds":round(time.monotonic()-started,3)})
    http.ingest(fixture,attempt,after_delivery=published,manager_order=sorted(http.MANAGERS),receipt_dir=dest)
    require(len(cuts)==8, "INCREMENTAL_CUT_COUNT")
    write(dest/"cuts.json",{"attempt":str(attempt),"plan":plan,"cuts":cuts})


def compare(root):
    a,b = [http.get_json(root/f"round-{i}"/"cuts.json") for i in (1,2)]
    require(a["attempt"]!=b["attempt"] and len(a["cuts"])==len(b["cuts"])==8
            and a["plan"]==b["plan"],"INCREMENTAL_ROUNDS")
    differences = []
    for first, second in zip(a["cuts"],b["cuts"]):
        for field in ("ordinal","wave","manager","zipSha256","sourcesSha256","state"):
            if first[field]!=second[field]:
                differences.append({"ordinal":first["ordinal"],"field":field})
    receipt = {"schema":"V9_DEV_INCREMENTAL_REPEAT_1K_V1","reproducible":not differences,
               "differences":differences,"rounds":[a,b],"run":os.environ["GITHUB_RUN_ID"],"attempt":os.environ["GITHUB_RUN_ATTEMPT"]}
    write(Path(os.environ["RUNNER_TEMP"])/"v9-incremental-repeat.json",receipt)
    require(not differences, "INCREMENTAL_SEMANTIC_DIVERGENCE")


if __name__ == "__main__":
    {"measure":measure,"compare":compare}[sys.argv[1]](Path(os.environ["JORNADA_V9_E2E_PRIVATE_ROOT"]))
