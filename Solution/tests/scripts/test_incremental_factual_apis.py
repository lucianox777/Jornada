import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_factual_apis import functional_receipt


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

    def test_complete_chain(self):
        proof = functional_receipt(self.second,self.apoio,"sha","run","1")
        self.assertEqual((proof["additionalApoioDeliveries"],proof["apiFacts"]), (2,11))

    def test_reject_other_attempt_partial_apoio_missing_audit_and_full_monitor(self):
        for key, value in (("attempt","2"),("bronzeSilverGoldServing",1),("scopedDenials",3)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                functional_receipt(self.second,dict(self.apoio,**{key:value}),"sha","run","1")
        for key, value in (("monitorRunType","FULL"),("monitorRunsCompared",4),("auditedSemiblindDenials",0)):
            second = copy.deepcopy(self.second)
            second["factualApis"]["checks"]["system-api"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                functional_receipt(second,self.apoio,"sha","run","1")
