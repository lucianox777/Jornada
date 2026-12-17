"""Private cut-local SQL and post-commit observations. Only durations leave custody."""
from datetime import datetime, timezone
import json
import time
import uuid


def check(condition):
    if not condition:
        raise ValueError("PROCESSOR_INTERNAL_TIMING")


def micros(value):
    dt = datetime.fromisoformat(value)
    check(dt.utcoffset() is not None)
    delta = dt - datetime(1970, 1, 1, tzinfo=timezone.utc)
    return (delta.days * 86400 + delta.seconds) * 1_000_000 + delta.microseconds


def post_commit_events(lines, delivery):
    """The Worker emits this existing success event only after PersistValidatedAsync returns."""
    delivery = uuid.UUID(delivery)
    events = {}
    for line in lines:
        if not line.startswith("{"):
            continue
        record = json.loads(line)
        state = record.get("State") or {}
        if (record.get("Category") != "Jornada.Processor.Worker.IngestionProcessor"
                or state.get("{OriginalFormat}") != "Entrega {EntregaId} processada. Lote={LoteId} Tentativa={Attempt} Pessoas={Pessoas} Registros={Registros}"
                or uuid.UUID(state["EntregaId"]) != delivery):
            continue
        key = (uuid.UUID(state["LoteId"]), state["Attempt"])
        check(type(key[1]) is int and key[1] > 0 and key not in events)
        events[key] = micros(record["Timestamp"])
    return events


def cut_measurements(rows, events, observed_us, upper_us, query_window):
    """SQL milestones use one clock. Application and client run on the same Linux host."""
    query_start, query_end = query_window
    check(query_start <= query_end)
    parts = []
    post_update = []
    used = set()
    for row in rows:
        lot, attempt, wait, work, since_update = row.split("|")
        key = uuid.UUID(lot), int(attempt)
        check(key not in used and key in events)
        used.add(key)
        wait, work = int(wait), int(work)
        since_update = int(since_update)
        check(min(wait, work, since_update) >= 0)
        # The SQL sample fell between the send and return of the read-only query.
        # Project the final write onto the host clock as an interval, not a point.
        delta = events[key] + since_update
        hi = delta - query_start + 2
        check(hi >= 0)
        post_update.append([max(0, delta - query_end - 2), hi])
        parts.append((wait, work, events[key]))
    check(parts and used == set(events))
    last_event = max(p[2] for p in parts)
    # A reader may see committed SQL before the worker has timestamped its log event.
    # Rounding both UTC instants to microseconds contributes at most one microsecond.
    lower = max(0, observed_us - last_event - 1)
    check(0 <= lower <= upper_us)
    return {"commitToClientUsBounds": [lower, upper_us], "lots": len(parts),
            "finalUpdateToPostCommitEventUsBoundsByLot": post_update, "retriedLots": sum(key[1] > 1 for key in used),
            "createdToLastReservationUsByLot": [p[0] for p in parts],
            "reservationToFinalUpdateUsByLot": [p[1] for p in parts],
            "clientMinusLatestPostCommitEventUs": observed_us - last_event}


def lot_query(delivery):
    delivery = str(uuid.UUID(delivery))
    return f"""DECLARE @sample datetimeoffset(7)=SYSUTCDATETIME();
        SELECT CONCAT(lote_id,'|',tentativa_count,'|',
        DATEDIFF_BIG(MICROSECOND,criado_em,ultima_tentativa_em),'|',
        DATEDIFF_BIG(MICROSECOND,ultima_tentativa_em,atualizado_em),'|',
        DATEDIFF_BIG(MICROSECOND,atualizado_em,@sample))
        FROM ingestao.lote WHERE entrega_id='{delivery}' AND status='PROCESSADO'
        ORDER BY lote_seq"""


def read_lot_times(read_rows, delivery):
    start = time.time_ns() // 1000
    rows = read_rows(lot_query(delivery))
    end = time.time_ns() // 1000
    return rows, (start, end)


def collect_committed_measurements(read_rows, read_lines, delivery, observed_us, upper_us):
    """Reconcile SQL with the real post-commit log, allowing its async flush.

    PROCESSADA is observable before the Worker/console emits its success line.
    Wait only for that existing evidence (at most two seconds); never fabricate
    an event, retry processing, change the SQL sample or extend the job limit.
    """
    rows, window = read_lot_times(read_rows, delivery)
    expected = []
    for row in rows:
        lot, attempt, *_ = row.split('|')
        expected.append((uuid.UUID(lot), int(attempt)))
    check(expected and len(set(expected)) == len(expected))
    deadline = time.monotonic() + 2
    while True:
        events = post_commit_events(read_lines(), delivery)
        if not set(events) <= set(expected):
            raise ValueError('PROCESSOR_INTERNAL_TIMING')
        if set(events) == set(expected):
            result = cut_measurements(rows, events, observed_us, upper_us, window)
            verify_receipt(result)
            return result
        if time.monotonic() >= deadline:
            raise ValueError('PROCESSOR_POST_COMMIT_EVENT_MISSING')
        time.sleep(.05)

def verify_receipt(receipt):
    check(isinstance(receipt, dict))
    n = receipt.get("lots")
    retried = receipt.get("retriedLots")
    check(type(n) is int and n > 0 and type(retried) is int and 0 <= retried <= n)
    def ordered(bounds):
        return (isinstance(bounds, list) and len(bounds) == 2
                and all(type(v) is int for v in bounds) and 0 <= bounds[0] <= bounds[1])
    for name in ("createdToLastReservationUsByLot", "reservationToFinalUpdateUsByLot"):
        values = receipt.get(name)
        check(isinstance(values, list) and len(values) == n and all(type(v) is int and v >= 0 for v in values))
    intervals = receipt.get("finalUpdateToPostCommitEventUsBoundsByLot")
    check(isinstance(intervals, list) and len(intervals) == n and all(ordered(v) for v in intervals))
    bounds = receipt.get("commitToClientUsBounds")
    signed = receipt.get("clientMinusLatestPostCommitEventUs")
    check(ordered(bounds) and type(signed) is int and bounds[0] == max(0, signed - 1))


class CutTiming:
    """Disjoint wall windows in the parent instrument, including evaluator work."""
    PHASES = {"http", "processor", "processor-diagnostics", "authorization", "runner",
              "publication-validation", "snapshot", "canonicalization", "quality",
              "integrity", "creation-metrics", "receipts"}

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.start = self.last = clock()
        self.phase = "http"
        self.seconds = {}

    def enter(self, phase):
        if phase not in self.PHASES:
            raise ValueError("CUT_TIMING_PHASE")
        self._close()
        self.phase = phase

    def _close(self):
        now = self.clock()
        if now < self.last:
            raise ValueError("CUT_TIMING_CLOCK")
        self.seconds[self.phase] = self.seconds.get(self.phase,0) + now-self.last
        self.last = now

    def receipt(self):
        self._close()
        total = self.last-self.start
        if abs(sum(self.seconds.values())-total) > max(1e-6,total*1e-9):
            raise ValueError("CUT_TIMING_BALANCE")
        return dict(schema=2, phasesSeconds=dict(self.seconds), cutSeconds=total,
                    scope="PARENT_WALL_THROUGH_EVALUATOR_BEFORE_FINAL_RECEIPT_FLUSH")
