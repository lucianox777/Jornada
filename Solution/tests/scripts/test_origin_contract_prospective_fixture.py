"""Prospective functional input, historical input and private-log boundary."""
import hashlib
import io
import json
from pathlib import Path
import re
import runpy
import types
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import incremental_directed_fact as directed


class OriginContractProspectiveFixtureTests(unittest.TestCase):
    def test_historical_zip_and_each_other_logical_field_are_preserved(self):
        historical = ROOT / 'tests/fixtures/ingestao/P3_fato_sem_atribuicao'
        with patch.object(directed, 'FIXTURE', historical):
            self.assertEqual(hashlib.sha256(directed.package()).hexdigest(),
                '61c07e702d7ee3f038eda36b3f6eae496bf3f65fec4d909e2c5aa95418f36b9a')
        current = directed.package()
        self.assertEqual(hashlib.sha256(current).hexdigest(), directed.PACKAGE_SHA)
        with ZipFile(io.BytesIO(current)) as z:
            self.assertEqual(z.namelist(), ['manifest.json', 'pessoas.jsonl', 'registros.jsonl'])
            for name in ('manifest.json', 'registros.jsonl'):
                self.assertEqual(z.read(name), (historical / name).read_bytes())
            before = [json.loads(x) for x in (historical / 'pessoas.jsonl').read_text().splitlines()]
            after = [json.loads(x) for x in z.read('pessoas.jsonl').splitlines()]
        self.assertEqual(after[0].pop('codigoPessoaOrigem'), 'FONTE-ENG-P3-PENDENTE')
        self.assertEqual(before, after)
        receipt = directed.receipt('commit', 'run', '1', 11)
        self.assertEqual(receipt['schema'], 'P3_DIRECTED_FACT_V2')
        self.assertFalse(receipt['statisticsIncluded'])
        self.assertEqual(receipt['packageSha256'], directed.PACKAGE_SHA)

    def test_browser_fixture_has_the_same_persistent_key_in_form_and_json(self):
        package = types.ModuleType("playwright")
        package.__path__ = []
        browser = types.ModuleType("playwright.sync_api")
        browser.sync_playwright = lambda: None
        with patch.dict(sys.modules, {"playwright": package, "playwright.sync_api": browser}):
            fixture = runpy.run_path(str(ROOT / 'scripts/test-devconsole-browser-ui.py'))
        person = fixture['PERSON']
        template = fixture['TEMPLATE']
        self.assertEqual(person.get('codigoPessoaOrigem'), 'UI-SYNTH-SOURCE-1')
        self.assertEqual(json.loads(template['pessoasJsonl'])['codigoPessoaOrigem'],
                         template['codigoPessoaOrigem'])

    def test_catalog_diagnostic_does_not_export_private_or_arbitrary_text(self):
        action = (ROOT.parent / '.github/actions/v9-dev-full-1k/action.yml').read_text()
        snippet = re.search(r'python3 - "\$root/catalog.log" <<\'PY\'\n(.*?)\n        PY', action, re.S)
        self.assertIsNotNone(snippet)
        code = textwrap.dedent(snippet.group(1))
        good = 'V9_DEV_E2E_FAILURE stage=catalog type=InvalidDataException code=RUNNER_V9_DEV_E2E_CATALOG_PIN_MISMATCH'
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / 'catalog.log'
            log.write_text('private-canary-do-not-export\n' + good + '\n' + good + ' private-canary-do-not-export\n' +
                           'V9_DEV_E2E_FAILURE stage=private-canary-do-not-export type=InvalidDataException code=UNCLASSIFIED\n')
            result = subprocess.run([sys.executable, '-c', code, str(log)], check=True, capture_output=True, text=True)
        self.assertEqual(result.stdout, good + '\n')
        self.assertEqual(result.stderr, '')
