"""Closed, aggregate-only receipt for the one-order diagnostic on the custody runner."""
from collections import defaultdict
import errno
import json
import os
from pathlib import Path
import re
import subprocess
import time

from e2e_http_resources import ResourceWindow

PHASES = {"http", "processor", "queue", "linkage", "publication", "index", "receipt", "comparison"}
CHILD_OPERATIONS = {
    "full-admission", "full-lease", "full-freeze-universe", "full-read-frozen", "full-prepare", "full-persist-batches",
    "full-publication", "publish-progressive-ledger", "publish-recompose-gold", "publish-serving", "publish-commit",
    "publish-blocking", "publish-blocking-v9-maintenance", "read-blocking-maintenance", "read-snapshot-authentication",
    "read-gold-candidates", "read-secure-origins", "read-silver-graph", "full-grouping", "full-gold-scoring", "full-translation",
    "read-gold-plan", "read-gold-open", "read-gold-stream", "read-gold-independent", "read-gold-hydrate",
    "read-gold-membership-guard", "read-gold-remount", "publish-lock", "publish-counts", "publish-integrity",
    "publish-cpf-review", "publish-threshold-proposal", "publish-progressive", "publish-conflicts",
    "publish-transitions", "publish-run-update",
}
ERRORS = {"sql_timeout", "lease_expired", "deadlock", "memory", "disk", "contract", "instrument_assertion", "other"}
OPERATIONS = {
    "prepare": "receipt", "package": "http", "submit": "http", "status": "processor",
    "lineage": "receipt", "replay": "http", "lot_census": "receipt", "head": "queue",
    "drain": "linkage", "publication_receipt": "publication", "snapshot": "receipt",
    "individual_comparison": "comparison", "witness": "comparison", "population": "comparison", "index_count": "index",
    "cut_receipt": "receipt", "final_census": "receipt", "processor_sql_sample": "receipt",
}
COUNTS = {"newVersions", "priorPendingReevaluated", "referencesConsulted", "affectedIdentities"}
SQL_GROUPS = {"silver_latest_person", "silver_person_insert", "silver", "gold", "index", "identity", "queue", "other"}


def classify(error, operation):
    if isinstance(error, MemoryError):
        return "memory"
    if isinstance(error, OSError) and error.errno in (errno.ENOSPC, errno.EDQUOT):
        return "disk"
    if isinstance(error, subprocess.TimeoutExpired):
        return "sql_timeout" if operation == "snapshot" else "other"
    code = str(error)
    sql = re.fullmatch(r"(?:SQL_LINEAGE_QUERY_FAILED|INCREMENTAL_SQL_SNAPSHOT_FAILED) exit=-?\d+ msg=(\d+) level=\d+ state=\d+", code)
    if sql:
        return {"1205":"deadlock", "1222":"sql_timeout", "8645":"sql_timeout",
                "701":"memory", "1101":"disk", "1105":"disk", "9002":"disk"}.get(sql[1], "other")
    if code == "SQL_LINEAGE_QUERY_TIMEOUT":
        return "sql_timeout"
    if code in ("PACKAGE_SIZE_DRIFT", "PACKAGE_BYTES_DRIFT", "PACKAGE_RECEIPT_INVALID"):
        return "contract"
    if isinstance(error, AssertionError) or re.fullmatch(r"INCREMENTAL_ORDER_[A-Z0-9_]+", code):
        return "instrument_assertion"
    return "other"


# Only aggregates leave SQL. A plan can be evicted or recompiled within the interval.
# These are cached statement counters, not a wall clock. No plans, literals or SQL text leave the DB.
PROCESSOR_SQL = """
SELECT CONCAT(bucket,'|',SUM(execution_count),'|',SUM(total_logical_reads),'|',SUM(total_logical_writes),
              '|',SUM(total_worker_time),'|',SUM(total_elapsed_time))
FROM sys.dm_exec_query_stats qs
CROSS APPLY sys.dm_exec_sql_text(qs.sql_handle) t
CROSS APPLY (SELECT SUBSTRING(t.text,qs.statement_start_offset/2+1,
 (CASE WHEN qs.statement_end_offset=-1 THEN DATALENGTH(t.text) ELSE qs.statement_end_offset END
 -qs.statement_start_offset)/2+1) AS stmt) s
CROSS APPLY (SELECT CASE WHEN stmt LIKE '%blocking[_]chave%' THEN 'index'
 WHEN stmt LIKE '%FROM silver.pessoa[_]observacao%' AND stmt LIKE '%ORDER BY versao[_]interna DESC%' THEN 'silver_latest_person'
 WHEN stmt LIKE '%INSERT% silver.pessoa[_]observacao%' THEN 'silver_person_insert'
 WHEN stmt LIKE '%silver.%' THEN 'silver' WHEN stmt LIKE '%gold.%' THEN 'gold'
 WHEN stmt LIKE '%identidade.%' THEN 'identity' WHEN stmt LIKE '%ingestao.%' THEN 'queue'
 ELSE 'other' END AS bucket) b
WHERE EXISTS (SELECT 1 FROM sys.dm_exec_plan_attributes(qs.plan_handle) a
 WHERE a.attribute='dbid' AND CONVERT(int,a.value)=DB_ID()) AND t.text NOT LIKE '%dm_exec_query_stats%'
GROUP BY bucket
"""


def error_location(traceback):
    evidence = {}
    while traceback:
        module = Path(traceback.tb_frame.f_code.co_filename).name
        if module in {"v9-incremental-orders.py", "incremental_order_diagnostic.py", "v9-e2e-1k-http.py",
                      "v9-incremental-repeat.py", "incremental_order_census.py", "e2e_http_resources.py",
                      "incremental_source_baseline.py", "incremental_p3_baseline.py"}:
            evidence = dict(module=module, line=traceback.tb_lineno)
        traceback = traceback.tb_next
    return evidence


class Diagnostic:
    def __init__(self, root, volume):
        self.path = root / "order-a-telemetry.json"
        self.volume = volume
        self.ordinal = 0
        self.operation = "prepare"
        self.start = self.last = time.monotonic_ns()
        self.ms = defaultdict(lambda: defaultdict(int))
        self.counts = {}
        self.evidence = None
        self.sql = {}
        self.drain = {}
        self.scorer = {}
        self.completed = 0
        self.resources = ResourceWindow(volume)
        self.failure = None
        self.sql_before = None

    def __enter__(self):
        self.resources.__enter__()
        self.save()
        return self

    def mark(self, ordinal, operation, new_versions=None):
        if operation not in OPERATIONS or not 0 <= ordinal <= 8:
            raise ValueError("INCREMENTAL_ORDER_DIAGNOSTIC_PHASE")
        now = time.monotonic_ns()
        self.ms[self.ordinal][self.operation] += now - self.last
        self.last, self.ordinal, self.operation = now, ordinal, operation
        if new_versions is not None:
            self.count(ordinal, newVersions=new_versions)
        self.save()

    def count(self, ordinal, **counts):
        if not counts.keys() <= COUNTS or any(type(v) is not int or v < 0 for v in counts.values()):
            raise ValueError("INCREMENTAL_ORDER_DIAGNOSTIC_COUNT")
        self.counts.setdefault(ordinal, {}).update(counts)

    def sql_sample(self, rows, before):
        counters = {}
        for row in rows:
            group, *fields = row.split("|")
            values = [int(v) for v in fields]
            if group not in SQL_GROUPS or len(values) != 5 or min(values) < 0:
                raise ValueError("INCREMENTAL_ORDER_DIAGNOSTIC_SQL")
            counters[group] = values
        if before:
            self.sql_before = counters
        else:
            self.sql[self.ordinal] = {group: [v - x for v,x in zip(values,self.sql_before.get(group,[0]*5))]
                                      for group,values in counters.items()}
            self.sql_before = None

    def read_probe(self, path):
        if not path.exists():
            return
        events = []
        failure = None
        for line in path.read_text().splitlines():
            fields = line.split("|")
            if len(fields) != 4:
                raise ValueError("INCREMENTAL_ORDER_DIAGNOSTIC_EVENT")
            phase, elapsed, code, operation = fields
            if operation not in CHILD_OPERATIONS or phase not in PHASES or not elapsed.isascii() or not elapsed.isdecimal() or code not in ERRORS | {"ok"}:
                raise ValueError("INCREMENTAL_ORDER_DIAGNOSTIC_EVENT")
            elapsed = int(elapsed)
            if events and elapsed < events[-1][1]:
                raise ValueError("INCREMENTAL_ORDER_DIAGNOSTIC_CLOCK")
            events.append((phase, elapsed, operation))
            if code != "ok":
                failure = dict(ordinal=self.ordinal, phase=phase, error=code, operation=operation)
        durations = defaultdict(int)
        operations = defaultdict(int)
        for (phase, start, operation), (_, end, _) in zip(events, events[1:]):
            operations[operation] += end-start
            durations[phase] += end-start
        self.drain[self.ordinal] = dict(phaseMs=dict(durations), operationMs=dict(operations), lastPhase=events[-1][0] if events else None)
        self.failure = failure

    def save(self):
        receipt = dict(schema="V9_INCREMENTAL_A_DIAGNOSTIC_V1", acceptanceEvaluated=False, order="A",
                       run=os.environ["GITHUB_RUN_ID"], attempt=os.environ["GITHUB_RUN_ATTEMPT"], sha=os.environ["GITHUB_SHA"],
                       completedCuts=self.completed, ordinal=self.ordinal, operation=self.operation,
                       phase=OPERATIONS[self.operation], error=self.failure, errorEvidence=self.evidence,
                       cutElapsedMs={i:sum(ops.values())/1e6 for i,ops in self.ms.items()},
                       lastBoundaryNs=self.last, instrumentStartNs=self.start,
                       exclusiveOperationMs={i:{k:v/1e6 for k,v in ops.items()} for i,ops in self.ms.items()},
                       elapsedMs=(self.last-self.start)/1e6, universe=self.counts, drainWithinLinkage=self.drain,
                       scorerWithinLinkage=self.scorer, processorWindowCachedSqlDeltas=self.sql,
                       runnerPeakRssBytes=self.resources.rss, runnerPeakDiskBytes=self.resources.disk,
                       samples=self.resources.samples)
        tmp=self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(receipt,allow_nan=False))
        tmp.replace(self.path)

    def __exit__(self, typ, error, traceback):
        if error is not None:
            names={KeyError:"missing_key",IndexError:"missing_index",AssertionError:"assertion",
                   FileNotFoundError:"missing_file",json.JSONDecodeError:"json_decode",ValueError:"validation",
                   MemoryError:"memory",subprocess.TimeoutExpired:"process_timeout",subprocess.CalledProcessError:"child_exit"}
            self.evidence=dict(category=names.get(type(error),"other"))
            self.evidence.update(error_location(traceback))
            if isinstance(error,subprocess.CalledProcessError):
                self.evidence["exitCode"]=error.returncode
            sql=re.fullmatch(r"(?:SQL_LINEAGE_QUERY_FAILED|INCREMENTAL_SQL_SNAPSHOT_FAILED) exit=-?\d+ msg=(\d+) level=\d+ state=\d+",str(error))
            if sql:
                self.evidence["sqlNumber"]=int(sql[1])
        if error is not None and self.failure is None:
            child = self.drain.get(self.ordinal, {}) if self.operation == "drain" else {}
            self.failure = dict(ordinal=self.ordinal, phase=child.get("lastPhase") or OPERATIONS[self.operation],
                                error=classify(error,self.operation))
        try:
            self.resources.__exit__(typ,error,traceback)
        finally:
            self.mark(self.ordinal,self.operation)


def publish(root):
    """Bind a possibly interrupted journal to this dispatch, without running any acceptance comparator."""
    run, attempt, sha = (os.environ[k] for k in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_SHA"))
    outcome = os.environ["ORDER_A_OUTCOME"]
    if outcome not in ("success","failure","cancelled") or os.environ["ORDER_B_OUTCOME"] != "skipped" or os.environ["ORDER_C_OUTCOME"] != "skipped":
        raise ValueError("INCREMENTAL_ORDER_DIAGNOSTIC_SCOPE")
    journal = root / "order-a-telemetry.json"
    report = json.loads(journal.read_bytes()) if journal.is_file() else dict(
        schema="V9_INCREMENTAL_A_DIAGNOSTIC_V1", acceptanceEvaluated=False, order="A", sha=sha,run=run,attempt=attempt,
        completedCuts=0,ordinal=0,operation="prepare",phase="receipt",error=dict(ordinal=0,phase="receipt",error="other"))
    if (report["run"],report["attempt"],report["sha"],report["order"],report["acceptanceEvaluated"]) != (run,attempt,sha,"A",False):
        raise ValueError("INCREMENTAL_ORDER_DIAGNOSTIC_BINDING")
    cuts = [json.loads(path.read_bytes()) for path in sorted((root/"round-1").glob("aggregate-cut-*.json"))]
    if [c["ordinal"] for c in cuts] != list(range(1,len(cuts)+1)) or (outcome=="success" and len(cuts)!=8):
        raise ValueError("INCREMENTAL_ORDER_DIAGNOSTIC_CUTS")
    report.update(orderOutcome=outcome, cuts=cuts, completedCuts=len(cuts))
    if outcome != "success" and not report["error"]:
        report["error"]=dict(ordinal=report["ordinal"],phase=report["phase"],error="other")
    start = root / "order-a-start.ns"
    if start.exists():
        start_ns=int(start.read_text())
        total=(time.monotonic_ns()-start_ns)/1e6
        if "instrumentStartNs" in report:
            report["prepareBeforeInstrumentMs"]=(report.pop("instrumentStartNs")-start_ns)/1e6
            report["afterLastBoundaryMs"]=total-(report.pop("lastBoundaryNs")-start_ns)/1e6
        report["actionToCollectionMs"]=total
        report["outsideRecordedIntervalsMs"]=total-report.get("elapsedMs",0)
    (Path(os.environ["RUNNER_TEMP"])/"v9-incremental-orders.json").write_text(json.dumps(report,allow_nan=False))
