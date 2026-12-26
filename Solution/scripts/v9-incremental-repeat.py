#!/usr/bin/env python3
"""Compare two isolated executions using source-keyed, private observations at each cut."""
from bisect import bisect_left
from collections import defaultdict
import gzip
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import time
import uuid

from v9_corpus_parity import admission_receipt
import e2e_accepted2099 as accepted2099
import incremental_paired_2011 as paired

spec = importlib.util.spec_from_file_location("delivery", Path(__file__).with_name("v9-e2e-1k-http.py"))
http = importlib.util.module_from_spec(spec)
spec.loader.exec_module(http)
require = http.require

# Only identity references carry the suffix Uuid. Everything else, including source
# timestamps, scores, ranks and the ordinal that published a result, remains literal.
TABLES = {
    "deliveries": ("q.ordinal,e.data_referencia,CONVERT(char(27),CONVERT(datetime2(7),SWITCHOFFSET(e.data_referencia,'+00:00')),126) referenceUtc",
                   "ingestao.v9_fila_entrega q JOIN ingestao.entrega e ON e.entrega_id=q.entrega_id"),
    "versions": ("""g.codigo gestor,p.codigo_pessoa_origem origem,p.versao_interna versao,
        p.conteudo_hash conteudo,p.source_as_of referencia,q.ordinal,
        CONVERT(char(27),CONVERT(datetime2(7),SWITCHOFFSET(p.source_as_of,'+00:00')),126) sourceUtc,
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
    "gold": ("g.pessoa_uuid personUuid,g.estado_identidade goldState,s.estado_identidade servingState, CONVERT(char(27),CONVERT(datetime2(7),SWITCHOFFSET(g.atualizado_em,'+00:00')),126) clockUtc",
             "gold.pessoa g LEFT JOIN serving.v_pessoa s ON s.pessoa_uuid=g.pessoa_uuid"),
    "index": ("""b.pessoa_uuid personUuid,b.atributo,b.valor_normalizado,b.semantica_temporal,
        b.normalizacao_versao,b.projection_fingerprint_sha256,b.vigencia_inicio,b.vigencia_fim,
        CONVERT(char(27),CONVERT(datetime2(7),SWITCHOFFSET(b.vigencia_inicio,'+00:00')),126) startUtc,
        CONVERT(char(27),CONVERT(datetime2(7),SWITCHOFFSET(b.vigencia_fim,'+00:00')),126) endUtc""",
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


def publication_proof(rows):
    proofs = rows.pop("p3Proof")
    require(len(proofs) == 1, "P3_PROOF_CARDINALITY")
    proof = proofs[0]
    require(all(type(proof.get(k)) is int and proof[k] == 0 for k in
                ("publicationDifferences", "confirmationDifferences", "precedenceDifferences")), "P3_PUBLICATION")
    require(proof["originsWithConfirmation"] == len(rows["origins"]) and proof["originsWithConfirmation"] > 0 and
            0 <= proof["propagatedObservations"] <= len(rows["versions"]), "P3_PROOF_COVERAGE")
    return proof


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def current_links_sql():
    return Path(__file__).with_name("incremental-current-links.sql").read_text(encoding="utf-8")


def snapshot(attempt, *, diagnostic=False, order_census=False, individual=False, p3_proof=False, read_json=None, causal=False):
    # sqlcmd must neither truncate nor wrap an individual JSON row.
    started = time.monotonic()
    queries = ["SET NOCOUNT ON;"]
    if order_census or p3_proof:
        queries.append(current_links_sql())
    datasets = dict(TABLES)
    causal = causal or os.environ.get("JORNADA_P3_CAUSAL_VARIANT") in ("P1", "P3")
    if causal and order_census and individual:
        datasets["causalEvents"] = (
            """p.gestor_codigo gestor,p.codigo_pessoa_origem origem,e.versao,e.tipo,e.estado,e.resultado,
               e.canonical_uuid person,e.target_uuid target,e.completo,q.ordinal cut""",
            """serving.v_identidade_origem_progressiva p JOIN identidade.pessoa_origem_progressiva_evento e
                 ON e.pessoa_origem_id=p.pessoa_origem_id
               LEFT JOIN ingestao.v9_fila_entrega q ON q.run_id=e.linkage_run_id""")

    if causal and order_census and individual:
        # Read only the current run. This per-cut trace remains inside custody.
        datasets["causalValidity"] = (
            """o.gestor_codigo gestor,o.codigo_pessoa_origem origem,v.estado captured,d.estado disposition,
               d.representante_observacao_id representative,d.progressiva_versao ledgerVersion,
               m.pessoa_observacao_id member,m.conteudo_hash memberHash""",
            """identidade.linkage_run_vigencia_origem v
               JOIN ingestao.v9_fila_entrega q ON q.run_id=v.linkage_run_id
               JOIN serving.v_identidade_origem_progressiva o ON o.pessoa_origem_id=v.pessoa_origem_id
               LEFT JOIN identidade.linkage_run_decisao_origem d ON d.linkage_run_id=q.run_id AND d.pessoa_origem_id=o.pessoa_origem_id
               LEFT JOIN identidade.linkage_run_vigencia_versao m ON m.linkage_run_id=q.run_id AND m.pessoa_origem_id=o.pessoa_origem_id
               WHERE q.ordinal=(SELECT MAX(ordinal) FROM ingestao.v9_fila_entrega WHERE run_id IS NOT NULL)""")
        if p3_proof:
            datasets["causalDocuments"] = (
                """c.pessoa_observacao_id observation,c.atributo_codigo field,c.classe_evidencia evidenceClass,
                   c.data_evidencia evidenceDate,c.valor_original original,c.base_origem_codigo sourceBase,
                   c.ocorrencia_origem_codigo occurrence""", "silver.vw_documento_evidencia_candidato_gold c")
        else:
            # These three objects are absent by construction from P1's frozen installation.
            queries.append("""IF OBJECT_ID('silver.vw_documento_evidencia_candidato_gold') IS NOT NULL
                OR OBJECT_ID('silver.documento_evidencia_observacao') IS NOT NULL
                OR OBJECT_ID('silver.documento_evidencia_valor') IS NOT NULL
                THROW 51001, 'CAUSAL_P1_DOCUMENT_SCHEMA', 1;""")
        datasets["causalVerified"] = (
            "v.pessoa_observacao_id observation,v.campo_codigo field,v.verificado_em verified",
            "silver.pessoa_campo_verificacao_observacao v")
        if p3_proof:
            datasets["causalConfirmations"] = (
                """o.gestor_codigo gestor,o.codigo_pessoa_origem origem,c.pessoa_observacao_id observation,
                   c.conteudo_hash content,c.ordinal_admissao admission,
                   CONVERT(char(27),CONVERT(datetime2(7),SWITCHOFFSET(c.data_referencia,'+00:00')),126) stamp,
                   CONVERT(char(27),CONVERT(datetime2(7),SWITCHOFFSET(c.recebido_em,'+00:00')),126) received""",
                """silver.pessoa_confirmacao_cadastral c JOIN serving.v_identidade_origem_progressiva o ON o.pessoa_origem_id=c.pessoa_origem_id""")
    if order_census and individual and p3_proof:
        # Same private SNAPSHOT as the observations and the independent current-link oracle.
        datasets["propagationEvents"] = (
            """o.pessoa_observacao_id observation,g.codigo gestor,o.codigo_pessoa_origem origem,
               e.canonical_uuid person,CONVERT(bit,CASE WHEN r.linkage_run_id IS NULL THEN 0 ELSE 1 END) withPublishedRun""",
            """#current c JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=c.pessoa_observacao_id
               JOIN ref.gestor g ON g.gestor_id=o.gestor_id
               JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=o.pessoa_origem_id
               JOIN identidade.pessoa_origem_progressiva_evento e ON e.pessoa_origem_id=p.pessoa_origem_id
                 AND e.versao=p.versao AND e.canonical_uuid=p.canonical_uuid
               LEFT JOIN identidade.linkage_run r ON r.linkage_run_id=e.linkage_run_id
               WHERE c.metodo_resolucao=N'PROPAGACAO_NA_ORIGEM' AND c.status=N'RESOLVIDO'
                 AND c.pessoa_uuid=e.canonical_uuid AND p.estado=N'REFERENCIA' AND e.estado=N'REFERENCIA'
                 AND e.completo=1 AND (e.linkage_run_id IS NULL OR r.status=N'PUBLICADO')""")
    if paired.enabled() and diagnostic:
        datasets["pairedOrigins"] = ("p.pessoa_origem_id id,p.gestor_codigo gestor,p.codigo_pessoa_origem origem",
                                     "serving.v_identidade_origem_progressiva p")
        datasets["pairedValidity"] = ("""q.ordinal cut,p.gestor_codigo gestor,p.codigo_pessoa_origem origem,
             v.estado,v.data_referencia_maxima,v.quantidade_confirmacoes,v.quantidade_versoes_maxima,
             m.conteudo_hash,m.ordem_confirmacao,o.versao_interna version,f.estado publishedValidity,
             rep.versao_interna representativeVersion""",
             """identidade.linkage_run_vigencia_origem v JOIN ingestao.v9_fila_entrega q ON q.run_id=v.linkage_run_id
             JOIN serving.v_identidade_origem_progressiva p ON p.pessoa_origem_id=v.pessoa_origem_id
             LEFT JOIN identidade.linkage_run_vigencia_versao m ON m.linkage_run_id=v.linkage_run_id
             AND m.pessoa_origem_id=v.pessoa_origem_id
             LEFT JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=m.pessoa_observacao_id
             OUTER APPLY (SELECT estado,representante_observacao_id FROM identidade.fn_vigencia_publicacao_linkage(q.run_id)
                          WHERE pessoa_origem_id=v.pessoa_origem_id) f
             LEFT JOIN silver.pessoa_observacao rep ON rep.pessoa_observacao_id=f.representante_observacao_id""")
    for name, (columns, source) in datasets.items():
        if paired.enabled() and diagnostic and name == "facts":
            source += """ JOIN ingestao.lote lot ON lot.lote_id=r.lote_id
                          JOIN ingestao.v9_fila_entrega fq ON fq.entrega_id=lot.entrega_id"""
            columns += """,fq.ordinal admittedOrdinal,CASE WHEN si.vigencia_versao_inicio
                           BETWEEN fq.recebido_em AND fq.publicado_em THEN 1 ELSE 0 END clockInAdmission"""
            for alias in ("r", "bc", "sp", "si"):
                common = ["operacao", "source_as_of"]
                if alias != "r":
                    common.extend(["status_analitico", "estado_atribuicao_identidade", "codigo_pessoa_origem",
                                   "vigencia_versao_inicio", "vigencia_versao_fim"])
                if alias != "sp":
                    common.extend(["data_inicio_concessao", "data_evento_concessao", "situacao_vigencia", "valor_concedido"])
                if alias != "bc":
                    common.extend(["data_hora_servico", "unidade_servico", "situacao"])
                columns += "".join(f",{alias}.{f} AS {alias}_{f}" for f in common)
        if order_census and not individual and name == "index":
            # The queue receipt verifies the committed index digest after every package.
            continue
        if order_census and name == "versions":
            source = source.replace("identidade.v_vinculo_corrente v", "#current v")
            columns += ",p.pessoa_observacao_id probeId,CONVERT(bit,CASE WHEN p.cpf IS NULL THEN 0 ELSE 1 END) hasCpf"
        if causal and order_census and individual and name == "versions":
            columns += ",p.nome_completo causalName,p.nome_mae causalMother,p.data_nascimento causalBirth,p.nome_cmp causalCmp,p.nome_mae_cmp causalMotherCmp"
        if diagnostic and name == "versions":
            columns += ",p.pessoa_observacao_id probeId,p.cpf,p.cpf_ausente_motivo,p.nome_completo,p.nome_mae,p.data_nascimento"
        if (diagnostic or individual) and name == "gold":
            columns += ",g.cpf,g.status_cpf,g.nome_completo,g.nome_mae,g.data_nascimento,g.fontes_distintas,g.estado_concordancia,g.completude_nucleo"
        queries.append(f"SELECT (SELECT '{name}' AS dataset,{columns} FOR JSON PATH,INCLUDE_NULL_VALUES,WITHOUT_ARRAY_WRAPPER) FROM {source};")
    if p3_proof:
        queries.append(Path(__file__).with_name("incremental-p3-publication.sql").read_text())
    if order_census or p3_proof:
        queries.append("COMMIT;")
    statement = "\n".join(queries)
    if read_json is None:
        container = f"v9-probe-sql-{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}"
        result = subprocess.run(["docker","exec","-i",container,"sh","-c",
            'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -I -S localhost -U sa -C -b -y 0 -w 65535 -d "$1" -i /dev/stdin',
            "sh", "JornadaV9Dev_"+attempt.hex], input=statement, capture_output=True, text=True, timeout=120)
        http.check_sql_result(result, "INCREMENTAL_SQL_SNAPSHOT_FAILED")
        output = result.stdout
    else:
        output = read_json(statement)
    rows = {name: [] for name in datasets}
    if causal and order_census and individual and not p3_proof:
        rows["causalDocuments"] = []
    if p3_proof:
        rows["p3Proof"] = []
    for line in output.splitlines():
        if line.strip():
            row = json.loads(line)
            rows[row.pop("dataset")].append(row)
    if "causalValidity" in rows:
        rows["causalSnapshotSeconds"] = time.monotonic() - started
    return rows


def temporal_state(rows, clocks, ordinal):
    # V9Maintenance reads the current Gold clock and the linked person's
    # resolved source observations. BuildSnapshot only ever adds the Gold
    # clock to stable keys and to currently projected aliases.
    business = defaultdict(set)
    instants = sorted({v["sourceUtc"] for v in rows["versions"]} |
                      {e["referenceUtc"] for e in rows["deliveries"]})
    for v in rows["versions"]:
        if v["estado"] == "RESOLVIDO":
            business[v["currentUuid"]].add(v["sourceUtc"])
    current = {}
    for person in rows["gold"]:
        identity = person["personUuid"]
        clock = person.pop("clockUtc")
        previous = clocks.get(identity)
        if previous and previous[0] != clock:
            require(previous[0] < clock, "INCREMENTAL_GOLD_CLOCK_ORDER")
        if not previous or previous[0] != clock:
            clocks[identity] = (clock, ordinal)
        current[identity] = clock
    if "causalValidity" in rows:
        rows["causalIndexClocks"] = {p.lower():(clock,clocks[p][1]) for p,clock in current.items()}
        rows["causalIndexIntervals"] = [[r[k] for k in ("personUuid","atributo","valor_normalizado",
            "semantica_temporal","normalizacao_versao","projection_fingerprint_sha256","startUtc","endUtc")]
            for r in rows["index"]]
    for row in rows["index"]:
        identity = row["personUuid"]
        start, end = row.pop("startUtc"), row.pop("endUtc")
        require(identity in current, "INCREMENTAL_INDEX_WITHOUT_GOLD")
        clock = current[identity]
        history = business[identity]
        if row["semantica_temporal"] == "STABLE_IDENTITY_DATUM":
            require(start == clock and end is None, "INCREMENTAL_STABLE_PROVENANCE")
        else:
            require(row["semantica_temporal"] == "VERSIONED_ALIAS", "INCREMENTAL_TEMPORAL_SEMANTICS")
            if end is not None:
                require(start in history and end in history and start <= end, "INCREMENTAL_CLOSED_ALIAS_PROVENANCE")
                continue
            if start in history:
                require(start <= clock, "INCREMENTAL_ALIAS_MINIMUM")
                # Includes a tie with the technical clock: retain the literal.
                continue
            require(start == clock, "INCREMENTAL_OPEN_ALIAS_PROVENANCE")
        # Preserve ordering and equality against every source instant at the
        # cut. Keep all business boundaries and NULL upper endpoints verbatim.
        rank = bisect_left(instants, clock)
        row["vigencia_inicio"] = {"goldCut": clocks[identity][1], "sourceRank": rank,
                                  "equalsSource": rank < len(instants) and clock == instants[rank]}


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


def receipt_query(ordinal, delivery, zip_sha, winner):
    delivery = uuid.UUID(delivery)
    require(type(ordinal) is int and ordinal > 0 and http.DIGEST.fullmatch(zip_sha)
            and len(winner) == 64 and all(c in "0123456789abcdef" for c in winner), "INCREMENTAL_RECEIPT_INPUT")
    return f"""SELECT COUNT(*) FROM ingestao.v9_fila_cursor c
            JOIN ingestao.v9_fila_entrega q ON q.ordinal=c.concluido JOIN identidade.linkage_run r ON r.linkage_run_id=q.run_id
            JOIN identidade.modelo_linkage m ON m.modelo_id=r.modelo_id
            JOIN identidade.blocking_chave_v9_cobertura b ON b.conteudo_sha256=q.indice_sha256 COLLATE Latin1_General_100_BIN2
            WHERE c.admitido={ordinal} AND c.concluido={ordinal} AND q.entrega_id='{delivery}'
            AND UPPER(q.pacote_sha256) COLLATE Latin1_General_100_BIN2='{zip_sha}' AND r.publicado_em=q.publicado_em AND r.tipo_run='INCREMENTAL'
            AND r.modelo_versao=9 AND r.status='PUBLICADO' AND r.avaliados=r.registros_elegiveis
            AND m.snapshot_referencia='{winner}';"""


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
    plan = {"commit":os.environ["GITHUB_SHA"],"inputPins":input_pins,"corpus":digest(order),"corpusParity":admission_receipt(fixture,order,factual=True),"truth":oracles,"initial":initial,
            "winner":accepted2099.operational_winner()}
    if paired.enabled():
        plan["sealedInputs"] = paired.seal(root)
    write(dest/"before-ingestion.json",plan)
    if number == 2:
        require(plan == http.get_json(root/"round-1/before-ingestion.json"), "INCREMENTAL_ROUND_INPUT_DRIFT")
    require(os.environ.get("JORNADA_INCREMENTAL_RANK_WITNESS") == "true", "INCREMENTAL_WITNESS_REQUIRED")
    clocks = {}
    cuts = []
    started = time.monotonic()
    fact_clocks = {}
    truth_versions = []
    functional = not paired.enabled() and number == 2 and os.environ.get("JORNADA_RANK_DIAGNOSTIC") != "true"
    accepted_base = number if accepted2099.enabled() and os.environ["JORNADA_E2E_ACCEPTED_PROFILE_MODE"] == "F1" else None
    if functional or accepted_base:
        import incremental_factual_apis as factual
        first_states = {}
        admitted_origins = set()
        progressive = factual.peer("v9-e2e-1k-progressive-states.py")["measure"]

    def published(ordinal, wave, item, observed):
        manager = item["manager"]
        require((wave,manager,item["zipSha256"])==order[ordinal-1],"INCREMENTAL_ORDINAL")
        if functional or accepted_base:
            admitted_origins.update((manager,opaque) for opaque in sources[wave,manager])
            progressive(fixture,"before",api_url=http.API,first_states=first_states,admitted=admitted_origins,accepted_base=accepted_base)
        with (dest/f"drain-{ordinal}.log").open("xb") as log:
            cmd = ["dotnet", "tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll",
                   item["deliveryId"], str(ordinal)]
            result = subprocess.run(cmd,env={**accepted2099.runner_env(),"JORNADA_V9_E2E_PRIVATE_ROOT":str(dest)},stdout=log,stderr=subprocess.STDOUT,timeout=3600)
        if result.returncode != 0:
            from incremental_runner_diagnostic import record_failure
            record_failure(dest/f"drain-{ordinal}.log", result.returncode, ordinal)
        require(result.returncode==0,"INCREMENTAL_DRAIN_FAILED")
        require(http.sql_scalar(receipt_query(ordinal, item["deliveryId"], item["zipSha256"], plan["winner"]), attempt)
                == "1", "INCREMENTAL_RECEIPT_FAILED")
        if (functional or accepted_base) and ordinal == 8:
            progressive(fixture,"after",api_url=http.API,first_states=first_states,accepted_base=accepted_base)
        rows = snapshot(attempt, diagnostic=True, p3_proof=True)
        proof = publication_proof(rows)
        import incremental_rank_diagnostic as rank
        observation_ids = [(r.pop("probeId"), rank.source(r)) for r in rows["versions"]]
        truth_versions.extend((ordinal,manager,opaque) for opaque in sources[wave,manager])
        require(len(truth_versions)==observed and sorted(truth_versions)==sorted(
            (x["ordinal"],x["gestor"],x["origem"]) for x in rows["versions"]), "INCREMENTAL_VERSION_CENSUS")
        require(rows["origins"] and rows["gold"] and all(x["goldState"]==x["servingState"] for x in rows["gold"]), "INCREMENTAL_GOLD_SERVING")
        temporal_state(rows, clocks, ordinal)
        if paired.enabled():
            paired.factual_clocks(rows["facts"], ordinal, fact_clocks)
        run = http.sql_scalar(f"SELECT run_id FROM ingestao.v9_fila_entrega WHERE ordinal={ordinal}", attempt)
        with gzip.open(dest / f"private-cut-{ordinal}.json.gz", "xt", encoding="utf-8") as stream:
            json.dump(dict(rows=rows, ids=observation_ids, run=run, delivery=item["deliveryId"]), stream)
        # Keep the original receipt comparison on exactly its admitted columns.
        for dataset, fields in (("versions", ("cpf", "cpf_ausente_motivo", "nome_completo", "nome_mae", "data_nascimento")),
                                ("gold", ("cpf", "status_cpf", "nome_completo", "nome_mae", "data_nascimento",
                                          "fontes_distintas", "estado_concordancia", "completude_nucleo"))):
            for row in rows[dataset]:
                for field in fields:
                    del row[field]
        serving_facts = [r for r in rows["facts"] if r["entrega_completa"] is not None]
        with_uuid = sum(r["servingUuid"] is not None for r in serving_facts)
        accepted2099.after_package(item["deliveryId"],ordinal,dest)
        cuts.append({"factualAttribution": {"silver":len(rows["facts"]), "serving":len(serving_facts),
                                            "withUuid":with_uuid, "withoutUuid":len(serving_facts)-with_uuid},
                     "ordinal":ordinal,"wave":wave,"manager":manager,"zipSha256":item["zipSha256"],
                     "sourcesSha256":item["sourceSetSha256Utf16le"],"state":canonical({name: rows[name] for name in TABLES}),"publicationProof":proof,
                     "elapsedSeconds":round(time.monotonic()-started,3)})
        if os.environ.get("JORNADA_P3_TARGET_ORDER") == "cpf-vigente":
            from incremental_cpf_review import read_cut
            cuts[-1]["cpfReview"] = read_cut(item["deliveryId"], ordinal, lambda sql: http.sql_scalar(sql, attempt))
    http.ingest(fixture,attempt,after_delivery=published,manager_order=sorted(http.MANAGERS),receipt_dir=dest)
    require(len(cuts)==8, "INCREMENTAL_CUT_COUNT")
    result = {"attempt":str(attempt),"plan":plan,"cuts":cuts}
    if accepted2099.enabled():result["acceptedDevProfile"]=accepted2099.receipt()
    try:
        if functional:
            from incremental_factual_apis import verify
            with gzip.open(dest/"private-cut-8.json.gz","rt",encoding="utf-8") as stream:
                rows = json.load(stream)["rows"]
            result["factualApis"] = verify(fixture,dest,attempt,http,rows)
            result["progressiveStates"] = http.get_json(fixture/"progressive-state-receipt.json")
    finally:
        write(dest/"cuts.json",result)


def compare(root):
    a,b = [http.get_json(root/f"round-{i}"/"cuts.json") for i in (1,2)]
    require(a["attempt"]!=b["attempt"] and len(a["cuts"])==len(b["cuts"])==8
            and a["plan"]==b["plan"],"INCREMENTAL_ROUNDS")
    differences = []
    for first, second in zip(a["cuts"],b["cuts"]):
        for field in ("ordinal","wave","manager","zipSha256","sourcesSha256","state","publicationProof"):
            if first[field]!=second[field]:
                differences.append({"ordinal":first["ordinal"],"field":field})
    import incremental_rank_diagnostic as rank
    diagnostic_only = os.environ.get("JORNADA_RANK_DIAGNOSTIC") == "true"
    require(all(entry["field"] == "state" for entry in differences), "INCREMENTAL_INPUT_DRIFT")
    receipt = {"schema": "V9_DEV_INCREMENTAL_RANK_DIAGNOSTIC_V1" if diagnostic_only else "V9_DEV_INCREMENTAL_REPEAT_1K_V2",
               "rounds": [a, b], "run": os.environ["GITHUB_RUN_ID"], "attempt": os.environ["GITHUB_RUN_ATTEMPT"],
               "diagnosticComplete": False, "acceptanceEvaluated": False}
    if os.environ.get("JORNADA_P3_TARGET_ORDER") == "cpf-vigente":
        from incremental_cpf_review import summarize
        totals = summarize(a["cuts"])
        require(totals == summarize(b["cuts"]) and
                [c["cpfReview"] for c in a["cuts"]] == [c["cpfReview"] for c in b["cuts"]], "CPF_REVIEW_REPRODUCIBILITY")
        receipt["cpfReview"] = totals
    receipt["differences" if diagnostic_only else "legacyDifferences"] = differences
    report_path = Path(os.environ["RUNNER_TEMP"]) / "v9-incremental-repeat.json"
    if accepted2099.selected():
        receipt['acceptedDevProfiles']=accepted2099.read_reports([a['attempt'],b['attempt']])
    histories = [{}, {}]
    comparisons = []
    for ordinal in range(1, 9):
        tables = []
        for number, history in enumerate(histories, 1):
            folder = root / f"round-{number}"
            with gzip.open(folder / f"private-cut-{ordinal}.json.gz", "rt", encoding="utf-8") as stream:
                private = json.load(stream)
            with (folder / f"rank-{ordinal}.json").open() as stream:
                witness = json.load(stream)
            require(uuid.UUID(witness["run"]) == uuid.UUID(private["run"]) and
                    uuid.UUID(witness["delivery"]) == uuid.UUID(private["delivery"]), "DIAGNOSTIC_RECEIPT_BINDING")
            try:
                normalized = rank.normalize_cut(private["rows"], witness, private["ids"], ordinal, history,
                                                g4=accepted2099.selected() and receipt["acceptedDevProfiles"][number-1]["profile"]["g4"])
                if paired.enabled():
                    provenance = http.get_json(folder / f"provenance-{ordinal}.json")
                    paired.additional_tables(normalized, private["rows"], witness, private["ids"], history, provenance)
                tables.append(normalized)
            except (ValueError, KeyError, TypeError, IndexError) as exc:
                # Invalid keys can contain a private observation or person.
                code = str(exc) if str(exc).startswith("INCREMENTAL_DIAGNOSTIC_") else "INVALID_PRIVATE_ROW"
                receipt.update(diagnosticCuts=comparisons, incompleteCut=ordinal, incompleteRound=number, reason=code)
                write(report_path, receipt)
                raise ValueError(f"{code} cut={ordinal} round={number}") from None
        comparisons.append(rank.compare_cut(*tables, ordinal))
    receipt.update(diagnosticComplete=True, diagnosticCuts=comparisons)
    if paired.enabled():
        require(paired.seal(root) == a["plan"]["sealedInputs"], "PAIRED_FINAL_INPUT")
        passed = all(c["equivalent"] for c in comparisons)
        require(any(c["tables"]["provenance"]["rowsA"] for c in comparisons)
                and comparisons[-1]["tables"]["facts"]["rowsA"] == 16
                and comparisons[-1]["tables"]["cadastralValidity"]["rowsA"] > 0, "PAIRED_COVERAGE")
        variants = [http.get_json(root / f"paired-build-{n}.json") for n in (1, 2)]
        # Historical Processor reproduction pins both variants independently of this workflow checkout.
        expected_variant = "0ddbd40dcbc45ced38e6e36ec68cd52376e0ae1f" if paired.processor_pair() else a["plan"]["commit"]
        paired.verify_builds(variants, expected_variant)
        schema = "P3_PAIRED_PROCESSOR_V1" if paired.processor_pair() else "P3_PAIRED_2011_V1"
        public = dict(schema=schema, run=receipt["run"], attempt=receipt["attempt"],
                      sha=a["plan"]["commit"], variants=variants, sealedInputs=a["plan"]["sealedInputs"],
                      corpusParity=a["plan"]["corpusParity"]["receiptSha256"], winner=a["plan"]["winner"],
                      cuts=comparisons, equivalent=passed)
        filename = "p3-paired-processor.json" if paired.processor_pair() else "p3-paired-2011.json"
        write(Path(os.environ["RUNNER_TEMP"]) / filename, public)
        require(passed, "PAIRED_SEMANTIC_DIVERGENCE")
        return
    if not diagnostic_only:
        from incremental_factual_apis import functional_receipt
        divergent = [cut["cut"] for cut in comparisons if not cut["equivalent"]]
        receipt.update(acceptanceEvaluated=False, p3Passed=False, reproducible=not divergent, divergentCuts=divergent)
        try:
            functional = functional_receipt(b,http.get_json(root/"round-2"/"apoio-tipo.json"),
                                                         os.environ["GITHUB_SHA"],receipt["run"],receipt["attempt"],
                                                         http.get_json(root/"round-2"/"directed-fact.json"),
                                                         accepted_profile=accepted2099.selected())
            require(os.environ["P3_SECOND_ROUND_OUTCOME"] == "success", "INCREMENTAL_ROUND_FAILED")
            receipt["functional1k"] = functional
        except (ValueError, OSError, TypeError, KeyError) as exc:
            receipt["functionalStatus"] = "FAIL"
            receipt["reason"] = ("DIRECTED_FUNCTIONAL_PROOF_REQUIRED" if str(exc)=="DIRECTED_FUNCTIONAL_PROOF_REQUIRED"
                                 else "INCREMENTAL_FUNCTIONAL_PROOF_INCOMPLETE")
            write(report_path,receipt)
            raise ValueError(receipt["reason"]) from None
        receipt.update(acceptanceEvaluated=True, functionalStatus="PASS", p3Passed=not divergent)
    write(report_path, receipt)
    if not diagnostic_only:
        require(receipt["reproducible"], "INCREMENTAL_SEMANTIC_DIVERGENCE")


if __name__ == "__main__":
    try:
        {"measure":measure,"compare":compare}[sys.argv[1]](Path(os.environ["JORNADA_V9_E2E_PRIVATE_ROOT"]))
    except (OSError, ValueError, TypeError, KeyError, IndexError, StopIteration, subprocess.SubprocessError) as error:
        # SQL keys and HTTP error bodies can carry private observation values.
        reason = str(error) if type(error) is ValueError else ""
        if not re.fullmatch(r"[A-Z][A-Z_0-9]{2,90}(?: exit=-?[0-9]+(?: msg=[0-9]+ level=[0-9]+ state=[0-9]+)?)?", reason):
            reason = "INCREMENTAL_PRIVATE_STEP_FAILED"
        raise SystemExit(reason) from None
