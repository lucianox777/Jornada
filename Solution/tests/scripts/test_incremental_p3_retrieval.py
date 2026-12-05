import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_p3_retrieval import reconcile


class RetrievalTests(unittest.TestCase):
    def test_pass_intersection_and_record_provenance(self):
        clauses = [dict(Feature=f, Values=["x", "y"]) for f in ("first", "second")]
        snapshot = dict(cut=7, run="run", sources=[dict(id=1, passes=[dict(PassId="p", Clauses=clauses)])],
                        keys=[dict(person=p, feature=f, value="x") for p, f in
                              [("a", "first"), ("a", "second"), ("b", "first")]],
                        origins={"a": [dict(Observations=[dict(ObservationId=21)])]})
        rank = dict(cut=7, run="run", sources=[dict(source=1, candidates=["a"])],
                    gold=[dict(source=1, person="a", record=21)])
        self.assertEqual(reconcile(snapshot, rank)[1]["a"],
                         [["p", [["first", ["x"]], ["second", ["x"]]]]])
        snapshot["keys"][1]["person"] = "b"
        with self.assertRaisesRegex(ValueError, "PRE_CANDIDATES"):
            reconcile(snapshot, rank)
        snapshot["keys"][1]["person"] = "a"
        rank["gold"][0]["record"] = 22
        with self.assertRaisesRegex(ValueError, "PRE_SCORED_ORIGIN"):
            reconcile(snapshot, rank)

    def test_residual_review_requires_extended_witness_and_final_individual_equality(self):
        from incremental_p3_retrieval import order_disposition
        from copy import deepcopy
        counts = [dict(incompatible=0, unexplained=0) for _ in range(8)]
        details = [dict(sharedSources=1, changedOwnDecisions=1, retrievalProof=dict(verifiedSources=1, candidatesOnSourcesOnlyP1=0, candidatesOnSourcesOnlyP3=0,
                   reviewedDecisions=1, added=2, removed=0, provedByD4=0, withoutIndividualProof=2)) for _ in counts]
        cuts = [dict(p3Comparison=dict(sourceFdrWithinLimit=True, differentComponents=[],
                                       pairDifferences={"fp":0})) for _ in counts]
        self.assertEqual(order_disposition(counts, details, cuts), "ORDINARY")
        counts[6]["unexplained"] = 36
        self.assertEqual(order_disposition(counts, details, cuts), "RESIDUAL_REVIEW")
        for field, value in (("differentComponents", ["identityPartitions"]), ("pairDifferences", {"fp":1})):
            changed = deepcopy(cuts)
            changed[-1]["p3Comparison"][field] = value
            with self.assertRaisesRegex(ValueError, "FINAL_PARTITIONS_PAIRS"):
                order_disposition(counts, details, changed)
        details[6]["retrievalProof"]["verifiedSources"] = True
        with self.assertRaisesRegex(ValueError, "EXTENDED_WITNESS"):
            order_disposition(counts, details, cuts)
        counts[6]["incompatible"] = 1
        with self.assertRaisesRegex(ValueError, "INCOMPATIBLE"):
            order_disposition(counts, details, cuts)

    def test_candidate_effect_requires_a_preexisting_reference_and_each_complete_pass(self):
        from incremental_p3_retrieval import compare_inputs, cascaded_bindings
        from copy import deepcopy
        source, contributor, person = ("B", 2, 1), ("A", 1, 1), "person"
        passes = [["pass", [["name", ["hit"]]]]]
        before = dict(sources=[[source, {}]], keys=[], origins={person:[]})
        revision = [1, "event", "REFERENCIA", None, person, None, True, "PUBLICADO"]
        origin = [contributor[:2], 1, "REFERENCIA", [contributor], [], [revision]]
        after = dict(sources=[[source, {person:passes}]], origins={person:[origin]},
                     keys=[[person, "name", "hit", {"aliasKeys":[[contributor,"PROPAGACAO_NA_ORIGEM"]]}]])
        old, new = {"retrieval":before}, {"retrieval":after,"events":[[contributor,person,None]]}
        decisions = [{source:[None,None,"INDEFINIDA",None,None]}, {source:[None,None,"ASSOCIACAO_EXISTENTE",None,person]}]
        evidence = [{source:dict(silver=[],gold=[],candidates=[])}, {source:dict(silver=[],candidates=[person],gold=[[person,contributor,"3",".99"]])}]
        links = [{source:[source,"NAO_RESOLVIDO","PENDENTE_PROBABILISTICO",None]},
                 {source:[source,"RESOLVIDO","LINKAGE_PROBABILISTICO",person]}]
        groups = [{source:{source}}, {source:{source}}]
        def evaluate(left, right):
            chains, summary = compare_inputs(left, right, decisions, evidence, links)
            return summary, cascaded_bindings(chains, groups, evidence, links, set(), set())
        self.assertEqual(evaluate(old,new)[1], {source})
        evidence[1][source]["gold"][0][3] = ".94"
        self.assertEqual(evaluate(old, new)[1], set())
        evidence[1][source]["gold"][0][3] = ".99"
        for alter in ("other contributor", "also Gold", "unpublished event", "preexisting key"):
            left, right = deepcopy(old), deepcopy(new)
            support = right["retrieval"]["keys"][0][3]
            if alter == "other contributor":
                support["aliasKeys"][0][0] = ("A", 9, 1)
            if alter == "also Gold":
                support["goldKeys"] = [True]
            if alter == "unpublished event":
                right["retrieval"]["origins"][person][0][-1][0][-1] = "EXECUTANDO"
            if alter == "preexisting key":
                left["retrieval"]["keys"] = deepcopy(right["retrieval"]["keys"])
            with self.subTest(alter=alter):
                summary, proven = evaluate(left,right)
                self.assertEqual((summary["withoutIndividualProof"], proven), (1, set()))

    def test_history_preserves_exact_side_and_multiplicity(self):
        from incremental_p3_retrieval import historical_changes
        def trace(rows):
            return dict(components=dict(decisionsByOrigin=rows, publishedEffects=[], identityPartitions=[]))
        prior, _ = historical_changes([trace([["a"], ["a"]]), trace([["b"]])], {})
        _, result = historical_changes([trace([["a"]]), trace([["b"], ["b"]])], prior)
        self.assertEqual(result["decisionsByOrigin.removed"], dict(carried=1, newlyChanged=0, noLongerChanged=1))
        self.assertEqual(result["decisionsByOrigin.added"], dict(carried=1, newlyChanged=1, noLongerChanged=0))
