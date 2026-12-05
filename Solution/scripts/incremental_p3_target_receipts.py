"""Verify sequential custody receipts using the original aggregate archive. No private artifacts."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import zipfile

from incremental_order_census import ORDERS, require
from incremental_p3_baseline import compare_cut, load_reference
from incremental_p3_pair_state import P1, candidate_reference

REPO = "repos/lucianox777/Jornada/"
PRIORITY = ("A", "C", "B")


def verify_order(order, sha, run, attempt, members, history, pins):
    names = ["P1", "P3", "comparison"]
    filenames = [f"p3-progress-{order}-{s}.json" for s in names]
    result_name = f"p3-target-{order}.json"
    require(set(members) == {*filenames, result_name}, "CAUSAL_ARTIFACT_MEMBERS")
    result = members[result_name]
    expected = dict(order=order, sha=sha, run=run, attempt=attempt, acceptanceEvaluated=False)
    require(result["schema"] == "P3_TARGET_ORDER_V1" and all(result[k] == v for k,v in expected.items()),
            "CAUSAL_RECEIPT_BINDING")
    physical = result["result"]
    proof = physical["pairedCausality"]
    require((proof["reference"],proof["measuredCandidate"],proof["historicalRun"],proof["order"]) ==
            (P1,pins["sha"],pins["run"],order) and proof["paired"] is True
            and proof["historicalReproduction"] is True and proof["acceptanceEvaluated"] is False,
            "CAUSAL_HISTORICAL_REPRODUCTION")
    for name, variant in zip(filenames, names):
        progress = members[name]
        require(progress["schema"] == "P3_CAUSAL_PROGRESS_V1" and progress["variant"] == variant
                and all(progress[k] == v for k,v in expected.items())
                and [r["cut"] for r in progress["cuts"]] == list(range(1,9)), "CAUSAL_PROGRESS_BINDING")
        if variant == "comparison":
            require(progress["cuts"] == proof["coverage"], "CAUSAL_COVERAGE")
        else:
            require(all(r["matchingComponents"] == 7 and r["differentComponents"] == [] for r in progress["cuts"]),
                    "CAUSAL_HISTORICAL_REPRODUCTION")
    plan = physical["plan"]
    require(plan["sha"] == sha and plan["order"] == order and all(plan[f] == history["plan"][f]
            for f in ("corpus","winner","truth")), "CAUSAL_PLAN")
    require(plan["corpusParity"]["schema"] == "V9_CORPUS_V2_PARITY_V2"
            and plan["corpusParity"]["sourceInventorySha256"] == history["plan"]["corpusParity"]["sourceInventorySha256"],
            "CAUSAL_CORPUS_ORIGIN")
    reference = load_reference()
    require(len(physical["cuts"]) == len(proof["cuts"]) == len(proof["coverage"]) == 8, "CAUSAL_CUT_BINDING")
    require(physical["serving"]["sample"]["status"] == "PASS", "CAUSAL_SERVING")
    for i,(current,prior,detail,count) in enumerate(zip(physical["cuts"],history["cuts"],proof["cuts"],proof["coverage"]),1):
        require(i == current["ordinal"] == prior["ordinal"] == count["cut"] and
                (current["wave"],current["manager"]) == (prior["wave"],prior["manager"]), "CAUSAL_CUT_BINDING")
        require(current["individual"]["componentSha256"] == pins["orders"][order][i-1]
                and not detail["referenceBaselineDifferences"] and not detail["candidateBaselineDifferences"],
                "CAUSAL_HISTORICAL_REPRODUCTION")
        require(current["p3Comparison"] == compare_cut(reference[order,i],current)
                and current["p3Comparison"]["sourceFdrWithinLimit"] is True, "CAUSAL_SOURCE_FDR")
        for field in ("quality","individual","pending","p3Comparison","protectedVerified","newVersions"):
            require(current[field] == prior[field], "CAUSAL_MEASURED_EQUIVALENCE")
        require(detail["components"].keys() == pins["orders"][order][i-1].keys()
                and set(count) == {"cut","compared","compatible","incompatible","unexplained"}
                and all(type(value) is int and value >= 0 for value in count.values()),
                "CAUSAL_COVERAGE")
        require(count == dict(cut=i,**detail["coverage"]) and
                count["compared"] == sum(v["removed"]+v["added"] for v in detail["components"].values())
                and count["compared"] == count["compatible"] and count["unexplained"] == count["incompatible"] == 0,
                "CAUSAL_INCOMPLETE")
    return physical


def api(relative):
    return subprocess.check_output(["gh","api",REPO+relative])


def archive(identity, fingerprint):
    data = api(f"actions/artifacts/{identity}/zip")
    require("sha256:"+hashlib.sha256(data).hexdigest() == fingerprint,"CAUSAL_ARCHIVE_DIGEST")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        require(len(z.namelist()) == len(set(z.namelist())) and all(Path(n).name == n for n in z.namelist()),
                "CAUSAL_ARTIFACT_MEMBERS")
        return {n:json.loads(z.read(n)) for n in z.namelist()}


def main(sha, registrations):
    require(re.fullmatch(r"[0-9a-f]{40}",sha) and 1 <= len(registrations) <= 3, "CAUSAL_REGISTRATIONS")
    pins = candidate_reference()
    history = archive(pins["artifactId"], pins["artifactDigest"])["v9-incremental-orders.json"]
    require((history["run"],int(history["attempt"]),history["sha"]) == (pins["run"],pins["attempt"],pins["sha"])
            and history["measured"] is True and history["requiresCausalComparison"] is True, "CAUSAL_CANDIDATE_ORIGIN")
    prior = {r["plan"]["order"]:r for r in history["rounds"]}
    require(prior.keys() == ORDERS.keys(), "CAUSAL_HISTORICAL_ORDERS")
    previous_end = ""
    receipts = []
    for order, registration in zip(PRIORITY,registrations):
        match = re.fullmatch(r"([1-9][0-9]*)/([1-9][0-9]*)",registration)
        require(match, "CAUSAL_REGISTRATIONS")
        run,attempt = match.groups()
        record = json.loads(api(f"actions/runs/{run}/attempts/{attempt}"))
        require(record["head_sha"] == sha and record["head_branch"] == "master" and record["event"] == "workflow_dispatch"
                and record["path"] == ".github/workflows/jornada-e2e-integral-v9-dev.yml"
                and str(record["id"]) == run and str(record["run_attempt"]) == attempt
                and record["conclusion"] == "success" and record["run_started_at"] > previous_end, "CAUSAL_RUN_BINDING")
        # updated_at can change after the run as evidence is handled. Bind
        # sequential runner occupation to the actual custody job instead.
        jobs = json.loads(api(f"actions/runs/{run}/attempts/{attempt}/jobs?per_page=100"))
        completed = [j for j in jobs["jobs"] if j["conclusion"] != "skipped"]
        require(jobs["total_count"] == len(jobs["jobs"]) and len(completed) == 1
                and completed[0]["conclusion"] == "success"
                and completed[0]["started_at"] >= record["run_started_at"], "CAUSAL_CUSTODY_JOB")
        previous_end = completed[0]["completed_at"]
        artifacts = json.loads(api(f"actions/runs/{run}/artifacts?per_page=100"))
        require(len(artifacts["artifacts"]) == artifacts["total_count"], "CAUSAL_ARTIFACT_INVENTORY")
        items = [a for a in artifacts["artifacts"] if a["name"] == f"causal-{order}-{sha}-{run}-{attempt}" and not a["expired"]]
        require(len(items) == 1 and items[0]["workflow_run"]["head_sha"] == sha, "CAUSAL_ARTIFACT_ORIGIN")
        art = items[0]
        result = verify_order(order,sha,run,attempt,archive(art["id"],art["digest"]),prior[order],pins)
        receipts.append(dict(order=order,run=run,attempt=attempt,artifactId=art["id"],digest=art["digest"],
                             counts=result["pairedCausality"]["coverage"]))
    complete = len(receipts) == 3
    return dict(schema="P3_TARGET_SERIES_V1",sha=sha,acceptanceEvaluated=False,orders=receipts,
                matchedOptimizedDigests=len(receipts)*56,complete=complete,historicalArtifact=pins["artifactId"],
                comparisons=history["comparisons"] if complete else [],fusionContrast=history["fusionContrast"] if complete else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("sha")
    parser.add_argument("runs",nargs="+",help="run/attempt in the admitted A, C, B sequence")
    args = parser.parse_args()
    print(json.dumps(main(args.sha,args.runs),allow_nan=False))
