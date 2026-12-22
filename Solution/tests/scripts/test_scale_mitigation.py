import sqlite3
import sys
import unittest
from pathlib import Path

SOLUTION = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SOLUTION / "scripts"))
import scale_mitigation as arm


class RestrictedFoundation(unittest.TestCase):
    def test_only_d8_additional_clause_and_pinned_reader(self):
        original = (SOLUTION / arm.READER).read_bytes()
        derived = arm.render(original)
        self.assertEqual(derived.count(arm.CORROBORATION.encode()), 1)
        self.assertEqual(derived.replace(arm.CORROBORATION.encode(), b""), original)
        for changed in (derived, original + b" "):
            with self.assertRaisesRegex(ValueError, "READER_PIN"):
                arm.render(changed)

    def test_exact_correlated_predicate(self):
        # Only the added conjunct. Adapt the SQL Server Unicode prefix.
        from contextlib import closing
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                ATTACH DATABASE ':memory:' AS identidade;
                CREATE TABLE identidade.cpf_ancora(pessoa_uuid int);
                CREATE TABLE identidade.pessoa_origem_progressiva(
                    canonical_uuid int, pessoa_origem_id int, estado text);
                INSERT INTO identidade.pessoa_origem_progressiva VALUES
                    (1, 7, 'REFERENCIA'), (1, 8, 'INDEFINIDA'), (2, 9, 'REFERENCIA');
                INSERT INTO identidade.cpf_ancora VALUES (2);
            """)
            def accepted(kind="ISOLADO", authorized=1):
                sql = """SELECT COUNT(*) FROM (SELECT 1 pessoa_uuid, 7 pessoa_origem_id) f
                    CROSS JOIN (SELECT ? motivo_publicacao) r WHERE ? """ + arm.D8 + arm.CORROBORATION
                return db.execute(sql.replace("N'", "'"), ("NOVA_IDENTIDADE_ESTOQUE_2097_" + kind, authorized)).fetchone()[0]
            self.assertEqual(accepted(), 0)
            self.assertEqual(accepted("GRUPO_COESO"), 1)
            db.execute("INSERT INTO identidade.cpf_ancora VALUES (1)")
            self.assertEqual(accepted(), 1)
            self.assertEqual(accepted(authorized=0), 0)
            db.execute("DELETE FROM identidade.cpf_ancora")
            db.execute("UPDATE identidade.pessoa_origem_progressiva SET estado='REFERENCIA' WHERE pessoa_origem_id=8")
            self.assertEqual(accepted(), 1)
            self.assertEqual(accepted("OUTRA"), 0)
            self.assertEqual(accepted(authorized=0), 0)

    def test_binary_variant_and_consumer_divergence(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            base = Path(root)
            (base / arm.READER.parent).mkdir(parents=True)
            (base / arm.READER).write_bytes((SOLUTION / arm.READER).read_bytes())
            for enabled in (True, False):
                clause = arm.CORROBORATION.replace("\n            ", "\n") if enabled else ""
                binary = (arm.D8 + clause + "\n      AND r.politica_publicacao_versao").encode("utf-16le")
                for project in (arm.READER.parent, "src/Jornada.Processor.Worker", "src/Jornada.Api",
                                "tests/Jornada.Integration.Tests"):
                    path = base / project / "bin/Release/net10.0/Jornada.Linkage.Runner.dll"
                    path.parent.mkdir(exist_ok=True, parents=True)
                    path.write_bytes(binary)
                self.assertEqual(arm.build_receipt(base, enabled)["arm"], "C" if enabled else "A")
                with self.assertRaisesRegex(ValueError, "BINARY_VARIANT"):
                    arm.build_receipt(base, not enabled)
                path.write_bytes(binary + b"x")
                with self.assertRaisesRegex(ValueError, "BINARY_DIVERGENCE"):
                    arm.build_receipt(base, enabled)
