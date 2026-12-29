#!/usr/bin/env python3
"""Prospective group diagnostics inside the existing protected custody job."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import time

from incremental_p5_corpus import _packages, aggregate_digest, prepare, prepare_two_small_groups, RUNTIME, WINNER
from incremental_p5_diagnostic import analyze, publication_digests
from incremental_p5_group_diagnostic import GroupDiagnostic
from incremental_p5_input_witness import witness
from incremental_p5_measure import require, save


def materialize(root, small, *, engineering_key=None, blocks=2, decades=False):
    require(not decades or blocks in (4,10) and not small, "GROUP_BLOCKS")
    require(blocks == 2 or (blocks == 4 or blocks == 10 and decades) and not small, "GROUP_BLOCKS")
    population, size, seed = (160,80,31709) if small else (100000 if blocks == 10 else 40000,10000,41709)
    source=runpy.run_path("scripts/e2e-http-cohort-driver.py")["generate_waves"](root,seed,people=population,engineering_key=engineering_key,decades=decades)
    return package_waves(root,source,small,blocks,decades,population,size,seed)


def package_waves(root,source,small,blocks,decades,population,size,seed):
    fixture=root/"fixture"
    runpy.run_path("scripts/v9_prepare_cadastral_corpus.py")["materialize"](source,fixture)
    all_packages=root/"all-packages"
    plan=prepare_two_small_groups(fixture,all_packages) if small else _packages(fixture,all_packages,seed,population,size) if blocks == 10 else prepare(fixture,all_packages,seed)
    cuts=plan[:8*blocks]
    proofs=[witness(fixture,size,offset=offset) for offset in range(0,size*blocks,size)]
    packages=root/"packages"
    packages.mkdir(mode=0o700)
    for c,p in zip(cuts,[d for proof in proofs for d in proof["deliveries"]],strict=True):
        require((c["manager"],c["wave"],c["versions"])==(p["manager"],p["wave"],p["versions"]), "GROUP_PLAN")
        (all_packages/c["file"]).rename(packages/c["file"])
    fields=("ordinal","manager","wave","versions","profile","stock","completePeople")
    profile=aggregate_digest([{k:c[k] for k in fields} for c in cuts[:16]])
    if blocks == 10:
        require(len(cuts)==80 and all(p["truth"]=="7de7dc688f6b4d4366621317bb0978fb7d55583e7f622584d0db4e758c5d0af3"
            and p["sourceFiles"]=={"observacoes.csv":"63277e36c1f9ee918fe338cdcb497ccdb605767e083878af1663687ae73663f2",
                "pessoas_verdade.csv":"bfb254a32362520b9dbaf80f5c8f5fa19a26d3922e4080330ba2ddd0d7960ab1"} for p in proofs),"DECADES_PROFILE")
    elif decades:
        require(profile=="a19bd8cdaada6d1a580734758ce67aeb5b49a0243366c7eb8941b275f3f3628f"
                and proofs[0]["truth"]=="c7d215c54dd96955ce876d35b5c8135a9c9023cf804adf95004f35c61b163aa6"
                and proofs[0]["sourceFiles"]=={'observacoes.csv': '874b682464eb55d33da030ac97e7c1b09d52c32daf1a57925ada7f9e8304f9f9', 'pessoas_verdade.csv': '91a174ce1f1052d06b02a2b37c4185c2fc3fa1f6dd075fa273326c0e2321b4e3'}
                and aggregate_digest([d["content"] for d in proofs[0]["deliveries"]])=="5432be13301133d4f9d5115061f4df28236cf400fa1821ebe3e0e1ed6c503bee","DECADES_PROFILE")
    elif not small:
        require(profile=="fc05ad3239f424a289f796d3169f02a4b11bbabf0334abb2311825153234cc03"
                and proofs[0]["truth"]=="2b195ea48dc06f080d604b6f28814e80b2ea4f66ac0d2e8deabc3dc1bea9582e"
                and proofs[0]["sourceFiles"]=={"observacoes.csv":"8af1227454dcec9c95954bceb85b90fbdeb0a975096c96efe7d0bc9c8dcdf2f9",
                    "pessoas_verdade.csv":"b2972295c41dc7733eec151188ed34c2a59d4daf4f4d07686bc307464d659b6d"}
                and aggregate_digest([d["content"] for d in proofs[0]["deliveries"]])=="1b5ca42db4ed0f92a51b94f59c03cae3cae1727accdc9269055b1f7a7a0d4e8c","HISTORICAL_PROFILE")
    return cuts,dict(proofs=proofs,planProfile=profile,orderedPackages=[c["sha"] for c in cuts])


def materialize_threshold_contrast(root):
    """Private B1–B16 inputs for both arms of the prospective 20k comparison."""
    import hashlib
    from decimal import Decimal

    contract = Path(__file__).resolve().parents[1] / "docs/evidence/V9_Limiar_Inferior_38/calibrator-thresholds-v1.json"
    raw = contract.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == "091f48097072fd396a9c66f1acce08a5554cfb3e53ab2fb8e9d9706ee7358cb0",
            "CONTRAST_CONFIGURATION")
    configuration = json.loads(raw, parse_float=Decimal)
    require(configuration["winnerSha256"] == WINNER and configuration["parameters"]["lower"] == Decimal("0.05"),
            "CONTRAST_THRESHOLD")
    cuts, seal = materialize(root, False)
    verify_threshold_population(cuts, seal)
    return cuts, seal


def verify_threshold_population(cuts, seal):
    require([cut["ordinal"] for cut in cuts] == list(range(1, 17))
            and [cuts[i]["completePeople"] for i in (7, 15)] == [10000, 20000]
            and [proof["bases"] for proof in seal["proofs"]] == [10000, 10000],
            "CONTRAST_POPULATION")
    require([sum(cut["versions"] for cut in cuts[start:start+8]) for start in (0, 8)]
            == [sum(delivery["versions"] for delivery in proof["deliveries"]) for proof in seal["proofs"]]
            and [cut["sha"] for cut in cuts] == seal["orderedPackages"], "CONTRAST_SEAL")


def run(root, destination, small, sha, started):
    require(subprocess.check_output(["git","rev-parse","HEAD:Solution/src"],text=True).strip()==RUNTIME
            and json.loads((root/"selection/winner-pin-receipt.json").read_bytes())["winnerSha256"]==WINNER,"PINS")
    cuts,seal=materialize(root,small)
    require(len(cuts)==16 and cuts[-1]["completePeople"]==(160 if small else 20000),"GROUP_POPULATION")
    modes=("groups-reference","groups-local") if small else ("groups-hosted",)
    prior=None
    os.environ["JORNADA_LOCAL_ORDER"]="B"
    for mode in modes:
        side=root/mode
        side.mkdir(mode=0o700)
        for name in ("packages","selection"):
            shutil.copytree(root/name,side/name)
        receipt=dict(schema="P5_GROUPS_V1",sha=sha,runtime=RUNTIME,winner=WINNER,seed=31709 if small else 41709,
                     run=os.environ["GITHUB_RUN_ID"],attempt=os.environ["GITHUB_RUN_ATTEMPT"],mode=mode,
                     cuts=[],observedPeople=0,verifiedPeople=0,input=seal,sealSha256=aggregate_digest(seal),
                     acceptanceEvaluated=False,stateDisposition="discard",stop="SEALED",_start=started)
        save(receipt,destination)
        try:
            runpy.run_path("scripts/incremental-local-first-cut.py")["rehearse"](side,pilot=(mode,cuts,receipt,destination,started+(60 if small else 145)*60))
            require(receipt["stop"]=="GROUPS" and len(receipt["cuts"])==16 and receipt["verifiedPeople"]==cuts[-1]["completePeople"],"GROUP_INCOMPLETE")
            if small:
                values=publication_digests(side,cuts)
                if prior is not None:
                    require(values==prior,"GROUP_CAPTURE_INTERFERENCE")
                    receipt["pairedPublicationDigests"]=aggregate_digest(values)
                prior=values
            if mode!="groups-reference":
                study=GroupDiagnostic(cuts)
                receipt["diagnostic"]=analyze(side,cuts,fixture=root/"fixture",group_study=study)
                receipt["groupDiagnostics"]=study.records
                for c,d,g in zip(receipt["cuts"],receipt["diagnostic"],study.records,strict=True):
                    flows=[row["flow"] for row in g["groups"]]
                    require(sum(f["undefined"] for f in flows)==c["census"]["pendingOrigins"]==d["pendingOrigins"]
                            and sum(f["origins"] for f in flows)==d["origins"]
                            and sum(x["count"] for x in g["stableExits"])==d["sameScoredNeighborhood"]-d["sameNeighborhoodStillPending"],"GROUP_RECEIPT_BALANCE")
        except Exception:
            receipt["stop"]="FAILED"
            raise
        finally:
            receipt.pop("_start",None)
            receipt["elapsedSeconds"]=round(time.monotonic()-started,3)
            save(receipt,destination)


if __name__=="__main__":
    os.umask(0o077)
    os.chdir(Path(__file__).resolve().parents[1])
    e=os.environ
    root=Path(e["JORNADA_V9_E2E_PRIVATE_ROOT"])
    sha=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    order=e["JORNADA_P3_TARGET_ORDER"]
    require(e["GITHUB_ACTIONS"]=="true" and e["GITHUB_REPOSITORY"]=="lucianox777/Jornada" and
            e["GITHUB_REF"]=="refs/heads/master" and e["GITHUB_REF_PROTECTED"]=="true" and
            e["GITHUB_EVENT_NAME"]=="workflow_dispatch" and e["RUNNER_ENVIRONMENT"]=="github-hosted" and
            sha==e["GITHUB_SHA"]==e["GITHUB_WORKFLOW_SHA"] and order in ("p5-grupos-ensaio","p5-grupos-20k") and
            root.resolve()==root and root.parent==Path(e["RUNNER_TEMP"]) and root.name.startswith("winner38."),"GROUP_CUSTODY")
    started=float(e["JORNADA_P5_START"])
    require(0<=time.monotonic()-started<30*60,"PREPARATION_TIME")
    try:
        run(root,root.parent/"p5-groups.json",order=="p5-grupos-ensaio",sha,started)
    except Exception as exc:
        code=str(exc)
        raise SystemExit(code if code.startswith("P5_") and code.replace("_","").isalnum() else "P5_GROUP_DIAGNOSTIC_FAILED") from None
