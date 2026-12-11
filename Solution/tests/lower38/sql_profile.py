"""Read-only aggregate query diagnostics in an explicitly disposable engineering database."""
import json


def install(sql, database, attempt):
    sql(database, f"""
        EXEC runner_dev.assert_attempt '{attempt}';
        ALTER DATABASE [{database}] SET QUERY_STORE=ON
          (OPERATION_MODE=READ_WRITE,QUERY_CAPTURE_MODE=ALL,MAX_STORAGE_SIZE_MB=64);
        IF EXISTS(SELECT 1 FROM sys.query_store_plan WHERE is_forced_plan=1)
          THROW 53006,'ENGINEERING_PROFILE_FORCED_PLAN',1;
    """)


def snapshot(sql, database):
    sql(database, "EXEC sys.sp_query_store_flush_db;")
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
        WITH operators AS (
          SELECT CONVERT(varchar(16),q.query_hash,2) hash,
            op.node.value('@PhysicalOp','nvarchar(80)') AS physicalOperator
          FROM sys.query_store_query q JOIN sys.query_store_plan p ON p.query_id=q.query_id
          CROSS APPLY (SELECT TRY_CONVERT(xml,p.query_plan) AS plan_xml) parsed
          CROSS APPLY parsed.plan_xml.nodes(
            'declare default element namespace "http://schemas.microsoft.com/sqlserver/2004/07/showplan"; //RelOp') op(node))
        SELECT (SELECT hash,physicalOperator,COUNT_BIG(*) AS estimatedPlanOccurrences
                FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
        FROM operators GROUP BY hash,physicalOperator;
    """, json_rows=True)
    return [json.loads(line) for line in raw.splitlines() if line.strip()]
