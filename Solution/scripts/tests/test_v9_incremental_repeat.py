import copy
import runpy
import unittest
from pathlib import Path

m = runpy.run_path(str(Path(__file__).resolve().parents[1] / "v9-incremental-repeat.py"))


class IncrementalRepeatTest(unittest.TestCase):
    def sample(self):
        rows = {dataset: [] for dataset in m["TABLES"]}
        for i in range(2):
            rows["versions"].append(dict(origem=str(i), gestor="SMS", versao=1, ordinal=1,
                                        currentUuid=str(i), referencia="2026-11-22"))
        return rows

    def test_uuid_renaming_and_row_order_preserve_digest(self):
        rows = self.sample()
        other = copy.deepcopy(rows)
        other["versions"].reverse()
        for item in other["versions"]:
            item["currentUuid"] += "-other"
        self.assertEqual(m["canonical"](rows), m["canonical"](other))

    def test_partition_change_and_business_date_are_visible(self):
        for field, value in (("currentUuid","1"),("referencia","2026-11-23")):
            rows = self.sample()
            before = m["canonical"](rows)
            rows["versions"][0][field] = value
            self.assertNotEqual(before, m["canonical"](rows))

    def test_unknown_identity_fails_closed(self):
        rows = self.sample()
        rows["gold"].append(dict(personUuid="no-source"))
        with self.assertRaisesRegex(ValueError,"WITHOUT_SOURCE"):
            m["canonical"](rows)
