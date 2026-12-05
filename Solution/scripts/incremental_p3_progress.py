"""Sanitized per-cut progress of one P1/P3 order. Raw comparisons stay in custody."""
import gzip
import json
import os
import time
from pathlib import Path
from tempfile import NamedTemporaryFile

from incremental_order_census import ORDERS, require
from v9_corpus_parity import file_digest

COMPONENTS = frozenset(("decisionsByOrigin", "identityPartitions", "pendingVersions", "validity",
                        "publishedEffects", "fusedBases", "splitBases"))


def public_cut(order, variant, ordinal, digests, reference):
    require(order in ORDERS and variant in ("P1", "P3") and type(ordinal) is int and 1 <= ordinal <= 8,
            "CAUSAL_CUT_BINDING")
    require(digests.keys() == reference.keys() == COMPONENTS, "CAUSAL_COMPONENTS")
    return dict(cut=ordinal, matchingComponents=sum(digests[k] == reference[k] for k in COMPONENTS),
                differentComponents=sorted(k for k in COMPONENTS if digests[k] != reference[k]))


def append_cut(folder, run, attempt, sha, order, variant, cut):
    scope = ("P1", "P3", "comparison")
    require(folder.is_dir() and not folder.is_symlink() and order in ORDERS and variant in scope,
            "CAUSAL_PROGRESS_SCOPE")
    path = folder / f"p3-progress-{order}-{variant}.json"
    require(not path.is_symlink(), "CAUSAL_PROGRESS_PATH")
    binding = dict(schema="P3_CAUSAL_PROGRESS_V1", run=run, attempt=attempt, sha=sha,
                   order=order, variant=variant, acceptanceEvaluated=False)
    if path.exists():
        record = json.loads(path.read_bytes())
        require({k: v for k, v in record.items() if k != "cuts"} == binding, "CAUSAL_PROGRESS_BINDING")
        cuts = record["cuts"]
    else:
        cuts = []
    require([row["cut"] for row in cuts] == list(range(1, cut["cut"])), "CAUSAL_PROGRESS_SEQUENCE")
    with NamedTemporaryFile(mode="w", dir=folder, delete=False) as out:
        json.dump(dict(binding, cuts=[*cuts, cut]), out, separators=(",", ":"), allow_nan=False)
    os.replace(out.name, path)


def checkpoint(variant, order, ordinal, digests, root, *, timings):
    from incremental_p3_baseline import load_reference
    from incremental_p3_pair_state import candidate_reference

    if os.environ.get("JORNADA_P3_TARGET_ORDER") != order:
        return
    temp = Path(os.environ["RUNNER_TEMP"])
    require(os.environ.get("JORNADA_P3_CAUSAL") == "true"
            and os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
            and os.environ.get("GITHUB_REF_PROTECTED") == "true"
            and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
            and root.parent == temp.resolve() and root.name.startswith("winner38."), "CAUSAL_PROGRESS_SCOPE")
    reference = (load_reference()[order, ordinal]["sha256"] if variant == "P1" else
                 candidate_reference()["orders"][order][ordinal - 1])
    cut = public_cut(order, variant, ordinal, digests, reference)
    cut["timings"] = timings
    append_cut(temp, os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"], os.environ["GITHUB_SHA"],
               order, variant, cut)
    require(not cut["differentComponents"], "CAUSAL_HISTORICAL_REPRODUCTION")
    if variant == "P1":
        compare_completed_cut(root, order, ordinal)


def compare_completed_cut(root, order, cut):
    from incremental_p3_baseline import load_reference
    from incremental_p3_pair_state import candidate_reference
    from incremental_p3_causal import classify_rows
    started = time.monotonic()
    folder = root / ("round-" + str(list(ORDERS).index(order) + 1))
    other = root / "causal-state/P3" / folder.name
    previous = set()
    if cut > 1:
        entries = json.loads((folder / f"attributions-{cut-1}.json").read_bytes())
        previous.update(tuple(x) if isinstance(x, list) else x for x in entries)
    traces, hashes = [], []
    for side in (folder, other):
        path = side / f"causal-{cut}.json.gz"
        require(path.is_file() and not path.is_symlink(), "CAUSAL_TRACE_BINDING")
        hashes.append(file_digest(path))
        with gzip.open(path,"rt", encoding="utf-8") as stream:
            trace = json.load(stream)
        require(trace["cut"] == cut and trace["order"] == order, "CAUSAL_TRACE_BINDING")
        traces.append(trace)
    chains = []
    result = classify_rows(*traces, load_reference()[order,cut]["sha256"],
                           candidate_reference()["orders"][order][cut-1], previous, private_chains=chains)
    with gzip.open(folder / f"candidate-chains-{cut}.json.gz", "xt", compresslevel=1, encoding="utf-8") as stream:
        json.dump(chains, stream, allow_nan=False)
    from incremental_p3_retrieval import historical_changes
    previous_rows = {}
    if cut > 1:
        with gzip.open(folder / f"row-history-{cut-1}.json.gz", "rt", encoding="utf-8") as stream:
            previous_rows = json.load(stream)
    changed_rows, result["rowHistory"] = historical_changes(traces, previous_rows)
    with gzip.open(folder / f"row-history-{cut}.json.gz", "xt", compresslevel=1, encoding="utf-8") as stream:
        json.dump(changed_rows, stream, allow_nan=False)
    result["comparisonSeconds"] = time.monotonic()-started
    with (folder / f"proof-{cut}.json").open("x") as out:
        json.dump(dict(traces=hashes,result=result), out, allow_nan=False)
    with (folder / f"attributions-{cut}.json").open("x") as out:
        json.dump(list(previous), out, allow_nan=False)
    append_cut(Path(os.environ["RUNNER_TEMP"]), os.environ["GITHUB_RUN_ID"],
               os.environ["GITHUB_RUN_ATTEMPT"], os.environ["GITHUB_SHA"], order, "comparison",
               dict(cut=cut, **result["coverage"]))
