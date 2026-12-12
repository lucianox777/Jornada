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


def publication_statements(sql,database):
    """Instruction locator for the local engineering case; never export SQL text."""
    from pathlib import Path
    source=(Path(__file__).resolve().parents[2]/'database/dev/RunnerThresholdGrant.sql').read_text()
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
