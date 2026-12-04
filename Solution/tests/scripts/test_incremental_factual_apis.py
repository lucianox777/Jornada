import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_factual_apis import functional_receipt
from incremental_directed_fact import receipt as directed_receipt


def complete_factual_round():
    system = dict(status="PASS", monitorRunType="INCREMENTAL", monitorRunsCompared=5,
                       monitorDeliveries=8, resultadoDeliveries=8, monitorResidentComponents=3,
                       auditedSemiblindDenials=3, semiblindDisabledNegatives=[401,403,503],
                       typedPersonAndRestrictedRoutes=["AA01","CRA1"])
    checks = {"system-api":system, "api":dict(status="PASS",cpfResolveMatchesSql=True),
              "person-census":dict(status="PASS",managers=4),
              "factual":dict(status="PASS",facts=16,attributed=11,unattributed=5,apiFacts=11,
                             benefits=8,services=8,truthOutsideZip=True)}
    second = dict(plan=dict(commit="sha"), factualApis=dict(publishedRuns=8,checks=checks,
                       identity=dict(baseIdentities=1000,fusedGold=0)),
                       progressiveStates=dict(sha="sha",githubRun="run",attempt="1",managers=4,
                       origins=1100,transitions=dict(PROVISORIA_INDEFINIDA=1,REFERENCIA_REFERENCIA=3)))
    apoio = dict(schema="APOIO_TIPO_HTTP_V1",sha="sha",run="run",attempt="1",resources=["AA01","CRA1"],
                      bronzeSilverGoldServing=2,identicalReplays=2,processedStatuses=2,authorizedResults=2,
                      scopedDenials=4)
    return second, apoio


class FunctionalReceiptTests(unittest.TestCase):
    def setUp(self):
        self.second, self.apoio = complete_factual_round()
        self.directed = directed_receipt("sha","run","1",11)

    def test_complete_chain(self):
        proof = functional_receipt(self.second,self.apoio,"sha","run","1",self.directed)
        self.assertEqual((proof["additionalApoioDeliveries"],proof["apiFacts"]), (2,11))

    def test_directed_delivery_is_required_and_excluded_from_scientific_counts(self):
        import hashlib
        from incremental_directed_fact import package, PACKAGE_SHA
        self.assertEqual(hashlib.sha256(package()).hexdigest(), PACKAGE_SHA)
        self.second["factualApis"]["checks"]["factual"].update(status="FAIL", attributed=16, apiFacts=16, unattributed=0)
        proof = functional_receipt(self.second,self.apoio,"sha","run","1",self.directed)
        self.assertEqual((proof["unattributedFacts"], proof["directedFunctionalDelivery"]["unattributed"]), (0,1))
        for field, value in (("ordinal",10), ("attempt","2"), ("statisticsIncluded",True),
                             ("historicalRowsPreserved",False), ("silverFacts",1), ("personRoutesChecked",0)):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError,"DIRECTED_FUNCTIONAL_PROOF_REQUIRED"):
                functional_receipt(self.second,self.apoio,"sha","run","1",dict(self.directed,**{field:value}))

    def test_reject_other_attempt_partial_apoio_missing_audit_and_full_monitor(self):
        for key, value in (("attempt","2"),("bronzeSilverGoldServing",1),("scopedDenials",3)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                functional_receipt(self.second,dict(self.apoio,**{key:value}),"sha","run","1",self.directed)
        for key, value in (("monitorRunType","FULL"),("monitorRunsCompared",4),("auditedSemiblindDenials",0)):
            second = copy.deepcopy(self.second)
            second["factualApis"]["checks"]["system-api"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                functional_receipt(second,self.apoio,"sha","run","1",self.directed)


class ProgressiveOriginTests(unittest.TestCase):
    def test_initial_state_survives_wave_two_and_missing_or_changed_reference_fails(self):
        import json
        import os
        import runpy
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import uuid

        measure = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts" /
                                     "v9-e2e-1k-progressive-states.py"))["measure"]
        protected, pending = (str(uuid.uuid4()) for _ in range(2))
        origins = {("A","a"),("B","b")}
        states = {"A":("a",protected,protected,"REFERENCIA",1)}
        def sql(query, attempt):
            return ["|".join([manager,opaque,initial,canonical,state,str(version),state,state])
                    for manager,(opaque,initial,canonical,state,version) in states.items()]
        def fetch(route,manager,key,body,headers):
            ids = json.loads(body)["pessoaUuids"]
            return 200,[dict(pessoaUuid=who,metadados=dict(estadoIdentidade=states[manager][3])) for who in ids]
        fake = {"sql_rows":sql,"MANAGERS":{"A","B"},"credentials":lambda:dict(A="a",B="b"),"http":fetch}
        env = dict(GITHUB_ACTIONS="true",JORNADA_E2E_V9_DEV_FULL="true",JORNADA_RUNTIME_MODE="DEV",
                   INCREMENTAL_ROUND="2",ASPNETCORE_URLS="http://127.0.0.1:5090",GITHUB_SHA="sha",
                   GITHUB_RUN_ID="1",GITHUB_RUN_ATTEMPT="1",JORNADA_V9_DEV_ATTEMPT=str(uuid.uuid4()))
        with TemporaryDirectory() as tmp, patch.dict(os.environ, env), patch.dict(
                measure.__globals__, {"HTTP":fake, "truth_origins":lambda root:origins}):
            root = Path(tmp)
            first = {}
            args = dict(api_url=env["ASPNETCORE_URLS"],first_states=first)
            with self.assertRaisesRegex(ValueError, "STATE_ORIGIN_CENSUS"):
                measure(root,"before",admitted=origins,**args)
            measure(root,"before",admitted={("A","a")},**args)
            states["B"] = ("b",pending,"","PROVISORIA",1)
            measure(root,"before",admitted=origins,**args)
            states["B"] = ("b",pending,"","INDEFINIDA",2)
            measure(root,"before",admitted=origins,**args)
            self.assertEqual(first["B","b"][3],"PROVISORIA")
            states["A"] = ("a",protected,str(uuid.uuid4()),"REFERENCIA",2)
            with self.assertRaisesRegex(ValueError, "STATE_REFERENCE_CHANGED"):
                measure(root,"after",**args)
            states["A"] = ("a",protected,protected,"REFERENCIA",1)
            measure(root,"after",**args)
            self.assertEqual(json.loads((root/"progressive-state-receipt.json").read_bytes())["transitions"],
                             dict(REFERENCIA_REFERENCIA=1,PROVISORIA_INDEFINIDA=1))
