"""Execute the actual nested invocation handler with a fake child process."""
import ast
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SOLUTION=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(SOLUTION/'scripts'))


class ObserverFailureHandoffTests(unittest.TestCase):
    def invoke(self, child, arm=4):
        tree=ast.parse((SOLUTION/'tests/lower38/engineering_trajectory.py').read_text())
        function=copy.deepcopy(next(n for n in ast.walk(tree)
                                    if isinstance(n,ast.FunctionDef) and n.name=='invoke'))
        # Expose the existing closure for the test; execute its real body.
        function.body=[n for n in function.body if not isinstance(n,ast.Nonlocal)]
        module=ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[]))
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);folder=root/'round-2';folder.mkdir()
            exported=[]
            namespace=dict(os=os,time=time,subprocess=subprocess,json=json,stock2099=True,
                           command='threshold-custody',app='isolated-fake-child',folder=folder,
                           root=root,stage=arm,i=2,scale=True,accepted_scale=False,cut_deadline=None,maximum_cut=16,on_diagnostic=exported.append,sql=lambda *a,**k:'{}',db='JornadaV9Dev_test',delivery='11111111-1111-4111-8111-111111111111')
            exec(compile(module,'<actual-trajectory-invoke>','exec'),namespace)
            output=io.StringIO()
            with patch.object(subprocess,'run',side_effect=child) as run,contextlib.redirect_stdout(output):
                with self.assertRaisesRegex(RuntimeError,'^ENGINEERING_CHILD_FAILED$'):
                    namespace['invoke']('python3','scripts/incremental_p5_client.py','observe',
                                        'PRIVATE_MANAGER','PRIVATE_DELIVERY','1')
            self.assertEqual(run.call_args.kwargs['timeout'],3600,'PO16/12 observer margin, identical on both arms')
            self.assertEqual(len(exported),1)
            stored=json.loads((root/'processor-failure-2.json').read_bytes())
            self.assertEqual(stored,exported[0])
            self.assertEqual(stored['transaction'],'INDETERMINADO')
            self.assertNotIn('PRIVATE_CANARY',json.dumps(stored)+output.getvalue())
            return stored

    def test_timeout_exports_diagnostic_before_cleanup_without_extending_limits(self):
        failure=subprocess.TimeoutExpired('unused',3600,output=b'PRIVATE_CANARY',stderr=b'PRIVATE_CANARY')
        result=self.invoke(failure)
        self.assertTrue(result['processTimedOut'])
        self.assertEqual(result['childExitCode'],-1)
        self.assertEqual(result['logStatus'],'DIAGNOSTIC_UNAVAILABLE')

    def test_same_PO_observer_limit_for_reference_and_experimental_arm(self):
        for arm in (3,4):
            with self.subTest(arm=arm):
                result=self.invoke(subprocess.TimeoutExpired('unused',3600),arm=arm)
                self.assertEqual(result['comparisonArm'],arm)
                self.assertIn('runtimeState',result)

    def test_rejected_child_preserves_failure_code_without_printing_raw_stderr(self):
        result=self.invoke(lambda *a,**k:subprocess.CompletedProcess([],1,b'PRIVATE_CANARY',
            b'PRIVATE_CANARY\nValueError: P5_OBSERVE_REJECTED\n'))
        self.assertFalse(result['processTimedOut'])
        self.assertEqual(result['childExitCode'],1)
        self.assertEqual(result['clientCode'],'P5_OBSERVE_REJECTED')


if __name__=='__main__':unittest.main()
