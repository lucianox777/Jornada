import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_p5_diagnostic import cohort_flows, mixture_transitions


class PilotDiagnosticTests(unittest.TestCase):
    def test_same_balance_does_not_hide_arrivals_exits_or_unevaluated_exit(self):
        rows = cohort_flows({"a", "b"}, {"b", "c"}, {"a":1,"b":1,"c":2}, {"b","c"}, 2)
        self.assertEqual([(r["entered"], r["exited"], r["persisted"], r["pending"]) for r in rows],
                         [(0,1,1,1), (1,0,0,1)])
        self.assertEqual((rows[0]["reevaluatedPending"],rows[0]["exitedAfterReevaluation"]), (1,0))

    def test_first_mixture_and_its_subsequent_expansion_are_separate(self):
        truth = {"a":1,"b":2,"c":2,"d":3}
        first = {"a":"u","b":"u","c":"v"}
        r = mixture_transitions({"a":"u","c":"v"}, first, truth)
        self.assertEqual((r["formed"],r["singleEntrant"],r["retained"]), (1,1,0))
        r = mixture_transitions(first, dict(first,d="u"), truth)
        self.assertEqual((r["formed"],r["addedToPreviouslyMixed"],r["current"]), (0,1,1))
        r = mixture_transitions({}, first, truth)
        self.assertEqual((r["formed"],r["multipleEntrants"]), (1,1))

    def test_mixture_cleared_while_another_forms_with_unchanged_balance(self):
        r=mixture_transitions({"a":"u","b":"u","c":"v"}, {"a":"u","b":"v","c":"v"},
                              {"a":1,"b":2,"c":3})
        self.assertEqual((r["prior"],r["current"],r["formed"],r["cleared"]), (1,1,1,1))

    def test_input_order_fields_and_admissions_have_independent_controls(self):
        from copy import deepcopy
        from incremental_p5_input_witness import compare_witnesses
        reference = dict(bases=160, observations=305, truth="oracle", sourceFiles={"source":"digest"},
                         deliveries=[dict(wave=i//4+1, manager=i%4, versions=3, manifest="contract",
                                          content="canonical", rowOrder="ordered") for i in range(8)])
        compare_witnesses(reference, deepcopy(reference))
        for field, message in (("content","LOGICAL_PACKAGE"), ("rowOrder","LOGICAL_ORDER"),
                               ("manifest","LOGICAL_PACKAGE"), ("manager","LOGICAL_PACKAGE")):
            changed=deepcopy(reference)
            changed["deliveries"][3][field]="different"
            with self.assertRaisesRegex(ValueError, message):
                compare_witnesses(reference,changed)

    def test_same_candidates_with_changed_scores_group_or_competitor_are_detected(self):
        from copy import deepcopy
        from incremental_p5_diagnostic import scored_neighborhoods
        ranks=dict(sources=[dict(source=1,group=1,candidates=["x","y"]), dict(source=2,group=1,candidates=[])],
                   gold=[dict(source=1,record=3,person="x",odds="2.00000001",posterior="0.8")],
                   silver=[dict(source=1,target=2,odds="3",posterior="0.9")])
        ref=scored_neighborhoods(ranks)
        for change in (lambda r:r["gold"][0].update(odds="2.00000002"),
                       lambda r:r["sources"][1].update(group=2), lambda r:r["sources"][0]["candidates"].pop()):
            alt=deepcopy(ranks)
            change(alt)
            self.assertNotEqual(ref[1],scored_neighborhoods(alt)[1])

    def test_later_anchor_does_not_assign_a_cause_to_an_earlier_association(self):
        from incremental_p5_diagnostic import anchored_errors
        truth={"x":"X","y":"Y","z":"Z"}
        current={"x":"u","y":"u","z":"u"}
        previous={"x":"u","y":"u"}
        newly_anchored=anchored_errors(previous,current,truth,{},{"u":"X"})
        self.assertEqual((newly_anchored["wrongAtCut"],newly_anchored["chronologyIndeterminate"]),(2,2))
        established=anchored_errors(previous,current,truth,{"u":"X"},{"u":"X"})
        self.assertEqual((established["unchangedWrong"],established["enteredKnownWrong"]),(1,1))
