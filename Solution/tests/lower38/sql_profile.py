"""Read-only aggregate query diagnostics in an explicitly disposable engineering database."""
import json
import re


def install(sql, database, attempt):
    sql(database, f"""
        EXEC runner_dev.assert_attempt '{attempt}';
        ALTER DATABASE [{database}] SET QUERY_STORE=ON
          (OPERATION_MODE=READ_WRITE,QUERY_CAPTURE_MODE=ALL,MAX_STORAGE_SIZE_MB=128);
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
          CASE WHEN t.query_sql_text LIKE '%blocking_chave_v9%' AND t.query_sql_text LIKE '%COUNT_BIG%'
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
          CASE WHEN t.query_sql_text LIKE '%blocking_chave_v9%' AND t.query_sql_text LIKE '%COUNT_BIG%'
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
                SELECT (SELECT q.query_id,p.plan_id,r.execution_type,r.count_executions,
                    LEFT(t.query_sql_text,4000) AS template,IIF(LEN(t.query_sql_text)>4000,1,0) AS templateTruncated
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
                # Strip every literal and comment before retaining a SQL shape.
                template=re.sub(r"N?'(?:''|[^'])*(?:'|$)", "'?'", row.pop("template"), flags=re.IGNORECASE)
                template=re.sub(r'"(?:""|[^"])*(?:"|$)', '"?"', template)
                template=re.sub(r"/\*.*?\*/|--[^\n]*", "", template, flags=re.DOTALL)
                template=re.sub(r"\b[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}\b", "UUID", template)
                template=re.sub(r"\b0x[0-9a-fA-F]+\b", "0x?", template)
                template=re.sub(r"\b\d+(?:\.\d+)?\b", "?", template)
                details.append(dict(hash=key[0],category=key[1],shape=" ".join(template.split()),**row))
        return dict(scope="QUERY_STORE_CUMULATIVE_STATEMENT_DELTA_APPROXIMATE",
                    status="INCOMPLETE_MUTABLE_QUERY_STORE",totals=None,queries=[],
                    missingQueries=[dict(hash=k[0],category=k[1]) for k in missing],
                    before=list(before.values()),after=list(after.values()),diagnostics=details)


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
