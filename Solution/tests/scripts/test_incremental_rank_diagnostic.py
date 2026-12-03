from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import incremental_rank_diagnostic as rank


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


def prepare(rows, witness):
    ids = [(i, rank.source(r)) for i, r in enumerate(rows["versions"], 1)]
    return rank.normalize_cut(rows, witness, ids, 2, {})


class IncrementalRankTests(unittest.TestCase):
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
