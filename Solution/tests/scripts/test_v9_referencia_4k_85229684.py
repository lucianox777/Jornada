import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[2] / "scripts/v9-comparar-referencia-4k-85229684.py"
spec = importlib.util.spec_from_file_location("comparison", path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ComparisonTests(unittest.TestCase):
    def test_exact_integer_limit_and_zero_reference(self):
        self.assertTrue(m.compare_count(17,5)["passGate"])
        self.assertFalse(m.compare_count(18,5)["passGate"])
        self.assertTrue(m.compare_density(0,0,11,7,3,2)["passGate"])
        self.assertFalse(m.compare_density(1,0,11,7,3,2)["passGate"])
        self.assertTrue(m.compare_density(77,6,11,7,3,2)["passGate"])
        self.assertFalse(m.compare_density(78,6,11,7,3,2)["passGate"])
        with self.assertRaises(ValueError):
            m.compare_density(0,0,11,7,3,0)

    def test_two_references_coexist_and_seed355_is_rejected(self):
        # Receipts invented exclusively for boundary tests, never used as a measurement.
        passes = ("P_FIRST_BIRTH_YEAR","P_LAST_M_PHON","P_PHON_M_LAST")
        reference = dict(schema="V9_DEV_FULL_SCALE_DIAGNOSTIC_V1",commit=m.OPERATIONAL,
            winnerSha256=m.curve.WINNER,profile="optimized4k",seed=m.SEED,population=4000,
            eligible=8214,fullCompleted=True,independentMembershipVerified=True,scientificTest=False,
            activation=False,identityCensusStatus="PASS",
            qualityTrace=dict(candidateIncidences=dict(ownBase=600,foreignBase=500),
                              preFullReferencesWithResolvedVersions=500),
            candidatePassEvidence=dict(sourceEligible=8214,resolvedReferences=500,incidences=1100,
                passFields=dict.fromkeys(passes),inclusive=[dict(base="foreignBase",passId=k,count=n)
                                                          for k,n in zip(passes,(500,20,5))]))
        member=dict(schema="V9_E2E_1K_MEMBERSHIP_ORACLE_V1",status="PASS",observations=8214,
                    candidatePeople=1100,silverEdges=9000,silverDirectionsCompared=18000,
                    secureRecords=2200,goldRecordScores=2200)
        for k in ("actualConsumedSilverEdgesVerified","actualConsumedScoresVerified","actualConsumedGroupsVerified",
                  "actualGoldRecordScoresVerified","independentR1DecisionVerified","silverSqlReplayEqual",
                  "silverDirectionalReplayVerified","independentScoreOracleVerified","frozenGroupReplayEqual"):
            member[k]=True
        extra=dict(schema="V9_DEV_FULL_EXTRA_RESOURCE_V1",status="MEASURED",sampleScope="FULL_WITH_OBSERVER_OVERHEAD",
                   sqlBatchScope="DISPOSABLE_INSTANCE_INCLUDING_OBSERVERS",exactRunnerSqlStatementCount=False,
                   rawSqlExported=False,sampleCount=3,probeError=None,instanceBatchRequests=80000)
        positive=m.assess(reference,member,extra)
        self.assertEqual((positive["historicalStatus"],positive["cohortScaleStatus"]),("FAIL_REOPEN_CURVE","PASS"))
        negative=m.assess(reference,dict(member,secureRecords=1800,goldRecordScores=1800),extra)
        self.assertEqual(negative["cohortScaleStatus"],"FAIL_REOPEN_CURVE")
        reference["candidatePassEvidence"]["inclusive"][-1]["count"]=0
        self.assertEqual(m.assess(reference,member,extra)["cohortScaleStatus"],"ESCALATED_DENSITY_INCREASE")
        with self.assertRaises(ValueError):
            m.assess(dict(reference,seed=355),member,extra)

    def test_preserved_gold_failure_and_inclusive_pass_escalation(self):
        receipt=m.preserved()
        self.assertEqual(receipt["status"],"FAIL_REOPEN_CURVE")
        c=receipt["confirmation"]
        self.assertFalse(m.compare_count(c["counters"]["goldRecordScores"]["observed10k"],1820)["passGate"])
        self.assertEqual(c["candidatePeople"]["growingDensityPasses"],["P_PHON_M_LAST"])
