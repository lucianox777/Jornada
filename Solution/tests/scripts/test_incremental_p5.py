"""Negative controls for the pilot's census, budget and nested stage boundaries."""
from copy import deepcopy
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_p5_corpus import ORDER, annotate_stocks, aggregate_digest, write_zip
from incremental_p5_measure import next_cut_deadline, phase_costs, verify_progress, PHASES


class Pilot40kTests(unittest.TestCase):
    def marks(self):
        return [dict(phase=p, ms=i*2, reads=i, bytesRead=i*8192, pageLookups=i*6,
                     rssBytes=1024, freeBytes=1048576) for i,p in enumerate(PHASES)]

    def test_index_is_nested_and_phase_costs_reconcile(self):
        result=phase_costs(self.marks())
        for field in ("ms","reads","bytesRead","pageLookups"):
            self.assertEqual(result["linkage"][field],result["beforePublication"][field]+result["publication"][field])
            self.assertLessEqual(result["v9Maintenance"][field], result["index"][field])
            self.assertLessEqual(result["index"][field], result["publication"][field])

    def test_missing_reordered_or_regressed_marks_fail(self):
        marks=self.marks()
        for bad in (marks[:-1], [marks[0],*reversed(marks[1:])], [*marks[:-1],dict(marks[-1],pageLookups=0)]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                phase_costs(bad)

    def test_composition_preserves_bytes_and_requires_bounded_volume(self):
        self.assertEqual(ORDER,("SMS","SMDET","SMADS","SEHAB"))
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            manifest=json.dumps(dict(pessoaSchemaVersao=7,codigoSistemaOrigem="SYNTH",formatoVersao=2)).encode()
            rows=[b'{"codigoPessoaOrigem":"A"}\n',b'{"codigoPessoaOrigem":"B"}\n']
            info=write_zip(root,"SMS",manifest,rows)
            with zipfile.ZipFile(root/info["file"]) as archive:
                self.assertEqual(archive.read("pessoas.jsonl"),b"".join(rows))
                self.assertEqual(archive.read("manifest.json"),manifest)
                self.assertEqual(archive.read("registros.jsonl"),b"")
            for invalid in ([],rows*5001):
                with self.assertRaises(ValueError):write_zip(root,"SMS",manifest,invalid)

    def test_next_cut_preserves_cleanup_and_uses_observed_duration(self):
        self.assertIsNotNone(next_cut_deadline(0, [], 2101))
        self.assertIsNone(next_cut_deadline(0, [], 2100))
        self.assertIsNone(next_cut_deadline(0, [1600], 2800))

    def test_progress_requires_the_sealed_prefix_and_independent_stock(self):
        plan = [dict(ordinal=i, stock=1250*i, completePeople=1250*i, versions=1250, sha=f"{i:064x}") for i in range(1, 33)]
        internal = dict(lots=1, retriedLots=0, createdToLastReservationUsByLot=[1],
                        reservationToFinalUpdateUsByLot=[1], finalUpdateToPostCommitEventUsBoundsByLot=[[0, 1]],
                        commitToClientUsBounds=[0, 1], clientMinusLatestPostCommitEventUs=0)
        cuts = [dict(ordinal=p["ordinal"], versions=p["versions"], sha=p["sha"],
                     processorInternal=internal, census=dict(people=p["stock"], completePeople=p["completePeople"], versionsReceived=p["stock"],
                                                             publicationOracle=True)) for p in plan]
        receipt = dict(plan=plan, planSha256=aggregate_digest(plan), cuts=cuts, observedPeople=40_000, verifiedPeople=40_000,
                       mode="hosted", stop="COMPLETE")
        verify_progress(receipt)
        for change in (lambda r: r["cuts"].pop(), lambda r: r["cuts"].reverse(),
                       lambda r: r["cuts"][1].update(sha="0"*64),
                       lambda r: r["cuts"][0]["census"].update(people=0),
                       lambda r: r.update(mode="rehearsal"), lambda r: r.update(inFlightOrdinal=32)):
            bad = deepcopy(receipt)
            change(bad)
            with self.assertRaises(ValueError):
                verify_progress(bad)

    def test_stock_counts_a_base_as_complete_only_after_all_its_versions(self):
        cuts = [dict(ordinal=1, origins={"a": "X", "b": "Y"}),
                dict(ordinal=2, origins={"a": "X"})]
        annotate_stocks(cuts, {"X", "Y"})
        self.assertEqual([(c["stock"], c["completePeople"]) for c in cuts], [(2, 1), (2, 2)])
