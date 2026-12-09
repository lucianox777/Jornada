"""Build one private, prepublication witness from the frozen scorer's actual records."""
from collections import defaultdict
from decimal import Decimal
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_p3_retrieval import reconcile
from incremental_p5_corpus import WINNER, aggregate_digest


def witness(snapshot, ranking):
    frames = reconcile(snapshot, ranking)
    eligible = {row["id"]: bool(row["passes"]) for row in snapshot["sources"]}
    records = defaultdict(dict)
    for row in ranking["gold"]:
        key = row["person"], row["record"]
        evidence = records[row["source"]]
        if key in evidence:
            raise ValueError("LOWER38_DUPLICATE_RECORD")
        posterior, odds = row["posterior"], row["odds"]
        if (posterior is None) != (odds is None):
            raise ValueError("LOWER38_INCOMPLETE_SCORE")
        if posterior is not None and not (Decimal(odds).is_finite() and 0 <= Decimal(posterior) <= 1):
            raise ValueError("LOWER38_INVALID_SCORE")
        evidence[key] = posterior, odds
    rows = []
    for source, frame in sorted(frames.items()):
        entries = sorted(records[source].items())
        scores = [(Decimal(odds), Decimal(p), person) for (person, _), (p, odds) in entries if p is not None]
        maximum = max((odds for odds, _, _ in scores), default=None)
        leaders = [(str(person), format(p, "f")) for odds, p, person in scores if odds == maximum]
        rows.append(dict(source=source, eligible=eligible[source], candidates=len(frame),
                         complete=set(frame) == {person for _, _, person in scores},
                         leaders=[dict(person=person, score=score) for person, score in sorted(set(leaders))],
                         frame=aggregate_digest([source, sorted(frame.items()), entries])))
    return dict(run=ranking["run"], delivery=ranking["delivery"], cut=ranking["cut"], winner=WINNER, rows=rows)


if __name__ == "__main__":
    cut = int(sys.argv[1])
    if len(sys.argv) != 2 or cut not in range(1, 17):
        raise SystemExit("LOWER38_CUT")
    root = Path("/private/round-2")
    with gzip.open(root / f"pre-decision-{cut}.json.gz", "rt") as stream:
        snapshot = json.load(stream)
    ranking = json.loads((root / f"rank-{cut}.json").read_bytes())
    if ranking["cut"] != cut:
        raise SystemExit("LOWER38_CUT")
    with (root / f"lower38-witness-{cut}.json").open("x") as stream:
        json.dump(witness(snapshot, ranking), stream, separators=(",", ":"), allow_nan=False)
