from copy import deepcopy
from pathlib import Path
import runpy
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import incremental_source_rulers as rulers

group_counter = runpy.run_path(str(SCRIPTS / "v9-e2e-1k-identity-census.py"))["source_fdr_groups"]


class EligibilityTests(unittest.TestCase):
    a, b, c = ("A", "x", 1), ("B", "y", 1), ("C", "z", 1)

    def setUp(self):
        self.bases = {self.a: 1, self.b: 1, self.c: 2}
        self.targets = {self.a: "ref", self.b: "ref", self.c: "other"}
        self.versions = {k: dict(probeId=i, metodo=rulers.PROPAGATION if i == 0 else "CPF",
                                 hasCpf=i != 0, estado="RESOLVIDO") for i, k in enumerate(self.bases)}
        self.event = dict(observation=0, gestor="A", origem="x", person="ref", withPublishedRun=True)
        self.first = {}
        self.latest = {}

    def classify(self, before, events):
        proven = rulers.propagation_keys(self.versions, self.targets, events)
        return rulers.unexplained_sources(self.versions, self.targets, before, set(self.first), self.latest, proven, {"CPF"})

    def measure(self, early, current=frozenset()):
        return rulers.measure(5, self.bases, self.targets, self.first, current, self.latest, {self.a}, early,
                              {1, 2}, group_counter)

    def test_proven_before_first_eligibility_with_and_without_parent_run(self):
        for published in (False, True):
            event = dict(self.event, withPublishedRun=published)
            missing, early = self.classify({0: "ref"}, [event])
            self.assertEqual(missing, set())
            primary, _, _, _, ops = self.measure(early)
            self.assertEqual(primary["eligible"], 0)
            self.assertIsNone(primary["observedFdr"])
            for k in ("propagationWithoutOwnDecision", "expanded", "allCurrentPropagations"):
                self.assertEqual((ops[k]["eligible"], ops[k]["trueAccepted"], ops[k]["linkedToTrueCounterpart"]), (1, 1, 1))

    def test_faithful_propagation_into_impure_destination_is_an_operational_error(self):
        self.targets[self.c] = "ref"
        primary, _, _, _, ops = self.measure({self.a})
        self.assertEqual(primary["accepted"], 0)
        for k in ("propagationWithoutOwnDecision", "expanded", "allCurrentPropagations"):
            self.assertEqual((ops[k]["falseAccepted"], ops[k]["falseNegatives"], ops[k]["observedFdr"]), (1, 1, 1))

    def test_prior_abstention_retained_after_propagation_even_if_reevaluated(self):
        self.first[self.a] = 2
        self.latest[self.a] = dict(resultado_publicacao="INDEFINIDA", publishedUuid=None)
        self.assertEqual(self.classify({}, [self.event]), (set(), set()))
        for current in (set(), {self.a}):
            primary, _, misses, _, ops = self.measure(set(), current)
            self.assertEqual((primary["eligible"], primary["accepted"], misses), (1, 0, {self.a}))
            self.assertEqual((ops["previouslyEligible"], ops["reevaluated"], ops["withOwnAbstention"]), (1, len(current), 1))
            self.assertEqual(ops["expanded"]["eligible"], 1)
            self.assertEqual(ops["expanded"]["linkedToTrueCounterpart"], 1)
            self.assertEqual(ops["propagationWithoutOwnDecision"]["eligible"], 0)

    def test_protection_does_not_remove_prior_eligibility_and_blocking_loss(self):
        self.first = {self.b: 1}
        self.latest = {self.b: dict(resultado_publicacao="INDEFINIDA", publishedUuid=None)}
        primary, _, misses, _, ops = self.measure({self.a})
        self.assertEqual((primary["eligible"], misses, ops["expanded"]["accepted"]), (1, {self.b}, 2))

    def test_unproved_gaps_remain_failures(self):
        for before, events in (({}, [self.event]), ({0: "other"}, [self.event]), ({0: "ref"}, []),
                               ({0: "ref"}, [dict(self.event, origem="z")]), ({0: "ref"}, [dict(self.event, person="other")])):
            self.assertEqual(self.classify(before, events), ({self.a}, set()))
        with self.assertRaisesRegex(ValueError, "DUPLICATE_OR_UNKNOWN_PROPAGATION"):
            self.classify({0: "ref"}, [self.event, self.event])
        for cut in (2, 5):
            self.first[self.a] = cut
            self.assertEqual(self.classify({0: "ref"}, [self.event]), ({self.a}, set()))
            with self.assertRaisesRegex(ValueError, "ELIGIBLE_WITHOUT_DECISION"):
                self.measure(set())

    def test_denominator_or_false_link_tampering_rejected(self):
        primary, _, _, _, ops = self.measure({self.a})
        for field, value in (("eligible", 2), ("observedFdr", 0.5), ("falseAccepted", 1)):
            bad = deepcopy(ops)
            bad["expanded"][field] = value
            with self.assertRaisesRegex(ValueError, "SOURCE_RULER"):
                rulers.validate(primary, bad, 1)
