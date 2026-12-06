"""Switch between two isolated measurement states within the job's one private custody directory."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from incremental_order_census import ORDERS, require
from incremental_p3_baseline import load_reference
from incremental_p3_causal import classify_rows
from v9_corpus_parity import compare_waves, file_digest

# Immutable reference inputs, winner selection and control files stay outside the two state directories.
STATE = ("fixture", "cohort-input.json", "catalog.sql", "wave-preflight-receipt.json", "schema.log",
         "round-1", "round-2", "round-3")
P1 = "a3f2e8eca9578483bcf699ac943846e4881c6e44"


CANDIDATE = "de571d975db03c079e0514f207a1e9d3a5dace9d"
CANDIDATE_REFERENCE = Path(__file__).with_name("incremental-p3-causal-baseline.json")
CANDIDATE_DIGEST = "4d40f4963400ab135af453544a4f5bc20b387d49c06545efa7d526f9d78894de"


def candidate_reference():
    raw = CANDIDATE_REFERENCE.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == CANDIDATE_DIGEST, "CAUSAL_CANDIDATE_BASELINE")
    record = json.loads(raw)
    require(record["sha"] == CANDIDATE and record["run"] == "47480324632" and record["attempt"] == 1
            and re.fullmatch(r"sha256:[a-f0-9]{64}", record["artifactDigest"])
            and record["orders"].keys() == ORDERS.keys(), "CAUSAL_CANDIDATE_ORIGIN")
    reference = load_reference()
    for order, cuts in record["orders"].items():
        require(len(cuts) == 8, "CAUSAL_CANDIDATE_CUTS")
        for ordinal, cut in enumerate(cuts, 1):
            require(cut.keys() == reference[order, ordinal]["sha256"].keys()
                    and all(re.fullmatch(r"[0-9a-f]{64}", h) for h in cut.values()), "CAUSAL_CANDIDATE_COMPONENTS")
    return record


def verify_current_link_reference(rounds):
    reference = candidate_reference()["orders"]
    require([r["plan"]["order"] for r in rounds] == list("ABC"), "CURRENT_LINK_REFERENCE_ORDERS")
    for result in rounds:
        order = result["plan"]["order"]
        cuts = result["cuts"]
        require([c["ordinal"] for c in cuts] == list(range(1, 9)), "CURRENT_LINK_REFERENCE_CUTS")
        for cut, expected in zip(cuts, reference[order]):
            require(cut.get("currentLinkOracleVerified") is True and
                    cut["individual"]["componentSha256"] == expected, "CURRENT_LINK_REFERENCE_DIGEST")


def material(root):
    # The eight ZIPs, the corresponding sidecars and all logical source fields of both versions are sealed.
    parity = compare_waves(root / "fixture-v1", root / "fixture")
    files = sorted((root / "selection").rglob("*"))
    require(not any(p.is_symlink() for p in files), "CAUSAL_MODEL_PATH")
    winner = {str(p.relative_to(root / "selection")): file_digest(p) for p in files if p.is_file()}
    require("selection.json" in winner and "winner-pin-receipt.json" in winner, "CAUSAL_MODEL")
    return dict(parity=parity, winner=winner, inputs=file_digest(root / "cohort-input-v1.json"))


def switch(root, order, outgoing, incoming, *, incomplete=False):
    stored = root / "causal-state"
    previous, following = stored / outgoing, stored / incoming
    receipt = Path(os.environ["RUNNER_TEMP"]) / f"v9-incremental-order-{order}.json"
    marker = stored / "active"
    require(marker.read_text() == outgoing and not marker.is_symlink(), "CAUSAL_ACTIVE_VARIANT")
    require((receipt.is_file() or (incomplete and outgoing == "P1")) and not receipt.is_symlink(), "CAUSAL_RECEIPT")
    marker.write_text("SWITCHING")
    for item in (*STATE, receipt.name):
        active = receipt if item == receipt.name else root / item
        require(not active.is_symlink() and not (previous / item).exists() and not (following / item).is_symlink(),
                "CAUSAL_STATE_COLLISION")
        if active.exists():
            active.rename(previous / item)
        if (following / item).exists():
            (following / item).rename(active)
    marker.write_text(incoming)


def prepare_fixture(root):
    require(not (root / "fixture").exists(), "CAUSAL_FRESH_FIXTURE")
    original = root / "fixture-v1"
    shutil.copytree(original, root / "fixture")
    subprocess.run([sys.executable, "scripts/e2e-http-cohort-preflight.py", root / "fixture",
                    root / "cohort-input.json"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    get = lambda p: json.loads((root / p).read_bytes())
    require(get("cohort-input.json") == get("cohort-input-v1.json"), "CAUSAL_P1_INPUT")
    import runpy
    runpy.run_path("scripts/v9-phase4-scale.py")["preflight_inputs"](root / "fixture", "http-cohort-10k", 10000, 355, "clean")
    shutil.copyfile(root / "fixture/delivery-preflight-receipt.json", root / "wave-preflight-receipt.json")


def verify_admissions(order, sealed_packages, reference, optimized):
    require(len(sealed_packages) == 8 and order in ORDERS, "CAUSAL_SEALED_PACKAGES")
    by_slot = {(p["wave"], p["manager"]): p for p in sealed_packages}
    sequence = [(wave, manager) for wave in (1, 2) for manager in ORDERS[order][wave-1]]
    require(set(by_slot) == {(f"wave-{w:02d}", m) for w, m in sequence}, "CAUSAL_SEALED_PACKAGES")
    for key, physical in (("zipV1Sha256", reference), ("zipV2Sha256", optimized)):
        require(len(physical) == 8 and all(
            (p["wave"], p["manager"]) == (w, m) and p["zipSha256"].lower() == by_slot[f"wave-{w:02d}", m][key].lower()
            for p, (w, m) in zip(physical, sequence)), "CAUSAL_PHYSICAL_PACKAGES")


def compare_order(root, order):
    number = list(ORDERS).index(order) + 1
    candidate = root / "causal-state/P3"
    observed = candidate_reference()
    expected = load_reference()
    states = [json.loads((p / f"round-{number}/order.json").read_bytes()) for p in (root, candidate)]
    admissions = []
    selected = os.environ.get("JORNADA_P3_TARGET_ORDER", "none")
    require(selected in ("none", order), "CAUSAL_TARGET_ORDER")
    round_numbers = [number] if selected == order else range(1, number + 1)
    for n in round_numbers:
        for path in (root, candidate):
            prior = json.loads((path / f"round-{n}/order-plan.json").read_bytes())
            require(prior["order"] == list(ORDERS)[n-1] and prior["sha"] == os.environ["GITHUB_SHA"],
                    "CAUSAL_RUN_BINDING")
            admissions.append(prior["attempt"])
    require(len(set(admissions)) == 2 * len(round_numbers), "CAUSAL_FRESH_DATABASES")
    ref_plan, plan = [s["plan"] for s in states]
    require(ref_plan["attempt"] != plan["attempt"] and (ref_plan["corpus"], ref_plan["truth"], ref_plan["winner"]) ==
            (plan["corpus"], plan["truth"], plan["winner"]), "CAUSAL_PLAN")
    sealed = json.loads((root / "causal-state/seal.json").read_bytes())["parity"]
    verify_admissions(order, sealed["packages"], ref_plan["packages"], plan["packages"])
    explained = set()
    cuts = []
    coverage = []
    for i in range(1, 9):
        paths = [p / f"round-{number}/causal-{i}.json.gz" for p in (root,candidate)]
        physical = [s["cuts"][i-1]["individual"]["componentSha256"] for s in states]
        historical = [expected[order,i]["sha256"], observed["orders"][order][i-1]]
        mismatches = []
        for actual, target in zip(physical, historical):
            require(actual.keys() == target.keys(), "CAUSAL_HISTORICAL_COMPONENTS")
            mismatches.append(sorted(k for k in target if actual[k] != target[k]))
        if selected == order:
            require(not any(mismatches), "CAUSAL_HISTORICAL_REPRODUCTION")
            cached = json.loads((root / f"round-{number}/proof-{i}.json").read_bytes())
            require(cached["traces"] == [file_digest(p) for p in paths], "CAUSAL_TRACE_BINDING")
            comparison = cached["result"]
        else:
            traces = []
            for path in paths:
                with gzip.open(path, "rt", encoding="utf-8") as stream:
                    traces.append(json.load(stream))
            require(all(t["order"] == order and t["cut"] == i for t in traces), "CAUSAL_TRACE_BINDING")
            comparison = classify_rows(*traces, *physical, explained)
        coverage.append(dict(cut=i, **comparison["coverage"]))
        # P1 has no Serving/API stage. Only counters and durations from its
        # authenticated physical receipt can leave the reference directory.
        reference_cut = states[0]["cuts"][i-1]
        metrics = {stage:{key:reference_cut[stage][key] for key in ("elapsedMs","rssBytes","diskBytes","samples")}
                   for stage in ("http","processor","linkage")}
        require(all(type(v) in (int,float) and v > 0 for group in metrics.values() for v in group.values()),
                "CAUSAL_REFERENCE_METRICS")
        cuts.append(dict(comparison, referenceMetrics=metrics, referenceBaselineDifferences=mismatches[0], candidateBaselineDifferences=mismatches[1]))
    return dict(reference=P1, measuredCandidate=observed["sha"], historicalRun=observed["run"],
                order=order, paired=True, acceptanceEvaluated=False, cuts=cuts, coverage=coverage,
                historicalReproduction=all(not (c["referenceBaselineDifferences"] or c["candidateBaselineDifferences"])
                                           for c in cuts))


def main(mode, order):
    root = Path(os.environ["JORNADA_V9_E2E_PRIVATE_ROOT"])
    temp = Path(os.environ["RUNNER_TEMP"])
    require(os.environ.get("JORNADA_P3_CAUSAL") == "true" and os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
            and os.environ.get("GITHUB_REF_PROTECTED") == "true" and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
            and root.resolve() == root and root.parent == temp and root.name.startswith("winner38.")
            and root.is_dir() and order in ORDERS, "CAUSAL_CUSTODY")
    state = root / "causal-state"
    target = os.environ.get("JORNADA_P3_TARGET_ORDER", "none")
    require(target in ("none", order), "CAUSAL_TARGET_ORDER")
    fresh = (target == order or order == "A")
    if mode == "seal" and fresh:
        candidate_reference()
        state.mkdir(mode=0o700)
        for side in ("P1", "P3"):
            (state / side).mkdir(mode=0o700)
        (state / "seal.json").write_text(json.dumps(material(root)))
        (state / "active").write_text("P3")
    elif mode == "fixture" and fresh:
        prepare_fixture(root)
    elif mode == "reference":
        require(json.loads((state / "seal.json").read_bytes()) == material(root), "CAUSAL_SEAL")
        switch(root, order, "P3", "P1")
    elif mode == "recover":
        marker = state / "active"
        if marker.is_file() and marker.read_text() == "P1":
            switch(root, order, "P1", "P3", incomplete=True)
    elif mode == "compare":
        diagnosis = compare_order(root, order)
        switch(root, order, "P1", "P3")
        require(json.loads((state / "seal.json").read_bytes()) == material(root), "CAUSAL_SEAL")
        folder = root / ("round-" + str(list(ORDERS).index(order) + 1))
        for i, comparison in enumerate(diagnosis["cuts"], 1):
            path = folder / f"aggregate-cut-{i}.json"
            cut = json.loads(path.read_bytes())
            require(cut["ordinal"] == i, "CAUSAL_CUT_BINDING")
            path.write_text(json.dumps(dict(cut, pairedDiagnosis=comparison), allow_nan=False))
        for path in (folder / "order.json",
                     temp / f"v9-incremental-order-{order}.json"):
            data = json.loads(path.read_bytes())
            require(data["plan"]["order"] == order, "CAUSAL_RECEIPT_ORDER")
            path.write_text(json.dumps(dict(data, pairedCausality=diagnosis), allow_nan=False))
        if target == order:
            import runpy
            monitored = json.loads((folder / "order.json").read_bytes())
            changed = json.loads((folder / "affected-private.json").read_bytes())
            runpy.run_path(str(Path(__file__).with_name("v9-incremental-orders.py")))["validate_order"](
                monitored, changed, load_reference())
            summary = dict(schema="P3_TARGET_ORDER_V2", sha=os.environ["GITHUB_SHA"],
                           run=os.environ["GITHUB_RUN_ID"], attempt=os.environ["GITHUB_RUN_ATTEMPT"],
                           order=order, acceptanceEvaluated=False, result=monitored)
            target_path = temp / f"p3-target-{order}.json"
            with target_path.open("x") as out:
                json.dump(summary, out, separators=(",", ":"), allow_nan=False)
            for variant in ("P1", "P3"):
                progress = json.loads((temp / f"p3-progress-{order}-{variant}.json").read_bytes())
                require((progress["sha"], progress["run"], progress["attempt"], progress["order"], progress["variant"]) ==
                        (summary["sha"], summary["run"], summary["attempt"], order, variant)
                        and [row["cut"] for row in progress["cuts"]] == list(range(1, 9))
                        and all(row["matchingComponents"] == 7 and not row["differentComponents"] for row in progress["cuts"]),
                        "CAUSAL_PROGRESS_BINDING")
            require(all(c["p3Comparison"]["sourceFdrWithinLimit"] for c in monitored["cuts"]), "CAUSAL_SOURCE_FDR")
            from incremental_p3_retrieval import order_disposition
            order_disposition(diagnosis["coverage"], diagnosis["cuts"], monitored["cuts"])
        require(diagnosis["historicalReproduction"], "CAUSAL_HISTORICAL_REPRODUCTION")
    else:
        require(False, "CAUSAL_MODE")


def public_error(error):
    # KeyError, paths, subprocess output and invalid JSON can contain a private source value.
    text = str(error)
    return text if isinstance(error, ValueError) and re.fullmatch(r"INCREMENTAL_ORDER_CAUSAL_[A-Z0-9_]+", text) else "INCREMENTAL_P3_PRIVATE_COMPARISON_FAILED"


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except Exception as exc:
        raise SystemExit(public_error(exc)) from None
