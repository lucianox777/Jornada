import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/v9-51835-causal-collector.py"
SQL = ROOT / "database/tests/20261128_V9_51835_Causal_ReadOnly_Collector.sql"
SHELL = ROOT / "scripts/v9-51835-causal-collect.sh"
SPEC = importlib.util.spec_from_file_location("causal_51835", SCRIPT)
C = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(C)


class Causal51835CollectorTests(unittest.TestCase):
    attempt = "11111111-1111-1111-1111-111111111111"
    run_id = "22222222-2222-2222-2222-222222222222"
    initial = "33333333-3333-3333-3333-333333333333"
    candidate = "44444444-4444-4444-4444-444444444444"

    def fixture(self, root):
        for wave in (1, 2):
            folder = root / "fixture/ingestion" / f"wave-{wave:02}" / "delivery"
            folder.mkdir(parents=True)
            rows = [{
                "GestorCodigo": "G1", "PackageFileName": f"w{wave}.zip",
                "OpaquePersonId": f"SYNTH-A-{wave}", "BasePersonId": "BASE-A",
            }]
            if wave == 1:
                rows.append({
                    "GestorCodigo": "G2", "PackageFileName": "ref.zip",
                    "OpaquePersonId": "SYNTH-REF", "BasePersonId": "BASE-REF",
                })
            (folder / "bridge-truth.jsonl").write_text(
                "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        frame = {
            "Attempt": self.attempt,
            "Rows": [
                {"Id": 10, "Origin": 7, "Version": 1, "Wave": 1, "Manager": "G1",
                 "Observation": {"NomeCompleto": "ANA A", "DataNascimento": "2000-01-01",
                                 "NomeMae": "MAE A"}},
                {"Id": 11, "Origin": 7, "Version": 2, "Wave": 2, "Manager": "G1",
                 "Observation": {"NomeCompleto": "ANA B", "DataNascimento": "2000-01-01",
                                 "NomeMae": "MAE A"}},
            ],
        }
        (root / "matrix-frame-private.json").write_text(json.dumps(frame), encoding="utf-8")

    def sql_receipt(self):
        definition = ("JOIN #dt10_rows origin_row ON "
                      "origin_row.pessoa_origem_id=l.pessoa_origem_id\n" + "-- exact fixture\n" * 80)
        digest = hashlib.sha256(definition.encode("utf-16le")).hexdigest().upper()
        common = dict(
            rawStatus="NAO_RESOLVIDO", rawReason="V9_R1_INDEFINIDO_CANDIDATO_FRACO",
            secondCandidateUuid=None, secondScore=None, margin=None, selectedCandidateUuid=None,
            persistedPublicationResult=None, persistedPublicationUuid=None,
            persistedPublicationStatus=None, persistedPublicationReason=None,
            progressiveState="PROVISORIA", progressiveVersion=0,
            protectedOrigin=0, protectedVersion=0, motherName="MAE A",
            birthDate="2000-01-01", sourceAsOf="2026-11-28T00:00:00+00:00",
            transversalAttributes=[])
        old = dict(common, observationId=10, originId=7, version=1, leaderOrder=2,
                   manager="G1", package="w1.zip", opaque="SYNTH-A-1",
                   truthManager="G1", truthPackage="w1.zip", truthOpaque="SYNTH-A-1",
                   rawReason="V9_R1_INDEFINIDO_CANDIDATO_FRACO",
                   bestCandidateUuid=self.candidate, bestScore=0.61,
                   reconstructedPublicationResult="INDEFINIDA",
                   reconstructedPublicationUuid=None, fullName="ANA A")
        leader = dict(common, observationId=11, originId=7, version=2, leaderOrder=1,
                      manager="G1", package="w2.zip", opaque="SYNTH-A-2",
                      truthManager="G1", truthPackage="w2.zip", truthOpaque="SYNTH-A-2",
                      rawReason="SEM_CANDIDATO_APOS_BUSCA_COMPLETA",
                      bestCandidateUuid=None, bestScore=0,
                      reconstructedPublicationResult="NOVA_IDENTIDADE",
                      reconstructedPublicationUuid=self.initial, fullName="ANA B")
        return {
            "schemaVersion": "V9_51835_CAUSAL_PRIVATE_V1",
            "attemptId": self.attempt, "runId": self.run_id,
            "collectionPoint": "AFTER_SERIALIZABLE_ROLLBACK_BEFORE_DISPOSAL",
            "publicationEvidence": "RECONSTRUCTED_FROM_PERSISTED_RAW_RESULTS",
            "procedureDefinitionSha256Utf16Le": digest,
            "procedureObjectDefinition": definition,
            "installedPredicateClassification": "ALL_ORIGIN_VERSIONS_20261026",
            "affectedOriginCount": 1, "affectedVersionCount": 2,
            "candidateTruthReferences": [
                {"candidateUuid": self.candidate, "manager": "G2",
                 "package": "ref.zip", "opaque": "SYNTH-REF"},
                {"candidateUuid": self.initial, "manager": "G1",
                 "package": "w2.zip", "opaque": "SYNTH-A-2"},
            ],
            "rows": [leader, old],
        }

    def test_enriches_private_rows_and_exports_only_classifications(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            self.fixture(root)
            private, public = C.collect(self.sql_receipt(), root)
            self.assertEqual(public["affectedOrigins"], 1)
            self.assertEqual(public["triggerClassCounts"],
                             {"LEADER_NO_CANDIDATE_PREVIOUS_VERSION_CANDIDATE": 1})
            versions = public["origins"][0]["versionsEvidence"]
            self.assertEqual(versions[0]["publicationDestination"], "SAME_TRUE_PERSON")
            self.assertEqual(versions[1]["bestCandidate"], "DIFFERENT_TRUE_PERSON")
            self.assertEqual(versions[1]["changedWinnerConsumedAttributeCategoriesVsLeader"],
                             ["fullName"])
            self.assertEqual(versions[1]["changedPersistedAttributeCategoriesVsLeader"],
                             ["fullName"])
            encoded = json.dumps(public, sort_keys=True)
            self.assertNotRegex(encoded, C.UUID)
            self.assertNotIn("SYNTH-", encoded)
            self.assertEqual(private["origins"][0]["versions"][0]["trueBasePerson"], "BASE-A")

    def test_rejects_unmapped_or_cross_truth_candidate_reference(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            self.fixture(root)
            receipt = self.sql_receipt()
            receipt["candidateTruthReferences"] = receipt["candidateTruthReferences"][:1]
            with self.assertRaises(ValueError):
                C.collect(receipt, root)

            receipt = self.sql_receipt()
            receipt["candidateTruthReferences"][0]["candidateUuid"] = self.initial
            with self.assertRaises(ValueError):
                C.collect(receipt, root)

    def test_bounded_sqlcmd_records_are_reassembled_without_identifier_logs(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "private.jsonl"
            receipt = self.sql_receipt()
            meta = {key: value for key, value in receipt.items()
                    if key not in ("candidateTruthReferences", "rows")}
            lines = ["META " + json.dumps(meta)]
            lines.extend("REF " + json.dumps(row)
                         for row in receipt["candidateTruthReferences"])
            lines.extend("ROW " + json.dumps(row) for row in receipt["rows"])
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            parsed = C.parse_sql_json(path)
            self.assertEqual(parsed["rows"], receipt["rows"])
            self.assertEqual(parsed["candidateTruthReferences"],
                             receipt["candidateTruthReferences"])

    def test_truth_relation_preserves_mixed_identity_classification(self):
        self.assertEqual(C.relation(self.candidate, "BASE-A",
                                    {self.candidate: {"BASE-A", "BASE-B"}}),
                         "MIXED_TRUE_PERSONS_INCLUDING_SOURCE")
        self.assertEqual(C.relation(self.candidate, "BASE-C",
                                    {self.candidate: {"BASE-A", "BASE-B"}}),
                         "DIFFERENT_MIXED_TRUE_PERSONS")

    def test_supplementary_attributes_are_not_mislabeled_as_winner_consumed(self):
        leader = {"fullName": "ANA", "birthDate": "2000-01-01", "motherName": "MARIA",
                  "transversalAttributes": []}
        previous = dict(leader, transversalAttributes=[{
            "code": "EMAIL_CONTATO", "instanceKey": "1", "value": "x@example.invalid",
            "evidenceStatus": "INFORMADO",
        }])
        consumed, persisted = C.changed_categories(previous, leader)
        self.assertEqual(consumed, [])
        self.assertEqual(persisted, ["contactEmail"])

    def test_definition_hash_and_exact_predicate_classification_are_required(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            self.fixture(root)
            for field, value in (("procedureDefinitionSha256Utf16Le", "0" * 64),
                                 ("installedPredicateClassification", "LEADER_ONLY_20261029")):
                with self.subTest(field=field):
                    receipt = self.sql_receipt()
                    receipt[field] = value
                    with self.assertRaises(ValueError):
                        C.collect(receipt, root)

    def test_sql_collector_has_no_operational_or_tempdb_mutation(self):
        text = SQL.read_text(encoding="utf-8")
        statements = re.compile(
            r"(?im)^\s*(INSERT|UPDATE|DELETE|MERGE|EXEC(?:UTE)?|CREATE|ALTER|DROP|TRUNCATE)\b")
        self.assertIsNone(statements.search(text))
        self.assertNotIn("INTO #", text.upper())
        self.assertIn("ORDER BY p.versao_interna DESC,p.pessoa_observacao_id DESC", text)
        self.assertIn("JOIN #dt10_rows origin_row", text)
        self.assertIn("@predicate_classification=N'LEADER_ONLY_20261029'", text)
        self.assertIn("AFTER_SERIALIZABLE_ROLLBACK_BEFORE_DISPOSAL", text)

    def test_single_diagnostic_entry_after_rollback_before_cleanup(self):
        result = subprocess.run(["bash", "-n", str(SHELL)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        text = SHELL.read_text(encoding="utf-8")
        for guard in ("GITHUB_ACTIONS", "GITHUB_REPOSITORY", "GITHUB_EVENT_NAME",
                      "GITHUB_RUN_ATTEMPT", "diagnostic51835-10k", "85229684",
                      "JORNADA_V9_DEV_ATTEMPT_DB", "-t 120",
                      "V9_51835_CAUSAL_COLLECTOR_REJECTED"):
            self.assertIn(guard, text)
        workflows = "\n".join(path.read_text(encoding="utf-8")
                              for path in (ROOT.parent / ".github/workflows").glob("*.yml"))
        self.assertEqual(workflows.count("bash scripts/v9-51835-causal-collect.sh"), 1)
        job = workflows.split("  diagnostic-51835-once:", 1)[1].split("  six-arm-verification:", 1)[0]
        ordered = ["id: diagnostic_full", "Finalize sanitized", "SQL_51835_REPRODUCED",
                   "SERIALIZABLE_ROLLBACK_COMPLETED", "bash scripts/v9-51835-causal-collect.sh",
                   "uses: actions/upload-artifact", "path: ${{ runner.temp }}/v9-51835-causal-public.json",
                   "Preserve physical failure", "*six_cleanup"]
        positions = [job.index(marker) for marker in ordered]
        self.assertEqual(positions, sorted(positions))

    def test_private_output_is_create_only_and_owner_readable(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "private.json"
            C.write_new(path, {"secret": "value"}, private=True)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(ValueError):
                C.write_new(path, {"secret": "replacement"}, private=True)


if __name__ == "__main__":
    unittest.main()
