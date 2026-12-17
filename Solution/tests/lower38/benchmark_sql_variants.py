"""Paired engineering runtime comparison, private prospective inputs, no #38 or A/P5."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
import time

SOLUTION = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(SOLUTION/"scripts"), str(SOLUTION/"tests/lower38")]
from engineering_trajectory import trajectory
from sql_layout import LAYOUTS
from incremental_p5_corpus import _packages, aggregate_digest
from incremental_p5_input_witness import witness
from e2e_http_resources import ResourceWindow


def run(args):
    os.umask(0o077)
    os.chdir(SOLUTION)
    variants = [("reference",args.reference.resolve(),"none","1")] + [
        ("optimized-"+layout,args.optimized.resolve(),layout,"1") for layout in args.layouts]
    frozen_consumers={}
    if args.gold2099_plan:
        from stage_control import freeze_consumers
        for build in {root for _,root,_,_ in variants}:
            frozen_consumers[str(build)]=freeze_consumers(SOLUTION,build)
    if args.include_diagnostics_off:
        variants.append(("diagnostics-off",args.optimized.resolve(),"none","0"))
    # Bind both compiled runtimes before any input is observed.
    pins = {name:{file:hashlib.sha256((root/"Solution/src/Jornada.Linkage.Runner/bin/Release/net10.0"/file).read_bytes()).hexdigest()
                  for file in ("Jornada.Linkage.Runner.dll","Jornada.Operational.Sql.dll")}
            for name,root,layout,trace in variants}
    report = dict(scope="ENGINEERING_B_PAIRED_CONTROL_WINNER_NOT_SCIENTIFIC_ACCEPTANCE", seed=31709,
                  baseline=args.baseline,runtimePins=pins,frozenConsumers=frozen_consumers,
                  plannedPopulations=args.populations,variantOrder=[name for name,_,_,_ in variants],results=[])
    args.output.write_text(json.dumps(report,indent=2))
    for population in args.populations:
        with tempfile.TemporaryDirectory(prefix="sql-paired-31709-",dir=args.private_root) as name:
            root=Path(name);inputs=root/"input";inputs.mkdir(mode=0o700)
            if population == 160:
                original=SOLUTION/".local/threshold-control-b/input"
                shutil.copytree(original/"packages",inputs/"packages")
                sealed=json.loads((original/"sealed.json").read_bytes())
                sealed.update(scope="ENGINEERING_B_SQL_GROWTH",seed=31709,people=160)
            else:
                source=runpy.run_path("scripts/e2e-http-cohort-driver.py")["generate_waves"](inputs,31709,people=population)
                fixture=inputs/"fixture"
                runpy.run_path("scripts/v9_prepare_cadastral_corpus.py")["materialize"](source,fixture)
                cuts=_packages(fixture,inputs/"packages",31709,population,population//2)
                proofs=[witness(fixture,population//2,offset=offset) for offset in (0,population//2)]
                sealed=dict(scope="ENGINEERING_B_SQL_GROWTH",seed=31709,people=population,cuts=cuts,
                            proof=dict(proofs=proofs,orderedPackages=[cut["sha"] for cut in cuts]))
            (inputs/"sealed.json").write_text(json.dumps(sealed))
            sample=dict(population=population,sealedInputSha256=hashlib.sha256((inputs/"sealed.json").read_bytes()).hexdigest(),arms=[])
            report["results"].append(sample)
            reference=[]
            for variant,build,layout,trace in variants:
                previous=None
                for stage in (3,4):
                    out=root/f"{variant}-{stage}";out.mkdir(mode=0o700)
                    # Audit is proof work, separate from speed measurements.
                    audit = args.candidate_audit=="small" and population==160 and variant!="reference"
                    os.environ["JORNADA_ENGINEERING_SQL_AUDIT"]="1" if audit else "0"
                    os.environ["JORNADA_ENGINEERING_DIAGNOSTICS"]=trace
                    if args.gold2099_plan:
                        os.environ["JORNADA_ENGINEERING_GOLD2099"] = "false" if variant=="reference" else "true"
                    started=time.monotonic()
                    def progress(cut):
                        report["progress"] = dict(population=population,variant=variant,stage=stage,cut=cut,
                            elapsedSeconds=time.monotonic()-started,
                            quality=json.loads((out/f"quality-{cut}.json").read_bytes()))
                        args.output.write_text(json.dumps(report,indent=2))
                    try:
                        with ResourceWindow(root) as resources:
                            trajectory(build,out,stage,prior=previous,combined_check=True,
                                       profile_input=inputs,on_cut=progress,profile_layout=layout)
                    except Exception as exc:
                        report["failure"] = dict(population=population,variant=variant,stage=stage,
                            elapsedSeconds=time.monotonic()-started,
                            code=str(exc).split(" ",1)[0] if str(exc).startswith("ENGINEERING_") else "LOCAL_INSTRUMENT_FAILURE")
                        error=out/"round-2/error.private"
                        if error.exists():
                            # Keep private diagnostics locally; never upload the
                            # raw error, connection strings or synthetic inputs.
                            shutil.copyfile(error,args.output.with_suffix(".failure.private"))
                            report["failure"]["privateDiagnosticPreserved"]=True
                        args.output.write_text(json.dumps(report,indent=2))
                        raise
                    quality=[json.loads((out/f"quality-{cut}.json").read_bytes()) for cut in range(1,17)]
                    aggregate=[json.loads(line) for line in (out/"aggregate.jsonl").read_text().splitlines()]
                    decisions=[(out/f"decisions-{cut}.private.json").read_bytes() for cut in range(1,17)]
                    creations=json.loads((out/"creation-metrics.json").read_bytes())
                    observed=dict(variant=variant,stage=stage,diagnosticsEnabled=trace=="1",elapsedSeconds=time.monotonic()-started,
                        includesCandidateAudit=audit,quality=quality,cuts=aggregate,creationMetrics=creations,
                        childDiagnostics=[json.loads(p.read_bytes()) for p in sorted(out.glob("diagnostic-*.json"))],
                        individualDecisionDigests=[hashlib.sha256(data).hexdigest() for data in decisions],
                        resources=resources.receipt(sum(cut["versions"] for cut in sealed["cuts"])),
                        plans=json.loads((out/"sql-plan-operators.json").read_bytes()),
                        sqlCompilation=json.loads((out/"sql-compilation.json").read_bytes()),
                        physicalLayoutSetup=json.loads((out/"physical-layout-setup.json").read_bytes()),
                        physicalLayoutAudit=json.loads((out/"physical-layout-audit.json").read_bytes()))
                    sample["arms"].append(observed)
                    observed["equivalenceStatus"] = "REFERENCE" if variant=="reference" else "PENDING"
                    args.output.write_text(json.dumps(report,indent=2))
                    if variant=="reference":
                        reference.append((aggregate,decisions,creations,quality))
                    else:
                        expected=reference[stage-3]
                        if aggregate!=expected[0] or creations!=expected[2]:
                            raise ValueError("ENGINEERING_PAIRED_STOCK_OR_METRIC_DIFFERENCE")
                        from compare_engineering_decisions import diagnose,equivalent
                        observed["literalDecisionEquality"] = decisions==expected[1]
                        if not observed["literalDecisionEquality"]:
                            observed["decisionDifferences"] = diagnose(expected[1],decisions)
                        # Validate census and ranking witnesses even when their
                        # serialized bytes happen to match between variants.
                        if not equivalent(expected[1],decisions):
                            observed["equivalenceStatus"] = "INDIVIDUAL_DIFFERENCE_REQUIRES_DIAGNOSIS"
                            report["failure"] = dict(code="ENGINEERING_PAIRED_INDIVIDUAL_DECISION_DIFFERENCE",population=population,stage=stage)
                            args.output.write_text(json.dumps(report,indent=2))
                            raise ValueError("ENGINEERING_PAIRED_INDIVIDUAL_DECISION_DIFFERENCE")
                        observed["approvedExactTieEquivalence"] = not observed["literalDecisionEquality"]
                        def semantics(row):
                            return {key:value for key,value in row.items() if key not in
                                {"timing","historicalTimingWindowSeconds","processorInternal","sqlProfile",
                                 "observerMilliseconds","candidateReadAuditObservations"}}
                        if [semantics(q) for q in quality]!=[semantics(q) for q in expected[3]]:
                            raise ValueError("ENGINEERING_PAIRED_QUALITY_DIFFERENCE")
                        observed["equivalentToReference"]=True
                        observed["equivalenceStatus"]="EQUIVALENT"
                    args.output.write_text(json.dumps(report,indent=2))
                    print(f"PAIRED_COMPLETE population={population} variant={variant} stage={stage}",flush=True)
                    previous=out
            sample["complete"]=True
            args.output.write_text(json.dumps(report,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--include-diagnostics-off",action="store_true")
    parser.add_argument("--gold2099-plan",action="store_true")
    parser.add_argument("--candidate-audit",choices=("small","none"),default="small")
    parser.add_argument("--baseline",default="949eb43395f7f77da7f7b0d76fcb269adb8caeb7")
    parser.add_argument("--reference",type=Path,required=True)
    parser.add_argument("--optimized",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--private-root",type=Path,default=Path("/tmp"))
    parser.add_argument("--populations",type=int,nargs="+",default=[160,1000,4000])
    parser.add_argument("--layouts",nargs="+",choices=LAYOUTS,default=['none'])
    args=parser.parse_args()
    if not args.private_root.is_dir(): raise ValueError("ENGINEERING_PRIVATE_STORAGE_REQUIRED")
    if len(set(args.layouts))!=len(args.layouts): raise ValueError("ENGINEERING_LAYOUT_SCOPE")
    if not args.populations or any(n not in (160,1000,4000,8000) for n in args.populations):
        raise ValueError("ENGINEERING_PROFILE_POPULATION")
    if args.gold2099_plan and (args.layouts!=['none'] or args.include_diagnostics_off):
        raise ValueError("GOLD2099_PHYSICAL_PLAN_ONLY")
    run(args)
