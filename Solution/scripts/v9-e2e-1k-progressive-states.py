"""Read every synthetic origin and compare the visible state at the two FULL cuts."""
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
import uuid

HTTP = runpy.run_path(str(Path(__file__).with_name("v9-e2e-1k-http.py")))
require = HTTP["require"]
STATES = {"PROVISORIA", "REFERENCIA", "INDEFINIDA"}


def truth_origins(root):
    origins = set()
    for wave in ("wave-01", "wave-02"):
        path = root / "ingestion" / wave / "delivery"
        manifest = HTTP["get_json"](path / "bridge-manifest.json")
        raw = (path / "bridge-truth.jsonl").read_bytes()
        seal = manifest["truthSidecar"]
        require(seal["allowedForScoring"] is False and seal["sha256"] == hashlib.sha256(raw).hexdigest().upper(),
                "STATE_TRUTH_SEAL")
        for line in raw.splitlines():
            row = json.loads(line)
            origins.add((row["GestorCodigo"], row["OpaquePersonId"]))
    return origins


def measure(root, cut, *, api_url=None, first_states=None, admitted=None, accepted_base=None):
    attempt = uuid.UUID(os.environ["JORNADA_V9_DEV_ATTEMPT"])
    require(cut in ("before", "after") and os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("JORNADA_E2E_V9_DEV_FULL") == "true"
            and os.environ.get("JORNADA_RUNTIME_MODE") == "DEV", "STATE_ADMISSION")
    if accepted_base is not None:
        from e2e_accepted2099 import admission, enabled
        admission()
        require(enabled() and os.environ.get("JORNADA_E2E_ACCEPTED_PROFILE_MODE") == "F1"
                and accepted_base in (1, 2) and api_url is not None and first_states is not None,
                "STATE_ADOPTED_F1_SCOPE")
    if api_url is not None:
        expected_round = accepted_base or 2
        require(api_url == os.environ["ASPNETCORE_URLS"] == f"http://127.0.0.1:{5088 + expected_round}"
                and os.environ.get("INCREMENTAL_ROUND") == str(expected_round), "STATE_INCREMENTAL_LISTENER")
        HTTP["http"].__globals__["API"] = api_url
    query = """SELECT CONCAT(p.gestor_codigo,'|',p.codigo_pessoa_origem,'|',p.initial_uuid,'|',
        p.canonical_uuid,'|',p.estado,'|',p.versao,'|',g.estado_identidade,'|',v.estado_identidade)
        FROM serving.v_identidade_origem_progressiva p
        LEFT JOIN gold.pessoa g ON g.pessoa_uuid=COALESCE(p.canonical_uuid,p.initial_uuid)
        LEFT JOIN serving.v_pessoa v ON v.pessoa_uuid=g.pessoa_uuid"""
    states = {}
    documents = defaultdict(dict)
    counts = Counter()
    for line in HTTP["sql_rows"](query, attempt):
        manager, opaque, initial, canonical, state, version, gold, serving = line.split("|")
        require(manager in HTTP["MANAGERS"] and state in STATES and state == gold == serving
                and bool(canonical) == (state == "REFERENCIA"), "STATE_PROJECTION_MISMATCH")
        key = manager, opaque
        require(key not in states, "STATE_DUPLICATE_ORIGIN")
        initial = str(uuid.UUID(initial))
        person = str(uuid.UUID(canonical)) if canonical else initial
        states[key] = [initial, int(version), person, state]
        if cut == "after" or first_states is None or key not in first_states:
            require(documents[manager].setdefault(person, state) == state, "STATE_UUID_CONFLICT")
        counts[state] += 1
    expected_origins = admitted if cut == "before" and first_states is not None else truth_origins(root)
    require(set(states) == expected_origins, "STATE_ORIGIN_CENSUS")
    if accepted_base is not None and cut == "after":
        from accepted2099_states import aggregate, record, require_coverage
        coverage = aggregate({key: row[3] for key, row in first_states.items()},
                             {key: row[3] for key, row in states.items()})
        record(accepted_base, coverage)
        require_coverage(coverage, "F1")
    required = {"PROVISORIA", "REFERENCIA"} if cut == "before" else {"INDEFINIDA", "REFERENCIA"}
    if accepted_base is None and (first_states is None or cut == "after"):
        require(required <= set(counts), "STATE_CUT_COVERAGE")
    credentials = HTTP["credentials"]()
    for manager, expected in sorted(documents.items()):
        people = sorted(expected)
        for i in range(0, len(people), 1000):
            batch = people[i:i + 1000]
            status, rows = HTTP["http"]("/api/v1/pessoas/consulta", manager, credentials[manager],
                                        json.dumps({"pessoaUuids": batch}).encode(), {"Content-Type": "application/json"})
            require(status == 200 and isinstance(rows, list) and len(rows) == len(batch), "STATE_HTTP_COUNT")
            actual = {str(uuid.UUID(row["pessoaUuid"])): row["metadados"]["estadoIdentidade"] for row in rows}
            require(actual == {pid: expected[pid] for pid in batch}, "STATE_HTTP_PROJECTION")
    snapshot = root / "progressive-before-private.json"
    if cut == "before" and first_states is not None:
        for key, value in states.items():
            first_states.setdefault(key, value)
        return
    if cut == "before":
        with snapshot.open("x") as out:
            json.dump([[*key, *value] for key, value in sorted(states.items())], out)
        return
    before = first_states if first_states is not None else {
        (manager, opaque): prev for manager, opaque, *prev in HTTP["get_json"](snapshot)}
    require({"PROVISORIA","REFERENCIA"} <= {row[3] for row in before.values()}, "STATE_INITIAL_COVERAGE")
    require(before.keys() == states.keys(), "STATE_CUT_ORIGINS_CHANGED")
    transitions = Counter()
    for key, (initial, version, person, state) in states.items():
        original, previous_version, previous_person, previous_state = before[key]
        transitions[previous_state + "_" + state] += 1
        require(initial == original and version >= previous_version, "STATE_HISTORY")
        if previous_state == "REFERENCIA":
            require(state == previous_state and person == previous_person, "STATE_REFERENCE_CHANGED")
        elif previous_state != state:
            require(version > previous_version, "STATE_UNVERSIONED_TRANSITION")
    require((accepted_base is not None or transitions["PROVISORIA_INDEFINIDA"] > 0)
            and transitions["REFERENCIA_REFERENCIA"] > 0,
            "STATE_REQUIRED_TRANSITIONS")
    if accepted_base == 1:
        return
    with (root / "progressive-state-receipt.json").open("x") as out:
        json.dump({"schema": "V9_DEV_1K_PROGRESSIVE_STATES", "before": dict(Counter(x[3] for x in before.values())),
                   "after": dict(counts), "transitions": dict(transitions), "origins": len(states), "managers": len(documents),
                   "sha": os.environ["GITHUB_SHA"] if api_url else os.environ["JORNADA_E2E_EXACT_SHA"], "githubRun": os.environ["GITHUB_RUN_ID"],
                   "attempt": os.environ["GITHUB_RUN_ATTEMPT"]}, out)


if __name__ == "__main__":
    try:
        measure(Path(sys.argv[2]), sys.argv[1])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        code = str(exc) if str(exc).startswith("STATE_") and str(exc).isidentifier() else type(exc).__name__
        sys.exit("V9_DEV_PROGRESSIVE_STATES_FAILED " + code)
