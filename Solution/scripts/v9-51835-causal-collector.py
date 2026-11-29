#!/usr/bin/env python3
"""Bind the private 51835 SQL census to independent truth and sanitize it.

The SQL input and the enriched output are protected evidence. Only the public
receipt may leave the private root. This tool never invokes the Runner, SQL or
GitHub and cannot authorize another cohort execution.
"""
import argparse
import hashlib
import json
import os
import re
import uuid
from collections import Counter
from pathlib import Path


MAX_PRIVATE_BYTES = 64 * 1024 * 1024
UUID = re.compile(r"(?i)\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
FORBIDDEN_PUBLIC_KEYS = re.compile(
    r"(?i)(uuid|observation.?id|origin.?id|base.?person|opaque|package|manager|"
    r"fullname|mothername|birthdate|sourceasof|attempt|runid|objectdefinition)"
)
ATTRIBUTE_CODES = {
    "TELEFONE_CONTATO": "contactPhone",
    "EMAIL_CONTATO": "contactEmail",
    "NOME_SOCIAL": "socialName",
}


def require(value):
    if not value:
        raise ValueError("V9_51835_CAUSAL_EVIDENCE_REJECTED")


def read_bytes(path):
    require(path.is_file() and not path.is_symlink())
    size = path.stat().st_size
    require(0 < size <= MAX_PRIVATE_BYTES)
    return path.read_bytes()


def read_json(path):
    return json.loads(read_bytes(path).decode("utf-8"))


def canonical_guid(value):
    require(isinstance(value, str) and str(uuid.UUID(value)) == value)
    return value


def write_new(path, value, private=False):
    require(not path.exists() and not path.is_symlink())
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descriptor = os.open(path, flags, 0o600 if private else 0o644)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(value, stream, sort_keys=True, separators=(",", ":"), allow_nan=False)
            stream.write("\n")
    except Exception:
        try:
            path.unlink()
        except OSError:
            pass
        raise


def parse_sql_json(path):
    raw = read_bytes(path).decode("utf-8").strip()
    # Current collector emits bounded line records so sqlcmd never wraps one
    # giant JSON value. Accept the former single-object form only for fixtures.
    if raw.startswith("{"):
        require(raw.endswith("}"))
        return json.loads(raw)
    meta, references, rows = [], [], []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        require(line.startswith(("META ", "REF ", "ROW ")))
        kind, payload = line.split(" ", 1)
        parsed = json.loads(payload)
        require(isinstance(parsed, dict))
        {"META": meta, "REF": references, "ROW": rows}[kind].append(parsed)
    require(len(meta) == 1 and rows)
    result = meta[0]
    require("candidateTruthReferences" not in result and "rows" not in result)
    result["candidateTruthReferences"] = references
    result["rows"] = rows
    return result


def truth_rows(root):
    result = {}
    for wave in (1, 2):
        path = root / "fixture" / "ingestion" / f"wave-{wave:02}" / "delivery" / "bridge-truth.jsonl"
        for line in read_bytes(path).decode("utf-8").splitlines():
            item = json.loads(line)
            key = (item["GestorCodigo"], item["PackageFileName"], item["OpaquePersonId"])
            require(key not in result and isinstance(item["BasePersonId"], str))
            result[key] = (item["BasePersonId"], wave)
    return result


def frame_rows(root):
    frame = read_json(root / "matrix-frame-private.json")
    require(isinstance(frame, dict) and isinstance(frame.get("Rows"), list))
    rows = {}
    for row in frame["Rows"]:
        observation_id = row.get("Id")
        require(type(observation_id) is int and observation_id > 0 and observation_id not in rows)
        rows[observation_id] = row
    return frame, rows


def attributes(row):
    raw = row.get("transversalAttributes")
    if isinstance(raw, str):
        raw = json.loads(raw)
    require(isinstance(raw, list))
    groups = {name: [] for name in ATTRIBUTE_CODES.values()}
    for value in raw:
        require(isinstance(value, dict) and value.get("code") in ATTRIBUTE_CODES)
        key = ATTRIBUTE_CODES[value["code"]]
        groups[key].append((value.get("instanceKey"), value.get("value"), value.get("evidenceStatus")))
    return {key: sorted(values, key=lambda x: tuple("" if v is None else str(v) for v in x))
            for key, values in groups.items()}


def changed_categories(row, leader):
    consumed = []
    for key, label in (("fullName", "fullName"), ("birthDate", "birthDate"),
                       ("motherName", "motherName")):
        if row.get(key) != leader.get(key):
            consumed.append(label)
    row_attrs, leader_attrs = attributes(row), attributes(leader)
    supplementary = [label for label in ATTRIBUTE_CODES.values()
                     if row_attrs[label] != leader_attrs[label]]
    return sorted(consumed), sorted(consumed + supplementary)


def relation(candidate, source_base, uuid_truth):
    if candidate is None:
        return "ABSENT"
    canonical_guid(candidate)
    targets = uuid_truth.get(candidate)
    if not targets:
        return "UNMAPPED_REFERENCE"
    if targets == {source_base}:
        return "SAME_TRUE_PERSON"
    if source_base in targets:
        return "MIXED_TRUE_PERSONS_INCLUDING_SOURCE"
    return ("DIFFERENT_TRUE_PERSON" if len(targets) == 1
            else "DIFFERENT_MIXED_TRUE_PERSONS")


def assert_public_safe(value, key=""):
    if key:
        require(FORBIDDEN_PUBLIC_KEYS.search(key) is None)
    if isinstance(value, dict):
        for child_key, child in value.items():
            require(isinstance(child_key, str))
            assert_public_safe(child, child_key)
    elif isinstance(value, list):
        for child in value:
            assert_public_safe(child)
    elif isinstance(value, str):
        require(UUID.search(value) is None and len(value) <= 160)
    else:
        require(value is None or type(value) in (bool, int, float))


def collect(sql, root):
    require(sql.get("schemaVersion") == "V9_51835_CAUSAL_PRIVATE_V1"
            and sql.get("collectionPoint") == "AFTER_SERIALIZABLE_ROLLBACK_BEFORE_DISPOSAL"
            and sql.get("publicationEvidence") == "RECONSTRUCTED_FROM_PERSISTED_RAW_RESULTS")
    attempt = canonical_guid(sql.get("attemptId"))
    run = canonical_guid(sql.get("runId"))
    definition = sql.get("procedureObjectDefinition")
    digest = sql.get("procedureDefinitionSha256Utf16Le")
    require(isinstance(definition, str) and len(definition) > 1000
            and isinstance(digest, str) and re.fullmatch(r"[0-9A-F]{64}", digest))
    require(hashlib.sha256(definition.encode("utf-16le")).hexdigest().upper() == digest)
    all_versions = ("JOIN #dt10_rows origin_row" in definition
                    and "origin_row.pessoa_origem_id=l.pessoa_origem_id" in definition)
    leader_only = "r.pessoa_observacao_id=l.leader_observacao_id" in definition
    classification = ("ALL_ORIGIN_VERSIONS_20261026" if all_versions else
                      "LEADER_ONLY_20261029" if leader_only else "UNCLASSIFIED")
    require(sql.get("installedPredicateClassification") == classification)

    rows = sql.get("rows")
    require(isinstance(rows, list) and rows
            and sql.get("affectedVersionCount") == len(rows))
    truth = truth_rows(root)
    frame, by_observation = frame_rows(root)
    require(frame.get("Attempt") == attempt)

    enriched = []
    seen_observations = set()
    for row in rows:
        observation_id = row.get("observationId")
        origin_id = row.get("originId")
        require(type(observation_id) is int and observation_id > 0
                and observation_id not in seen_observations
                and type(origin_id) is int and origin_id > 0
                and type(row.get("version")) is int and row["version"] > 0
                and type(row.get("leaderOrder")) is int and row["leaderOrder"] > 0)
        seen_observations.add(observation_id)
        key = (row.get("truthManager"), row.get("truthPackage"), row.get("truthOpaque"))
        require(key in truth and row.get("manager") == key[0]
                and row.get("package") == key[1] and row.get("opaque") == key[2])
        base, wave = truth[key]
        frame_row = by_observation.get(observation_id)
        require(frame_row is not None and frame_row.get("Origin") == origin_id
                and frame_row.get("Version") == row["version"]
                and frame_row.get("Wave") == wave and frame_row.get("Manager") == key[0])
        observation = frame_row.get("Observation")
        require(isinstance(observation, dict)
                and observation.get("NomeCompleto") == row.get("fullName")
                and observation.get("NomeMae") == row.get("motherName")
                and observation.get("DataNascimento") == row.get("birthDate"))
        for field in ("bestCandidateUuid", "secondCandidateUuid", "selectedCandidateUuid",
                      "reconstructedPublicationUuid"):
            if row.get(field) is not None:
                canonical_guid(row[field])
        require(row.get("persistedPublicationResult") is None
                and row.get("persistedPublicationUuid") is None
                and row.get("persistedPublicationStatus") is None
                and row.get("persistedPublicationReason") is None
                and row.get("protectedOrigin") == 0)
        prior = "ABSENT"
        if frame_row.get("Status") == "RESOLVIDO" or frame_row.get("State") == "REFERENCIA":
            prior = {
                "CPF_DETERMINISTICO": "DETERMINISTIC",
                "UUID_JORNADA_RETROALIMENTACAO": "DETERMINISTIC",
                "CORRECAO_GOVERNADA": "GOVERNED",
                "LINKAGE_PROBABILISTICO": "PROBABILISTIC",
            }.get(frame_row.get("Method"), "ESTABLISHED_METHOD_UNDETERMINED")
        enriched.append(dict(row, trueBasePerson=base, wave=wave, priorReference=prior))

    by_origin = {}
    for row in enriched:
        by_origin.setdefault(row["originId"], []).append(row)
    require(sql.get("affectedOriginCount") == len(by_origin))

    # Bind only the identity references present in affected rows to independent
    # truth. The SQL query intentionally exports no unrelated source.
    candidate_ids = {row.get(field) for row in enriched
                     for field in ("bestCandidateUuid", "secondCandidateUuid",
                                   "selectedCandidateUuid", "reconstructedPublicationUuid")
                     if row.get(field) is not None}
    uuid_truth = {}
    references = sql.get("candidateTruthReferences")
    require(isinstance(references, list))
    for reference in references:
        candidate = canonical_guid(reference.get("candidateUuid"))
        key = (reference.get("manager"), reference.get("package"), reference.get("opaque"))
        require(candidate in candidate_ids and key in truth)
        base = truth[key][0]
        uuid_truth.setdefault(candidate, set()).add(base)
    require(candidate_ids == set(uuid_truth))

    public_origins = []
    private_origins = []
    for ordinal, (_, origin_rows) in enumerate(sorted(by_origin.items()), 1):
        origin_rows.sort(key=lambda item: (item["leaderOrder"], -item["observationId"]))
        require([row["leaderOrder"] for row in origin_rows] == list(range(1, len(origin_rows) + 1)))
        leader = origin_rows[0]
        require(leader["reconstructedPublicationResult"] == "NOVA_IDENTIDADE"
                and isinstance(leader.get("rawReason"), str)
                and leader["rawReason"].startswith("SEM_CANDIDATO_")
                and any(row.get("bestCandidateUuid") or row.get("secondCandidateUuid")
                        or row.get("selectedCandidateUuid") for row in origin_rows))
        versions = []
        for version_ordinal, row in enumerate(origin_rows, 1):
            source_base = row["trueBasePerson"]
            consumed_changes, all_changes = changed_categories(row, leader)
            versions.append({
                "ordinal": f"V{version_ordinal:03d}",
                "wave": row["wave"],
                "leader": row["leaderOrder"] == 1,
                "priorReference": row["priorReference"],
                "rawStatus": row.get("rawStatus"),
                "rawReason": row.get("rawReason"),
                "bestCandidate": relation(row.get("bestCandidateUuid"), source_base, uuid_truth),
                "secondCandidate": relation(row.get("secondCandidateUuid"), source_base, uuid_truth),
                "selectedCandidate": relation(row.get("selectedCandidateUuid"), source_base, uuid_truth),
                "presentedCandidatesNotSelected": sum(
                    candidate != row.get("selectedCandidateUuid")
                    for candidate in (row.get("bestCandidateUuid"), row.get("secondCandidateUuid"))
                    if candidate is not None),
                "publicationDestination": relation(row.get("reconstructedPublicationUuid"), source_base, uuid_truth),
                "reconstructedPublicationResult": row.get("reconstructedPublicationResult"),
                "changedWinnerConsumedAttributeCategoriesVsLeader": consumed_changes,
                "changedPersistedAttributeCategoriesVsLeader": all_changes,
            })
        previous_candidate = any(row["leaderOrder"] > 1 and
                                 (row.get("bestCandidateUuid") or row.get("secondCandidateUuid")
                                  or row.get("selectedCandidateUuid")) for row in origin_rows)
        public_origins.append({
            "ordinal": f"O{ordinal:03d}",
            "versions": len(origin_rows),
            "leaderHasCandidateOrSelection": bool(
                leader.get("bestCandidateUuid") or leader.get("secondCandidateUuid")
                or leader.get("selectedCandidateUuid")),
            "previousVersionHasCandidateOrSelectionInSameExecution": previous_candidate,
            "versionsEvidence": versions,
        })
        private_origins.append({"ordinal": f"O{ordinal:03d}", "originId": origin_rows[0]["originId"],
                                "versions": origin_rows})

    trigger_counts = Counter(
        "LEADER_SELF_CONTRADICTION" if item["leaderHasCandidateOrSelection"] else
        "LEADER_NO_CANDIDATE_PREVIOUS_VERSION_CANDIDATE"
        if item["previousVersionHasCandidateOrSelectionInSameExecution"] else
        "OTHER_VERSION_CONFIGURATION" for item in public_origins)
    public = {
        "schema": "V9_51835_CAUSAL_PUBLIC_V1",
        "physicalOutcome": "SQL_51835_REPRODUCED",
        "procedureDefinitionSha256Utf16Le": digest.lower(),
        "installedPredicateClassification": classification,
        "collectionClassification": "POST_ROLLBACK_READ_ONLY_RECONSTRUCTION",
        "publicationObservation": "PROVISIONAL_VALUES_ROLLED_BACK_RECONSTRUCTED_NOT_OBSERVED",
        "affectedOrigins": len(public_origins),
        "affectedVersions": len(enriched),
        "triggerClassCounts": dict(sorted(trigger_counts.items())),
        "origins": public_origins,
        "rawIdentifiersExported": False,
        "rawAttributesExported": False,
    }
    assert_public_safe(public)
    private = {
        "schema": "V9_51835_CAUSAL_ENRICHED_PRIVATE_V1",
        "attemptId": attempt,
        "runId": run,
        "procedureDefinitionSha256Utf16Le": digest,
        "installedPredicateClassification": classification,
        "origins": private_origins,
        "publicReceiptSha256": hashlib.sha256(json.dumps(
            public, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest(),
    }
    return private, public


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-root", required=True, type=Path)
    parser.add_argument("--private-sql", required=True, type=Path)
    parser.add_argument("--private-output", required=True, type=Path)
    parser.add_argument("--public-output", required=True, type=Path)
    args = parser.parse_args()
    root = args.private_root.resolve(strict=True)
    require(root.is_dir() and not args.private_root.is_symlink()
            and args.private_sql.resolve().is_relative_to(root)
            and args.private_output.parent.resolve() == root
            and args.private_output.name == "v9-51835-causal-enriched-private.json"
            and args.public_output.parent.resolve() == root.parent
            and args.public_output.name == "v9-51835-causal-public.json")
    private, public = collect(parse_sql_json(args.private_sql), root)
    write_new(args.private_output, private, private=True)
    write_new(args.public_output, public, private=False)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit("V9_51835_CAUSAL_EVIDENCE_REJECTED") from None
