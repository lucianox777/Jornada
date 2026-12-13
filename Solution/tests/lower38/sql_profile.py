"""Read-only aggregate query diagnostics in an explicitly disposable engineering database."""
import json
import re


def install(sql, database, attempt):
    sql(database, f"""
        EXEC runner_dev.assert_attempt '{attempt}';
        ALTER DATABASE [{database}] SET QUERY_STORE=ON
          (OPERATION_MODE=READ_WRITE,QUERY_CAPTURE_MODE=ALL,MAX_STORAGE_SIZE_MB=128,WAIT_STATS_CAPTURE_MODE=ON);
        IF EXISTS(SELECT 1 FROM sys.query_store_plan WHERE is_forced_plan=1)
          THROW 53006,'ENGINEERING_PROFILE_FORCED_PLAN',1;
    """)


def snapshot(sql, database):
    sql(database, """
        IF EXISTS(SELECT 1 FROM sys.database_query_store_options WHERE actual_state_desc<>'READ_WRITE')
          THROW 53007,'ENGINEERING_PROFILE_QUERY_STORE_INCOMPLETE',1;
        EXEC sys.sp_query_store_flush_db;
    """)
    raw = sql(database, """
        WITH summary AS (
        SELECT CONVERT(varchar(16),q.query_hash,2) AS hash,
          CASE WHEN q.object_id=OBJECT_ID(N'runner_dev.consume_threshold_grant') THEN 'grant-consumption'
               WHEN q.object_id=OBJECT_ID(N'qualidade.sp_registrar_conflitos_linkage_publicados') THEN 'conflicts'
               WHEN q.object_id=OBJECT_ID(N'identidade.sp_registrar_transicoes_linkage_run') THEN 'semantic-transitions'
               WHEN t.query_sql_text LIKE '%#runner_proposal%' THEN 'threshold-proposal'
               WHEN t.query_sql_text LIKE '%#runner_evidence%' THEN 'threshold-evidence'
               WHEN q.object_id=OBJECT_ID(N'runner_dev.publish_thresholds') THEN 'threshold-publication'
               WHEN t.query_sql_text LIKE '%sp_getapplock%' THEN 'application-lock'
               WHEN t.query_sql_text LIKE '%blocking_chave_v9%' AND t.query_sql_text LIKE '%COUNT_BIG%'
                 THEN 'candidate-count'
               WHEN t.query_sql_text LIKE '%blocking_chave_v9%' AND t.query_sql_text LIKE '%gold.pessoa%'
                 AND t.query_sql_text LIKE '%ORDER BY%' THEN 'candidate-read'
               WHEN t.query_sql_text LIKE '%blocking_chave_v9%' THEN 'blocking'
               WHEN t.query_sql_text LIKE '%vinculo_corrente%' THEN 'current-link'
               WHEN t.query_sql_text LIKE '%identity_map%' THEN 'identity-map'
               WHEN t.query_sql_text LIKE '%gold.pessoa%' THEN 'gold'
               WHEN t.query_sql_text LIKE '%silver.%' THEN 'silver'
               ELSE 'other' END AS category,
          SUM(CONVERT(bigint,r.count_executions)) AS executions,
          SUM(r.avg_logical_io_reads*r.count_executions) AS logicalReads,
          SUM(r.avg_cpu_time*r.count_executions) AS cpuUs,
          SUM(r.avg_duration*r.count_executions) AS durationUs
        FROM sys.query_store_query q
        JOIN sys.query_store_query_text t ON t.query_text_id=q.query_text_id
        JOIN sys.query_store_plan p ON p.query_id=q.query_id
        JOIN sys.query_store_runtime_stats r ON r.plan_id=p.plan_id
        WHERE t.query_sql_text NOT LIKE '%query_store%'
        GROUP BY q.query_hash,
          CASE WHEN q.object_id=OBJECT_ID(N'runner_dev.consume_threshold_grant') THEN 'grant-consumption'
               WHEN q.object_id=OBJECT_ID(N'qualidade.sp_registrar_conflitos_linkage_publicados') THEN 'conflicts'
               WHEN q.object_id=OBJECT_ID(N'identidade.sp_registrar_transicoes_linkage_run') THEN 'semantic-transitions'
               WHEN t.query_sql_text LIKE '%#runner_proposal%' THEN 'threshold-proposal'
               WHEN t.query_sql_text LIKE '%#runner_evidence%' THEN 'threshold-evidence'
               WHEN q.object_id=OBJECT_ID(N'runner_dev.publish_thresholds') THEN 'threshold-publication'
               WHEN t.query_sql_text LIKE '%sp_getapplock%' THEN 'application-lock'
               WHEN t.query_sql_text LIKE '%blocking_chave_v9%' AND t.query_sql_text LIKE '%COUNT_BIG%'
                 THEN 'candidate-count'
               WHEN t.query_sql_text LIKE '%blocking_chave_v9%' AND t.query_sql_text LIKE '%gold.pessoa%'
                 AND t.query_sql_text LIKE '%ORDER BY%' THEN 'candidate-read'
               WHEN t.query_sql_text LIKE '%blocking_chave_v9%' THEN 'blocking'
               WHEN t.query_sql_text LIKE '%vinculo_corrente%' THEN 'current-link'
               WHEN t.query_sql_text LIKE '%identity_map%' THEN 'identity-map'
               WHEN t.query_sql_text LIKE '%gold.pessoa%' THEN 'gold'
               WHEN t.query_sql_text LIKE '%silver.%' THEN 'silver'
               ELSE 'other' END)
        SELECT (SELECT hash,category,executions,logicalReads,cpuUs,durationUs
                FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) FROM summary;
    """, json_rows=True)
    return {(r["hash"],r["category"]):r for line in raw.splitlines() if line.strip()
            for r in [json.loads(line)]}


def difference(before, after):
    if before.keys() - after.keys():
        print("ENGINEERING_PROFILE_QUERY_STORE_RESET " + json.dumps(dict(
            beforeQueries=len(before),afterQueries=len(after),
            missing=[before[key] for key in sorted(before.keys()-after.keys())])),flush=True)
        raise ValueError("ENGINEERING_PROFILE_QUERY_STORE_RESET")
    rows = []
    for key, row in after.items():
        values = {}
        for field in ("executions","logicalReads","cpuUs","durationUs"):
            change = row[field]-before.get(key,{}).get(field,0)
            if change < -1e-4:
                raise ValueError("ENGINEERING_PROFILE_QUERY_STORE_RESET")
            values[field] = max(0,change)
        if values["executions"]:
            rows.append(dict(hash=key[0],category=key[1],**values))
    return dict(scope="QUERY_STORE_CUMULATIVE_STATEMENT_DELTA_APPROXIMATE",
                totals={field:sum(r[field] for r in rows) for field in
                        ("executions","logicalReads","cpuUs","durationUs")},
                queries=sorted(rows,key=lambda r:r["logicalReads"],reverse=True))


def plan_operators(sql, database):
    raw = sql(database, """
        DECLARE @plans TABLE(hash varchar(16),plan_xml xml);
        INSERT @plans(hash,plan_xml)
        SELECT CONVERT(varchar(16),q.query_hash,2),TRY_CONVERT(xml,p.query_plan)
        FROM sys.query_store_query q JOIN sys.query_store_plan p ON p.query_id=q.query_id
        JOIN sys.query_store_query_text t ON t.query_text_id=q.query_text_id
        WHERE t.query_sql_text NOT LIKE '%query_store%';
        WITH operators AS (
          SELECT p.hash,
            op.node.value('@PhysicalOp','nvarchar(80)') AS physicalOperator,
            op.node.value('declare default element namespace "http://schemas.microsoft.com/sqlserver/2004/07/showplan"; (./*/Object/@Schema)[1]','nvarchar(128)') AS schemaName,
            op.node.value('declare default element namespace "http://schemas.microsoft.com/sqlserver/2004/07/showplan"; (./*/Object/@Table)[1]','nvarchar(128)') AS tableName,
            op.node.value('declare default element namespace "http://schemas.microsoft.com/sqlserver/2004/07/showplan"; (./*/Object/@Index)[1]','nvarchar(128)') AS indexName,
            op.node.value('@EstimateRows','nvarchar(80)') AS estimatedRows,
            op.node.value('(@EstimatedRowsRead)[1]','nvarchar(80)') AS estimatedRowsRead
          FROM @plans p
          CROSS APPLY p.plan_xml.nodes(
            'declare default element namespace "http://schemas.microsoft.com/sqlserver/2004/07/showplan"; //RelOp') op(node))
        SELECT (SELECT hash,physicalOperator,schemaName,
                  IIF(tableName LIKE '[[]#%',N'TEMP_TABLE',tableName) AS tableName,
                  IIF(tableName LIKE '[[]#%',N'TEMP_INDEX',indexName) AS indexName,
                  estimatedRows,estimatedRowsRead,COUNT_BIG(*) AS estimatedPlanOccurrences
                FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
        FROM operators GROUP BY hash,physicalOperator,schemaName,
                  IIF(tableName LIKE '[[]#%',N'TEMP_TABLE',tableName),
                  IIF(tableName LIKE '[[]#%',N'TEMP_INDEX',indexName),estimatedRows,estimatedRowsRead;
    """, json_rows=True,timeout=30)
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def observed_difference(sql, database, before, after):
    """Query Store is advisory. Never report incomplete deltas as complete IO.

    Functional/census guards are independent and remain fail-closed. A missing
    diagnostic row is preserved explicitly, not counted as zero or discarded.
    """
    try:
        result = difference(before,after)
        result["status"] = "COMPLETE_OBSERVED_DELTA"
        return result
    except ValueError as exc:
        if str(exc) != "ENGINEERING_PROFILE_QUERY_STORE_RESET":
            raise
        missing = sorted(before.keys()-after.keys())
        details = []
        for key in missing:
            if not re.fullmatch(r"[0-9A-F]{16}",key[0]):
                raise ValueError("ENGINEERING_PROFILE_HASH")
            raw = sql(database, """
                SELECT (SELECT q.query_id,p.plan_id,r.execution_type,r.count_executions
                    FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
                FROM sys.query_store_query q JOIN sys.query_store_query_text t ON t.query_text_id=q.query_text_id
                LEFT JOIN sys.query_store_plan p ON p.query_id=q.query_id
                LEFT JOIN sys.query_store_runtime_stats r ON r.plan_id=p.plan_id
                WHERE q.query_hash=CONVERT(binary(8),'"""+key[0]+"""',2);
            """,json_rows=True)
            for line in raw.splitlines():
                if not line.strip():
                    continue
                row=json.loads(line)
                # V2: no SQL shape or text leaves the disposable database.
                row.pop("template",None)
                details.append(dict(hash=key[0],category=key[1],**row))
        return dict(scope="QUERY_STORE_CUMULATIVE_STATEMENT_DELTA_APPROXIMATE",
                    status="INCOMPLETE_MUTABLE_QUERY_STORE",totals=None,queries=[],
                    missingQueries=[dict(hash=k[0],category=k[1]) for k in missing],
                    before=list(before.values()),after=list(after.values()),diagnostics=details)


def wait_snapshot(sql,database):
    raw=sql(database,"""
        SELECT (SELECT CONVERT(varchar(16),q.query_hash,2) hash,w.wait_category category,
                       SUM(w.total_query_wait_time_ms) waitMs
                FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
        FROM sys.query_store_query q JOIN sys.query_store_query_text t ON t.query_text_id=q.query_text_id
        JOIN sys.query_store_plan p ON p.query_id=q.query_id
        JOIN sys.query_store_wait_stats w ON w.plan_id=p.plan_id
        WHERE t.query_sql_text NOT LIKE '%query_store%'
        GROUP BY q.query_hash,w.wait_category;
        """,json_rows=True)
    rows=[json.loads(line) for line in raw.splitlines() if line.strip()]
    if any(not re.fullmatch(r"[0-9A-F]{16}",r["hash"]) or type(r["category"]) is not int
           or not 0<=r["category"]<=23 or r["waitMs"]<0 for r in rows):
        raise ValueError("ENGINEERING_PROFILE_WAIT_SCHEMA")
    return {(r["hash"],r["category"]):r for r in rows}


def wait_difference(before,after):
    missing=before.keys()-after.keys()
    regressed=[key for key in before.keys()&after.keys() if after[key]["waitMs"]<before[key]["waitMs"]]
    if missing or regressed:
        return dict(status="INCOMPLETE_MUTABLE_QUERY_STORE",waitMs=None,queries=[],
                    missingCounters=len(missing),regressedCounters=len(regressed))
    rows=[dict(hash=row["hash"],category=row["category"],
               waitMs=row["waitMs"]-before.get(key,dict(waitMs=0))["waitMs"])
          for key,row in after.items()]
    return dict(status="COMPLETE_OBSERVED_DELTA",waitMs=sum(r["waitMs"] for r in rows),queries=rows,
                scope="QUERY_STORE_WAIT_INTERVAL_SUM_NOT_RUNNER_WALL_CLOCK")


def compilation_counters(sql,database):
    """Retained candidate compile counters, not exclusive wall time.

    Like other Query Store diagnostics these may omit evicted entries; never
    subtract their sum from an observed phase or claim complete reconciliation.
    """
    raw=sql(database,"""
        SELECT COUNT_BIG(*) AS queryVariants,COALESCE(SUM(q.count_compiles),0) AS compiles,
          COALESCE(SUM(q.avg_compile_duration*q.count_compiles),0) AS compileDurationMicroseconds,
          COALESCE(MAX(LEN(t.query_sql_text)),0) AS maximumStatementCharacters
        FROM sys.query_store_query q JOIN sys.query_store_query_text t ON t.query_text_id=q.query_text_id
        WHERE q.object_id=0 AND t.query_sql_text NOT LIKE '%query_store%'
          AND t.query_sql_text LIKE '%blocking_chave_v9%' AND t.query_sql_text LIKE '%gold.pessoa%'
        FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;
    """,json_rows=True,timeout=15)
    return dict(scope='RETAINED_QUERY_STORE_CANDIDATE_COMPILES_NOT_EXCLUSIVE_TIME',counters=json.loads(raw))


def publication_statements(sql,database,source_path=None):
    """Instruction locator for the local engineering case; never export SQL text."""
    from pathlib import Path
    source=(source_path or Path(__file__).resolve().parents[2]/'database/dev/RunnerThresholdGrant.sql').read_text()
    normal_source=re.sub(r'\s+',' ',source)
    raw=sql(database,"""
        EXEC sys.sp_query_store_flush_db;
        SELECT (SELECT CONVERT(varchar(16),q.query_hash,2) hash,
          OBJECT_SCHEMA_NAME(q.object_id)+'.'+OBJECT_NAME(q.object_id) module,
          t.query_sql_text template,SUM(r.count_executions) executions,
          SUM(r.avg_logical_io_reads*r.count_executions) logicalReads,
          SUM(r.avg_cpu_time*r.count_executions) cpuUs,
          SUM(r.avg_duration*r.count_executions) durationUs
          FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
        FROM sys.query_store_query q JOIN sys.query_store_query_text t ON t.query_text_id=q.query_text_id
        JOIN sys.query_store_plan p ON p.query_id=q.query_id
        JOIN sys.query_store_runtime_stats r ON r.plan_id=p.plan_id
        WHERE t.query_sql_text NOT LIKE '%query_store%' AND
          (q.object_id=OBJECT_ID(N'runner_dev.publish_thresholds') OR
           t.query_sql_text LIKE '%#runner_evidence%' OR t.query_sql_text LIKE '%#runner_proposal%')
        GROUP BY q.query_hash,q.object_id,t.query_sql_text;
    """,json_rows=True)
    result=[]
    for line in raw.splitlines():
        if not line.strip():continue
        row=json.loads(line);text=row.pop('template');text=re.sub(r'\s+',' ',text).strip().rstrip(';')
        # Match only a literal statement prefix. No private SQL/parameters enter the receipt.
        prefix=text[:min(len(text),160)]
        match=re.search(r'\s+'.join(re.escape(token) for token in prefix.split()),source)
        row['sourceLine']=None if match is None else source[:match.start()].count('\n')+1
        low=text.lower()
        row['operation']=next((name for token,name in (
            ('isjson(', 'model-json-guard'),('json_value(', 'model-json-guard'),
            ('#runner_evidence','lower-evidence'),('#runner_members','current-version-consensus'),
            ('#vigencia','vigency'),('insert identidade.pessoa_origem_progressiva_evento','origin-event'),
            ('update p set','origin-update'),('#dt10_rows','publication-rows'),
            ('#dt10_leaders','publication-leaders')) if token in low),'other')
        result.append(row)
    return dict(scope='LOCAL_QUERY_STORE_CUMULATIVE_TWO_CUTS_NOT_EXCLUSIVE_PHASE',statements=result)


def policy_guard_equivalence(sql,database,candidate_path):
    """Evaluate old/new guards over temporary adversarial frames, never publish.

    Raw leader/model inputs come from an ACTUAL Runner lower publication.
    Only connection-local test tables are changed; no grant or business row is edited.
    """
    import subprocess
    old=subprocess.check_output(['git','show','4bf1d7fb2c105f75fbd226f4879802cdd3c16bab:Solution/database/dev/RunnerThresholdGrant.sql'],text=True)
    new=candidate_path.read_text()
    def block(source):
        a=source.index('    IF EXISTS(',source.index('-- DT-10 V9: the lower nonmatch'))
        b=source.index('        -- The DT-15 approval',a)
        return source[a:b]+'\nEND;\n'
    setup="""
    DECLARE @linkage_run_id uniqueidentifier=(SELECT TOP(1) h.linkage_run_id
      FROM identidade.linkage_run h JOIN identidade.linkage_resultado r ON r.linkage_run_id=h.linkage_run_id
      WHERE h.status='PUBLICADO' AND r.motivo_publicacao='NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO'
      ORDER BY h.publicado_em DESC);
    IF @linkage_run_id IS NULL THROW 53008,'ENGINEERING_GUARD_REQUIRES_REAL_PUBLICATION',1;
    SELECT TOP(1) CAST(NULL AS bigint) replay_version,r.resultado_publicacao,
      N'LIMIAR_INFERIOR_V9_GOVERNADO' proposal_reason,r.politica_publicacao_versao,
      r.pessoa_observacao_id leader_observacao_id,r.modelo_id,r.modelo_versao,
      r.motivo_publicacao,r.universo_referencia
    INTO #dt10_leaders FROM identidade.linkage_resultado r WHERE r.linkage_run_id=@linkage_run_id
      AND r.motivo_publicacao='NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO';
    SELECT m.modelo_id,9 modelo_versao,o.payload_fitted snapshot_bytes,
      HASHBYTES('SHA2_256',o.payload_fitted) snapshot_sha256,
      CONVERT(binary(32),o.fit_fingerprint_sha256,2) fit_fingerprint,
      CONVERT(decimal(38,28),0.05) limiar_inferior,CONVERT(decimal(38,28),0.95) limiar_superior,
      l.politica_publicacao_versao politica_versao,1 habilitada
    INTO #runner_policy FROM #dt10_leaders l JOIN identidade.modelo_linkage m ON m.modelo_id=l.modelo_id
    JOIN identidade.modelo_linkage_v9_operacional o ON o.modelo_id=m.modelo_id;
    ALTER TABLE #runner_policy ALTER COLUMN snapshot_bytes varbinary(max) NULL;
    SELECT @linkage_run_id run_id,p.modelo_id model_id,p.snapshot_sha256 snapshot_hash,
      p.limiar_inferior lower_threshold,p.limiar_superior upper_threshold INTO #runner_scope FROM #runner_policy p;
    SELECT * INTO #original_policy FROM #runner_policy;
    DECLARE @out TABLE(scenario varchar(40),variant varchar(10),sqlNumber int);
    """
    scenarios=[('valid',''),('duplicate-valid','INSERT #runner_policy SELECT * FROM #original_policy;'),
      ('disabled-corrupt',"INSERT #runner_policy SELECT * FROM #original_policy; UPDATE TOP(1) #runner_policy SET habilitada=0,snapshot_bytes=0x7B;"),
      ('unmatched-corrupt',"INSERT #runner_policy SELECT * FROM #original_policy; UPDATE TOP(1) #runner_policy SET politica_versao='UNMATCHED',snapshot_bytes=0x7B;"),
      ('matching-corrupt',"UPDATE #runner_policy SET snapshot_bytes=snapshot_bytes+0x20;"),
      ('null-snapshot',"UPDATE #runner_policy SET snapshot_bytes=NULL;"),
      ('missing-policy','DELETE #runner_policy;'),
      ('threshold-mismatch','UPDATE #runner_policy SET limiar_superior=0.96;')]
    script=setup
    for scenario,mutation in scenarios:
        for label,guard in [('baseline',block(old)),('candidate',block(new))]:
            script+='\nDELETE #runner_policy; INSERT #runner_policy SELECT * FROM #original_policy;\n'+mutation+'\n'
            script+="BEGIN TRY\nEXEC sys.sp_executesql N'"+guard.replace("'","''")+"',N'@linkage_run_id uniqueidentifier',@linkage_run_id;\n"
            script+=f"INSERT @out VALUES('{scenario}','{label}',0); END TRY BEGIN CATCH INSERT @out VALUES('{scenario}','{label}',ERROR_NUMBER()); END CATCH;\n"
    script+="SELECT (SELECT scenario,variant,sqlNumber FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) FROM @out;"
    raw=sql(database,script,json_rows=True);rows=[json.loads(line) for line in raw.splitlines() if line.strip()]
    assert len(rows)==16
    for name,_ in scenarios:
        pair=[r['sqlNumber'] for r in rows if r['scenario']==name]
        if len(pair)!=2 or pair[0]!=pair[1]:raise ValueError('ENGINEERING_POLICY_GUARD_DIFFERENCE')
        expected=0 if name in ('valid','duplicate-valid','disabled-corrupt','unmatched-corrupt') else 51830
        if pair!=[expected,expected]:raise ValueError('ENGINEERING_POLICY_GUARD_EXPECTATION')
    return dict(scope='TEMPORARY_VALIDATION_ONLY_ACTUAL_RUNNER_INPUT_NO_PUBLICATION',passed=True,scenarios=rows)


def load_counters(sql,database):
    """One read-only post-integrity census; time is already inside the parent cut."""
    import time
    began=time.monotonic()
    raw=sql(database,"""
        SELECT (SELECT
          (SELECT COUNT_BIG(*) FROM silver.pessoa_observacao) AS versions,
          (SELECT COUNT_BIG(*) FROM identidade.pessoa_origem_progressiva) AS progressiveOrigins,
          (SELECT COUNT_BIG(*) FROM gold.pessoa) AS goldPeople,
          (SELECT COUNT_BIG(*) FROM gold.pessoa WHERE estado_identidade='REFERENCIA') AS goldReferences,
          (SELECT COUNT_BIG(*) FROM identidade.pessoa_origem_progressiva_evento) AS originEvents,
          (SELECT COUNT_BIG(*) FROM identidade.linkage_transicao_semantica) AS semanticLedger,
          (SELECT COUNT_BIG(*) FROM identidade.linkage_resultado) AS resultRows,
          (SELECT COUNT_BIG(*) FROM identidade.linkage_resultado WHERE publicado_em IS NOT NULL) AS publishedRows,
          (SELECT MAX(DATALENGTH(payload_fitted)) FROM identidade.modelo_linkage_v9_operacional) AS snapshotBytes
          FOR JSON PATH,INCLUDE_NULL_VALUES,WITHOUT_ARRAY_WRAPPER);
    """,json_rows=True)
    counters=json.loads(raw)
    if not isinstance(counters,dict) or not counters or any(not (k=='snapshotBytes' and v is None) and (type(v) is not int or v<0) for k,v in counters.items()):
        raise ValueError('ENGINEERING_LOAD_COUNTER_SCHEMA')
    return dict(counters=counters,observerSeconds=time.monotonic()-began,
                timingScope='SUBSET_OF_PARENT_INTEGRITY_DO_NOT_ADD')


def costly_statements(sql,database):
    """Retained Query Store statement census. Raw SQL stays private in this local run."""
    raw=sql(database,"""
        EXEC sys.sp_query_store_flush_db;
        SELECT TOP(75) (SELECT CONVERT(varchar(16),q.query_hash,2) hash,
          OBJECT_SCHEMA_NAME(q.object_id)+'.'+OBJECT_NAME(q.object_id) module,
          SUM(r.count_executions) executions,
          SUM(r.avg_logical_io_reads*r.count_executions) logicalReads,
          SUM(r.avg_cpu_time*r.count_executions) cpuUs,
          SUM(r.avg_duration*r.count_executions) durationUs,
          t.query_sql_text template FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
        FROM sys.query_store_query q JOIN sys.query_store_query_text t ON t.query_text_id=q.query_text_id
        JOIN sys.query_store_plan p ON p.query_id=q.query_id
        JOIN sys.query_store_runtime_stats r ON r.plan_id=p.plan_id
        WHERE t.query_sql_text NOT LIKE '%SELECT TOP(75)%'
        GROUP BY q.query_hash,q.object_id,t.query_sql_text
        ORDER BY SUM(r.avg_cpu_time*r.count_executions) DESC;
    """,json_rows=True)
    private=[json.loads(line) for line in raw.splitlines() if line.strip()]
    public=[]
    for row in private:
        if not re.fullmatch('[0-9A-F]{16}',row['hash']):raise ValueError('ENGINEERING_QUERY_HASH')
        data={k:v for k,v in row.items() if k!='template'}
        text=row['template'].lower()
        data['operation']=next((label for token,label in (
            ('query_store','instrument-query-store'),('as semanticledger','instrument-load-census'),
            ('isjson(', 'model-json-guard'),('json_value(', 'model-json-guard'),
            ('pessoa_confirmacao_cadastral','cadastral-provenance'),
            ('blocking_chave_v9','blocking'),('vinculo_corrente','current-link'),
            ('identity_map','identity-map'),('silver.pessoa_observacao','silver'),
            ('gold.pessoa','gold')) if token in text),'other')
        public.append(data)
    return dict(scope='RETAINED_CUMULATIVE_STATEMENTS_NOT_EXCLUSIVE_PHASE_OR_SQL_CPU_TOTAL',statements=public),private
