import copy
import io
import json
from pathlib import Path
import sys
import unittest
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from incremental_processor_timing import cut_measurements, micros, post_commit_events, verify_receipt


class ProcessorTimingTests(unittest.TestCase):
    def setUp(self):
        self.delivery, self.lot = uuid.uuid4(), uuid.uuid4()
        self.stamp = "2026-12-06T14:15:16.1234567+00:00"
        self.event = {"Category": "Jornada.Processor.Worker.IngestionProcessor",
                      "Timestamp": self.stamp, "State": {
                          "{OriginalFormat}": "Entrega {EntregaId} processada. Lote={LoteId} Tentativa={Attempt} Pessoas={Pessoas} Registros={Registros}",
                          "EntregaId": str(self.delivery), "LoteId": str(self.lot), "Attempt": 2}}
        self.row = f"{self.lot}|2|100|200|700"

    def read(self, events):
        return post_commit_events(io.StringIO(''.join(json.dumps(e) + '\n' for e in events)), str(self.delivery))

    def test_bounds_and_private_correlation(self):
        other = dict(self.event, State={**self.event["State"], "EntregaId": str(uuid.uuid4())})
        marks = self.read([other, self.event])
        observed = micros(self.stamp)
        result = cut_measurements([self.row], marks, observed+20, 80, (observed+500, observed+800))
        self.assertEqual([19, 80], result["commitToClientUsBounds"])
        self.assertEqual([[0, 202]], result["finalUpdateToPostCommitEventUsBoundsByLot"])
        self.assertEqual([100], result["createdToLastReservationUsByLot"])
        self.assertEqual([200], result["reservationToFinalUpdateUsByLot"])
        self.assertEqual(1, result["retriedLots"])
        self.assertNotIn(str(self.lot), json.dumps(result))
        self.assertEqual([0, 80], cut_measurements([self.row], marks, observed-20, 80, (observed+500, observed+800))["commitToClientUsBounds"])

    def test_receipt_rejects_missing_or_contradictory_phase_bounds(self):
        marks = self.read([self.event])
        observed = micros(self.stamp) + 20
        receipt = cut_measurements([self.row], marks, observed, 80, (observed, observed+500))
        verify_receipt(receipt)
        for key, invalid in (("lots", True), ("retriedLots", 2),
                             ("reservationToFinalUpdateUsByLot", []),
                             ("commitToClientUsBounds", [0, 80]),
                             ("finalUpdateToPostCommitEventUsBoundsByLot", [[2, 1]])):
            bad = copy.deepcopy(receipt)
            bad[key] = invalid
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_receipt(bad)
        with self.assertRaises(ValueError):
            verify_receipt(None)

    def test_multiple_lots_use_last_confirmation_once(self):
        second = uuid.uuid4()
        marks = {(self.lot, 2): 1000, (second, 1): 2400}
        r = cut_measurements([self.row, f"{second}|1|18|42|30"], marks, 2450, 75, (1600, 2500))
        self.assertEqual(2, r["lots"])
        self.assertEqual([49, 75], r["commitToClientUsBounds"])
        self.assertEqual([200, 42], r["reservationToFinalUpdateUsByLot"])

    def test_missing_duplicate_wrong_attempt_impossible_interval(self):
        marks = self.read([self.event])
        with self.assertRaises(ValueError):
            self.read([self.event, self.event])
        for rows, events, observed, upper in (
                ([self.row], {}, 0, 1), ([self.row.replace("|2|", "|1|")], marks, 0, 5),
                ([self.row, self.row], marks, 0, 1),
                ([self.row], marks, micros(self.stamp)+1000, 2),
                ([f"{self.lot}|2|-1|5|30"], marks, 0, 5)):
            with self.subTest(rows=rows, upper=upper), self.assertRaises(ValueError):
                cut_measurements(rows, events, observed, upper, (0, 500))


class CutTimingTests(unittest.TestCase):
    def test_creation_and_receipt_work_are_included_in_disjoint_total(self):
        from incremental_processor_timing import CutTiming
        values = iter((0,1,4,100,101))
        timer = CutTiming(clock=lambda:next(values))
        timer.enter("quality")
        timer.enter("creation-metrics")
        timer.enter("receipts")
        receipt = timer.receipt()
        self.assertEqual(receipt["cutSeconds"],101)
        self.assertEqual(receipt["phasesSeconds"]["creation-metrics"],96)
        self.assertEqual(sum(receipt["phasesSeconds"].values()),101)

    def test_unknown_phase_and_reversed_clock_reject(self):
        from incremental_processor_timing import CutTiming
        with self.assertRaisesRegex(ValueError,"CUT_TIMING_PHASE"):
            CutTiming(clock=lambda:0).enter("private payload")
        values = iter((10,9))
        timer = CutTiming(clock=lambda:next(values))
        with self.assertRaisesRegex(ValueError,"CUT_TIMING_CLOCK"):
            timer.receipt()
