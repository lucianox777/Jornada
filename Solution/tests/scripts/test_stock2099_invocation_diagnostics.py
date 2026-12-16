"""Actual Runner mode and comparison arm are separate authenticated bindings."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from lower38_runner_diagnostics import read, read_invocation


class InvocationDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'journal.jsonl'
        self.row = dict(Schema=1, Arm=4, Cut=2, Sequence=1, ElapsedMs=10,
                        Operation='publication-returned', Category='ok', Code='OK', SqlNumber=None,
                        Guard=None, Transaction='COMMIT_CONFIRMADO', Publication='CONFIRMADA')
        self.write()

    def write(self):
        self.path.write_text(json.dumps(self.row) + '\n')

    def test_historical_reader_mismatch_and_actual_invocation_binding(self):
        self.assertEqual(read(self.path, 3, 2, 1)['status'], 'DIAGNOSTIC_UNAVAILABLE')
        for arm in (3, 4):
            result = read_invocation(self.path, arm, 4, 2, 1, stock2099=True)
            self.assertEqual(result['status'], 'OBSERVED')
            self.assertEqual((result['arm'], result['comparisonArm'], result['runnerArm']), (4, arm, 4))

    def test_other_modes_keep_previous_shape(self):
        for arm in (3, 4):
            self.row['Arm'] = arm
            self.write()
            self.assertEqual(read_invocation(self.path, arm, arm, 2, 1), read(self.path, arm, 2, 1))

    def test_wrong_journal_identity_remains_unavailable(self):
        for field, value in [('Arm', 3), ('Cut', 1), ('Sequence', 2)]:
            with self.subTest(field=field):
                old = self.row[field]
                self.row[field] = value
                self.write()
                self.assertEqual(read_invocation(self.path, 3, 4, 2, 1, stock2099=True)['status'],
                                 'DIAGNOSTIC_UNAVAILABLE')
                self.row[field] = old

    def test_invalid_mode_bindings_are_rejected(self):
        for arm, mode, experiment in [(3, 4, False), (4, 3, True), (True, 4, True), (3, True, True), (3, 4, 1)]:
            with self.subTest(arm=arm, mode=mode, experiment=experiment), self.assertRaises(ValueError):
                read_invocation(self.path, arm, mode, 2, 1, stock2099=experiment)

    def test_resolution_failure_is_not_hidden_by_mapping(self):
        self.row.update(Operation='runner-prepare', Category='contract_guard', Code='GUARD_REJECTED',
                        Guard='RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION',
                        Transaction='INDETERMINADO', Publication='INDETERMINADO')
        self.write()
        result = read_invocation(self.path, 3, 4, 2, 1, stock2099=True, failed=True)
        self.assertEqual(result['code'], 'GUARD_REJECTED')
        self.assertEqual(result['guard'], self.row['Guard'])
        self.assertEqual(result['transaction'], 'INDETERMINADO')


if __name__ == '__main__':
    unittest.main()
