"""Sanitized failure evidence, without SQL, model, data or changed acceptance."""
import copy
import ast
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

S = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(S / 'scripts'))
import incremental_runner_diagnostic as diagnostic


class RunnerDiagnosticTests(unittest.TestCase):
    def sample(self):
        return ('Unhandled exception. System.InvalidOperationException: INCREMENTAL_PROBE_HEAD\n'
            'PRIVATE_PERSON PRIVATE_CONNECTION PRIVATE_GRANT\n'
            'at Private in /private/SECRET/IncrementalRankProbe.cs:line 194\n'
            'at Private in /private/SECRET/PRIVATE_PERSON.cs:line 9\n'
            'Microsoft.Data.SqlClient.SqlException (0x80131904): PRIVATE_MESSAGE\n'
            'ClientConnectionId: PRIVATE_CONNECTION\nError Number:229,State:5,Class:14\n')

    def env(self, temp):
        return dict(RUNNER_TEMP=str(temp), GITHUB_SHA='a' * 40, GITHUB_RUN_ID='123',
            GITHUB_RUN_ATTEMPT='1', INCREMENTAL_ROUND='1', JORNADA_INCREMENTAL_ORDER='',
            JORNADA_E2E_ACCEPTED_2099='true', JORNADA_E2E_ACCEPTED_PROFILE_MODE='F1')

    def test_only_versioned_literal_guard_types_numeric_sql_and_public_source_frames(self):
        d = diagnostic.sanitize(self.sample())
        self.assertEqual(d['publicGuardCodes'], ['INCREMENTAL_PROBE_HEAD'])
        self.assertEqual(d['exceptionTypes'], ['InvalidOperationException', 'SqlException'])
        self.assertEqual(d['sql'], [dict(number=229, state=5, severity=14)])
        self.assertEqual(d['frames'], [dict(module='IncrementalRankProbe.cs', line=194)])
        self.assertNotIn('PRIVATE', json.dumps(d))
        self.assertNotIn('SECRET', json.dumps(d))

    def test_identity_guard_numbers_remain_visible_without_reclassifying_them(self):
        value = diagnostic.sanitize('Msg 51835, Level 16, State 1, Server PRIVATE_HOST\n'
            'Msg 51957, Level 16, State 2, Server PRIVATE_HOST\n')
        self.assertEqual([row['number'] for row in value['sql']], [51835, 51957])
        self.assertNotIn('classification', value)

    def test_unknown_or_data_derived_guard_and_source_names_cannot_leave_custody(self):
        value = diagnostic.sanitize('System.InvalidOperationException: RUNNER_V9_PRIVATE_PERSON_123\n'
            'at Private in /private/PRIVATE_PERSON.cs:line 9\n')
        self.assertEqual(value['publicGuardCodes'], [])
        self.assertEqual(value['frames'], [])
        self.assertNotIn('PRIVATE', json.dumps(value))

    def test_failed_process_evidence_written_before_original_failure_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory);log = temp / 'drain-1.log'
            with patch.dict(os.environ, self.env(temp)):
                import runpy
                import e2e_accepted2099
                source = S / 'scripts/v9-incremental-repeat.py'
                tree = ast.parse(source.read_text())
                callback = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'published')
                first = next(i for i, n in enumerate(callback.body) if isinstance(n, ast.With))
                last = next(i for i, n in enumerate(callback.body) if i >= first and isinstance(n, ast.Expr)
                    and isinstance(n.value, ast.Call) and any(isinstance(a, ast.Constant)
                        and a.value == 'INCREMENTAL_DRAIN_FAILED' for a in n.value.args))
                block = compile(ast.Module(body=callback.body[first:last+1], type_ignores=[]), str(source), 'exec')
                require = runpy.run_path(str(source))['require']
                def failed(*args, **kwargs):
                    kwargs['stdout'].write(self.sample().encode())
                    return SimpleNamespace(returncode=-6)
                with patch.object(e2e_accepted2099, 'runner_env', return_value={}):
                    with self.assertRaisesRegex(ValueError, 'INCREMENTAL_DRAIN_FAILED'):
                        exec(block, dict(dest=temp, ordinal=1, item={'deliveryId':'PRIVATE_DELIVERY'},
                            subprocess=SimpleNamespace(run=failed, STDOUT=-2), accepted2099=e2e_accepted2099,
                            require=require))
                result = json.loads((temp / 'incremental-runner-diagnostic.json').read_text())
                diagnostic.validate(result, 'a' * 40, '123', '1')
                self.assertEqual(result['nativeExit'], -6)
                self.assertEqual(result['cut'], 1)
                self.assertEqual((temp / 'incremental-runner-diagnostic.json').stat().st_mode & 0o777, 0o600)
                self.assertEqual(log.read_text(), self.sample())
                self.assertFalse(diagnostic.record_failure(log, -6, 1))
                self.assertEqual(json.loads((temp / 'incremental-runner-diagnostic.json').read_text()), result)

    def test_disabled_profile_and_invalid_metadata_leave_no_diagnostic_artifact(self):
        with tempfile.TemporaryDirectory() as directory:
            temp = Path(directory);log = temp / 'private.log';log.write_text(self.sample())
            for key, value in [('JORNADA_E2E_ACCEPTED_2099', 'false'), ('GITHUB_SHA', 'PRIVATE_SHA'),
                               ('GITHUB_RUN_ID', 'PRIVATE_RUN'), ('GITHUB_RUN_ATTEMPT', '0')]:
                with self.subTest(key=key), patch.dict(os.environ, {**self.env(temp), key: value}):
                    self.assertFalse(diagnostic.record_failure(log, 1, 1))
                    self.assertFalse((temp / 'incremental-runner-diagnostic.json').exists())

    def test_binding_closed_schema_boolean_numeric_and_private_values_rejected(self):
        good = dict(schema='INCREMENTAL_RUNNER_DIAGNOSTIC_V1', sha='a' * 40, run='123', attempt='1',
            mode='F1', round=1, order='', cut=1, nativeExit=1, timedOut=False, stage='drain', **diagnostic.sanitize(self.sample()))
        diagnostic.validate(good, 'a' * 40, '123', '1')
        for key, value in [('sha', 'b' * 40), ('cut', True), ('cut', 12), ('nativeExit', True),
                           ('nativeExit', 0), ('timedOut', 1), ('round', True), ('order', 'PRIVATE_PERSON'),
                           ('publicGuardCodes', ['PRIVATE_PERSON']),
                           ('frames', [dict(module='PRIVATE_PERSON.cs', line=9)]),
                           ('sql', [dict(number=True, state=1, severity=16)]), ('private', 'PRIVATE_CONNECTION')]:
            bad = copy.deepcopy(good);bad[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                diagnostic.validate(bad, 'a' * 40, '123', '1')


if __name__ == '__main__':unittest.main()
