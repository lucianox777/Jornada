import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT=Path(__file__).resolve().parents[2]/"scripts/v9-51835-diagnostic.py"


class Diagnostic51835Tests(unittest.TestCase):
    def execute(self,root,output,succeeded):
        return subprocess.run([sys.executable,str(SCRIPT),"--private-root",str(root),
            "--output",str(output),"--full-succeeded",str(succeeded).lower()],
            capture_output=True,text=True,check=False)

    def test_success_requires_complete_aggregate_parity(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name); output=root/"v9-51835-diagnostic.json"
            receipt=dict(schema="V9_DEV_FULL_SCALE_DIAGNOSTIC_V1",profile="diagnostic51835-10k",
                population=10000,seed=85229684,fullCompleted=True,
                qualityTrace={"candidateIncidences":{"ownBase":2,"foreignBase":3}},
                candidatePassEvidence={"incidences":5})
            (root/"diagnostic-receipt.json").write_text(json.dumps(receipt))
            actual=self.execute(root,output,True)
            self.assertEqual(actual.returncode,0,actual.stderr)
            result=json.loads(output.read_text())
            self.assertEqual(result["outcome"],"NOT_REPRODUCED_THIS_ATTEMPT")
            self.assertEqual(result["passAggregateParity"],"PROVEN")
            self.assertFalse(result["byteForByteCorpusReuse"])

    def test_missing_success_receipt_and_incomplete_execution_never_prove_parity(self):
        for succeeded,expected in ((True,"NOT_REPRODUCED_THIS_ATTEMPT"),
                                   (False,"EXECUTION_INCOMPLETE_WITHOUT_FAILURE_RECEIPT")):
            with self.subTest(succeeded=succeeded), tempfile.TemporaryDirectory() as name:
                root=Path(name); output=root/"v9-51835-diagnostic.json"
                self.assertEqual(self.execute(root,output,succeeded).returncode,0)
                result=json.loads(output.read_text())
                self.assertEqual(result["outcome"],expected)
                self.assertEqual(result["passAggregateParity"],"NOT_PROVEN")

    def test_existing_failure_receipt_is_validated_not_overwritten(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name); output=root/"v9-51835-diagnostic.json"
            receipt=dict(schema="V9_51835_DIAGNOSTIC_V1",outcome="SQL_51835_REPRODUCED",
                profile="diagnostic51835-10k",population=10000,seed=85229684,
                rawIdentifiersExported=False,rawAttributesExported=False)
            output.write_text(json.dumps(receipt))
            before=output.read_bytes()
            self.assertEqual(self.execute(root,output,False).returncode,0)
            self.assertEqual(output.read_bytes(),before)

    def test_existing_receipt_rejects_unauthorized_profile_or_seed(self):
        for change in ({"profile":"diagnostic10k"},{"population":4000},{"seed":355}):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as name:
                root=Path(name); output=root/"v9-51835-diagnostic.json"
                receipt=dict(schema="V9_51835_DIAGNOSTIC_V1",outcome="SQL_51835_REPRODUCED",
                    profile="diagnostic51835-10k",population=10000,seed=85229684,
                    rawIdentifiersExported=False,rawAttributesExported=False)
                receipt.update(change)
                output.write_text(json.dumps(receipt))
                self.assertNotEqual(self.execute(root,output,False).returncode,0)


if __name__=="__main__":
    unittest.main()
