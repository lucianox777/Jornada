import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import subprocess
S=Path(__file__).resolve().parents[2];sys.path.insert(0,str(S/'scripts'))
from processor_runtime_diagnostics import capture,validate_sql
class RuntimeDiagnostics(unittest.TestCase):
    def fixture(self):
        return dict(sessions=2,requests=1,openTransactions=1,transactionCount=1,transactionLogBytes=123,
                    processedLots=0,processingLots=1,otherLots=0,waits=[dict(category='LOCK',count=1,maxMs=400)])
    def test_only_fixed_fields_and_nonnegative_integral_counters_leave_custody(self):
        self.assertEqual(validate_sql(self.fixture()),self.fixture())
        for name,value in [('sessions',True),('transactionCount',-1),('requests','1'),('sql','PRIVATE_CANARY')]:
            d=self.fixture();d[name]=value
            with self.subTest(name=name),self.assertRaises(ValueError):validate_sql(d)
        d=self.fixture();d['waits'][0]['category']='PRIVATE_CANARY'
        with self.assertRaises(ValueError):validate_sql(d)
    def test_bound_identity_and_sql_scope_are_separate_from_publication_proof(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root);(p/'service-processes.json').write_text(json.dumps(dict(processor=dict(pid=123,startTicks='456'))))
            with patch('processor_runtime_diagnostics.subprocess.run',return_value=subprocess.CompletedProcess([],0,'ALIVE\n','PRIVATE_CANARY')):
                r=capture(lambda *a,**k:json.dumps(self.fixture()),'JornadaV9Dev_unit','container',p,'11111111-1111-4111-8111-111111111111')
            self.assertEqual((r['sqlStatus'],r['workerStatus']),('OBSERVED','ALIVE'))
            self.assertEqual(r['transaction'],'INDETERMINADO');self.assertEqual(r['publication'],'INDETERMINADO')
            self.assertNotIn('PRIVATE_CANARY',json.dumps(r));self.assertNotIn('456',json.dumps(r))
    def test_unavailable_pid_or_sql_never_hides_original_failure_or_invents_health(self):
        with tempfile.TemporaryDirectory() as root:
            r=capture(lambda *a,**k: (_ for _ in ()).throw(RuntimeError('PRIVATE_CANARY')),'JornadaV9Dev_unit','c',Path(root),'bad')
        self.assertEqual((r['sqlStatus'],r['workerStatus']),('UNAVAILABLE','UNAVAILABLE'))
        self.assertNotIn('PRIVATE_CANARY',json.dumps(r))
if __name__=='__main__':unittest.main()
