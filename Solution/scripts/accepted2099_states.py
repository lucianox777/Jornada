"""Aggregate origin states without exporting origin keys or individual rows."""
from collections import Counter
from itertools import product
import json
import os
from pathlib import Path

from incremental_order_census import require

STATES = ("PROVISORIA", "REFERENCIA", "INDEFINIDA")
TRANSITIONS = tuple(f"{a}_{b}" for a, b in product(STATES, repeat=2))


def aggregate(before, after):
    require(before.keys() == after.keys(), "STATE_CUT_ORIGINS_CHANGED")
    require(set(before.values()) | set(after.values()) <= set(STATES), "STATE_UNKNOWN")
    initial = Counter(before.values())
    final = Counter(after.values())
    changes = Counter(f"{state}_{after[key]}" for key, state in before.items())
    return {
        "before": {state: initial[state] for state in STATES},
        "after": {state: final[state] for state in STATES},
        "transitions": {transition: changes[transition] for transition in TRANSITIONS},
    }


def validate(value):
    require(set(value) == {"before", "after", "transitions"}, "STATE_PUBLIC_SCHEMA")
    for field, keys in (("before", STATES), ("after", STATES), ("transitions", TRANSITIONS)):
        counts = value[field]
        require(set(counts) == set(keys) and all(type(n) is int and n >= 0 for n in counts.values()),
                "STATE_PUBLIC_COUNTS")
    for state in STATES:
        require(value["before"][state] == sum(value["transitions"][f"{state}_{b}"] for b in STATES)
                and value["after"][state] == sum(value["transitions"][f"{a}_{state}"] for a in STATES),
                "STATE_PUBLIC_BALANCE")
    return value


def require_coverage(value, mode):
    validate(value)
    require(mode in ("F1", "V10"), "STATE_PUBLIC_MODE")
    if mode == "F1":
        require(all(value["before"][state] > 0 for state in ("PROVISORIA", "REFERENCIA")),
                "STATE_INITIAL_COVERAGE")
    require(value["after"]["REFERENCIA"] > 0 and
            (mode == "F1" or value["after"]["INDEFINIDA"] > 0), "STATE_CUT_COVERAGE")
    require(value["transitions"]["REFERENCIA_REFERENCIA"] > 0 and
            (mode == "F1" or value["transitions"]["PROVISORIA_INDEFINIDA"] > 0),
            "STATE_REQUIRED_TRANSITIONS")


def binding(base):
    return dict(sha=os.environ["GITHUB_SHA"], run=os.environ["GITHUB_RUN_ID"],
                attempt=os.environ["GITHUB_RUN_ATTEMPT"], base=base)


def record(base, counts):
    with (Path(os.environ["RUNNER_TEMP"]) / f"accepted2099-states-{base}.json").open("x") as out:
        json.dump({**binding(base), "counts": validate(counts)}, out, sort_keys=True)


def read_base(temp, base):
    record = json.loads((temp / f"accepted2099-states-{base}.json").read_bytes())
    expected = binding(base)
    require(set(record) == {*expected, "counts"} and
            all(record[key] == value for key, value in expected.items()), "STATE_PUBLIC_BINDING")
    return validate(record["counts"])
