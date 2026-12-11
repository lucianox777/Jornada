import hashlib
import importlib.util
import json
import tempfile
from unittest.mock import patch
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import e2e_http_cohort as cohort


def digest(value):
    return hashlib.sha256(str(value).encode()).hexdigest()


def measure(rows):
    return dict(rows=rows, elapsedMs=1000, rssBytes=30000, diskBytes=40000, rowsPerSecond=rows,
                samples=2, resourceScope="HOST_SUM_PROCESS_RSS_AND_VOLUME_USED")


def valid():
    rows = []
    for wave, counts in enumerate(cohort.WAVE_VERSIONS, 1):
        for manager, count in zip(cohort.MANAGERS, counts):
            key = digest((wave, manager))
            rows.append(dict(wave=wave, manager=manager, part=1, parts=1,
                             originalZipSha256=key, zipSha256=key, bronzeSha256=key,
                             receiptDigest=key, replayReceiptDigest=key, truthMembersDigest=key,
                             silverMembersDigest=key, truthVersions=count, silverVersions=count,
                             lotVersions=[count], lotRecords=[0], zipBytes=4096, uncompressedBytes=8192,
                             records=0, metrics=measure(count)))
    diagnostic = dict(normalizedPublicationSha256=digest(2), completelyResolved=4000, allVersionsResolved=4000, pureAmongCovered=4250, cohesiveAmongCovered=4100, partiallyResolved=1000,
                      completelyUnresolved=5000, fusions=2, splits=1, publicationPropagationErrors=0,
                      pairMetrics=dict(tp=4753, fp=14, fn=18479, truePairs=23232, predictedPairs=4767,
                                       actualNegativePairs=269177974, fpr=14/269177974, fdr=14/4767, recall=4753/23232))
    return dict(diagnostic=diagnostic, schema=cohort.SCHEMA, sha="c"*40, run="123", attempt="1", seed=355,
                corpusFingerprint=cohort.INPUT_FINGERPRINT, verifiedInputFingerprint=cohort.INPUT_FINGERPRINT, generatorTrees=dict(cohort.TREES), winnerSha256=cohort.WINNER,
                truthSealByWave=[digest(1),digest(2)], baseIdentities=10000, truthVersions=23204,
                matchedDistinctVersions=23204, silverRowCount=23204, sqlUniqueDeliveries=8,
                deliveries=rows, durationMs=145000, stages={s:measure(23204) for s in cohort.STAGES},
                stageOutcomes={s:"success" for s in cohort.STAGES},
                independentScoreVerified=True, independentDecisionVerified=True, signedSelectionVerified=True,
                isolationVerified=True, originalVersionsDigest=cohort.VERSION_DIGEST, observedVersionsDigest=cohort.VERSION_DIGEST)


class Cohort10kTests(unittest.TestCase):
    def test_complete_cohort(self):
        self.assertEqual(cohort.validate(valid(), "c"*40, "123", "1")["baseIdentities"], 10000)

    def test_missing_or_contradictory_evidence(self):
        mutations = [
            lambda r:r.update(baseIdentities=4300, truthVersions=10000),
            lambda r:r.update(baseIdentities=9999), lambda r:r.update(truthVersions=23203),
            lambda r:r.update(matchedDistinctVersions=23100), lambda r:r.update(silverRowCount=24205),
            lambda r:r.update(originalVersionsDigest=digest(7)), lambda r:r.update(sha="e"*40),
            lambda r:r.update(generatorTrees={}), lambda r:r.update(verifiedInputFingerprint=digest(3)), lambda r:r.update(sqlUniqueDeliveries=9),
            lambda r:r["deliveries"].pop(), lambda r:r["deliveries"][0].update(manager="SMS"),
            lambda r:r["deliveries"][0].update(wave=2), lambda r:r["deliveries"][0].update(bronzeSha256=digest(7)),
            lambda r:r["deliveries"][0].update(silverMembersDigest=digest(8)),
            lambda r:r["deliveries"][0].update(replayReceiptDigest=digest(9)),
            lambda r:r["deliveries"][0].update(lotVersions=[300]),
            lambda r:r["deliveries"][0]["metrics"].pop("rssBytes"), lambda r:r["stages"]["full"].pop("diskBytes"),
            lambda r:r["stageOutcomes"].update(full="failure"), lambda r:r.update(independentScoreVerified=False),
            lambda r:r.update(durationMs=21600001), lambda r:r.update(truthSealByWave=[digest(1)]*2)]
        for i, change in enumerate(mutations):
            with self.subTest(i=i):
                receipt=valid()
                change(receipt)
                with self.assertRaises(ValueError):
                    cohort.validate(receipt, "c"*40, "123", "1")

    def test_integral_requires_actual_success_and_exact_attempt(self):
        path = Path(cohort.__file__).with_name("e2e-integral-dev-evidence.py")
        spec = importlib.util.spec_from_file_location("integral", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "http-cohort-10k.json").write_text(json.dumps(valid()))
            for stage, attempt, expected in (("failure", "1", "BLOQUEADO"), ("success", "2", "NAO_VALIDADO"),
                                             ("success", "1", "PASS")):
                with patch.dict("os.environ", HTTP_COHORT_10K_STEP=stage):
                    row, summary = module.cohort_coverage(root, "c"*40, "123", attempt)
                    self.assertEqual(row["status"], expected)
                    self.assertEqual(bool(summary), expected == "PASS")

    def test_complete_resolution_excludes_mixed_and_partially_resolved_bases(self):
        path = Path(cohort.__file__).with_name("e2e-http-cohort-census.py")
        spec = importlib.util.spec_from_file_location("census", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        census, truth = [], {}
        for i, (base, dest) in enumerate((("a", "x"), ("b", "y"), ("c", "y"), ("d", None), ("e", "z"), ("e", None))):
            truth[i] = dict(base=base, manager="SMS", wave=2 if i == 5 else 1)
            census.append(dict(observationId=i, currentUuid=dest, publishedUuid=dest, hasCpf=False,
                               currentStatus="RESOLVIDO" if dest else "NAO_RESOLVIDO",
                               currentMethod="V9", goldState=None, runResult=None, publicationReason=None))
        identity = dict(falseFusedGoldIdentities=1, splitBaseIdentities=0, pairMetrics=dict(truePairs=1, fp=1))
        result = module.compare_cut(census, truth, identity, digest)
        self.assertEqual((result["completelyResolved"], result["partiallyResolved"], result["completelyUnresolved"]),
                         (1, 1, 1))
        self.assertEqual((result["allVersionsResolved"], result["pureAmongCovered"], result["cohesiveAmongCovered"]), (3, 2, 4))
        self.assertEqual(result["basesWithAnyResolvedVersion"], 4)
        self.assertEqual(result["pairMetrics"]["fpr"], 1/14)

    def test_sampled_resources_include_both_endpoints(self):
        from e2e_http_resources import ResourceWindow
        samples = iter([(2000, 3000), (1000, 4000)])
        with ResourceWindow("/", lambda _: next(samples)) as window:
            active = window.receipt(0)
            self.assertEqual(active["rows"],0)
            self.assertGreater(active["elapsedMs"],0)
            self.assertEqual(active["rssBytes"],2000)
        measured = window.receipt(20)
        cohort.metrics(measured)
        self.assertEqual((measured["samples"], measured["rssBytes"], measured["diskBytes"]), (2, 2000, 4000))

    def test_pair_denominator_and_publication_digest_are_required(self):
        receipt = valid()
        receipt["diagnostic"]["pairMetrics"]["actualNegativePairs"] -= 1
        with self.assertRaisesRegex(ValueError, "PAIR_DENOMINATORS"):
            cohort.validate(receipt, "c"*40, "123", "1")
        receipt = valid()
        del receipt["diagnostic"]["normalizedPublicationSha256"]
        with self.assertRaisesRegex(ValueError, "PUBLICATION"):
            cohort.validate(receipt, "c"*40, "123", "1")

    def test_dedicated_dispatch_rejects_each_unbound_dimension(self):
        from e2e_http_admission import admit
        env = json.loads(Path(cohort.__file__).with_name("e2e-http-10k-admission.json").read_bytes())
        env.update(GITHUB_SHA="a"*40, JORNADA_E2E_EXACT_SHA="a"*40, GITHUB_WORKFLOW_SHA="a"*40)
        inputs = dict(inputFingerprint=cohort.INPUT_FINGERPRINT, originalVersionsDigest=cohort.VERSION_DIGEST,
                      baseIdentities=10000, versions=23204)
        admit(env, inputs)
        for field in env:
            with self.subTest(environment=field), self.assertRaises(ValueError):
                admit({**env, field: "unauthorized"}, inputs)
        for field in inputs:
            with self.subTest(corpus=field), self.assertRaises(ValueError):
                admit(env, {**inputs, field: "different"})

    def test_coverage_denominator_is_reconstructed_for_old_receipts_and_checked_when_present(self):
        data = valid()["diagnostic"]
        self.assertEqual(cohort.diagnostic_summary(data)["basesWithAnyResolvedVersion"], 5000)
        with self.assertRaisesRegex(ValueError, "COVERAGE_DENOMINATOR"):
            cohort.diagnostic_summary({**data, "basesWithAnyResolvedVersion": 4000})
