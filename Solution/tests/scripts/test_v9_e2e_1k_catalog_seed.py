import hashlib
import re
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("catalog", ROOT / "scripts/v9-e2e-1k-catalog-seed.py")
CAT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CAT)


class CatalogSeedTests(unittest.TestCase):
    def test_exact_reviewed_seed_without_person_fixture(self):
        raw = (ROOT / "database/Jornada_Seed_Dev.sql").read_bytes()
        sql = CAT.derive(raw)
        self.assertEqual(hashlib.sha256(sql.encode()).hexdigest(), "3baf6aaf30079d56c0a8fc2b0681c6612f3fe01544b708507641d2b0497c4c44")
        self.assertIn("MERGE ref.gestor", sql)
        self.assertIn("INSERT controle.credencial_api", sql)
        self.assertNotIn("INSERT gold.pessoa", sql)
        self.assertNotIn("INSERT silver.pessoa_observacao", sql)
        self.assertNotIn("INSERT identidade.linkage_run", sql)
        self.assertNotIn(CAT.DEMO_DELIVERIES, sql)
        self.assertIn("/pessoa/v7/pessoa.schema.json", sql)
        self.assertIn("v.versao<>7 AND v.status=N'ATIVA'", sql)
        self.assertEqual(sql.count("V9_E2E_CATALOG_REQUIRES_EMPTY_ATTEMPT"), 2)
        self.assertIn("Jornada.V9.DevAttempt", sql)
        self.assertTrue(sql.endswith("COMMIT TRANSACTION;\n"))

    def test_runner_catalog_pin_matches_the_reviewed_derived_batch(self):
        sql = CAT.derive((ROOT / "database/Jornada_Seed_Dev.sql").read_bytes())
        runner = (ROOT / "src/Jornada.Linkage.Runner/V9DevE2EFullCommand.cs").read_text()
        pin = re.search(r'Encoding.UTF8.GetBytes\(catalog\)\)\) != "([a-f0-9]{64})"', runner)
        self.assertIsNotNone(pin)
        self.assertEqual(hashlib.sha256(sql.encode()).hexdigest(), pin.group(1))
        self.assertNotEqual(hashlib.sha256((sql + "\n").encode()).hexdigest(), pin.group(1))
        helper = (ROOT / "scripts/incremental-local-first-cut.py").read_text()
        local_pin = re.search(r'^CATALOG = "([a-f0-9]{64})"', helper, re.MULTILINE)
        self.assertIsNotNone(local_pin)
        self.assertEqual(local_pin.group(1), pin.group(1))

    def test_seed_drift_rejected(self):
        raw = (ROOT / "database/Jornada_Seed_Dev.sql").read_bytes()
        with self.assertRaisesRegex(ValueError, "SEED_DRIFT"):
            CAT.derive(raw + b"\n")


if __name__ == "__main__":
    unittest.main()
