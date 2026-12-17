"""Do not mistake async post-commit log arrival for absent product evidence."""
import json
from pathlib import Path
import sys
import unittest
import uuid
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts'))
import incremental_processor_timing as timing


class PostCommitTimingTests(unittest.TestCase):
    def setUp(self):
        self.delivery, self.lot = uuid.uuid4(), uuid.uuid4()
        self.stamp = '2026-12-16T06:00:00+00:00'
        self.instant = timing.micros(self.stamp)
        self.rows = [f'{self.lot}|1|100|200|700']
        self.window = (self.instant+690, self.instant+710)
        self.event = json.dumps(dict(Category='Jornada.Processor.Worker.IngestionProcessor',
            Timestamp=self.stamp, State={
                '{OriginalFormat}':'Entrega {EntregaId} processada. Lote={LoteId} Tentativa={Attempt} Pessoas={Pessoas} Registros={Registros}',
                'EntregaId':str(self.delivery), 'LoteId':str(self.lot), 'Attempt':1}))

    def collect(self, lines, clocks):
        with patch.object(timing, 'read_lot_times', return_value=(self.rows,self.window)) as sql, \
                patch.object(timing.time,'monotonic',side_effect=clocks), \
                patch.object(timing.time,'sleep') as sleep:
            result=timing.collect_committed_measurements(lambda q:self.rows,lines,str(self.delivery),
                                                        self.instant+100,1000)
        self.assertEqual(sql.call_count,1,'do not replace the original independent SQL sample')
        return result,sleep

    def test_original_missing_event_counterproof_and_delayed_real_event(self):
        with self.assertRaises(ValueError):
            timing.cut_measurements(self.rows,{},self.instant+100,1000,self.window)
        lines=Mock(side_effect=[[],[self.event]])
        result,sleep=self.collect(lines,[0,.1])
        self.assertEqual(lines.call_count,2)
        self.assertEqual(sleep.call_args.args,(.05,))
        expected=timing.cut_measurements(self.rows,{(self.lot,1):self.instant},
                                         self.instant+100,1000,self.window)
        self.assertEqual(result,expected,'same timestamps, denominator and bounds')

    def test_already_flushed_event_needs_no_wait(self):
        result,sleep=self.collect(lambda:[self.event],[0])
        sleep.assert_not_called()
        self.assertEqual(result['lots'],1)

    def test_event_never_arriving_rejects_without_fabrication(self):
        with self.assertRaisesRegex(ValueError,'^PROCESSOR_POST_COMMIT_EVENT_MISSING$'):
            self.collect(lambda:[],[0,3])

    def test_different_attempt_or_duplicate_event_remains_a_failure(self):
        event=json.loads(self.event);event['State']['Attempt']=2
        for lines in ([json.dumps(event)],[self.event,self.event]):
            with self.subTest(lines=len(lines)), self.assertRaises(ValueError):
                self.collect(lambda:lines,[0])

    def test_duplicate_sql_lots_do_not_get_deduplicated(self):
        self.rows*=2
        with self.assertRaises(ValueError):
            self.collect(lambda:[self.event],[0])


if __name__=='__main__':
    unittest.main()
