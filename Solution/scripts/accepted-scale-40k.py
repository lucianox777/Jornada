"""Measure the accepted DEV profile in the protected custody job."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

from accepted_scale_metrics import verify_population
from scale_mitigation import build_receipt
from e2e_accepted2099 import CHILD, CONFIGURATION, PARENT, root as custody_root, verify_runtime
from incremental_p5_corpus import aggregate_digest
from incremental_p5_measure import require, save

SOLUTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SOLUTION / "tests/lower38"))
from engineering_trajectory import trajectory

FAILURES = {
    "P5_CONTROL_1931_DIVERGENCE", "P5_DECISION1931_COVERAGE", "P5_DECADES_PROFILE",
    "SCALE_C_READER_PIN", "SCALE_C_BINARY_VARIANT", "SCALE_C_BINARY_DIVERGENCE",
    "ACCEPTED_SCALE_CUT_LIMIT", "ACCEPTED_SCALE_CUSTODY", "ACCEPTED_SCALE_PINS",
    "CONTRAST_SAFE_CLOSURE", "CPF2099_BEST_TIE_APPROVED", "CPF2099_BEST_TIE_WITNESS",
    "CPF2099_GRANT_UNAVAILABLE", "ENGINEERING_CHILD_FAILED", "GRANT_CONSUMPTION",
    "P5_GROUP_PLAN", "P5_HISTORICAL_PROFILE", "P5_SCALE_COUNTER_SCHEMA",
    "P5_SCALE_POPULATION", "P5_SCALE_PREFIX_VERSIONS", "P5_SCALE_LOGICAL_CORPUS", "P5_SCALE_SEAL", "P5_SCALE_CAPACITY", "P5_FUSION1931_PROFILE_BALANCE",
    "P5_SCALE_WAIT_COUNTER_RESET", "P5_SCALE_WAIT_SCHEMA", "PROPAGATION",
    "QUEUE_INDEX_RECEIPT", "SERVING", "STOCK2097_PAIR_FDR_SAFETY_STOP",
    "THRESHOLD_CLOSURE_WINDOW", "FUSION1931_CUT", "P5_FUSION1931_RECEIPT",
    "P5_FUSION1931_DUPLICATE", "P5_FUSION1931_PASS", "P5_FUSION1931_CENSUS", "P5_FUSION1931_TF",
    "P5_FUSION1931_GROUP", "P5_FUSION1931_SEQUENCE", "P5_FUSION1931_VERSIONS",
    "P5_FUSION1931_WITNESSES", "P5_FUSION1931_ORACLE_BALANCE", "P5_FUSION1931_FLOW",
}


LOGICAL_DELIVERIES = (
    "1b5ca42db4ed0f92a51b94f59c03cae3cae1727accdc9269055b1f7a7a0d4e8c",
    "c627554b95fe0e69d43ab75892c980653b56f22b47b6b53890cbc36f80676ba2",
    "ee4266cb4fa2e788674ddabd10ea75b38b0fa13a86b673e61230da180ef7085f",
    "25e0e92e9364b82bb6167ab1a220cb8dfdd440f358e1d61fc3393d0592eab292",
)


DECADE_DELIVERIES = (
    "5432be13301133d4f9d5115061f4df28236cf400fa1821ebe3e0e1ed6c503bee",
    "2fcba2ea2a28dd26c7ebcfe8be564224f5b965f4cdc9591e0102cef3fa24447b",
    "d5b7c4e71a2817fad8d4fc92914264059fc2917b3cc1b65f438b18233b5d4737",
    "e868e63d9e359c3499987d161926cc9b52b013f575b7b2074c7ef22e417581fb",
)

HUNDRED_DELIVERIES = (
    "7accfdcd717e2deba13be26fdfb8fd9c9824b6d08687df0e609c84aa7de45f75",
    "6c32a136020af9a4554ab07cc16317267cc2261a1ea99121ee843097c0ba7691",
    "44c8c15c5166a2fd3481f82549a648423e4db6218be579daaa2b98c10aa1087b",
    "4ef27635e368609aabca635d67fad6519db79badd0c1c2083dffb28563ecb783",
    "ab2d4c4b42b15fe12ccfe3c9694dd3a303045a536b0eb72eaa5f8c180e30c732",
    "25f0f4936185871f5c9e0080f0e3db512f718dcb34016567d2aba05a13d51b21",
    "1ea8323be0ab21904174096e9c66b94d07484980d8a6d8b76817e148fcacebeb",
    "e0a720b5c5d1e259abefb5691144ae97afee93d2fb75819a593df96bc4f8a5e6",
    "f4e13b6a80b156b6c52c93afe79f1e7c1d9d2399f0aa2aa25b77f58ff2b96fb6",
    "76b67b7dc107de6461a723e7346eaa97ba34c6d272d8fcb844c09cd73e54ed1a",
)

def reference_control(ordinal):
    import hashlib
    raw = (SOLUTION / "scripts/decision_control1931.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == "abebba4fc7cf11b813b09889ebc6d64c91980a9e1fe3874a99816de15d26e923", "CONTROL_1931_DIVERGENCE")
    reference = json.loads(raw)
    return dict(zip(reference["fields"], reference["rows"][ordinal-1], strict=True))


def check_control(ordinal, metrics):
    require(all(metrics[k] == v for k,v in reference_control(ordinal).items()),
            "CONTROL_1931_DIVERGENCE")


def main():
    os.umask(0o077)
    os.chdir(SOLUTION)
    env = os.environ
    root = custody_root()
    verify_runtime()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    require(head == env["GITHUB_SHA"] == env["GITHUB_WORKFLOW_SHA"]
            and env["JORNADA_E2E_ACCEPTED_PROFILE_MODE"] == "SCALE40K", "SCALE_DISPATCH")
    start = float(env["JORNADA_P5_START"])
    output = root.parent / "accepted-40k.json"
    receipt = dict(schema="V9_DEV_ACCEPTED_SCALE_40K_V1", sha=head, runtime=subprocess.check_output(
        ["git","rev-parse","HEAD:Solution/src"],text=True).strip(), run=env["GITHUB_RUN_ID"],
        attempt=env["GITHUB_RUN_ATTEMPT"], parent=PARENT, child=CHILD, configuration=CONFIGURATION,
        seed=41709, order="B", expectedBases=40000, phase="prepare", cuts=[], diagnostics=[],
        jobStartedAt=env["JORNADA_P5_JOB_STARTED_AT"], jobLimitMinutes=330, closureMinutes=15,
        complete=False, statisticalCertification=False, stateDisposition="discard", prefixReferenceRun=49837930800)
    from scale_chain1931 import Chain
    chain = Chain(root,receipt) if env.get("SCALE_LANE") else None
    blocks = chain.maximum//8 if chain else 4
    save(receipt,output)
    try:
        profile = env.get("JORNADA_DECISION_PROFILE", "none")
        require(profile in ("none", "control", "decades") and
                (profile == "none" or env["JORNADA_MITIGATION_C"] == "false"), "SCALE_DISPATCH")
        from decision_archive1931 import g4_enabled, g4c_enabled
        g4 = g4_enabled(env)
        g4c = g4c_enabled(env)
        decades = profile == "decades"
        if profile != "none":
            from decision_profile1931 import verify_build
            receipt.update(decisionProfile=profile, observerSha256=verify_build(SOLUTION, g4, g4c, env.get("SCALE_R1")=="true"),
                           prefixReferenceRun=None if decades else 49837930800)
        variant = env.get("JORNADA_MITIGATION_C", "false")
        require(variant in ("true", "false"), "SCALE_DISPATCH")
        receipt["experiment1931"] = build_receipt(SOLUTION, variant == "true")
        if profile == "none" and variant == "false":
            from e2e_accepted2099 import profile_build
            receipt["profile"] = profile_build()
            if receipt["profile"]["g4"]:
                receipt["experiment1931"].update(arm="G4", baseline=51464629765, observationalPairFdr=False)
        if g4c:
            receipt["experiment1931"].update(arm="G4C", baseline=51688739647 if decades else 51688784565,
                                             withoutG4=51543525024 if decades else 51464629765,
                                             observationalPairFdr=False)
        elif g4:
            receipt["experiment1931"].update(arm="G4", baseline=51543525024 if decades else 51464629765,
                                             observationalPairFdr=decades)
        if chain:
            receipt["experiment1931"].update(observationalPairFdr=blocks==10,
                baseline=51688739647 if decades else 51688784565, rule=receipt["blockRule"])
        save(receipt, output)
        require(json.loads((root/"selection/winner-pin-receipt.json").read_bytes())["winnerSha256"] == PARENT,
                "SCALE_PARENT")
        subprocess.run(["dotnet","tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll",
                        "stock2097-derive",str(root/"stock2097")],capture_output=True,check=True)
        if chain and chain.previous:
            sealed=json.loads((root/"sealed.json").read_bytes())
            cuts,proof=sealed["cuts"],sealed["proof"]
            require(receipt["seal"]==aggregate_digest(proof),"CHAIN_SEAL")
        else:
            cuts,proof = runpy.run_path("scripts/incremental-p5-groups.py")["materialize"](root,False,blocks=blocks,decades=decades)
        verify_population(cuts,proof,blocks)
        logical = tuple(aggregate_digest([d["content"] for d in block["deliveries"]]) for block in proof["proofs"])
        require(logical == (HUNDRED_DELIVERIES if blocks==10 else DECADE_DELIVERIES if decades else LOGICAL_DELIVERIES), "SCALE_LOGICAL_CORPUS")
        save(dict(cuts=cuts,proof=proof),root/"sealed.json")
        receipt.update(phase="trajectory", seal=aggregate_digest(proof), prefixLogicalProfile=proof["planProfile"],
                       expectedVersions=sum(c["versions"] for c in cuts), logicalDeliveries=logical,
                       prefixVersions=sum(c["versions"] for c in cuts[:16]))
        if blocks==10:
            require(receipt["expectedVersions"]==233861,"SCALE_PREFIX_VERSIONS")
        else:
            require(receipt["prefixVersions"] == (46636 if decades else 46659) and receipt["expectedVersions"] == (93421 if decades else 93402), "SCALE_PREFIX_VERSIONS")
        save(receipt,output)
        folder = root/"stage-4"
        folder.mkdir(mode=0o700)

        def record_cut(ordinal):
            row = json.loads((folder/f"quality-{ordinal}.json").read_bytes())
            cut = cuts[ordinal-1]
            state = json.loads((folder/"aggregate.jsonl").read_text().splitlines()[-1])
            require(state["cut"] == ordinal and state["grantConsumed"] is True, "SCALE_RECEIPT")
            attribution = row["fusion1931"]
            require(attribution["schema"] == "FUSION1931_V2" and attribution["cut"] == ordinal
                    and attribution["falsePairs"] == row["versionPairs"]["fp"], "FUSION1931_RECEIPT")
            if profile == "control" and g4:
                # 51464629765 reproduced this entire reference. The intervention
                # may change outcomes, never the truth denominator or any guard.
                from g4_outcomes1931 import pair_bounds
                row["controlTruePairs"] = pair_bounds(reference_control(ordinal), row["versionPairs"])
            receipt["cuts"].append(dict(cut=ordinal, group=(ordinal-1)//8+1,
                versions=cut["versions"], admittedBases=cut["stock"], completeBases=cut["completePeople"],
                quality=row, publication=state))
            if chain and chain.lane=="parity":
                from scale_parity1931 import compare
                mismatch=compare(receipt["cuts"][-1],root.parent/"decisions-1931"/f"cut-{ordinal:02d}.json.gz")
                receipt["parity"].append(dict(cut=ordinal,differences=mismatch))
                if mismatch:
                    print("CHAIN_PARITY_DIVERGENCE",ordinal,mismatch,flush=True)
                require(not mismatch,"CHAIN_PARITY_DIVERGENCE")
            receipt.pop("inFlight",None)
            save(receipt,output)

            if profile == "control" and not g4:
                check_control(ordinal, row["versionPairs"])
            if profile != "none":
                require(row["decision1931"]["cut"] == ordinal, "DECISION1931_COVERAGE")

        def record_phase(ordinal,phase,timing):
            receipt["inFlight"] = dict(cut=ordinal,phase=phase,timing=timing)
            save(receipt,output)

        def record_diagnostic(diagnostic):
            receipt["diagnostics"].append(diagnostic)
            save(receipt,output)

        trajectory(None,folder,4,custody=root,stock2099=True,on_cut=record_cut,
                   on_phase=record_phase,on_diagnostic=record_diagnostic,chain=chain)
        if chain:
            require(len(receipt["cuts"])==chain.last,"CHAIN_LENGTH")
            chain.receipt["blocks"][-1]["secondsBeforeSeal"]=time.monotonic()-start
            if chain.last < chain.maximum:
                chain.seal()
                return
            if chain.lane=="parity":
                require(receipt["parity"]==[dict(cut=i,differences=[]) for i in range(1,33)],"CHAIN_PARITY_DIVERGENCE")
        require(len(receipt["cuts"]) == blocks*8 and receipt["cuts"][-1]["completeBases"] == blocks*10000,
                "SCALE_COMPLETE")
        receipt.update(complete=True, phase="complete")
    except Exception as exc:
        code = str(exc).split(" ",1)[0]
        receipt["failure"] = code if code in FAILURES or code.startswith("P5_CHAIN_") else "INSTRUMENT_OR_COVERAGE"
        raise SystemExit("ACCEPTED_SCALE_40K_INCOMPLETE") from None
    finally:
        receipt["elapsedSeconds"] = time.monotonic()-start
        save(receipt,output)


if __name__ == "__main__":
    main()
