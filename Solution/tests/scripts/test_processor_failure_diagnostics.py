import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

SOLUTION = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SOLUTION / 'scripts'))
from processor_failure_diagnostics import read, summarize


class ProcessorFailureDiagnosticsTests(unittest.TestCase):
    def test_closed_observations_preserve_guard_and_number_without_private_details(self):
        private = 'PRIVATE_CANARY_NOT_PUBLIC'
        event = dict(Category='Jornada.Processor.Worker.IngestionProcessor', LogLevel='Error',
                     Exception='Microsoft.Data.SqlClient.SqlException: '+private+'\nError Number:229,State:5\n'
                               'System.InvalidDataException: CPF2099_FROZEN_STATE_DRIFT_STOP '
                               'RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION',
                     Message=private, State={'EntregaId': private})
        result = summarize(b'ValueError: P5_OBSERVE_QUARANTINE\n', [json.dumps(event)], 4, 2,
                           elapsed_seconds=783.054)
        self.assertEqual(result['clientCode'], 'P5_OBSERVE_QUARANTINE')
        self.assertEqual(result['sqlNumbers'], {'229': 1})
        self.assertEqual(result['cpfCodes'], {'CPF2099_FROZEN_STATE_DRIFT_STOP': 1})
        self.assertEqual(result['runnerGuards'], {'RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION': 1})
        self.assertNotIn(private, json.dumps(result))
        self.assertEqual(result['rootCause'], 'UNDETERMINED')
        self.assertEqual(result['transaction'], 'INDETERMINADO')

    def test_unknown_exception_codes_numbers_and_invalid_rows_never_escape(self):
        private = 'PRIVATE_CANARY_NOT_PUBLIC'
        rows = ['broken '+private, '[]', json.dumps(dict(
            Category='Jornada.Processor.Worker.ProcessorWorker', LogLevel='Warning',
            Exception='Error Number:99999999 CPF2099_PRIVATE_CANARY_NOT_PUBLIC '+private)),
            json.dumps(dict(Category=private, LogLevel='Error', Exception=private))]
        result = summarize(private.encode(), rows, 4, 2, elapsed_seconds=1)
        self.assertEqual(result['clientCode'], 'UNCLASSIFIED')
        self.assertEqual(result['unclassifiedSqlNumbers'], 1)
        self.assertEqual(result['malformedLogRecords'], 2)
        self.assertEqual(result['sqlNumbers'], {})
        self.assertEqual(result['cpfCodes'], {})
        self.assertNotIn(private, json.dumps(result))

    def test_validation_rule_is_allowlisted_without_requiring_raw_exception(self):
        event = dict(Category='Jornada.Processor.Worker.IngestionProcessor', LogLevel='Warning',
                     State={'ValidationStage':'PERSISTENCIA_PESSOA',
                            'ValidationRule':'CPF2099_CURRENT_CENSUS_MISMATCH'})
        result = summarize(b'', [json.dumps(event)], 4, 4, elapsed_seconds=1)
        self.assertEqual(result['cpfCodes'], {'CPF2099_CURRENT_CENSUS_MISMATCH':1})
        self.assertEqual(result['validationStages'], {'PERSISTENCIA_PESSOA':1})
        event['State']['ValidationRule'] = 'PRIVATE_CANARY_NOT_PUBLIC'
        event['State']['ValidationStage'] = 'PRIVATE_CANARY_NOT_PUBLIC'
        result = summarize(b'', [json.dumps(event)], 4, 4, elapsed_seconds=1)
        self.assertEqual(result['cpfCodes'], {})
        self.assertEqual(result['validationStages'], {})
        self.assertNotIn('PRIVATE_CANARY_NOT_PUBLIC', json.dumps(result))

    def test_missing_logs_cannot_prove_no_error_or_rollback(self):
        with tempfile.TemporaryDirectory() as path:
            result = read(b'ValueError: P5_OBSERVE_REJECTED\n', Path(path)/'absent', 3, 1,
                          elapsed_seconds=1)
        self.assertEqual(result['logStatus'], 'DIAGNOSTIC_UNAVAILABLE')
        self.assertEqual(result['clientCode'], 'P5_OBSERVE_REJECTED')
        self.assertEqual(result['publication'], 'INDETERMINADO')

    def test_conflicting_client_codes_and_untrusted_substrings_are_not_accepted(self):
        result = summarize(b'ValueError: P5_OBSERVE_REJECTED\nValueError: P5_OBSERVE_BODY\n', [], 4, 2,
                           elapsed_seconds=1)
        self.assertTrue(result['clientCodeConflict'])
        self.assertEqual(result['clientCode'], 'UNCLASSIFIED')
        self.assertEqual(summarize(b'private P5_OBSERVE_BODY private', [], 4, 2,
                                  elapsed_seconds=1)['clientCode'], 'UNCLASSIFIED')

    def test_scope_rejects_invalid_arms_cuts_clocks_and_booleans(self):
        for arm, cut, clock in [(True,2,1),(4,True,1),(4,17,1),(2,2,1),(4,2,-1),
                                (4,2,float('nan')),(4,2,float('inf')),(4,2,True)]:
            with self.subTest(arm=arm, cut=cut, clock=clock), self.assertRaises(ValueError):
                summarize(b'', [], arm, cut, elapsed_seconds=clock)


class ObserveClientTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observe = staticmethod(runpy.run_path(str(SOLUTION/'scripts/incremental_p5_client.py'))['observe'])

    def test_client_failure_reasons_remain_fail_closed_and_separate(self):
        for status, body, expected in [(503, {}, 'P5_OBSERVE_HTTP_STATUS'),
                (200, {'status':'REJEITADA'}, 'P5_OBSERVE_REJECTED'),
                (200, {'status':'QUARENTENA'}, 'P5_OBSERVE_QUARANTINE'),
                (200, {}, 'P5_OBSERVE_BODY'), (200, None, 'P5_OBSERVE_BODY')]:
            with self.subTest(expected=expected), patch.dict(self.observe.__globals__,
                    {'http': lambda *a:(status,body),
                     'HTTP': {'credentials':lambda:{'manager':'local-test'}}}):
                with self.assertRaisesRegex(ValueError, '^'+expected+'$'):
                    self.observe('manager', '00000000-0000-4000-8000-000000000001', '1')

    def test_processed_status_retains_original_receipt_and_no_extra_poll(self):
        with patch.dict(self.observe.__globals__, {'http': lambda *a:(200,{'status':'PROCESSADA'}),
                'HTTP': {'credentials':lambda:{'manager':'local-test'}}}), patch('sys.stdout',new_callable=io.StringIO) as out:
            self.observe('manager', '00000000-0000-4000-8000-000000000001', '1')
        result=json.loads(out.getvalue())
        self.assertEqual(len(result),2)
        self.assertTrue(all(type(x) is int for x in result))


if __name__ == '__main__':
    unittest.main()
