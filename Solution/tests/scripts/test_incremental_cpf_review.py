from pathlib import Path
import sys
import unittest
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_cpf_review import NO_CASE, read_cut, reference_coverage, summarize, validate


class CpfReviewReceiptTests(unittest.TestCase):
    def read(self, text):
        return read_cut(UUID(int=1), 1, lambda _: text)

    def test_each_reassessment_has_one_outcome(self):
        varied = self.read("2|4|1|2|1|1|4|2")
        empty = self.read("0|0|0|0|0|0|0|0")
        cuts = [dict(ordinal=n, cpfReview=empty) for n in range(1, 9)]
        self.assertEqual(summarize(cuts)["thirdDestinationCoverage"], NO_CASE)
        cuts[2]["cpfReview"] = varied
        self.assertEqual(summarize(cuts), dict(totals=varied, thirdDestinationCoverage="exercitado"))
        with self.assertRaises(ValueError):
            summarize(cuts[1:] + cuts[1:2])

    def test_incomplete_contradictory_and_invalid_receipts(self):
        for invalid in ("", "1|2|1|1|0|0|2|1", "1|1|1|1|0|0|2|1", "1|1|1|1|0|0|1|0",
                        "1|1|2|1|0|0|1|1", "0|1|1|1|0|0|1|1", "-1|0|0|0|0|0|0|0"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.read(invalid)
        zero = self.read("0|0|0|0|0|0|0|0")
        for counts in (dict(zero, selected=False), dict(zero, unknown=0), {}):
            with self.assertRaises(ValueError):
                validate(counts)

    def test_reference_differences_keep_their_own_proof_obligation(self):
        before = self.read("0|0|0|0|0|0|0|0")
        after = self.read("1|1|1|1|0|0|1|1")
        reference = [dict(versions="a"*64)] * 8
        cuts = [dict(ordinal=n, currentLinkOracleVerified=True, individual=dict(componentSha256=reference[n-1]),
                     cpfReview=after if n == 6 else before) for n in range(1, 9)]
        self.assertEqual(reference_coverage(cuts, reference), [])
        for index in (1, 7):
            cuts[index]["individual"] = dict(componentSha256={"versions": "b"*64})
        self.assertEqual(reference_coverage(cuts, reference), [
            dict(cut=2, components=["versions"], priorOrCurrentReanchorings=0),
            dict(cut=8, components=["versions"], priorOrCurrentReanchorings=1)])
        cuts[4]["currentLinkOracleVerified"] = False
        with self.assertRaises(ValueError):
            reference_coverage(cuts, reference)
