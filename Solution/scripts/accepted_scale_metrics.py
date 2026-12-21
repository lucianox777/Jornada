"""Closed aggregate counters for a single isolated scale trajectory."""
import threading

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

def verify_population(cuts, proof):
    proofs = proof["proofs"]
    require([c["ordinal"] for c in cuts] == list(range(1, 33))
            and [cut["completePeople"] for cut in cuts[7::8]] == [10000,20000,30000,40000]
            and [block["bases"] for block in proofs] == [10000]*4, "SCALE_POPULATION")
    require([c["sha"] for c in cuts] == proof["orderedPackages"]
            and [sum(c["versions"] for c in cuts[start:start+8]) for start in range(0,32,8)]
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
        self.error = False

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
        for key in self.peak:
            self.peak[key] = max(self.peak[key], value[key])
        self.minimum_free = min(self.minimum_free, value["unallocatedBytes"])
        return value

    def sample_loop(self):
        while not self.stop.wait(2):
            try:
                self.sample()
            except Exception:
                self.error = True
                return

    def start(self):
        self.before = counts(self.query(STOCK), ("goldPeople","indexRows"))
        self.waits_before = self.wait_stats()
        self.tempdb_before = self.tempdb()
        self.peak = dict(self.tempdb_before)
        self.minimum_free = self.peak.pop("unallocatedBytes")
        self.samples = 1
        self.host.__enter__()
        self.thread = threading.Thread(target=self.sample_loop, daemon=True)
        self.thread.start()

    def close(self, *, collect=False):
        if self.thread is None:
            return None
        self.stop.set()
        self.thread.join()
        self.thread = None
        self.host.__exit__(None, None, None)
        if not collect:
            return None
        require(not self.error, "SCALE_TEMPDB_SAMPLE")
        after = self.sample()
        stock_after = counts(self.query(STOCK), ("goldPeople","indexRows"))
        waits = self.wait_stats()
        delta = {}
        for name, previous in self.waits_before.items():
            require(name in waits and all(waits[name][k] >= n for k,n in previous.items()), "SCALE_WAIT_COUNTER_RESET")
        for name, values in waits.items():
            row = {key: value-self.waits_before.get(name, {}).get(key,0) for key,value in values.items()}
            if any(row.values()):
                delta[name] = row
        host = self.host.receipt(0)
        return dict(stockBefore=self.before, stockAfter=stock_after, peakRssBytes=host["rssBytes"],
                    peakDiskBytes=host["diskBytes"], rssSamples=host["samples"],
                    tempdb=dict(before=self.tempdb_before, after=after, peak=self.peak,
                                minimumUnallocatedBytes=self.minimum_free, samples=self.samples, nominalIntervalSeconds=2),
                    sqlWaits=delta, waitsScope="DEDICATED_SQL_INSTANCE_DELTA_INCLUDES_BACKGROUND_NOT_WALL_TIME")
