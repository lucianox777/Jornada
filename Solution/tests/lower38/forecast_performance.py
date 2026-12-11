"""Planning sensitivities from authenticated partial receipts, never an admission decision."""
import argparse
import json
import zipfile
from pathlib import Path


def forecast(receipt):
    quality = receipt["stages"]["3"]["quality"]
    if receipt["run"] != "48828949587" or len(quality) != 10:
        raise ValueError("FORECAST_REFERENCE")
    anchor = quality[-1]
    seconds = anchor["timing"]["cutSeconds"]
    scenarios = []
    for population in (20000, 40000, 100000):
        cuts = population // 10000 * 8
        estimates = {}
        for scenario in ("FLAT_B10", "LINEAR_RESIDENT_STOCK", "RESIDENT_STOCK_AND_EVALUATED"):
            reference_seconds = sum(q["timing"]["cutSeconds"] for q in quality)
            for cut in range(11, cuts + 1):
                group, position = divmod(cut - 1, 8)
                template = quality[position]
                stock = group * 10000 + template["originPairs"]["people"]
                evaluated = group * 2094 + template["sourceVersions"]["groups"]["1"]["evaluated"]
                factor = 1
                if scenario != "FLAT_B10":
                    factor *= max(1, stock / anchor["originPairs"]["people"])
                if scenario == "RESIDENT_STOCK_AND_EVALUATED":
                    factor *= max(1, evaluated / sum(g["evaluated"] for g in anchor["sourceVersions"]["groups"].values()))
                reference_seconds += seconds * factor
            # Both arms assumed to cost as the reference; no measured experimental arm exists.
            estimates[scenario] = dict(referenceMinutes=reference_seconds/60,
                                      pairedWith25PercentMarginMinutes=(2*reference_seconds/60+20)*1.25)
        scenarios.append(dict(people=population, cutsPerArm=cuts, scenarios=estimates))
    return dict(scope="CONDITIONAL_PLANNING_SENSITIVITY_NOT_SCIENTIFIC_PREDICTION_OR_ADMISSION",
                sourceRun=receipt["run"], observedCuts=10,
                assumptions=dict(groupPeople=10000, cutsPerGroup=8, repeatedGroupShape="B1_TO_B8",
                    priorGroupReevaluations=2094, reference="B10_GROUP_1", technicalOverheadMinutes=20,
                    overheadBasis="5_MIN_PREPARE_PLUS_15_MIN_SAFE_CLOSE_ASSUMPTION",
                    margin=0.25, armsCostEqual=True, lateCutCostFloor="B10_INTERNAL_WINDOW",
                    excludes="UNMEASURED_RESIDUAL_EVALUATOR_AND_EXPERIMENTAL_POLICY_DYNAMICS"),
                measured=dict(firstTenInternalWindowSeconds=sum(q["timing"]["cutSeconds"] for q in quality),
                              b10InternalWindowSeconds=seconds, b10People=anchor["originPairs"]["people"]),
                balanceP5Minutes=176.35, maxJobMinutes=330, estimates=scenarios,
                admission="NOT_AUTHORIZED_NO_NEW_A_P5")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with zipfile.ZipFile(args.artifact) as archive:
        receipt = json.loads(archive.read("threshold-contrast.json"))
    args.output.write_text(json.dumps(forecast(receipt), indent=2) + "\n")
