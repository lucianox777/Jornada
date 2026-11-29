#!/usr/bin/env python3
"""Compare preserved 10k evidence to one measured optimized4k; never start a Runner."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OPERATIONAL = "fe839cf8aba7a98bab0620c3ec061b2298dffd47"
SEED = 85229684
TEN = ROOT / "docs/evidence/V9_Fase_A_46301008353/v9-vigencia-d-public.json"
DIGEST = "5f91baf28e534111376e7ae45206b2653e3b58904bd8b7ed3e2a861ad5720115"
spec = importlib.util.spec_from_file_location("curve", ROOT / "scripts/v9-publication-scale-curve.py")
curve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(curve)


def require(ok):
    if not ok:
        raise ValueError("COHORT_REFERENCE_EVIDENCE_INVALID")


def count(n):
    require(type(n) is int and n >= 0)
    return n


def compare_count(ten, four):
    lhs, rhs = count(ten)*10, count(four)*34
    return dict(observed10k=ten, reference4k=four, lhs=lhs, rhs=rhs, passGate=lhs <= rhs)


def compare_density(ten, four, s10, g10, s4, g4):
    require(all(count(n) > 0 for n in (s10,g10,s4,g4)))
    lhs, rhs = count(ten)*s4*g4, count(four)*s10*g10
    return dict(observed10k=ten, reference4k=four, lhs=lhs, rhs=rhs, passGate=lhs <= rhs)


def preserved():
    raw = TEN.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == DIGEST)
    return json.loads(raw)


def assess(diagnostic, membership, extra):
    ten = preserved()
    previous = ten["confirmation"]
    require(diagnostic["schema"] == "V9_DEV_FULL_SCALE_DIAGNOSTIC_V1"
            and diagnostic["commit"] == ten["commit"] == OPERATIONAL
            and diagnostic["winnerSha256"] == curve.WINNER and diagnostic["profile"] == "optimized4k"
            and diagnostic["seed"] == SEED and diagnostic["population"] == 4000
            and diagnostic["fullCompleted"] is True and diagnostic["independentMembershipVerified"] is True
            and diagnostic["scientificTest"] is False and diagnostic["activation"] is False
            and membership["schema"] == "V9_E2E_1K_MEMBERSHIP_ORACLE_V1" and membership["status"] == "PASS"
            and all(membership[key] is True for key in ("actualConsumedSilverEdgesVerified",
                "actualConsumedScoresVerified","actualConsumedGroupsVerified","actualGoldRecordScoresVerified",
                "independentR1DecisionVerified","silverSqlReplayEqual","silverDirectionalReplayVerified",
                "independentScoreOracleVerified","frozenGroupReplayEqual")))
    evidence = diagnostic["candidatePassEvidence"]
    trace = diagnostic["qualityTrace"]
    s4, g4 = evidence["sourceEligible"], evidence["resolvedReferences"]
    require(s4 == diagnostic["eligible"] == membership["observations"] == 8214
            and g4 == trace["preFullReferencesWithResolvedVersions"])
    composition = trace["candidateIncidences"]
    require(set(composition) >= {"ownBase","foreignBase"}
            and all(count(n) == 0 for k,n in composition.items() if k not in {"ownBase","foreignBase"})
            and sum(count(n) for n in composition.values()) == evidence["incidences"] == membership["candidatePeople"])
    candidates10 = previous["candidatePeople"]
    passes10 = {r["passId"]:r["foreign10k"] for r in candidates10["inclusivePasses"]}
    require(set(evidence["passFields"]) == set(passes10))
    inclusive = {}
    for row in evidence["inclusive"]:
        key = (row["base"],row["passId"])
        require(key not in inclusive and key[0] in {"ownBase","foreignBase"} and key[1] in passes10)
        inclusive[key] = count(row["count"])
    checked4 = {k:membership[k] for k in ("goldRecordScores","silverEdges","silverDirectionsCompared")}
    require(checked4["silverDirectionsCompared"] == 2*count(checked4["silverEdges"])
            and checked4["goldRecordScores"] == membership["secureRecords"])
    checked4["instanceBatchRequests"] = curve.full10k_instance_batch_requests(extra)
    counters = {k:compare_count(previous["counters"][k]["observed10k"], v) for k,v in checked4.items()}
    s10,g10 = (candidates10["observed10k"][key] for key in ("S","G"))
    own = compare_count(candidates10["ownBase"]["observed10k"],composition["ownBase"])
    union = compare_density(candidates10["union"]["foreign10k"],composition["foreignBase"],s10,g10,s4,g4)
    passes = {k:compare_density(v,inclusive.get(("foreignBase",k),0),s10,g10,s4,g4) for k,v in passes10.items()}
    verdict = "PASS"
    if not all(v["passGate"] for v in (*counters.values(), own, union)):
        verdict = "FAIL_REOPEN_CURVE"
    elif not all(v["passGate"] for v in passes.values()):
        verdict = "ESCALATED_DENSITY_INCREASE"
    return dict(observedRun10k=ten["actionsRun"], operationalCommit=OPERATIONAL,
                methodologicalRevisionAfter10k=True, historicalStatus=ten["status"],
                historicalCandidateStatus=candidates10["status"], originalReceiptSha256=DIGEST,
                cohortScaleStatus=verdict, originalIdentity10k=previous["identity"], identityCensusStatus4k=diagnostic["identityCensusStatus"],
                denominators=dict(S4=s4,G4=g4,S10=s10,G10=g10), counters=counters,
                ownBase=own,foreignUnion=union,inclusiveForeignPasses=passes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    diag, member, _, extra = curve.load_full10k_evidence(args.evidence)
    result = assess(diag,member,extra)
    print(json.dumps(result,sort_keys=True,allow_nan=False))
