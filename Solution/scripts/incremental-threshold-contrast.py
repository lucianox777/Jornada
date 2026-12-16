"""One protected custody job. Only fixed-schema aggregate receipts leave its private root."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import runpy
import secrets
import subprocess
import sys
import time

from incremental_p5_corpus import WINNER, aggregate_digest
from incremental_p5_measure import save, require

SOLUTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOLUTION / "tests/lower38"))
from engineering_trajectory import trajectory
from e2e_http_resources import ResourceWindow
from incremental_threshold_stock import differences

def main():
    os.umask(0o077)
    os.chdir(SOLUTION)
    env = os.environ
    stock2097 = env.get("JORNADA_STOCK2097") == "true"
    stock2099 = env.get("JORNADA_STOCK2099") == "true"
    require(not (stock2097 and stock2099),"STOCK2099_EXCLUSIVE_MODE")
    stock_policy = stock2097 or stock2099
    admission = None
    if stock2099:
        from stock2099_admission import read_admission
        admission = read_admission(env)
    elif stock2097:
        from stock2097_admission import read_admission
        admission = read_admission(env)
    root = Path(env["JORNADA_V9_E2E_PRIVATE_ROOT"])
    require(env["GITHUB_ACTIONS"] == "true" and env["RUNNER_ENVIRONMENT"] == "github-hosted"
            and env["GITHUB_REPOSITORY"] == "lucianox777/Jornada"
            and (admission is not None or env["GITHUB_REF_PROTECTED"] == "true" and env["GITHUB_REF"] == "refs/heads/master")
            and env["GITHUB_EVENT_NAME"] == "workflow_dispatch"
            and env["GITHUB_SHA"] == env["GITHUB_WORKFLOW_SHA"] == subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
            and env["JORNADA_P3_TARGET_ORDER"] == "lower38-20k" and root == root.resolve()
            and root.parent == Path(env["RUNNER_TEMP"]) and root.name.startswith("winner38.")
            and root.stat().st_mode & 0o077 == 0, "CONTRAST_CUSTODY")
    require(json.loads((root/"selection/winner-pin-receipt.json").read_bytes())["winnerSha256"] == WINNER, "CONTRAST_WINNER")
    start = float(env["JORNADA_P5_START"])
    dest = root.parent/"threshold-contrast.json"
    runtime = subprocess.check_output(["git","rev-parse","HEAD:Solution/src"],text=True).strip()
    report = dict(runtime=runtime, configuration=hashlib.sha256((SOLUTION/"docs/evidence/V9_Limiar_Inferior_38/calibrator-thresholds-v1.json").read_bytes()).hexdigest(), schema="RUNNER_THRESHOLD_CONTRAST_V1", sha=env["GITHUB_SHA"], run=env["GITHUB_RUN_ID"],
                  attempt=env["GITHUB_RUN_ATTEMPT"], winner=WINNER, seed=41709, stages={}, phase="prepare",
                  jobStartedAt=env["JORNADA_P5_JOB_STARTED_AT"], jobLimitMinutes=330 if stock2099 else 234, closureMinutes=15)
    save(report,dest)
    try:
        if stock_policy:
            report.update(schema="STOCK_INDEFINIDA_2097_D8_PAIRED20K_V2", admission=admission, phase="derive-policy-only-model")
            save(report,dest)
            subprocess.run(["dotnet","tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll",
                            "stock2097-derive",str(root/"stock2097")],check=True)
            report["derivation"] = json.loads((root/"stock2097/derivation-receipt.json").read_bytes())
            report["configurationRole"] = "PARENT_PARAMETER_PROVENANCE_NOT_CHILD_CERTIFICATION"
            report["experimentalConfigurationSha256"] = report["derivation"]["configurationSha256"]
            report["historicalReferenceRun"] = 49118902397
            report["previousExperimentRun"] = 49462709082
            report["amendment"] = "D8_20261215"
            report["experimentKind"] = "NEW_EXPERIMENT_NOT_RETRY"
            report["inputScope"] = "FROZEN_LOGICAL_CORPUS_B16_ONE_MATERIALIZATION_BYTE_IDENTICAL_BETWEEN_ARMS"
        if stock2099:
            report.update(schema="GOLD_CPF_2099_D8_PAIRED20K_V1", previousExperimentRun=49612417292,
                amendment="FIRST_CPF_2099_20261215", decisionRequired="PO_NO_MERGE_NO_ADOPTION",
                arms={"3":"A_D1_D8", "4":"B_D1_D8_GOLD_PLAN_FIRST_CPF"})
        cuts, proof = runpy.run_path("scripts/incremental-p5-groups.py")["materialize_threshold_contrast"](root)
        save(dict(cuts=cuts,proof=proof),root/"sealed.json")
        report.update(seal=aggregate_digest(proof), expectedPeople=20000, lower="0.05")
        require(time.monotonic()-start < 45*60, "CONTRAST_PREPARATION_WINDOW")
        previous = None
        budget_history = []
        for stage in (3,4):
            require(stage == 3 or report["stages"]["3"]["complete"],"CONTRAST_ADMISSION")
            folder=root/f"stage-{stage}"
            folder.mkdir(mode=0o700)
            report["phase"]=f"stage-{stage}"
            save(report,dest)
            progress = dict(complete=False, quality=[], cuts=[])
            report["stages"][str(stage)] = progress
            def record_cut(i):
                progress["quality"].append(json.loads((folder/f"quality-{i}.json").read_bytes()))
                progress["cuts"] = [json.loads(r) for r in (folder/"aggregate.jsonl").read_text().splitlines()]
                progress["creationMetrics"] = json.loads((folder/"creation-metrics.json").read_bytes())
                save(report,dest)
            def record_phase(i,phase,window):
                report["inFlight"] = dict(stage=stage,cut=i,phase=phase,timing=window)
                progress["resourcesPartial"] = resources.receipt(sum(c["versions"] for c in cuts[:len(progress["cuts"])]))
                save(report,dest)
            def record_diagnostic(diagnostic):
                report.setdefault("processorDiagnostics" if diagnostic.get("schema") == "PROCESSOR_FAILURE_V1"
                                  else "childDiagnostics", []).append(diagnostic)
                save(report,dest)
            with ResourceWindow(root) as resources:
                trajectory(None,folder,stage,prior=previous,custody=root,on_cut=record_cut,on_phase=record_phase,
                           budget_history=budget_history,on_diagnostic=record_diagnostic,stock2097=stock2097 and stage==4,stock2099=stock2099)
            rows = [json.loads(line) for line in (folder/"aggregate.jsonl").read_text().splitlines()]
            require([r["cut"] for r in rows]==list(range(1,17)) and all(set(r)=={"cut","evaluated","lowerPublications","grantConsumed","stockDigests"}
                    and set(r["stockDigests"])=={"versions","origins","gold","facts","index"}
                    and all(len(h)==64 and set(h)<=set("0123456789abcdef") for h in r["stockDigests"].values())
                    and type(r["evaluated"]) is int and r["evaluated"]>=0 and type(r["lowerPublications"]) is int
                    and r["lowerPublications"]>=0 and r["grantConsumed"] is (stage==4 or stock2099) for r in rows),"CONTRAST_RECEIPTS")
            totals = Counter()
            regions = Counter()
            for i in range(1,17):
                private = json.loads((folder/"round-2"/f"threshold-{i}.json").read_bytes())
                for obs in private["observations"]:
                    regions[obs["Region"]]+=1
                    for key in ("CandidatePeople","SecureRecords","ComparedRecords","ScoreableRecords","PeopleWithoutScoreableEvidence"):
                        totals[key]+=obs["Census"][key]
            require(sum(regions.values())==sum(r["evaluated"] for r in rows),"CONTRAST_DENOMINATORS")
            report["stages"][str(stage)]={"complete":True,"cuts":rows,"census":dict(totals),"regions":dict(regions),
                "quality":[json.loads((folder/f"quality-{i}.json").read_bytes()) for i in range(1,17)],
                "creationMetrics":json.loads((folder/"creation-metrics.json").read_bytes()),
                "resources":resources.receipt(sum(c["versions"] for c in cuts))}
            previous=folder
        quality_difference = differences
        creation_difference = differences
        if stock2099:
            from stock2099_receipts import paired_differences
            quality_difference = paired_differences
            creation_difference = lambda a,b: paired_differences(a,b,creation=True)
            report["comparisonScope"] = dict(sharedMetrics="ALL_MEASURES_STRICT_SCHEMA", diagnostics="BOTH_ARMS",
                sparseCounters="rawReasons,r1Reasons,originStates,stock2097", netEffectOnly=True)
        elif stock2097:
            from stock2097_receipts import paired_differences
            quality_difference = paired_differences
            creation_difference = lambda a,b: paired_differences(a,b,creation=True)
            report["comparisonScope"] = dict(sharedMetrics="ALL_COMMON_MEASURES_STRICT_SCHEMA",
                experimentalOnlyDiagnostics=["quality.stock2097", "creationMetrics.stock2097Creations"],
                diagnosticsRetainedIn="stages.4", sparseCounters="rawReasons,r1Reasons,originStates")
        report["differences"] = [dict(cut=i+1, metrics=quality_difference(a,b)) for i,(a,b) in enumerate(
            zip(report["stages"]["3"]["quality"], report["stages"]["4"]["quality"], strict=True))]
        report["creationDifferences"] = [dict(cut=a["cut"], metrics=creation_difference(a["metrics"],b["metrics"]))
            for a,b in zip(report["stages"]["3"]["creationMetrics"],report["stages"]["4"]["creationMetrics"],strict=True)]
        report["phase"]="complete"
        if stock_policy:
            final = [report["stages"][side]["quality"][-1]["pairSafety"]["status"] for side in ("3","4")]
            report["safetyCriteria"] = dict(pairFdrFinal=final, contractErrors=0, resolutionGuardsTriggered=0,
                status="PASS" if final == ["PASS","PASS"] else "NAO_CALCULAVEL")
            report["decisionRequired"] = "PO_AFTER_RESULTS_NO_OPERATIONAL_ACTIVATION"
        if stock2099:
            findings=[]
            for arm in ('3','4'):
                for ordinal,q in enumerate(report['stages'][arm]['quality'],1):
                    seconds=q['timing']['processorObservedSeconds']
                    require(type(seconds)in(int,float) and seconds>=0
                            and q['processorPerformanceOver1200Seconds']==(seconds>1200),
                            'CPF2099_PERFORMANCE_TIMING_MISMATCH')
                    if seconds>1200:findings.append(dict(arm=int(arm),cut=ordinal,seconds=seconds))
            report['performanceAssessment']=dict(observerLimitSeconds=3600,historicalFindingBoundarySeconds=1200,
                findings=findings,status='FINDINGS_PRESENT_NOT_PERFORMANCE_PASS' if findings else
                'OBSERVED_NO_OVER_1200_NOT_CAPACITY_CERTIFICATION')
        report["mandatedSafetyCriteriaEvaluated"] = stock_policy
        report["acceptanceEvaluated"] = False
        report["statisticalCertification"] = False
    except Exception as exc:
        # Only codes from a closed vocabulary may leave custody.
        known = {
            "THRESHOLD_CLOSURE_WINDOW",
            "STOCK2099_EXCLUSIVE_MODE",
            "CPF2099_PERFORMANCE_TIMING_MISMATCH",
            "CPF2099_FROZEN_STATE_DRIFT_STOP",
            "CPF2099_CONFIGURATION_DRIFT",
            "CPF2099_GRANT_UNAVAILABLE",
            "CPF2099_COMPARISON_SCHEMA",
            "ENGINEERING_PERMISSION_INVENTORY",
            "ENGINEERING_CHILD_FAILED",
            "PROCESSOR_POST_COMMIT_EVENT_MISSING",
            "PROCESSOR_INTERNAL_TIMING",
            "PROPAGATION",
            "LOWER_ELIGIBILITY",
            "LOWER_PUBLICATION",
            "NO_POSITIVE_CREATION",
            "STOCK_BEFORE_POLICY_DIFFERENCE",
            "QUEUE_INDEX_RECEIPT",
            "GRANT_CONSUMPTION",
            "SERVING",
            "P5_CONTRAST_SOURCE",
            "P5_CONTRAST_LOGICAL_INPUT",
            "P5_CONTRAST_RECEIPTS",
            "P5_CONTRAST_DENOMINATORS",
            "CONTRAST_SAFE_CLOSURE",
            "P5_CONTRAST_SEAL",
            "P5_CONTRAST_POPULATION",
            "CUT_TIMING_CLOCK",
            "CUT_TIMING_PHASE",
            "CUT_TIMING_BALANCE",
            "P5_STOCK2097_PAIR_FDR_SAFETY_STOP",
            "P5_CONTRAST_METRIC_SCHEMA",
            "STOCK2097_COMPARISON_CREATION_SCOPE",
            "STOCK2097_COMPARISON_CREATION_KINDS",
            "STOCK2097_COMPARISON_GROUPS",
            "STOCK2097_COMPARISON_DIAGNOSTIC_SCOPE",
            "STOCK2097_COMPARISON_REASON_COVERAGE",
            "STOCK2097_COMPARISON_REASON_KEY",
            "STOCK2097_INVALID_COUNT",
            "P5_STOCK2097_SPLIT_CPF_COVERAGE",
            "P5_STOCK2097_SPLIT_ORACLE_COVERAGE",
            "P5_STOCK2097_SPLIT_CREATION_TARGET",
            "P5_STOCK2097_SPLIT_PARTITION",
            "P5_STOCK2097_SPLIT_INDEPENDENT_BALANCE",
        }
        report["failure"] = next((code for code in known if str(exc).split(" ",1)[0] == code),"INSTRUMENT_OR_COVERAGE")
        if report["phase"] in ("stage-3","stage-4"):
            log = root/report["phase"]/"aggregate.jsonl"
            report["completedCuts"] = len(log.read_text().splitlines()) if log.is_file() else 0
        raise
    finally:
        report["elapsedSeconds"]=round(time.monotonic()-start,3)
        save(report,dest)

if __name__=="__main__":
    try:
        main()
    except Exception:
        raise SystemExit("THRESHOLD_CONTRAST_INCOMPLETE") from None
