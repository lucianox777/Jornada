"""Contrato §4.3 da coorte HTTP comparável de 10.000 pessoas-base."""
from collections import defaultdict
import math
import re

SCHEMA = "V9_DEV_HTTP_COHORT_10K_V1"
INPUT_FINGERPRINT = "5ef4212d3618373775ddb54263a0685b3f46a579ed3ed7e85ba46c07857fdcb8"
MANAGERS = ("SEHAB", "SMADS", "SMDET", "SMS")
STAGES = ("generation", "http", "processor", "full", "oracle", "serving")
WINNER = "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee"
TREES = {
    "Solution/src/Jornada.Linkage.SyntheticCorpus": "56cc0c102e1100dc43352211dfd5e0ba1b20ef3f",
    "Solution/data/reference/ibge-nomes-2022": "99e29998a377f94872bd5a5a1b92e284dc6fee70",
    "Solution/data/reference/synthetic-birth-sp": "23ae3b7b56076795e4d69228a4dcffbaff1f7958",
}
VERSION_DIGEST = "8b2b5ec25634c068fe2a7c9ee8f86869c72f160e53ea2592d7838119df74bf14"
INPUT_OUTPUTS = {
    "gabarito.json": "1568a84d837ce82d2f51c06d51905637d7c5fb68220c1e907bd7bdd3fcc38576",
    "observacoes.csv": "735d223e79d0e4453186f7cd187ae22fbbe72eee410c2056b8d1da24e2a55e70",
    "pessoas_verdade.csv": "d7424b43b8584d138fc18fe5b6b3bcbcd3bcafb32a39d1ae6e3c8f997d932b5b",
}
WAVE_VERSIONS = ((4915, 4770, 4798, 4888), (936, 944, 949, 1004))
MAX_COMPRESSED = 250 * 1024**2
MAX_UNCOMPRESSED = 2 * 1024**3
MAX_ROWS = 10000


def require(ok, error):
    if not ok:
        raise ValueError("HTTP_COHORT_10K_" + error)


def integer(value, minimum=0):
    return type(value) is int and value >= minimum


def digest(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def metrics(row):
    require(isinstance(row, dict) and all(integer(row.get(k), 1) for k in
            ("rows", "elapsedMs", "rssBytes", "diskBytes")), "METRICS")
    require(integer(row.get("samples"), 2) and row.get("resourceScope") == "HOST_SUM_PROCESS_RSS_AND_VOLUME_USED",
            "RESOURCE_SCOPE")
    rate = row.get("rowsPerSecond")
    expected = row["rows"] * 1000 / row["elapsedMs"]
    require(type(rate) in (int, float) and math.isfinite(rate) and
            math.isclose(rate, expected, rel_tol=1e-5, abs_tol=1e-4), "THROUGHPUT")


def diagnostic_summary(data):
    require(isinstance(data, dict) and digest(data.get("normalizedPublicationSha256")), "PUBLICATION")
    counts = ("allVersionsResolved", "partiallyResolved", "completelyUnresolved", "completelyResolved",
              "pureAmongCovered", "cohesiveAmongCovered", "fusions", "splits",
              "publicationPropagationErrors")
    require(all(integer(data.get(k)) for k in counts) and sum(data[k] for k in counts[:3]) == 10000 and
            data["completelyResolved"] <= min(data["allVersionsResolved"], data["pureAmongCovered"], data["cohesiveAmongCovered"]) and
            max(data["pureAmongCovered"], data["cohesiveAmongCovered"]) <= 10000 - data["completelyUnresolved"],
            "DIAGNOSTIC_CENSUS")
    covered_bases = data["allVersionsResolved"] + data["partiallyResolved"]
    reported = data.get("basesWithAnyResolvedVersion", covered_bases)
    require(integer(reported) and reported == covered_bases, "COVERAGE_DENOMINATOR")
    pair = data.get("pairMetrics")
    numeric = ("tp", "fp", "fn", "truePairs", "predictedPairs", "actualNegativePairs")
    require(isinstance(pair, dict) and all(integer(pair.get(k)) for k in numeric) and
            pair["tp"] + pair["fp"] == pair["predictedPairs"] and pair["tp"] + pair["fn"] == pair["truePairs"]
            and pair["actualNegativePairs"] + pair["truePairs"] == math.comb(23204, 2), "PAIR_DENOMINATORS")
    rates = {}
    for name, numerator, denominator in (("fpr", "fp", "actualNegativePairs"), ("fdr", "fp", "predictedPairs"),
                                         ("recall", "tp", "truePairs")):
        rate = pair[numerator] / pair[denominator] if pair[denominator] else None
        require(name in pair and pair[name] == rate, "PAIR_RATE")
        rates[name] = rate
    current = {**{k: data[k] for k in counts}, "normalizedPublicationSha256": data["normalizedPublicationSha256"],
               "pairMetrics": {**{k: pair[k] for k in numeric}, **rates}}
    current["basesWithAnyResolvedVersion"] = covered_bases
    historical = {
        "normalizedPublicationSha256": "1ec7b2383f97f1c21ef1bde6da8af3a4d9f7f3c574b4429e5cf6b5f4e3a4d405",
        "tp": 4753, "fp": 14, "fn": 18479, "fdr": 14/4767, "fpr": 14/269177974, "fusions": 2,
        "publicationPropagationErrors": 0, "completelyResolved": 4081, "splits": 0,
    }
    values = {**current, **current["pairMetrics"]}
    current["comparison"] = {
        name: {"current": values[name], "phaseA": value,
               "referenceRun": 46166333738 if name in ("completelyResolved", "splits") else 46345330260}
        for name, value in historical.items()
    }
    return current


def validate(receipt, sha, run, attempt):
    require(isinstance(receipt, dict) and receipt.get("schema") == SCHEMA and
            re.fullmatch("[0-9a-f]{40}", sha) and run.isdecimal() and attempt.isdecimal() and
            (receipt.get("sha"), receipt.get("run"), receipt.get("attempt")) == (sha, run, attempt), "IDENTITY")
    require(receipt.get("seed") == 355 and receipt.get("generatorTrees") == TREES and
            receipt.get("winnerSha256") == WINNER and digest(receipt.get("corpusFingerprint")) and
            receipt["corpusFingerprint"] == INPUT_FINGERPRINT == receipt.get("verifiedInputFingerprint"), "SOURCE")
    seals = receipt.get("truthSealByWave")
    require(isinstance(seals, list) and len(seals) == 2 and all(map(digest, seals)) and
            len(set(seals)) == 2, "TRUTH_SEALS")
    require(receipt.get("baseIdentities") == 10000 and
            all(receipt.get(k) == 23204 for k in ("truthVersions", "matchedDistinctVersions", "silverRowCount")) and
            digest(receipt.get("originalVersionsDigest")) and
            receipt["originalVersionsDigest"] == VERSION_DIGEST == receipt.get("observedVersionsDigest"), "CENSUS")
    require(all(receipt.get(k) is True for k in ("independentScoreVerified", "independentDecisionVerified",
            "signedSelectionVerified", "isolationVerified")), "VERIFICATIONS")
    require(integer(receipt.get("durationMs"), 1) and receipt["durationMs"] <= 21600000, "SIX_HOURS")
    require(receipt.get("stageOutcomes") == dict.fromkeys(STAGES, "success") and
            isinstance(receipt.get("stages"), dict) and set(receipt["stages"]) == set(STAGES), "STAGES")
    for value in receipt["stages"].values():
        metrics(value)
    deliveries = receipt.get("deliveries")
    require(isinstance(deliveries, list) and 8 <= len(deliveries) == receipt.get("sqlUniqueDeliveries"), "DELIVERIES")
    groups = defaultdict(list)
    receipts, zips, order = set(), set(), []
    for item in deliveries:
        wave, manager = item.get("wave"), item.get("manager")
        require(wave in (1, 2) and manager in MANAGERS and integer(item.get("part"), 1), "ROUTE")
        require(all(digest(item.get(k)) for k in ("originalZipSha256", "zipSha256", "bronzeSha256",
                "receiptDigest", "truthMembersDigest")) and item["zipSha256"] == item["bronzeSha256"] and
                item["receiptDigest"] == item.get("replayReceiptDigest") and
                item["truthMembersDigest"] == item.get("silverMembersDigest"), "BINDING")
        require(item["receiptDigest"] not in receipts and item["zipSha256"] not in zips, "REPLAY")
        receipts.add(item["receiptDigest"])
        zips.add(item["zipSha256"])
        count, records = item.get("truthVersions"), item.get("records")
        require(integer(count, 1) and count <= MAX_ROWS and count == item.get("silverVersions") and
                integer(records) and records == 0, "DELIVERY_COUNTS")
        lots, facts = item.get("lotVersions"), item.get("lotRecords")
        require(isinstance(lots, list) and isinstance(facts, list) and len(lots) == len(facts) > 0 and
                all(integer(x) and x <= MAX_ROWS for x in lots + facts) and
                sum(lots) == count and sum(facts) == records, "LOTS")
        require(integer(item.get("zipBytes"), 1) and item["zipBytes"] <= MAX_COMPRESSED and
                integer(item.get("uncompressedBytes"), 1) and item["uncompressedBytes"] <= MAX_UNCOMPRESSED, "ZIP_LIMIT")
        metrics(item.get("metrics"))
        require(item["metrics"]["rows"] == count, "DELIVERY_METRICS")
        groups[wave, manager].append(item)
        order.append((wave, manager, item["part"]))
    require(order == sorted(order) and len(groups) == 8 and
            sum(x["truthVersions"] for x in deliveries) == 23204, "COVERAGE")
    for (wave, manager), items in groups.items():
        expected = WAVE_VERSIONS[wave - 1][MANAGERS.index(manager)]
        require(sum(x["truthVersions"] for x in items) == expected, "GROUP_VERSIONS")
        require([x["part"] for x in items] == list(range(1, len(items)+1)) and
                all(x.get("parts") == len(items) for x in items) and
                len({x["originalZipSha256"] for x in items}) == 1, "PARTS")
        if len(items) == 1:
            require(items[0]["zipSha256"] == items[0]["originalZipSha256"], "ORIGINAL_ZIP")
        else:
            original_sizes = {(x.get("originalZipBytes"), x.get("originalUncompressedBytes")) for x in items}
            require(len(original_sizes) == 1, "SPLIT_SIZE")
            compressed, expanded = original_sizes.pop()
            require(integer(compressed, 1) and integer(expanded, 1) and
                    (compressed > MAX_COMPRESSED or expanded > MAX_UNCOMPRESSED) and
                    all(x.get("splitReason") == "ZIP_LIMIT" for x in items), "SPLIT")
    diagnostic_summary(receipt.get("diagnostic"))
    return receipt
