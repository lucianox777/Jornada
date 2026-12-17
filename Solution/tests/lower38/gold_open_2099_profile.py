"""#2099 public-control query/plan diagnosis, engineering B; no #38 or scoring.

Uses the existing offline disposable SQL lifecycle and canonical query export.
The optional RECOMPILE trial changes SQL execution planning only. Any row or
canonical-state discrepancy stops immediately; timings are never equivalence.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import runpy
import re
import shutil
import subprocess
import sys
import tempfile
import time

SOLUTION=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(SOLUTION/'scripts'),str(SOLUTION/'tests/lower38')]
import sql_profile
from sql_layout import CONTENT


def run(args):
    os.umask(0o077)
    # Resolve invocation paths before changing directory; reject missing builds
    # before creating SQL so the dotnet SDK can never replace a missing probe.
    args.queries=args.queries.resolve(strict=True);args.output=args.output.resolve()
    if args.probe_root is not None:
        args.probe_root=args.probe_root.resolve(strict=True)
        for file in ('Jornada.Integration.Tests.dll','Jornada.Integration.Tests.runtimeconfig.json','Jornada.Linkage.Runner.dll'):
            if not (args.probe_root/file).is_file():raise ValueError('GOLD2099_READER_BUILD_REQUIRED')
    if args.reader_control is not None:args.reader_control=args.reader_control.resolve(strict=True)
    os.chdir(SOLUTION)
    if os.environ.get('GITHUB_ACTIONS') is not None:raise ValueError('GOLD2099_ENGINEERING_LOCAL_ONLY')
    exported=json.loads(args.queries.read_bytes())
    if exported['winner']!='eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09' or exported['scope']!='ENGINEERING_B_PUBLIC_CONTROL_SQL_ONLY':
        raise ValueError('GOLD2099_CONTROL_BINDING')
    report=dict(scope='ENGINEERING_B_PUBLIC_QUERY_PROFILE_NOT_SCIENTIFIC_MEASUREMENT',construction='DETERMINISTIC_ORDINAL_HASH_ENGINEERING2099_NOT_CUSTODIED_CORPUS',control=exported['winner'],runtimeBinarySha256=hashlib.sha256((args.probe_root/'Jornada.Linkage.Runner.dll').read_bytes()).hexdigest() if args.probe_root else None,queryExportSha256=hashlib.sha256(args.queries.read_bytes()).hexdigest(),instrumentSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),results=[],cleanup=False)
    def save():args.output.write_text(json.dumps(report,indent=2))
    def literal(x):return 'NULL' if x is None else "N'"+str(x).replace("'","''")+"'"
    def execute(case,trial):
        sql=case['sql']
        if trial=='materialize':
            q=case['union']
            sql=("SELECT c.pessoa_uuid INTO #gold2099_stream FROM ("+q+") c;\n"
                 "SELECT g.pessoa_uuid FROM #gold2099_stream c INNER JOIN gold.pessoa g ON g.pessoa_uuid=c.pessoa_uuid "
                 "WHERE g.estado_identidade=N'REFERENCIA' ORDER BY g.pessoa_uuid; DROP TABLE #gold2099_stream;\n"
                 "SELECT c.pessoa_uuid INTO #gold2099_verify FROM ("+q+") c;\n"
                 "SELECT verified.pessoa_uuid,COUNT_BIG(CASE WHEN verified.estado_identidade=N'REFERENCIA' "
                 "THEN verified.pessoa_uuid END) OVER(),verified.estado_identidade FROM(VALUES(1)) seed(n) "
                 "LEFT JOIN(SELECT c.pessoa_uuid,g.estado_identidade FROM #gold2099_verify c "
                 "LEFT JOIN gold.pessoa g ON g.pessoa_uuid=c.pessoa_uuid) verified ON 1=1 "
                 "ORDER BY verified.pessoa_uuid; DROP TABLE #gold2099_verify;")
        if trial=='recompile':sql=sql.replace('ORDER BY g.pessoa_uuid;','ORDER BY g.pessoa_uuid OPTION(RECOMPILE);').replace('ORDER BY verified.pessoa_uuid;','ORDER BY verified.pessoa_uuid OPTION(RECOMPILE);')
        tag='GOLD2099_PROFILE_'+str(trial).upper()
        sql=re.sub(r'\bg\b','g_'+tag,sql)
        sql=re.sub(r'\bverified\b','verified_'+tag,sql)
        if trial=='materialize':sql=sql.replace('#gold2099_stream','#gold2099_stream_'+tag).replace('#gold2099_verify','#gold2099_verify_'+tag)
        types={'NVarChar':'nvarchar','VarChar':'varchar','Char':'char','NChar':'nchar'}
        signature=','.join(p['name']+' '+types[p['type']]+'('+str(p['size'])+')' for p in case['parameters'])
        bindings=','.join(p['name']+'='+literal(p['value']) for p in case['parameters'])
        return 'SET TRANSACTION ISOLATION LEVEL SNAPSHOT; BEGIN TRANSACTION; EXEC sys.sp_executesql '+literal(sql)+','+literal(signature)+','+bindings+'; COMMIT;'
    def tagged_stats(sql,db,tag):
        raw=sql(db,f"""
        EXEC sys.sp_query_store_flush_db;
        SELECT q.query_id,SUM(r.count_executions) executions,
          SUM(r.avg_logical_io_reads*r.count_executions) logicalReads,
          SUM(r.avg_cpu_time*r.count_executions) cpuUs,
          SUM(r.avg_duration*r.count_executions) durationUs,
          MAX(q.count_compiles) compiles
        FROM sys.query_store_query q JOIN sys.query_store_query_text t ON t.query_text_id=q.query_text_id
        JOIN sys.query_store_plan p ON p.query_id=q.query_id
        JOIN sys.query_store_runtime_stats r ON r.plan_id=p.plan_id
        WHERE t.query_sql_text NOT LIKE '%query_store%' AND t.query_sql_text LIKE '%GOLD2099_PROFILE_{tag.upper()}%'
        GROUP BY q.query_id FOR JSON PATH;
        """,json_rows=True)
        return json.loads(raw) if raw.strip() else []
    def delta(before,after):
        fields=('executions','logicalReads','cpuUs','durationUs','compiles')
        old={r['query_id']:r for r in before};new={r['query_id']:r for r in after}
        if not new:return dict(status='UNAVAILABLE_TAG_NOT_CAPTURED')
        if old.keys()-new.keys():return dict(status='UNAVAILABLE_QUERY_STORE_EVICTION')
        values={f:sum(r[f]-old.get(k,{}).get(f,0) for k,r in new.items()) for f in fields}
        if any(v<0 for v in values.values()):return dict(status='UNAVAILABLE_QUERY_STORE_RESET')
        return dict(status='RETAINED_QUERY_STORE_DELTA_NOT_PARENT_TIME',**values)
    save()
    local=runpy.run_path('scripts/incremental-local-first-cut.py')
    try:
      with tempfile.TemporaryDirectory(prefix='gold2099-',dir='/tmp') as folder:
       with local['disposable_sql'](Path(folder)) as state:
        _,_,_,_,db,attempt,sql=state
        if sql(db,"SELECT CASE WHEN OBJECT_ID(N'runner_dev.assert_attempt',N'P') IS NULL THEN 0 ELSE 1 END;")=="0":
          try:
            sql_profile.install(sql,db,attempt)
          except subprocess.CalledProcessError as exc:
            diagnostic=(exc.stdout or '')+(exc.stderr or '')
            if 'Msg 2812' not in diagnostic or 'runner_dev.assert_attempt' not in diagnostic:raise
            report['preparationControl']=dict(missingProcedure='runner_dev.assert_attempt',sqlNumber=2812,reproduced=True)
          else:raise ValueError('GOLD2099_MISSING_ASSERT_NOT_REJECTED')
          sql(db,':r database/dev/RunnerThresholdGrant.sql')
        sql_profile.install(sql,db,attempt)
        for population in (1000,10000,20000):
          # Separate synthetic cohort; no scientific corpus or identity decisions.
          sql(db,f"""
          IF OBJECT_ID('tempdb..#profile_people') IS NOT NULL DROP TABLE #profile_people;
          CREATE TABLE #profile_people(n int PRIMARY KEY,uuid uniqueidentifier NOT NULL);
          INSERT #profile_people
          SELECT TOP({population}) ROW_NUMBER() OVER(ORDER BY (SELECT NULL)),
            CONVERT(uniqueidentifier,CONVERT(binary(16),HASHBYTES('SHA2_256',CONCAT('engineering2099:',ROW_NUMBER() OVER(ORDER BY (SELECT NULL))))))
          FROM sys.all_objects a CROSS JOIN sys.all_objects b;
          INSERT identidade.pessoa(pessoa_uuid,status) SELECT uuid,'ATIVO' FROM #profile_people p
          WHERE NOT EXISTS(SELECT 1 FROM identidade.pessoa i WHERE i.pessoa_uuid=p.uuid);
          INSERT gold.pessoa(pessoa_uuid,cpf,status_cpf,nome_completo,data_nascimento,nome_mae,fontes_distintas,estado_concordancia,estado_identidade,completude_nucleo,atualizado_em)
          SELECT uuid,NULL,'SEM_CPF',N'ANA PAULA SILVA','19900101',N'MARIA SILVA',1,'BASELINE_FONTE_UNICA','REFERENCIA','COMPLETO',SYSDATETIMEOFFSET()
          FROM #profile_people p WHERE NOT EXISTS(SELECT 1 FROM gold.pessoa g WHERE g.pessoa_uuid=p.uuid);
          INSERT identidade.blocking_chave_v9(pessoa_uuid,normalizacao_versao,projection_schema_version,projection_fingerprint_sha256,atributo,valor_normalizado,semantica_temporal,vigencia_inicio)
          SELECT p.uuid,N'IDENTITY_NORMALIZATION_V1',N'{exported['ProjectionSchemaVersion']}',N'{exported['ProjectionFingerprintSha256']}',k.atributo,k.valor,'VERSIONED_ALIAS','2020-01-01T00:00:00+00:00'
          FROM #profile_people p CROSS APPLY(VALUES
           (N'name_prefix_3',CASE WHEN n%100=0 THEN N'JOA' ELSE N'ANA' END),
           (N'name_prefix_4',CASE WHEN n%100=0 THEN N'JOAO' ELSE N'ANA ' END),
           (N'mother_name_prefix_3',N'MAR'),(N'mother_name_prefix_4',N'MARI')) k(atributo,valor)
          WHERE NOT EXISTS(SELECT 1 FROM identidade.blocking_chave_v9 i WHERE i.pessoa_uuid=p.uuid);
          """,timeout=90)
          canonical_before=sql(db,CONTENT);record=dict(population=population,cases=[])
          for case in ([] if args.reader_only else exported['cases']):
            baseline=None
            for label,trial in (('reference','reference'),('recompile-trial','recompile'),('materialize-trial','materialize'),('reference-repeat','reference')):
              before=tagged_stats(sql,db,trial)
              start=time.monotonic();rows=sql(db,execute(case,trial),timeout=90);elapsed=time.monotonic()-start
              measured=delta(before,tagged_stats(sql,db,trial))
              if baseline is None:baseline=rows
              if rows!=baseline or sql(db,CONTENT)!=canonical_before:raise ValueError('GOLD2099_CANONICAL_DIFFERENCE_STOP')
              record['cases'].append(dict(name=case['name'],variant=label,seconds=elapsed,rowsSha256=hashlib.sha256(rows.encode()).hexdigest(),nonemptyOutputLines=len(rows.splitlines()),canonicalUnchanged=True,queryStoreDelta=measured))
          if args.probe_root is not None:
            if args.reader_control is None or hashlib.sha256(args.reader_control.read_bytes()).hexdigest()!=exported['winner']:
              raise ValueError('GOLD2099_READER_CONTROL_BINDING')
            _,_,sid,password,_,_,_=state
            certificate=Path(folder)/local['ROUND']/'sql-server.pem'
            connection=f"Server=127.0.0.1,1433;Database={db};User Id=sa;Password={password};Encrypt=Mandatory;ServerCertificate=/private/sql-server.pem;Pooling=False"
            dotnet=Path(shutil.which('dotnet')).resolve().parent
            command=['docker','run','--rm','--user',str(os.getuid())+':'+str(os.getgid()),'--network','container:'+sid,'--memory','768m','--cpus','2',
              '--mount',f'type=bind,src={dotnet},dst=/dotnet,readonly',
              '--mount',f'type=bind,src={args.probe_root.resolve()},dst=/probe,readonly',
              '--mount',f'type=bind,src={args.reader_control.resolve()},dst=/public-control.json,readonly',
              '--mount',f'type=bind,src={certificate},dst=/private/sql-server.pem,readonly',
              '-e','JORNADA_TEST_SQL_CONNECTION','-e','JORNADA_V9_DEV_ATTEMPT',
              '-e','DOTNET_NOLOGO=1','-e','DOTNET_CLI_HOME=/tmp/dotnet-home','-e','HOME=/tmp','-e','DOTNET_ROOT=/dotnet',
              '--entrypoint','/dotnet/dotnet',local['IMAGE'],
              '/probe/Jornada.Integration.Tests.dll','gold2099-reader-profile','/public-control.json']
            process=subprocess.run(command,text=True,capture_output=True,timeout=240,
              env={**os.environ,'JORNADA_TEST_SQL_CONNECTION':connection,'JORNADA_V9_DEV_ATTEMPT':str(attempt)})
            if process.returncode:
              (args.output.parent/'gold2099-reader-error.private').write_text(process.stderr)
              if 'GOLD2099_CANONICAL_DIFFERENCE_STOP' in process.stderr:raise ValueError('GOLD2099_CANONICAL_DIFFERENCE_STOP')
              raise ValueError('GOLD2099_READER_INSTRUMENT_FAILED')
            record['reader']=json.loads(process.stdout)
            # Match the actual SqlClient statements, excluding digest SQL and
            # diagnostics. Plans remain estimated; runtime/IO/waits are retained
            # Query Store measurements, not summed parent phase durations.
            sql(db,'EXEC sys.sp_query_store_flush_db;')
            raw=sql(db,"""
              SELECT (SELECT q.query_id,p.plan_id,CONVERT(varchar(16),q.query_hash,2) AS hash,
                CASE WHEN t.query_sql_text LIKE '%FORCE ORDER%' THEN 1 ELSE 0 END AS forceOrder,
                CASE WHEN t.query_sql_text LIKE '%COUNT_BIG%' THEN 'independent-count' ELSE 'candidate-read' END AS role,
                q.count_compiles AS compiles,q.avg_compile_duration AS avgCompileUs,
                r.count_executions AS executions,r.avg_duration AS avgDurationUs,
                r.avg_cpu_time AS avgCpuUs,r.avg_logical_io_reads AS avgLogicalReads,
                (SELECT w.wait_category_desc AS category,SUM(w.total_query_wait_time_ms) AS totalMs
                 FROM sys.query_store_wait_stats w WHERE w.plan_id=p.plan_id
                 GROUP BY w.wait_category_desc FOR JSON PATH) AS waits,
                (SELECT x.node.value('@PhysicalOp','nvarchar(80)') AS physicalOperator,
                  x.node.value('@EstimateRows','nvarchar(80)') AS estimatedRows,
                  x.node.value('declare default element namespace "http://schemas.microsoft.com/sqlserver/2004/07/showplan"; (./*/Object/@Table)[1]','nvarchar(128)') AS tableName,
                  x.node.value('declare default element namespace "http://schemas.microsoft.com/sqlserver/2004/07/showplan"; (./*/Object/@Index)[1]','nvarchar(128)') AS indexName
                 FROM (SELECT TRY_CONVERT(xml,p.query_plan) AS plan_xml) px
                 CROSS APPLY px.plan_xml.nodes('declare default element namespace "http://schemas.microsoft.com/sqlserver/2004/07/showplan"; //RelOp') x(node)
                 FOR JSON PATH) AS estimatedOperators
                FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
              FROM sys.query_store_query q
              JOIN sys.query_store_query_text t ON t.query_text_id=q.query_text_id
              JOIN sys.query_store_plan p ON p.query_id=q.query_id
              JOIN sys.query_store_runtime_stats r ON r.plan_id=p.plan_id
              WHERE t.query_sql_text LIKE '%blocking_chave_v9%' AND t.query_sql_text LIKE '%gold.pessoa%'
                AND t.query_sql_text NOT LIKE '%HASHBYTES%' AND t.query_sql_text NOT LIKE '%query_store%'
                AND t.query_sql_text NOT LIKE '%GOLD2099_PROFILE_%';
            """,json_rows=True)
            record['readerQueryPlans']=[json.loads(line) for line in raw.splitlines() if line.strip()]
            if sql(db,CONTENT)!=canonical_before:raise ValueError('GOLD2099_CANONICAL_DIFFERENCE_STOP')
          profile=sql_profile.snapshot(sql,db)
          record['queryStore']=[v for v in profile.values() if v['category'] in ('candidate-read','candidate-count')]
          record['operators']=sql_profile.plan_operators(sql,db)
          report['results'].append(record);save();print('GOLD2099_PROFILE_COMPLETE',population,flush=True)
       report['cleanup']=True;save()
    except Exception as exc:
      report['failure']=type(exc).__name__;report['sqlDiagnosticNumbers']=re.findall(r'Msg (\d+), Level \d+',getattr(exc,'stdout','') or '');save();raise

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--queries',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--reader-only',action='store_true');parser.add_argument('--probe-root',type=Path);parser.add_argument('--reader-control',type=Path);run(parser.parse_args())
