"""Bounded aggregate state at observer failure, never rows, SQL text or process IDs.

The existing disposable harness installer connection inspects only its own DB.
READ UNCOMMITTED progress is diagnostic, never proof of publication or rollback.
"""
import json
import re
import subprocess
import uuid

WAIT_CLASSES = {'LOCK', 'IO', 'LOG', 'MEMORY', 'CPU', 'PARALLEL', 'CLIENT', 'OTHER', 'NONE'}
FIELDS = {'sessions', 'requests', 'openTransactions', 'transactionCount',
          'transactionLogBytes', 'processedLots', 'processingLots', 'otherLots'}


def validate_sql(value):
    if type(value) is not dict or set(value) != FIELDS | {'waits'}:
        raise ValueError('PROCESSOR_RUNTIME_DIAGNOSTIC_SCHEMA')
    if any(type(value[k]) is not int or value[k] < 0 for k in FIELDS):
        raise ValueError('PROCESSOR_RUNTIME_DIAGNOSTIC_COUNT')
    waits = value['waits']
    if (type(waits) is not list or any(type(r) is not dict or set(r) != {'category', 'count', 'maxMs'}
        or r['category'] not in WAIT_CLASSES or type(r['count']) is not int or r['count'] < 0
        or type(r['maxMs']) is not int or r['maxMs'] < 0 for r in waits)
        or len({r['category'] for r in waits}) != len(waits)):
        raise ValueError('PROCESSOR_RUNTIME_DIAGNOSTIC_WAITS')
    return value


def capture(sql, database, container, folder, delivery):
    result = dict(schema='PROCESSOR_RUNTIME_STATE_V1', sqlStatus='UNAVAILABLE', workerStatus='UNAVAILABLE',
                  progressScope='READ_UNCOMMITTED_DIAGNOSTIC_NOT_PUBLICATION_PROOF',
                  transaction='INDETERMINADO', publication='INDETERMINADO',
                  sqlScope='CURRENT_DISPOSABLE_DB_ENG_SERVICES_RECEIVER_AND_WORKER',
                  consistency='LIVE_DMV_COUNTS_NOT_ATOMIC_PUBLICATION_PROOF')
    try:
        # PID/start ticks remain private; the public result is only a closed state.
        pids=json.loads((folder/'service-processes.json').read_bytes())
        worker=pids['processor']
        if (set(worker) != {'pid','startTicks'} or type(worker['pid']) is not int or worker['pid'] <= 0
                or type(worker['startTicks']) is not str or not worker['startTicks'].isdigit()):
            raise ValueError('PROCESSOR_RUNTIME_PRIVATE_PROCESS_SCHEMA')
        code="""import pathlib,sys
p=pathlib.Path('/proc')/sys.argv[1]/'stat'
try:
 fields=p.read_text().rsplit(')',1)[1].split()
 print('ALIVE' if fields[19]==sys.argv[2] and fields[0] not in ('Z','X') else 'EXITED_OR_REPLACED')
except (FileNotFoundError,ProcessLookupError):print('EXITED_OR_REPLACED')
"""
        child=subprocess.run(['docker','exec',container,'python3','-c',code,str(worker['pid']),worker['startTicks']],
                             capture_output=True,text=True,timeout=5)
        state=child.stdout.strip()
        if child.returncode==0 and state in {'ALIVE','EXITED_OR_REPLACED'}:result['workerStatus']=state
    except Exception:
        pass
    try:
        if not database.startswith('JornadaV9Dev_'):raise ValueError('PROCESSOR_RUNTIME_DATABASE_SCOPE')
        identifier=str(uuid.UUID(str(delivery)))
        query=f"""
        SET LOCK_TIMEOUT 1000; SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;
        WITH sessions AS (SELECT session_id,open_transaction_count FROM sys.dm_exec_sessions
          WHERE is_user_process=1 AND login_name=N'eng_services' AND database_id=DB_ID()),
        requests AS (SELECT r.wait_type,CONVERT(bigint,r.wait_time) wait_ms FROM sys.dm_exec_requests r
          JOIN sessions s ON s.session_id=r.session_id WHERE r.database_id=DB_ID()),
        waits AS (SELECT CASE WHEN wait_type IS NULL THEN 'NONE' WHEN wait_type LIKE 'LCK[_]%' THEN 'LOCK'
          WHEN wait_type LIKE 'PAGEIOLATCH%' OR wait_type LIKE 'IO[_]%' THEN 'IO'
          WHEN wait_type='WRITELOG' THEN 'LOG' WHEN wait_type LIKE 'RESOURCE_SEMAPHORE%' THEN 'MEMORY'
          WHEN wait_type='SOS_SCHEDULER_YIELD' THEN 'CPU' WHEN wait_type LIKE 'CX%' THEN 'PARALLEL'
          WHEN wait_type='ASYNC_NETWORK_IO' THEN 'CLIENT' ELSE 'OTHER' END category,wait_ms FROM requests),
        transactions AS (SELECT DISTINCT d.transaction_id,d.database_transaction_log_bytes_used
          FROM sys.dm_tran_database_transactions d JOIN sys.dm_tran_session_transactions t ON t.transaction_id=d.transaction_id
          JOIN sessions s ON s.session_id=t.session_id WHERE d.database_id=DB_ID())
        SELECT (SELECT COUNT_BIG(*) FROM sessions) sessions,(SELECT COUNT_BIG(*) FROM requests) requests,
          COALESCE((SELECT SUM(CONVERT(bigint,open_transaction_count)) FROM sessions),0) openTransactions,
          (SELECT COUNT_BIG(*) FROM transactions) transactionCount,
          COALESCE((SELECT SUM(database_transaction_log_bytes_used) FROM transactions),0) transactionLogBytes,
          (SELECT COUNT_BIG(*) FROM ingestao.lote WHERE entrega_id='{identifier}' AND status='PROCESSADO') processedLots,
          (SELECT COUNT_BIG(*) FROM ingestao.lote WHERE entrega_id='{identifier}' AND status='PROCESSANDO') processingLots,
          (SELECT COUNT_BIG(*) FROM ingestao.lote WHERE entrega_id='{identifier}' AND status NOT IN ('PROCESSADO','PROCESSANDO')) otherLots,
          JSON_QUERY(COALESCE((SELECT category,COUNT_BIG(*) count,MAX(wait_ms) maxMs FROM waits GROUP BY category FOR JSON PATH),N'[]')) waits
        FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;
        """
        result['sql']=validate_sql(json.loads(sql(database,query,json_rows=True,timeout=10)))
        result['sqlStatus']='OBSERVED'
    except Exception as error:
        safe={'PROCESSOR_RUNTIME_DIAGNOSTIC_SCHEMA','PROCESSOR_RUNTIME_DIAGNOSTIC_COUNT',
              'PROCESSOR_RUNTIME_DIAGNOSTIC_WAITS','PROCESSOR_RUNTIME_DATABASE_SCOPE'}
        result['sqlCode']=str(error) if type(error)is ValueError and str(error) in safe else 'QUERY_OR_JSON_UNAVAILABLE'
        if isinstance(error,subprocess.CalledProcessError):
            from lower38_runner_diagnostics import SQL_NUMBERS
            raw=error.stdout if isinstance(error.stdout,str) else (error.stdout or b'').decode('utf-8',errors='replace')
            result['sqlNumbers']=sorted({int(n) for n in re.findall(r'\bMsg (\d+)\b',raw)} & SQL_NUMBERS)
    return result
