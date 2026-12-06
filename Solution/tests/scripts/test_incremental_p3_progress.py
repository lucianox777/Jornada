import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_p3_progress import COMPONENTS, append_cut, public_cut


class TargetOrderProgressTests(unittest.TestCase):
    def test_counts_are_bound_to_the_same_order_variant_attempt_and_historical_cut(self):
        reference = dict.fromkeys(COMPONENTS, "a" * 64)
        with TemporaryDirectory() as folder:
            temp = Path(folder)
            first = public_cut("C", "P3", 1, reference, reference)
            append_cut(temp, "101", "1", "f"*40, "C", "P3", first)
            second = public_cut("C", "P3", 2, dict(reference, validity="b"*64), reference)
            path = temp / "p3-progress-C-P3.json"
            with self.assertRaisesRegex(ValueError, "BINDING"):
                append_cut(temp, "102", "1", "f"*40, "C", "P3", second)
            with self.assertRaisesRegex(ValueError, "SEQUENCE"):
                append_cut(temp, "101", "1", "f"*40, "C", "P3", first)
            append_cut(temp, "101", "1", "f"*40, "C", "P3", second)
            self.assertEqual(json.loads(path.read_bytes())["cuts"], [
                dict(cut=1, matchingComponents=7, differentComponents=[]),
                dict(cut=2, matchingComponents=6, differentComponents=["validity"])])
            self.assertNotIn("b"*64, path.read_text())
            with self.assertRaisesRegex(ValueError, "COMPONENTS"):
                public_cut("C", "P3", 2, dict(reference, private="value"), reference)

    def test_current_link_requires_all_reference_digests_and_oracle_checks(self):
        from copy import deepcopy
        from incremental_p3_pair_state import candidate_reference, verify_current_link_reference
        reference = candidate_reference()["orders"]
        rounds = [dict(plan=dict(order=order), cuts=[
            dict(ordinal=n, currentLinkOracleVerified=True, individual=dict(componentSha256=digest))
            for n, digest in enumerate(reference[order], 1)]) for order in "ABC"]
        verify_current_link_reference(rounds)
        for field in ("validity", "publishedEffects", "identityPartitions"):
            altered = deepcopy(rounds)
            altered[-1]["cuts"][-1]["individual"]["componentSha256"][field] = "0" * 64
            with self.assertRaisesRegex(ValueError, "REFERENCE_DIGEST"):
                verify_current_link_reference(altered)
        rounds[1]["cuts"][6]["currentLinkOracleVerified"] = False
        with self.assertRaisesRegex(ValueError, "REFERENCE_DIGEST"):
            verify_current_link_reference(rounds)
        with self.assertRaisesRegex(ValueError, "REFERENCE_ORDERS"):
            verify_current_link_reference(rounds[:2])

    def test_each_order_binds_both_actual_transports_to_their_own_sealed_wave(self):
        from incremental_p3_pair_state import verify_admissions
        from incremental_order_census import ORDERS
        sealed = [dict(wave=f"wave-{w:02d}",manager=m,zipV1Sha256=f"old-{w}-{m}",zipV2Sha256=f"new-{w}-{m}")
                  for w in (1, 2) for m in ORDERS["A"][w-1]]
        for order in ("A", "C", "B"):
            a,b = [[dict(wave=w,manager=m,zipSha256=f"{side}-{w}-{m}")
                    for w in (1,2) for m in ORDERS[order][w-1]] for side in ("old","new")]
            verify_admissions(order,sealed,a,b)
            for invalid in (b[::-1], b[1:], a):
                with self.assertRaisesRegex(ValueError,"PHYSICAL_PACKAGES"):
                    verify_admissions(order,sealed,a,invalid)
            with self.assertRaisesRegex(ValueError,"SEALED_PACKAGES"):
                verify_admissions(order,sealed[:-1] + [sealed[0]],a,b)

    def test_coverage_counts_a_changed_protected_link_as_incompatible(self):
        from copy import deepcopy
        from test_incremental_p3_causal import fixture, pins, classify_rows
        old, _ = fixture()
        new = deepcopy(old)
        new["variant"] = "P3"
        new["components"]["publishedEffects"][1][2] = "LINKAGE_PROBABILISTICO"
        count = classify_rows(old, new, pins(old), pins(new), set())["coverage"]
        self.assertEqual(count, dict(compared=2, compatible=0, incompatible=2, unexplained=0))

    def test_validity_checks_original_content_admission_ties_and_owner(self):
        from copy import deepcopy
        from incremental_p3_validity import capture
        first, second = ("M","X",1), ("M","X",2)
        keys = {1:first, 2:second}
        versions = {first:dict(conteudo="h1"), second:dict(conteudo="h2")}
        stable = {first:("M",13,1),second:("M",13,2)}
        def row(id):
            return dict(gestor="M",origem="X",observation=id,content=f"h{id}",admission=id,stamp="2026-01-01",received="same")
        def proof():
            return dict(causalConfirmations=[row(2),row(1)],causalValidity=[dict(gestor="M",origem="X",
                        representative=2,member=2,memberHash="h2",captured="CONFIRMADA_A7",disposition="VIGENTE_NO_RUN",ledgerVersion=1)])
        verified, = capture(proof(), keys, versions, stable, 2)
        self.assertEqual(verified[-2:], (stable[second],True))
        for section,change,code in (("causalValidity",{"member":1,"memberHash":"h1"},"CAPTURE"),
                  ("causalValidity",{"representative":1},"REPRESENTATIVE"),
                  ("causalConfirmations",{"content":"h1"},"OWNER"),
                  ("causalConfirmations",{"origem":"Y"},"OWNER"),
                  ("causalConfirmations",{"admission":3},"ORDER")):
            rows = proof()
            rows[section][0].update(change)
            with self.assertRaisesRegex(ValueError,code):
                capture(rows, keys, versions, stable, 2)

    def test_only_a_document_with_a_complete_admissible_date_explains_the_gold_field(self):
        from copy import deepcopy
        from incremental_p3_gold import proven_publications
        person = "P"
        source = ["G",17,1]
        docs = [[source,"nome_completo","DOCUMENTO","2026-01-01","new","base","e1"]]
        def trace(variant,name):
            return dict(variant=variant,components=dict(identityPartitions=[[source,person]],
                        decisionsByOrigin=[[source[:2],1,"REFERENCIA",person,person]],
                        publishedEffects=[[person,{"nome_completo":name}]]),
                        goldWitness=dict(verified=[],observations=[[source,1,"old","mother","1960-01-04","2026","OLD","MOTHER"]],
                                         documents=deepcopy(docs)))
        old,new = trace("P1","old"),trace("P3","new")
        self.assertEqual(proven_publications(old,new,set()),{person})
        for field,value in ((3,None),(4,"wrong")):
            changed=deepcopy(new)
            changed["goldWitness"]["documents"][0][field]=value
            self.assertEqual(proven_publications(old,changed,set()),set())
        new["goldWitness"]["documents"].append([source,"nome_completo","DOCUMENTO","2026-01-01","conflict","base","e2"])
        self.assertEqual(proven_publications(old,new,set()),set())

    def test_a_shared_person_label_is_insufficient_to_explain_an_index_delta(self):
        from incremental_p3_index import explain
        old_key = ("M",21,1)
        key = ("P","full_name","value","VERSIONED_ALIAS","normalization","fingerprint")
        before = dict(indexWitness=[[*key,[old_key],False,None]])
        after = dict(indexWitness=[])
        self.assertEqual(explain(before,after,set(),{"P"}),set())
        self.assertEqual(explain(before,after,{old_key},set()),{key})
        before["indexWitness"][0][-2:] = [True,1]
        self.assertEqual(explain(before,after,{old_key},set()),set())
        self.assertEqual(explain(before,after,{old_key},{"P"}),{key})

    def test_index_boundaries_rebuilt_from_the_source_and_gold_clocks(self):
        from incremental_p3_index import prove
        import gzip
        record = ("M","opaque",1)
        stable = {record:("M",1,1)}
        projected = dict(normalization="V",fingerprint="F",sources=[[13,["n","alias",True]]],
                         gold=[["A",["n","alias",True],["d","year",False]]])
        actual = dict(gold=[dict(personUuid="A",goldState="REFERENCIA")],causalIndexClocks={"a":("2026",2)},
                      causalIndexIntervals=[["A","n","alias","VERSIONED_ALIAS","V","F","2024",None],
                                            ["A","d","year","STABLE_IDENTITY_DATUM","V","F","2026",None]])
        with TemporaryDirectory() as folder:
            path=Path(folder)
            with gzip.open(path/"projection-2.json.gz","wt") as out: json.dump(projected,out)
            def result():
                return prove(path,2,actual,{record:dict(probeId=13,sourceUtc="2024")},stable,{record:"A"},{"A":"target"})
            self.assertEqual(len(result()),2)
            for position,wrong in ((3,"STABLE_IDENTITY_DATUM"),(6,"2026"),(7,"2025")):
                previous=actual["causalIndexIntervals"][0][position]
                actual["causalIndexIntervals"][0][position]=wrong
                with self.assertRaisesRegex(ValueError,"INDEX_INTERVAL"):
                    result()
                actual["causalIndexIntervals"][0][position]=previous

    def test_receipt_requires_the_same_cut_order_science_history_and_run_envelope(self):
        from copy import deepcopy
        from unittest.mock import patch
        import incremental_p3_target_receipts as receipts
        order,sha,run="C","a"*40,"101"
        identity=dict(order=order,sha=sha,run=run,attempt="1",acceptanceEvaluated=False)
        pins=dict(sha="previous",run="123",orders={order:[dict.fromkeys(COMPONENTS,"x")] * 8})
        classifications=dict(compared=0,compatible=0,incompatible=0,unexplained=0)
        coverage=[dict(cut=i,**classifications) for i in range(1,9)]
        pairs=[dict(referenceBaselineDifferences=[],candidateBaselineDifferences=[],coverage=classifications,
                    components={k:dict(removed=0,added=0,directD4Removed=0,directD4Added=0,unexplainedRemoved=0,unexplainedAdded=0) for k in COMPONENTS}) for _ in coverage]
        q=dict(sourceFdrWithinLimit=True)
        cuts=[dict(ordinal=i, wave=1 if i<=4 else 2, manager="synthetic",individual=dict(componentSha256=pins["orders"][order][i-1]),
                   quality={},pending={},p3Comparison=q,protectedVerified=2,newVersions=2) for i in range(1,9)]
        plan=dict(order=order,sha=sha,truth="T",corpus="C",winner="W",
                  corpusParity=dict(schema="V9_CORPUS_V2_PARITY_V2",sourceInventorySha256="i"*64))
        history=dict(cuts=deepcopy(cuts),plan=deepcopy(plan))
        diagnosis=dict(reference=receipts.P1,measuredCandidate=pins["sha"],historicalRun=pins["run"],order=order,
                       paired=True,historicalReproduction=True,acceptanceEvaluated=False,cuts=pairs,coverage=coverage)
        physical=dict(plan=plan,cuts=cuts,pairedCausality=diagnosis,serving=dict(sample=dict(status="PASS")))
        members={"p3-target-C.json":dict(schema="P3_TARGET_ORDER_V1",result=physical,**identity)}
        for variant in ("P1","P3","comparison"):
            cs=coverage if variant=="comparison" else [dict(cut=i,matchingComponents=7,differentComponents=[]) for i in range(1,9)]
            members[f"p3-progress-C-{variant}.json"]=dict(schema="P3_CAUSAL_PROGRESS_V1",variant=variant,cuts=cs,**identity)
        with patch.object(receipts,"compare_cut",return_value=q):
            def check(items):return receipts.verify_order(order,sha,run,"1",items,history,pins)
            self.assertEqual(check(members),physical)
            for field,value in (("run","100"),("attempt","2"),("order","B")):
                altered=deepcopy(members)
                altered["p3-progress-C-P1.json"][field]=value
                with self.assertRaisesRegex(ValueError,"BINDING"):check(altered)
            altered=deepcopy(members)
            altered["p3-target-C.json"]["result"]["cuts"][3]["protectedVerified"]=1
            with self.assertRaisesRegex(ValueError,"EQUIVALENCE"):check(altered)
            altered=deepcopy(members)
            altered["p3-target-C.json"]["result"]["pairedCausality"]["coverage"][6]["unexplained"]=1
            with self.assertRaisesRegex(ValueError,"COVERAGE|INCOMPLETE"):check(altered)

            # Sanitized counters from 47555926376/1, artifact 15950331169.
            historical = json.loads((Path(__file__).parent / "fixtures/p3-a7-a8-coverage.json").read_text())
            sample = json.loads(json.dumps(members))
            proof = sample["p3-target-C.json"]["result"]["pairedCausality"]
            progress = sample["p3-progress-C-comparison.json"]["cuts"]
            for index, data in enumerate(historical, 6):
                proof["cuts"][index].update(deepcopy(data))
                summary = dict(cut=index+1, **data["coverage"])
                proof["coverage"][index] = summary.copy()
                progress[index] = summary.copy()
            self.assertEqual([r["unexplained"] for r in progress[-2:]], [36, 20])
            with self.assertRaisesRegex(ValueError, "CAUSAL_INCOMPLETE"):
                check(sample)
            for index in (6, 7):
                for summary in (proof["cuts"][index]["coverage"], proof["coverage"][index], progress[index]):
                    summary.update(compatible=summary["compared"], unexplained=0)
            with self.assertRaisesRegex(ValueError, "CAUSAL_COVERAGE"):
                check(sample)

    def test_component_schema_and_category_balance(self):
        from incremental_p3_target_receipts import reconcile_coverage
        from copy import deepcopy
        data = json.loads((Path(__file__).parent / "fixtures/p3-a7-a8-coverage.json").read_text())[0]
        names = set(COMPONENTS)
        for key, value in (("incompatibleAdded", 1), ("removed", -1), ("added", False),
                           ("added", 1.0), ("unexpected", 0)):
            counters = deepcopy(data["components"])
            counters["decisionsByOrigin"][key] = value
            with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, "CAUSAL_COVERAGE"):
                reconcile_coverage(counters, names)
        for missing in (True, False):
            counters = deepcopy(data["components"])
            if missing:
                del counters["pendingVersions"]
            else:
                counters["unexpected"] = {}
            with self.assertRaisesRegex(ValueError, "CAUSAL_COVERAGE"):
                reconcile_coverage(counters, names)
