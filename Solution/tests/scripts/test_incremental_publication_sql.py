"""The physical plan may change. Keep the authoritative DT-10 decisions byte-for-byte."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS = ROOT / "database/migrations"
PROCEDURE = "CREATE OR ALTER PROCEDURE identidade.sp_publicar_resolucao_progressiva_linkage_lote"


def publication_batch(file):
    text = (MIGRATIONS / file).read_text(encoding="utf-8")
    return text.split(PROCEDURE, 1)[1].split("\nGO", 1)[0]


class IncrementalPublicationSqlTests(unittest.TestCase):
    def test_d4_preserves_dt15_integrity_and_only_the_current_observation_can_vote(self):
        original = publication_batch("20261129_DT10_Publicacao_Vigencia_Cadastral.sql")
        installed = publication_batch("20261203_V9_Incremental_Corte_SQL.sql")
        start, end = "-- Mesmos guardas da procedure escalar", "-- Todas as propostas passaram"
        def guards(text):
            return text.split(start, 1)[1].split(end, 1)[0]
        self.assertEqual(guards(installed), guards(original))
        self.assertIn("x.pessoa_observacao_id=v.representante_observacao_id", installed)
        self.assertIn("WHERE v.estado='SEM_PROPOSTA_VIGENTE'", installed)
        self.assertIn("OPTION (HASH JOIN, RECOMPILE)", installed)

    def test_incremental_installer_uses_the_versioned_publication_extensions_in_order(self):
        installer = (ROOT / "database/Jornada_Dev_Incremental_Publicacao.sql").read_text(encoding="utf-8")
        canonical = (MIGRATIONS / "manifest.txt").read_text().splitlines()
        self.assertIn("migrations/20261203_V9_Incremental_Corte_SQL.sql", canonical)
        self.assertIn("Missing canonical incremental publication migration", installer)
        includes = [line.removeprefix(":r database/migrations/") for line in installer.splitlines() if line.startswith(":r ")]
        self.assertEqual(includes[-1], "20261204_V9_Gold_Nome_Publicacao_Por_UUID.sql")
        self.assertIn("migrations/" + includes[-1], canonical)
        self.assertEqual(includes[:-1], [
            "20261125_Linkage_Publication_Scale.sql", "20261126_Linkage_Publication_Scale_V2.sql",
            "20261126_Linkage_Publication_Scale_V3.sql",
        ])
        # This administrative extension is separate from the installed canonical 3.70 manifest.
        manifest = (MIGRATIONS / "manifest.txt").read_text(encoding="utf-8").splitlines()
        for filename in includes[:-1]:
            self.assertNotIn("migrations/" + filename, manifest)
