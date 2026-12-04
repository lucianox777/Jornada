"""Reconcile each physical cut with its pre-registered P1 counterpart."""
import hashlib
import json
from pathlib import Path

from incremental_order_census import ORDERS, require

REFERENCE = Path(__file__).with_name("incremental-p1-individual-baseline.json")
REFERENCE_SHA256 = "352199400dcb54b4c6d74f54d4233bb17b71dadcf82643138fce7244b747b168"


def load_reference():
    data = REFERENCE.read_bytes()
    require(hashlib.sha256(data).hexdigest() == REFERENCE_SHA256, "P1_INDIVIDUAL_REFERENCE")
    cuts = json.loads(data)["cuts"]
    index = {(row["order"], row["cut"]): row for row in cuts}
    expected = {(order, cut) for order in ORDERS for cut in range(1, 9)}
    require(len(cuts) == len(index) and index.keys() == expected, "P1_CUTS")
    return index


def compare_cut(reference, cut):
    current = cut["individual"]
    source = current["source"]
    bounds = current["bound"]
    pair = cut["quality"]
    causes = current["falseNegativeCauses"]
    proof = current["publicationProof"]
    actual = current["componentSha256"]
    require(actual.keys() == reference["sha256"].keys(), "P3_COMPONENT_COVERAGE")
    differences = sorted(name for name in actual if actual[name] != reference["sha256"][name])
    require((pair["people"], pair["versions"], pair["truePairs"]) ==
            tuple(reference["pair"][k] for k in ("people","versions","truePairs")), "P3_UNIVERSE")
    require(source["trueAccepted"] + source["falseAccepted"] == source["accepted"]
            and source["linkedToTrueCounterpart"] + source["falseNegatives"] == source["recallEligible"]
            and bounds["TotalAccepted"] == source["accepted"] and bounds["FalseAccepted"] == source["falseAccepted"]
            and bounds["ComparedConfigurations"] == 24 and bounds["PredeclaredMaximumAcceptedPerIdentity"] == 8
            and bounds["IndependentGroups"] == 10000 and bounds["OperationallyCertified"] is False, "P3_DENOMINATORS")
    require(sum(causes["sources"].values()) == source["falseNegatives"]
            and sum(causes["pairs"].values()) == pair["fn"], "P3_FN")
    require(pair["tp"] + pair["fn"] == pair["truePairs"] and pair["tp"] + pair["fp"] == pair["predictedPairs"],
            "P3_PAIRS")
    require(all(proof.get(k) == 0 for k in ("confirmationDifferences","precedenceDifferences","publicationDifferences"))
            and proof["originsWithConfirmation"] > 0, "P3_PUBLICATION")
    fdr = None if source["accepted"] == 0 else source["falseAccepted"] / source["accepted"]
    require(source["observedFdr"] == fdr, "P3_OBSERVED_FDR")
    fdr_ok = fdr is None or 100 * source["falseAccepted"] <= source["accepted"]
    return dict(differentComponents=differences, sourceFdrWithinLimit=fdr_ok,
                sourceDifferences={name: source[name] - reference["source"][name]
                                   for name in ("accepted","falseAccepted","linkedToTrueCounterpart","recallEligible")},
                pairDifferences={name: pair[name] - reference["pair"][name] for name in ("tp","fp","fn","fusedGold","splitBases")})
