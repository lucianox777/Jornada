from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_order_census import ORDERS, metrics, pending_census


class IncrementalOrdersTests(unittest.TestCase):
    def test_version_denominators_and_affected_people(self):
        bases = dict(a=1,b=1,c=2,d=3,e=1)
        scores, fused, split = metrics(bases, dict(a="x",b="x",c="x",d=None,e="y"))
        self.assertEqual((scores["tp"],scores["fp"],scores["fn"]), (1,2,2))
        self.assertEqual((scores["predictedPairs"],scores["truePairs"]), (3,3))
        self.assertEqual((fused,split), ({1,2},{1}))
        self.assertEqual((scores["fdr"],scores["recall"]), (2/3,1/3))
        none,_,_ = metrics(dict(a=1), dict(a=None))
        self.assertIsNone(none["recall"])
        self.assertIsNone(none["fdr"])
        with self.assertRaisesRegex(ValueError,"ORACLE_COVERAGE"):
            metrics(bases,dict(a="x"))

    def test_prior_pending_can_resolve_inside_a_new_cross_manager_group(self):
        a,b=("SMS","old",1),("SMADS","new",1)
        result=pending_census(2,{a:1,b:2},{a,b},{b},{a:5,b:5},{a})
        self.assertEqual([result[k] for k in ("entered","exited","balance","priorReevaluated","priorResolved",
                                             "mixedGroups","mixedAcrossManagers")], [1]*7)
        self.assertEqual(result["oldestAgePackages"],0)
        reentry=pending_census(2,{a:1,b:2},{a,b},{a,b},{a:5,b:5},set())
        self.assertEqual(reentry["returnedToPending"],1)
        self.assertEqual(reentry["priorPendingReevaluated"],0)

    def test_orders_keep_wave_boundaries_and_c_changes_between_waves(self):
        for waves in ORDERS.values():
            self.assertEqual(len(waves),2)
            self.assertTrue(all(set(w)=={"SEHAB","SMADS","SMDET","SMS"} and len(w)==4 for w in waves))
        self.assertEqual(ORDERS["B"][0],ORDERS["A"][0][::-1])
        self.assertEqual(ORDERS["C"],(("SMADS","SMS","SEHAB","SMDET"),("SMDET","SEHAB","SMS","SMADS")))

    def test_publication_is_a_disjoint_part_of_the_measured_runner(self):
        import runpy
        verify = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/v9-incremental-orders.py"))["verify_publication_timing"]
        phases = dict(beforePublicationMs=204.5, publicationToReturnMs=33.75, runnerMs=238.25)
        verify(phases, 250)
        for invalid in ({}, dict(phases, beforePublicationMs=True), dict(phases, publicationToReturnMs=0),
                        dict(phases, runnerMs=220), dict(phases, beforePublicationMs=float("nan"))):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "PUBLICATION_PHASE_TIMING"):
                verify(invalid, 250)
        with self.assertRaisesRegex(ValueError, "PUBLICATION_PHASE_TIMING"):
            verify(phases, 200)

    def test_consolidation_requires_all_physical_orders_and_identical_zip_set(self):
        import hashlib
        import json
        import os
        import runpy
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from e2e_http_cohort import INPUT_FINGERPRINT, VERSION_DIGEST, WINNER

        import incremental_p3_baseline as p3
        reference = p3.load_reference()
        consolidate=runpy.run_path(str(Path(__file__).resolve().parents[2]/"scripts/v9-incremental-orders.py"))["consolidate"]
        for fault in ("none","partial","zip","metrics","publication-timing","missing-internal","duplicate-attempt","parity","serving","ruler","paired","wrong-paired-order"):
            with self.subTest(fault=fault), TemporaryDirectory() as tmp:
                root=Path(tmp)
                env=dict(RUNNER_TEMP=tmp,GITHUB_SHA="f"*40,GITHUB_RUN_ID="1",GITHUB_RUN_ATTEMPT="1")
                paired = fault in ("paired", "wrong-paired-order")
                env["JORNADA_P3_CAUSAL"] = "true" if paired else "false"
                env["JORNADA_P3_TARGET_ORDER"] = "vinculo-vigente" if fault in ("none", "publication-timing", "missing-internal") else "none"
                env["JORNADA_PROCESSOR_PHASES"] = "true" if fault == "missing-internal" else "false"
                if paired:
                    (root / "causal-state").mkdir()
                    (root / "causal-state/active").write_text("P3")
                for i,order in enumerate("ABC",1):
                    folder=root/f"round-{i}"
                    folder.mkdir()
                    env[f"ORDER_{order}_OUTCOME"]="failure" if fault=="partial" and order=="C" else "success"
                    cuts,packages=[],[]
                    for wave in (1,2):
                        for gestor in ORDERS[order][wave-1]:
                            ordinal=len(cuts)+1
                            sha=hashlib.sha256(f"{wave}{gestor}".encode()).hexdigest()
                            if fault=="zip" and order=="B" and ordinal==1:sha="f"*64
                            package=dict(wave=wave,manager=gestor,zipSha256=sha)
                            packages.append(package)
                            cost=dict(samples=2,elapsedMs=3,rssBytes=4,diskBytes=5)
                            ref = reference[order,ordinal]
                            q = dict(ref["pair"], fusedGold=1, fusedBases=2, splitBases=1)
                            cut=dict(**package,ordinal=ordinal,quality=q,http=cost,processor=cost,linkage=cost)
                            if env["JORNADA_P3_TARGET_ORDER"] == "vinculo-vigente" and not (
                                    fault == "publication-timing" and order == "C" and ordinal == 8):
                                cut["runnerTiming"] = dict(beforePublicationMs=1, publicationToReturnMs=1, runnerMs=2)
                            component = dict(ref["sha256"], fusedBases="a"*64)
                            proof = dict(confirmationDifferences=0, precedenceDifferences=0, publicationDifferences=0,
                                         originsWithConfirmation=q["people"], propagatedObservations=0)
                            cut["individual"]=dict(historicalPairParity=False, componentSha256=component, publicationProof=proof,
                                                   source=ref["source"], bound=ref["bound"], falseNegativeCauses=ref["fn"])
                            src = ref["source"]
                            empty = {k: None if k in ("observedFdr", "recall") else 0 for k in src}
                            cut["individual"]["operationalSources"] = dict(
                                currentlyEligible=src["eligible"], previouslyEligible=0, reevaluated=0,
                                beforeFirstEligibility=0, afterEligibility=0, withOwnAbstention=0,
                                propagationWithoutOwnDecision=empty, allCurrentPropagations=empty, expanded=src,
                                referencesWithPublishedRun=int(fault == "ruler"), referencesWithoutRun=0)
                            cut["p3Comparison"] = p3.compare_cut(ref,cut)
                            traces = [dict(base=key, versions=1, protected=0, references=1, fused=True,
                                           reasons={}, retrieval={}, intervals={}, mechanisms={}, scores={})
                                      for key in ("private1","private2")]
                            (folder/f"fusion-private-{ordinal}.jsonl").write_text(
                                "".join(json.dumps(row)+"\n" for row in traces))
                            if fault=="metrics" and order=="A" and ordinal==3:cut["linkage"]={**cost,"samples":0}
                            cuts.append(cut)
                            if fault!="partial" or order!="C" or ordinal<=2:
                                (folder/f"aggregate-cut-{ordinal}.json").write_text(json.dumps(cut))
                    plan=dict(order=order,attempt="1" if fault=="duplicate-attempt" else str(i),sha=env["GITHUB_SHA"],
                              corpus=INPUT_FINGERPRINT,truth=VERSION_DIGEST,winner=WINNER,packages=packages)
                    plan["corpusParity"] = dict(schema="V9_CORPUS_V2_PARITY_V2",receiptSha256="c"*64,
                        packages=[dict(**p,versions=2900 + int(j<4)) for j,p in
                                  enumerate(sorted(packages,key=lambda p:(p["wave"],p["manager"])))])
                    if fault=="parity" and order=="C":
                        plan["corpusParity"]["receiptSha256"]="d"*64
                    serving = dict(sample=dict(status="PASS",cpfResolveMatchesSql=True,associatedPersonRoutes=3),
                                   metrics=dict(rows=4,samples=1,elapsedMs=1,rssBytes=1,diskBytes=1))
                    if fault=="serving" and order=="B":
                        serving["sample"]["cpfResolveMatchesSql"]=False
                    summary = dict(plan=plan,cuts=cuts,serving=serving)
                    if paired:
                        summary["pairedCausality"] = dict(paired=True, acceptanceEvaluated=False,
                            order="A" if fault=="wrong-paired-order" else order, cuts=[{} for _ in range(8)])
                    (folder/"order.json").write_text(json.dumps(summary))
                    (folder/"affected-private.json").write_text(json.dumps([dict(fused=["private1","private2"],split=["private1"])]*8))
                with patch.dict(os.environ,env):
                    if fault in ("zip","metrics","publication-timing","missing-internal","duplicate-attempt","parity","serving","ruler","wrong-paired-order"):
                        with self.assertRaises(ValueError):consolidate(root)
                    else:
                        consolidate(root)
                        raw=(root/"v9-incremental-orders.json").read_text()
                        self.assertNotIn("private1",raw)
                        receipt=json.loads(raw)
                        self.assertEqual(receipt["measured"],fault in ("none","paired"))
                        if paired:
                            self.assertIs(receipt["acceptanceEvaluated"], False)
                        if fault in ("none","paired"):
                            self.assertEqual(len(receipt["comparisons"]),6)
                            self.assertFalse(receipt["historicalPairParity"])
                            self.assertTrue(receipt["requiresCausalComparison"])
                            self.assertTrue(receipt["sourceFdrWithinLimit"])
                            self.assertEqual(len(receipt["fusionContrast"]),24)
                        else:
                            self.assertEqual(len(receipt["rounds"][2]["cuts"]),2)
                            self.assertEqual(receipt["comparisons"],[])

    def test_cohort_requests_use_only_the_listener_proved_for_the_order(self):
        import runpy
        import os
        from unittest.mock import patch
        http=runpy.run_path(str(Path(__file__).resolve().parents[2]/"scripts/v9-incremental-repeat.py"))["http"]
        env=dict(JORNADA_HTTP_COHORT_PROFILE="clean",GITHUB_WORKFLOW="Jornada E2E integral V9 DEV",
                 JORNADA_E2E_HTTP_VOLUME_COUNT="10000",JORNADA_INCREMENTAL_ORDER="")
        with patch.dict(os.environ,env):
            self.assertEqual(http.request_base_url(),"http://127.0.0.1:5098")
            for order,port in zip("ABC",(5089,5090,5091)):
                expected=f"http://127.0.0.1:{port}"
                with patch.dict(os.environ,JORNADA_INCREMENTAL_ORDER=order,ASPNETCORE_URLS=expected):
                    with self.assertRaisesRegex(ValueError,"ORDER_HTTP_LISTENER"):http.request_base_url()
                    with patch.object(http,"API",expected):self.assertEqual(http.request_base_url(),expected)
