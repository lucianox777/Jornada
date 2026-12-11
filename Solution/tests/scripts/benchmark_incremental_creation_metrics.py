"""Engineering-only synthetic benchmark. No model, corpus, SQL or publication."""
import argparse
import hashlib
import json
import platform
import statistics
import time

from test_incremental_creation_metrics import HistoricalHistory, StockHistory, panel


def run(bases, repeats, *, optimized_only=False):
    observations = []
    reference_digest = None
    for implementation in ((StockHistory,) if optimized_only else (HistoricalHistory, StockHistory)):
        elapsed = []
        for _ in range(repeats):
            history = panel(implementation,bases)
            start = time.perf_counter()
            if implementation is StockHistory:
                result = history.creation_metrics_by_cut(16)
            else:
                result = [dict(cut=h,metrics=history.creation_metrics(h)) for h in range(1,17)]
            elapsed.append(time.perf_counter()-start)
            digest = hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            reference_digest = reference_digest or digest
            if digest != reference_digest:
                raise AssertionError("EVALUATOR_SEMANTIC_DIFFERENCE")
        observations.append(dict(implementation=implementation.__name__,seconds=elapsed,
                                 medianSeconds=statistics.median(elapsed),digest=digest))
    return dict(bases=bases,origins=3*bases,horizons=16,implementations=observations)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output",required=True)
    parser.add_argument("--optimized-only",action="store_true",
                        help="Profile evaluator-only large panels without quadratic historical execution")
    args = parser.parse_args()
    report = dict(scope="ENGINEERING_B_SYNTHETIC_NO_MODEL",seed=31709,python=platform.python_version(),
                  platform=platform.platform(),repeats=3,
                  optimizedOnly=args.optimized_only,
                  results=[run(n,3,optimized_only=args.optimized_only) for n in
                           ((10000,20000,40000,100000) if args.optimized_only else (200,400,800,1600))])
    with open(args.output,"w") as stream:
        json.dump(report,stream,indent=2)
    print(json.dumps(report))
