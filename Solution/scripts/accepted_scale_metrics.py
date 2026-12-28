"""Closed aggregate counters for a single isolated scale trajectory."""
import errno
import re
import subprocess
import threading
from collections import Counter

from e2e_http_resources import ResourceWindow
from incremental_p5_measure import require

TEMPDB = """
SELECT CONCAT(SUM(CONVERT(bigint, user_object_reserved_page_count)) * 8192,'|',
       SUM(CONVERT(bigint, internal_object_reserved_page_count)) * 8192,'|',
       SUM(CONVERT(bigint, version_store_reserved_page_count)) * 8192,'|',
       SUM(CONVERT(bigint, unallocated_extent_page_count)) * 8192,'|',
       COALESCE((SELECT reserved_space_kb * 1024 FROM sys.dm_tran_version_store_space_usage
                 WHERE database_id = DB_ID()),0))
FROM tempdb.sys.dm_db_file_space_usage;
"""
STOCK = """
SELECT CONCAT((SELECT COUNT_BIG(*) FROM gold.pessoa),'|',
       (SELECT COUNT_BIG(*) FROM identidade.blocking_chave_v9));
"""
WAITS = """
SELECT CONCAT(wait_type,'|',wait_time_ms,'|',waiting_tasks_count) FROM sys.dm_os_wait_stats
WHERE waiting_tasks_count > 0;
"""

def verify_population(cuts, proof, blocks=4):
    require(blocks in (4,10), "SCALE_POPULATION")
    proofs = proof["proofs"]
    require([c["ordinal"] for c in cuts] == list(range(1, blocks*8+1))
            and [cut["completePeople"] for cut in cuts[7::8]] == list(range(10000,blocks*10000+1,10000))
            and [block["bases"] for block in proofs] == [10000]*blocks, "SCALE_POPULATION")
    require([c["sha"] for c in cuts] == proof["orderedPackages"]
            and [sum(c["versions"] for c in cuts[start:start+8]) for start in range(0,blocks*8,8)]
                == [sum(d["versions"] for d in block["deliveries"]) for block in proofs], "SCALE_SEAL")


def counts(raw, keys):
    values = raw.split("|")
    require(len(values) == len(keys) and all(value.isascii() and value.isdecimal() for value in values),
            "SCALE_COUNTER_SCHEMA")
    return dict(zip(keys, map(int, values), strict=True))


class CutResources:
    """Sample transient tempdb use while retaining peak host RSS per cut."""

    def __init__(self, sql, database, volume):
        self.sql = sql
        self.database = database
        self.host = ResourceWindow(volume)
        self.stop = threading.Event()
        self.thread = None
        self.started = False
        self.failures = Counter()
        self.host_started = False
        self.capacity_failure = False
        self.samples = 0
        self.peak = {}
        self.minimum_free = None

    def query(self, statement):
        return self.sql(self.database, statement, timeout=10)

    def tempdb(self):
        return counts(self.query(TEMPDB), ("userBytes","internalBytes","versionStoreBytes","unallocatedBytes","databaseVersionStoreBytes"))

    def wait_stats(self):
        result = {}
        for row in self.query(WAITS).splitlines():
            name, separator, values = row.partition("|")
            require(separator and name.isascii() and all(c.isupper() or c.isdigit() or c == "_" for c in name)
                    and name not in result, "SCALE_WAIT_SCHEMA")
            result[name] = counts(values, ("milliseconds","tasks"))
        return result

    def sample(self):
        value = self.tempdb()
        self.samples += 1
        free = value["unallocatedBytes"]
        for key, amount in value.items():
            if key != "unallocatedBytes":
                self.peak[key] = max(self.peak.get(key, 0), amount)
        self.minimum_free = min(self.minimum_free, free) if self.minimum_free is not None else free
        return value

    def diagnostic(self, phase, read):
        # Only resource instrumentation is optional. Never log exception text,
        # SQL output, command lines or connection parameters.
        try:
            return read()
        except Exception as exc:
            # This boundary wraps only read-only diagnostic operations. Never
            # silently lose an unanticipated exception in the sampling thread.
            if isinstance(exc, MemoryError) or getattr(exc, "errno", None) in (errno.ENOMEM, errno.ENOSPC):
                raise ValueError("P5_SCALE_CAPACITY") from None
            if isinstance(exc, subprocess.CalledProcessError):
                # sqlcmd returns SQL Server errors on stdout. Keep confirmed
                # memory and space failures fatal even inside the sampler.
                text = str(exc.output or "") + str(exc.stderr or "")
                if exc.returncode in (137, -9) or re.search(
                        r"\bMsg\s+(?:701|802|8645|8651|1101|1105|9002|3959)\b", text):
                    raise ValueError("P5_SCALE_CAPACITY") from None
                reason = "TIMEOUT" if re.search(r"timed? out|timeout", text, re.I) else "SQL"
            elif isinstance(exc, (TimeoutError, subprocess.TimeoutExpired)):
                reason = "TIMEOUT"
            elif isinstance(exc, ValueError):
                reason = "COUNTER_RESET" if exc.args == ("P5_SCALE_WAIT_COUNTER_RESET",) else "SCHEMA"
            else:
                reason = "UNAVAILABLE"
            self.failures[phase+"_"+reason] += 1
            return None

    def sample_loop(self):
        while not self.stop.wait(2):
            try:
                self.diagnostic("TEMPDB_PERIODIC", self.sample)
            except ValueError:
                self.capacity_failure = True
                return

    def begin_host(self):
        self.host.__enter__()
        self.host_started = True

    def start(self):
        self.before = self.diagnostic("STOCK_START", self.stock)
        self.waits_before = self.diagnostic("WAITS_START", self.wait_stats)
        self.tempdb_before = self.diagnostic("TEMPDB_START", self.sample)
        self.diagnostic("HOST_START", self.begin_host)
        self.started = True
        self.diagnostic("SAMPLER_START", self.begin_thread)

    def begin_thread(self):
        thread = threading.Thread(target=self.sample_loop, daemon=True)
        thread.start()
        self.thread = thread

    def stock(self):
        return counts(self.query(STOCK), ("goldPeople","indexRows"))

    def wait_delta(self):
        waits = self.wait_stats()
        if self.waits_before is None:
            return None
        delta = {}
        for name, previous in self.waits_before.items():
            require(name in waits and all(waits[name][k] >= n for k,n in previous.items()), "SCALE_WAIT_COUNTER_RESET")
        for name, values in waits.items():
            row = {key: value-self.waits_before.get(name, {}).get(key,0) for key,value in values.items()}
            if any(row.values()):
                delta[name] = row
        return delta

    def close(self, *, collect=False):
        if not self.started:
            return None
        self.started = False
        self.stop.set()
        if self.thread is not None:
            self.thread.join()
            self.thread = None
        if self.host_started:
            self.diagnostic("HOST_END", lambda: self.host.__exit__(None, None, None))
        if not collect:
            return None
        require(not self.capacity_failure, "SCALE_CAPACITY")
        after = self.diagnostic("TEMPDB_END", self.sample)
        stock_after = self.diagnostic("STOCK_END", self.stock)
        delta = self.diagnostic("WAITS_END", self.wait_delta)
        host = self.diagnostic("HOST_RECEIPT", lambda: self.host.receipt(0)) if self.host_started else None
        if host is None:
            host = dict(rssBytes=None,diskBytes=None,samples=0)
        return dict(stockBefore=self.before, stockAfter=stock_after, peakRssBytes=host["rssBytes"],
                    peakDiskBytes=host["diskBytes"], rssSamples=host["samples"],
                    samplingFailures=dict(self.failures), samplingComplete=not self.failures,
                    tempdb=dict(before=self.tempdb_before, after=after, peak=self.peak or None,
                                minimumUnallocatedBytes=self.minimum_free, samples=self.samples, nominalIntervalSeconds=2),
                    sqlWaits=delta, waitsScope="DEDICATED_SQL_INSTANCE_DELTA_INCLUDES_BACKGROUND_NOT_WALL_TIME")
