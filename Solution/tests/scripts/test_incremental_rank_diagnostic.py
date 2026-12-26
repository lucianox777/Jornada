from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import gzip
import json
import os
import runpy
import uuid
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import incremental_rank_diagnostic as rank

compare_receipt = runpy.run_path(str(Path(rank.__file__).with_name("v9-incremental-repeat.py")))["compare"]


def fixture(p="a", q="b", scores=("0.1234567890123456789012345678",) * 2):
    people = [p, q]
    versions = [dict(gestor="G", origem=str(i), versao=1, currentUuid=u, metodo="M", estado="RESOLVIDO")
                for i, u in enumerate(people, 1)]
    origins = [dict(gestor=r["gestor"], origem=r["origem"], versao=1, initialUuid=r["currentUuid"],
                    canonicalUuid=r["currentUuid"]) for r in versions]
    raw = sorted(sorted(people), key=lambda u: rank.Decimal(scores[people.index(u)]), reverse=True)
    decisions = [dict(gestor="G", origem="1", versao=1, ordinal=2, resolvedUuid=p, publishedUuid=p,
                      firstUuid=raw[0], secondUuid=raw[1], status="RESOLVIDO", margem=0)]
    rows = dict(versions=versions, origins=origins, decisions=decisions, deliveries=[], facts=[], gold=[], index=[])
    witness = dict(cut=2, sources=[dict(source=1, group="private", candidates=people)], silver=[],
                   gold=[dict(source=1, record=i, person=u, odds=score, posterior="0.50")
                         for i, (u, score) in enumerate(zip(people, scores), 1)])
    return rows, witness


def prepare(rows, witness, **kwargs):
    ids = [(i, rank.source(r)) for i, r in enumerate(rows["versions"], 1)]
    return rank.normalize_cut(rows, witness, ids, 2, {}, **kwargs)


class IncrementalRankTests(unittest.TestCase):
    def test_g4_filters_ranking_only_and_requires_a_bit_per_raw_score(self):
        rows, witness = fixture(scores=("9", "6"))
        with self.assertRaisesRegex(ValueError, "G4_WITNESS"):
            prepare(rows, witness, g4=True)
        for e in witness["gold"]:
            e["excludedByG4"] = e["person"] == "a"
        with self.assertRaisesRegex(ValueError, "G4_WITNESS"):
            prepare(rows, witness)
        wrong = prepare(rows, witness, g4=True)
        self.assertFalse(rank.compare_cut(wrong, wrong, 2)["equivalent"])
        rows["decisions"][0].update(firstUuid="b", secondUuid=None)
        ok = prepare(rows, witness, g4=True)
        self.assertTrue(rank.compare_cut(ok, ok, 2)["equivalent"])
        self.assertEqual(len(ok["goldRecordScores"]), 2)
        self.assertEqual(len(next(iter(ok["candidates"].values()))["members"]), 2)
        witness["gold"][1]["excludedByG4"] = True
        rows["decisions"][0].update(firstUuid=None)
        empty = prepare(rows, witness, g4=True)
        self.assertEqual(next(iter(empty["rank"].values()))["groups"], [])
        self.assertFalse(rank.compare_cut(ok, empty, 2)["equivalent"])
        witness["gold"][1]["excludedByG4"] = 1
        with self.assertRaisesRegex(ValueError, "G4_WITNESS"):
            prepare(rows, witness, g4=True)

    def test_exact_tie_and_uuid_relabel_only_change_raw_order(self):
        a, b = prepare(*fixture()), prepare(*fixture("c", "b"))
        diff = rank.compare_cut(a, b, 2)
        self.assertTrue(diff["equivalent"])
        self.assertEqual((diff["exactTieOrderChanges"], diff["exactTieTopTwoChanges"]), (1, 1))

    def test_changed_link_partition_and_published_destination(self):
        rows, witness = fixture()
        a = prepare(rows, witness)
        altered = deepcopy(rows)
        altered["versions"][0]["currentUuid"] = "b"
        altered["decisions"][0]["publishedUuid"] = "b"
        diff = rank.compare_cut(a, prepare(altered, witness), 2)
        self.assertFalse(diff["equivalent"])
        for table in ("partitions", "links", "decisions"):
            self.assertGreater(diff["tables"][table]["different"], 0)
        self.assertEqual(diff["tables"]["decisions"]["fields"], {"publishedUuid": 1})

    def test_equal_rounded_posterior_does_not_normalize_distinct_odds(self):
        scores = ("0.12345678901234567890123456781", "0.12345678901234567890123456782")
        a, b = prepare(*fixture(scores=scores)), prepare(*fixture(scores=scores[::-1]))
        diff = rank.compare_cut(a, b, 2)
        self.assertEqual(diff["exactTieOrderChanges"], 0)
        self.assertFalse(diff["equivalent"])
        self.assertEqual(diff["tables"]["rank"]["different"], 1)
        rows, witness = fixture(scores=scores)
        rows["decisions"][0].update(firstUuid="a", secondUuid="b")
        invalid = rank.compare_cut(a, prepare(rows, witness), 2)
        self.assertFalse(invalid["equivalent"])
        self.assertEqual(invalid["unverifiedRanksB"], 1)

    def test_unscored_candidate_is_still_part_of_candidate_universe(self):
        rows, witness = fixture()
        witness["gold"].pop()
        rows["decisions"][0]["secondUuid"] = None
        a = prepare(rows, witness)
        witness["sources"][0]["candidates"].pop()
        diff = rank.compare_cut(a, prepare(rows, witness), 2)
        self.assertFalse(diff["equivalent"])
        self.assertEqual(diff["tables"]["candidates"]["different"], 1)

    def test_acceptance_receipt_requires_all_eight_semantic_comparisons(self):
        for change in ("exactTie", "publishedLink", "partition", "distinctScores", "missingClass", "roundFailure",
                       "cpfComplete", "cpfChangedCut", "cpfMissing"):
            cpf_mode = change.startswith("cpf")
            passed = change in ("exactTie", "cpfComplete")
            with self.subTest(change=change), TemporaryDirectory() as directory:
                root = Path(directory)
                from test_incremental_factual_apis import complete_factual_round
                functional, apoio = complete_factual_round()
                if change == "missingClass":
                    functional["factualApis"]["checks"]["factual"].update(
                        status="FAIL",attributed=16,apiFacts=16,unattributed=0)
                for number in (1, 2):
                    folder = root / f"round-{number}"
                    folder.mkdir()
                    cuts = []
                    for ordinal in range(1, 9):
                        rows, witness = fixture("a" if number == 1 else "c", "b")
                        decision = rows["decisions"][0]
                        decision["ordinal"] = ordinal
                        if number == 2 and ordinal == 2:
                            if change == "publishedLink":
                                decision["publishedUuid"] = "b"
                            elif change == "partition":
                                rows["versions"][0]["currentUuid"] = "b"
                            elif change == "distinctScores":
                                witness["gold"][0]["odds"] = "0.12345678901234567890123456789"
                                decision.update(firstUuid="c", secondUuid="b")
                        run, delivery = str(uuid.uuid4()), str(uuid.uuid4())
                        witness.update(cut=ordinal, run=run, delivery=delivery)
                        (folder / f"rank-{ordinal}.json").write_text(json.dumps(witness))
                        with gzip.open(folder / f"private-cut-{ordinal}.json.gz", "wt") as stream:
                            ids = [(i, rank.source(row)) for i, row in enumerate(rows["versions"], 1)]
                            json.dump(dict(run=run, delivery=delivery, ids=ids, rows=rows), stream)
                        cuts.append(dict(ordinal=ordinal, wave=1, manager="G", zipSha256="zip", sourcesSha256="set", state=number, publicationProof=dict(publicationDifferences=0,
                            confirmationDifferences=0, precedenceDifferences=0, originsWithConfirmation=1, propagatedObservations=0)))
                        if cpf_mode and not (change == "cpfMissing" and number == 2 and ordinal == 3):
                            # Shift a single reassessment between cuts: round totals still agree.
                            source_cut = 4 if change == "cpfChangedCut" and number == 2 else 3
                            count = int(ordinal == source_cut)
                            cuts[-1]["cpfReview"] = dict(reanchorings=count, selected=count, thirdWinners=count,
                                                         transfers=count, confirmations=0, abstentions=0)
                    result = dict(attempt=number, cuts=cuts, plan=functional["plan"])
                    if number == 2:
                        result.update(functional)
                        (folder/"apoio-tipo.json").write_text(json.dumps(apoio))
                        from incremental_directed_fact import receipt as directed_receipt
                        directed = directed_receipt("sha","run","1",11)
                        if change == "missingClass":
                            directed["unattributed"] = 0
                        (folder/"directed-fact.json").write_text(json.dumps(directed))
                    (folder / "cuts.json").write_text(json.dumps(result))
                with patch.dict(os.environ, RUNNER_TEMP=directory, GITHUB_RUN_ID="run", GITHUB_RUN_ATTEMPT="1", GITHUB_SHA="sha",
                                JORNADA_P3_TARGET_ORDER="cpf-vigente" if cpf_mode else "none",
                                JORNADA_RANK_DIAGNOSTIC="false", JORNADA_PAIRED_2011="false",
                                P3_SECOND_ROUND_OUTCOME="failure" if change == "roundFailure" else "success"):
                    if change == "cpfMissing":
                        with self.assertRaisesRegex(KeyError, "cpfReview"):
                            compare_receipt(root)
                        continue
                    if change == "cpfChangedCut":
                        with self.assertRaisesRegex(ValueError, "CPF_REVIEW_REPRODUCIBILITY"):
                            compare_receipt(root)
                        continue
                    if passed:
                        compare_receipt(root)
                    elif change in ("missingClass", "roundFailure"):
                        reason = ("DIRECTED_FUNCTIONAL_PROOF_REQUIRED" if change == "missingClass"
                                  else "INCREMENTAL_FUNCTIONAL_PROOF_INCOMPLETE")
                        with self.assertRaisesRegex(ValueError,reason):
                            compare_receipt(root)
                    else:
                        with self.assertRaisesRegex(ValueError, "INCREMENTAL_SEMANTIC_DIVERGENCE"):
                            compare_receipt(root)
                receipt = json.loads((root / "v9-incremental-repeat.json").read_text())
                self.assertTrue(receipt["diagnosticComplete"])
                self.assertEqual(receipt["p3Passed"], passed)
                if change == "cpfComplete":
                    self.assertEqual(receipt["cpfReview"]["totals"]["thirdWinners"], 1)
                else:
                    self.assertNotIn("cpfReview", receipt)
                if change in ("missingClass", "roundFailure"):
                    self.assertEqual(receipt["functionalStatus"], "FAIL")
                    self.assertFalse(receipt["acceptanceEvaluated"])
                    self.assertTrue(receipt["reproducible"])
                    self.assertEqual(len(receipt["diagnosticCuts"]),8)
                    continue
                self.assertTrue(receipt["acceptanceEvaluated"])
                self.assertEqual(receipt["reproducible"], passed)
                self.assertEqual(receipt["divergentCuts"], [] if passed else [2])
