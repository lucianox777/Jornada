import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_threshold_stock import stock_quality


class ContrastStockTests(unittest.TestCase):
    def test_same_cut_processor_runner_order_cannot_be_recovered_from_the_prior_cut_snapshot(self):
        from incremental_threshold_stock import StockHistory
        cuts=[dict(manager="M",block=1,versions=1,origins=dict(a="X")),
              dict(manager="M",block=1,versions=1,origins=dict(b="X"))]
        history=StockHistory(cuts)
        def origin(code,target):
            return dict(gestor="M",origem=code,canonicalUuid=target,
                        estado="REFERENCIA" if target else "INDEFINIDA")
        def version(code,target):
            return dict(gestor="M",origem=code,versao=1,currentUuid=target,
                        estado="RESOLVIDO" if target else None,metodo=None)
        history.observe(1,dict(origins=[origin("a",None)],versions=[version("a",None)],decisions=[]))
        # Two possible event orders have the SAME end-of-cut snapshots:
        # Processor publishes CPF(X), then Runner creates a duplicate; or
        # Runner creates first, and the counterpart is published later in that cut.
        prior_to_runner_when_processor_is_first={"X"}
        prior_to_runner_when_runner_is_first=set()
        self.assertNotEqual("X" in prior_to_runner_when_processor_is_first,
                            "X" in prior_to_runner_when_runner_is_first)
        history.observe(2,dict(origins=[origin("a","new"),origin("b","cpf")],
            versions=[version("a","new"),version("b","cpf")],decisions=[
                dict(gestor="M",origem="a",versao=1,ordinal=2,resultado_publicacao="NOVA_IDENTIDADE",
                     publishedUuid="new",motivo_publicacao="NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO")]))
        measured=history.creation_metrics(2)
        # Preserve the historical coarse counters, not an invented finer order.
        self.assertEqual(measured["lowerCreations"],dict(created=1,immediateDuplicates=0,
                         retrospectiveCounterpartPublications=0))
        self.assertIsNone(measured["lowerImmediateFOR"]["upperBound"])

    def setUp(self):
        self.cuts = [dict(manager="M", versions=4, origins=dict(a="X", b="X", c="Y", d="Z"))]
        self.rows = dict(origins=[], versions=[])
        for code, target in zip("abcd", ("1", "1", "1", None)):
            self.rows["origins"].append(dict(gestor="M", origem=code, canonicalUuid=target,
                                              estado="REFERENCIA" if target else "INDEFINIDA"))
            self.rows["versions"].append(dict(gestor="M", origem=code, versao=1, currentUuid=target,
                                               estado="RESOLVIDO" if target else None))

    def test_mixed_and_pending_stock(self):
        result = stock_quality(self.cuts, self.rows)
        self.assertEqual((result["pendingOrigins"], result["totalOrigins"]), (1, 4))
        self.assertEqual((result["versionPairs"]["tp"], result["versionPairs"]["fp"]), (1, 2))
        self.assertEqual(result["originPairs"]["fusedBases"], 2)

    def test_missing_or_duplicate_origin_and_duplicate_version(self):
        for dataset, rows in (("origins", self.rows["origins"][:-1]),
                              ("origins", self.rows["origins"] * 2),
                              ("versions", self.rows["versions"] * 2)):
            with self.subTest(dataset=dataset), self.assertRaises(ValueError):
                stock_quality(self.cuts, {**self.rows, dataset: rows})

    def test_population_seal_rejects_truncation_retransmission_and_hash_change(self):
        import runpy
        verify = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/incremental-p5-groups.py"))["verify_threshold_population"]
        cuts = [dict(ordinal=i, completePeople=10000 if i == 8 else 20000 if i == 16 else 0,
                     versions=2500, sha=str(i)) for i in range(1, 17)]
        seal = dict(proofs=[dict(bases=10000, observations=16000,
                                deliveries=[dict(versions=2500) for _ in range(8)]) for _ in range(2)],
                    orderedPackages=[c["sha"] for c in cuts])
        self.assertNotEqual(
            [sum(c["versions"] for c in cuts[start:start+8]) for start in (0,8)],
            [p["observations"] for p in seal["proofs"]])
        verify(cuts, seal)
        for field, value in (("completePeople",160), ("versions",1), ("sha","changed"), ("ordinal",15)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify([*cuts[:-1], dict(cuts[-1], **{field:value})], seal)
        seal["proofs"][0]["deliveries"][0]["versions"] -= 1
        with self.assertRaisesRegex(ValueError,"P5_CONTRAST_SEAL"):
            verify(cuts, seal)

    def test_numeric_difference_keeps_zero_and_undefined_denominators(self):
        from incremental_threshold_stock import differences
        delta = differences(dict(n=0, rate=None), dict(n=2, rate=None))
        self.assertEqual(delta["n"], dict(reference=0, experimental=2, absolute=2, relative=None))
        with self.assertRaises(ValueError):
            differences(dict(n=1), dict(x=1))

    def test_creation_is_counted_once_across_replay_and_reevaluation(self):
        from incremental_threshold_stock import StockHistory
        history = StockHistory(self.cuts)
        rows = {**self.rows, "decisions":[dict(gestor="M",origem="a",versao=1,ordinal=1,
            resultado_publicacao="NOVA_IDENTIDADE",publishedUuid="1",
            motivo_publicacao="NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO")]}
        for r in rows["versions"]:
            r["metodo"] = None
        history.observe(1, rows)
        history.observe(2, rows)
        report = history.creation_metrics(2)
        self.assertEqual(report["lowerCreations"]["created"], 1)
        self.assertEqual(report["lowerImmediateFOR"]["denominator"], 1)
        self.assertIsNone(report["lowerImmediateFOR"]["upperBound"])

    def test_phase_windows_are_disjoint_and_reject_reversed_clocks(self):
        from incremental_threshold_stock import phase_intervals
        events = [dict(phase="score",elapsedMs=10),dict(phase="publish",elapsedMs=25)]
        self.assertEqual(phase_intervals(events,40),dict(prepare=10,score=15,publish=15))
        with self.assertRaises(ValueError):
            phase_intervals(events,20)
        with self.assertRaises(ValueError):
            phase_intervals(list(reversed(events)),40)
        with self.assertRaises(ValueError):
            phase_intervals([],True)

    def test_branch_specific_phase_keeps_zero_work_on_other_arm(self):
        from incremental_threshold_stock import differences
        result = differences(dict(phaseIntervalsMs=dict(score=10)),
                             dict(phaseIntervalsMs=dict(score=8,publish=4)))
        self.assertEqual(result["phaseIntervalsMs"]["publish"]["reference"],0)
        self.assertEqual(result["phaseIntervalsMs"]["publish"]["absolute"],4)

    def test_cross_group_mixture_and_late_first_group_creation_keep_attribution(self):
        from incremental_threshold_stock import StockHistory
        cuts = [dict(manager="A",block=1,versions=1,origins=dict(a="X")),
                dict(manager="B",block=2,versions=1,origins=dict(b="Y"))]
        rows = dict(origins=[dict(gestor=m,origem=c,estado="REFERENCIA",canonicalUuid="u")
                            for m,c in (("A","a"),("B","b"))],
                    versions=[dict(gestor=m,origem=c,versao=1,estado="RESOLVIDO",currentUuid="u",metodo=None)
                              for m,c in (("A","a"),("B","b"))])
        quality = stock_quality(cuts,rows)
        self.assertEqual(quality["versionPairs"]["fp"],1)
        self.assertEqual(quality["groups"][1]["withinGroupVersionPairs"]["fp"],0)
        self.assertEqual(quality["groups"][1]["crossGroupIncidentFalseVersionPairs"],1)
        self.assertEqual(quality["groups"][2]["crossGroupIncidentFalseVersionPairs"],1)
        history = StockHistory(cuts)
        rows["decisions"] = [dict(gestor="A",origem="a",versao=1,ordinal=9,
            resultado_publicacao="NOVA_IDENTIDADE",publishedUuid="u",
            motivo_publicacao="NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO")]
        observed = history.observe(9,rows)
        self.assertEqual(observed["groups"][1]["evaluated"],1)
        self.assertEqual(observed["groups"][2]["evaluated"],0)
        self.assertEqual(history.creation_metrics(9)["groups"][1]["lowerCreations"]["created"],1)
        self.assertEqual(history.creation_metrics(9)["groups"][2]["lowerCreations"]["created"],0)

    def test_latest_source_decision_is_independent_of_sql_row_order(self):
        from incremental_threshold_stock import StockHistory
        older = dict(gestor="M",origem="a",versao=1,ordinal=1,
            resultado_publicacao="INDEFINIDA",publishedUuid=None,motivo_publicacao="INDEFINIDA")
        newer = {**older,"ordinal":2,"resultado_publicacao":"ASSOCIAR","publishedUuid":"1"}
        results = []
        for decisions in ([older,newer],[newer,older]):
            history = StockHistory(self.cuts)
            rows = {**self.rows,"versions":[{**r,"metodo":None} for r in self.rows["versions"]],
                    "decisions":decisions}
            results.append(history.observe(2,rows))
            self.assertEqual(history.eligible["M","a",1]["ordinal"],2)
        self.assertEqual(results[0],results[1])
