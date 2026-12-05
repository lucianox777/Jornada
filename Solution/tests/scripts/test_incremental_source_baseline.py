from copy import deepcopy
from pathlib import Path
import json
import runpy
import sys
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import incremental_source_baseline as p1

identity = runpy.run_path(str(SCRIPTS/"v9-e2e-1k-identity-census.py"))
repeat = runpy.run_path(str(SCRIPTS/"v9-incremental-repeat.py"))


class SourceBaselineTests(unittest.TestCase):
    def sources(self, managers, bases, targets, anchors=()):
        keys = [(g, str(i), 1) for i,g in enumerate(managers)]
        people = dict(zip(keys, bases))
        actual = dict(zip(keys, targets))
        by_key = {k:dict(hasCpf=i in anchors, metodo="CPF_DETERMINISTICO" if i in anchors else "LINKAGE_PROBABILISTICO")
                  for i,k in enumerate(keys)}
        latest = {k:dict(publishedUuid=t, resultado_publicacao="ASSOCIACAO_EXISTENTE" if t else "INDEFINIDA")
                  for k,t in actual.items() if not by_key[k]["hasCpf"]}
        return p1.published_sources(people, by_key, actual, latest, identity["PROTECTED"],
                                    set(bases) | {"unseen"}, identity["source_fdr_groups"])

    def test_p3_compares_every_component_and_checks_observed_risk_without_rounding(self):
        import copy
        import incremental_p3_baseline as p3
        ref = p3.load_reference()["A",8]
        source = dict(ref["source"])
        current = dict(componentSha256=dict(ref["sha256"]), source=source, bound=dict(ref["bound"]),
                       falseNegativeCauses=ref["fn"], publicationProof=dict(publicationDifferences=0,
                       precedenceDifferences=0,confirmationDifferences=0,originsWithConfirmation=10000))
        cut = dict(quality=ref["pair"], individual=current)
        self.assertEqual(p3.compare_cut(ref,cut)["differentComponents"], [])
        for component in ref["sha256"]:
            changed = copy.deepcopy(cut)
            changed["individual"]["componentSha256"][component] = "0"*64
            self.assertEqual(p3.compare_cut(ref,changed)["differentComponents"], [component])
        source.update(accepted=10001, trueAccepted=9900, falseAccepted=101, observedFdr=101/10001)
        current["bound"].update(TotalAccepted=10001,FalseAccepted=101)
        self.assertFalse(p3.compare_cut(ref,cut)["sourceFdrWithinLimit"])
        for field in ("publicationDifferences","confirmationDifferences","precedenceDifferences"):
            changed = copy.deepcopy(cut)
            changed["individual"]["publicationProof"][field]=1
            with self.assertRaises(ValueError):
                p3.compare_cut(ref,changed)

    def test_cross_manager_recall_includes_blocking_losses_and_abstentions(self):
        report, groups, misses, members = self.sources("ABABAA", "xxyyzz", ["p","p","q",None,"r","r"], (0,))
        self.assertEqual((report["recallEligible"], report["linkedToTrueCounterpart"],
                          report["falseNegatives"], report["withoutCrossManagerCounterpart"]), (3,1,2,2))
        self.assertEqual(report["recall"], 1/3)
        self.assertEqual((report["accepted"],report["falseAccepted"]), (4,0))
        self.assertEqual(len(misses),2)
        self.assertIn(dict(BaseIdentityFingerprint="unseen",TrueAccepted=0,FalseAccepted=0),groups)

    def test_impure_destination_falsifies_every_nonprotected_accept(self):
        report, *_ = self.sources("ABA", "xxy", ["p","p","p"], (0,))
        self.assertEqual(report["falseAccepted"], 2)
        self.assertEqual(report["observedFdr"],1)
        self.assertEqual(report["recall"],0)
        empty, *_ = self.sources("A","x",[None])
        self.assertIsNone(empty["recall"])
        self.assertIsNone(empty["observedFdr"])

    def test_mutation_of_each_historical_count_fails(self):
        ref = json.loads((SCRIPTS/"incremental-p1-pair-baseline.json").read_bytes())
        for order, cuts in ref["orders"].items():
            self.assertEqual(len(cuts),8)
            for ordinal, values in enumerate(cuts,1):
                quality = dict(zip(ref["fields"], values))
                self.assertTrue(p1.historical_pairs(order, ordinal, quality))
                for field in quality:
                    altered = {**quality, field:quality[field]+1}
                    self.assertFalse(p1.historical_pairs(order,ordinal,altered))

    # This fixture checks semantic digests without a physical order or custody directory.
    @patch.dict("os.environ", {"JORNADA_P3_TARGET_ORDER": "none", "JORNADA_P3_CAUSAL_VARIANT": ""})
    def test_semantic_components_ignore_only_technical_names_and_clock(self):
        def sample(prefix,clock, attribute="ANA", state="RESOLVIDO", date="2026-10-01"):
            key=("A",prefix+"opaque",1)
            target=prefix+"uuid"
            row=dict(currentUuid=target, estado=state, metodo="CPF_DETERMINISTICO",sourceUtc=date,ordinal=1)
            rows=dict(gold=[dict(personUuid=target,goldState="REFERENCIA",clockUtc=clock,nome_completo=attribute)],
                      versions=[row], origins=[dict(gestor="A",origem=key[1],versao=1,estado="REFERENCIA",
                                                     initialUuid=target,canonicalUuid=target)],
                      decisions=[], deliveries=[dict(referenceUtc=date)],facts=[],
                      index=[dict(personUuid=target,atributo="NOME",valor_normalizado=attribute,
                                  semantica_temporal="STABLE_IDENTITY_DATUM",normalizacao_versao="V9",
                                  projection_fingerprint_sha256="schema",vigencia_inicio=clock,vigencia_fim=None,
                                  startUtc=clock,endUtc=None)])
            before = deepcopy(rows)
            repeat["temporal_state"](rows,{},1)
            result=p1.semantic_components(rows,{key:("A","base",1)},{key:row},{key:target},set(),set(),set(),{})
            self.assertNotIn(prefix+"uuid",json.dumps(result))
            self.assertEqual(before["versions"],rows["versions"])
            return result
        a=sample("a","2026-11-01")
        self.assertEqual(a,sample("b","2026-11-02"))
        for field in ("validity","publishedEffects"):
            self.assertNotEqual(a[field],sample("b","2026-11-02","MARIA")[field])
        self.assertNotEqual(a["validity"],sample("a","2026-11-01",date="2026-10-02")["validity"])

    def test_loss_attribution_and_exclusive_totals(self):
        a,b=("A","one",1),("B","two",1)
        keys={a:dict(metodo="LINKAGE_PROBABILISTICO"),b:dict(metodo="CPF_DETERMINISTICO")}
        evidence={a:dict(available=1,recovered=0,rawReason="ABAIXO_T_LINKAGE",publication="INDEFINIDA")}
        def result():
            return p1.loss_counts({a},{"base":{a,b}},evidence,keys,{a:None,b:"p"},1)
        self.assertEqual(result()["sources"]["blockingMiss"],1)
        evidence[a]["recovered"]=1
        self.assertEqual(result()["sources"]["belowThreshold"],1)
        evidence[a]["rawReason"]="MARGEM_ENTRE_CANDIDATOS_INSUFICIENTE"
        self.assertEqual(result()["sources"]["margin"],1)
        self.assertEqual(sum(result()["pairs"].values()),1)
        with self.assertRaisesRegex(ValueError,"FN_CAUSE_TOTAL"):
            p1.loss_counts({a},{"base":{a,b}},evidence,keys,{a:None,b:"p"},2)

    def test_frozen_candidates_are_compared_with_truth_before_publication(self):
        a,b,c=("A","one",1),("B","two",1),("C","three",1)
        row=dict(source=1,group="g",candidates=["P"])
        witness=dict(sources=[row], gold=[dict(source=1,person="P",record=2,odds="1.000000000000001",
                                                posterior="0.95")],silver=[])
        by_id={1:a,2:b,3:c}
        bases={a:"x",b:"x",c:"x"}
        decision={a:dict(motivo="ABAIXO_T_LINKAGE",motivo_publicacao="INDEFINIDA",
                         resultado_publicacao="INDEFINIDA",margem=None)}
        original=deepcopy((witness,bases,decision))
        trace=p1.evaluation_witness(bases,by_id,witness,{2:"p",3:"q"},decision,{"x":{a,b,c}})[a]
        self.assertEqual((trace["available"],trace["recovered"],trace["missed"]),(2,1,1))
        self.assertEqual(trace["scoreRanges"]["gold-true-odds"],["1.000000000000001"]*2)
        self.assertEqual(original,(witness,bases,decision))

    def test_null_reason_is_valid_only_for_raw_resolved_decision(self):
        a,b=("A","one",1),("B","two",1)
        decision=dict(status="RESOLVIDO",motivo=None,motivo_publicacao="REFERENCIA_PROGRESSIVA_CONFIRMADA",
                      resultado_publicacao="ASSOCIACAO_EXISTENTE",margem=None)
        witness=dict(sources=[dict(source=1,candidates=["p"])],gold=[],silver=[])
        def trace():
            return p1.evaluation_witness({a:1,b:1},{1:a,2:b},witness,{2:"p"},
                                         {a:decision},{1:{a,b}})[a]
        self.assertEqual(trace()["rawReason"],"RESOLVIDO_SEM_MOTIVO_RAW")
        self.assertIsNone(decision["motivo"])
        decision["status"]="CONFLITO"
        with self.assertRaisesRegex(ValueError,"DECISION_REASON_CODE"):
            trace()
        decision.update(status="RESOLVIDO",motivo="unexpected private text")
        with self.assertRaisesRegex(ValueError,"DECISION_REASON_CODE"):
            trace()
        decision.update(motivo=None,motivo_publicacao=None)
        with self.assertRaisesRegex(ValueError,"DECISION_REASON_CODE"):
            trace()
