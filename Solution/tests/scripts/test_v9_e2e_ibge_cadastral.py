"""Auxiliary HTTP bridge contract; no model, scoring or scientific execution."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_v9_e2e_ibge_bridge_preflight import fixture, PREFLIGHT

SPEC = importlib.util.spec_from_file_location('flat_cadastral', ROOT / 'scripts/e2e_ibge_cadastral.py')
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
REFERENCE = '2026-11-22T00:00:00+00:00'


def dump(path, value):path.write_text(json.dumps(value) + '\n')


def make_source(root):
    fixture(root)
    header_path = root / 'ingestion/bridge-manifest.json'
    header = json.loads(header_path.read_bytes())
    header.update(pessoaSchemaVersao=1, dataReferencia=REFERENCE)
    for item in header['packages']:
        package = root / 'ingestion' / item['FileName']
        with zipfile.ZipFile(package) as archive:
            people = archive.read('pessoas.jsonl')
        with zipfile.ZipFile(package, 'w') as archive:
            archive.writestr('manifest.json', json.dumps(dict(formatoVersao=2, pessoaSchemaVersao=1,
                codigoSistemaOrigem=item['GestorCodigo'], dataReferencia=REFERENCE)))
            archive.writestr('pessoas.jsonl', people)
            archive.writestr('registros.jsonl', b'')
        item.update(PessoaSchemaVersao=1, sha256=MODULE.file_digest(package).upper())
    dump(header_path, header)
    PREFLIGHT.verify(root)


class FlatCadastralTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.v1, self.v2 = self.root / 'v1', self.root / 'v2'
        self.v1.mkdir()
        make_source(self.v1)

    def convert(self):return MODULE.materialize(self.v1, self.v2)

    def mutate_zip(self, field, value):
        header_path = self.v2 / 'ingestion/bridge-manifest.json'
        header = json.loads(header_path.read_bytes())
        item = header['packages'][0]
        package = self.v2 / 'ingestion' / item['FileName']
        with zipfile.ZipFile(package) as archive:data = {n: archive.read(n) for n in archive.namelist()}
        if field == 'manifest':
            manifest = json.loads(data['manifest.json']);manifest['dataReferencia'] = value
            data['manifest.json'] = json.dumps(manifest).encode()
        elif field == 'records':data['registros.jsonl'] = value
        else:
            rows = data['pessoas.jsonl'].splitlines()
            person = json.loads(rows[0]);person[field] = value
            rows[0] = json.dumps(person).encode();data['pessoas.jsonl'] = b'\n'.join(rows) + b'\n'
        with zipfile.ZipFile(package, 'w') as archive:
            for name, raw in data.items():archive.writestr(name, raw)
        item['sha256'] = MODULE.file_digest(package).upper()
        dump(header_path, header)

    def test_all_1000_rows_four_packages_transport_only_and_source_bytes_immutable(self):
        before = {p.relative_to(self.v1): MODULE.file_digest(p) for p in self.v1.rglob('*') if p.is_file()}
        receipt = self.convert()
        self.assertEqual(1000, receipt['versions'])
        self.assertEqual(4, len(receipt['packages']))
        self.assertTrue(all(receipt[k] for k in ('oracleUnchanged', 'otherPersonFieldsUnchanged', 'recordsUnchanged', 'orderingUnchanged')))
        self.assertEqual(before, {p.relative_to(self.v1): MODULE.file_digest(p) for p in self.v1.rglob('*') if p.is_file()})
        self.assertEqual(PREFLIGHT.verify(self.v1)['materializedObservations'], PREFLIGHT.verify(self.v2)['materializedObservations'])
        header = json.loads((self.v2 / 'ingestion/bridge-manifest.json').read_bytes())
        self.assertEqual(7, header['pessoaSchemaVersao'])
        for item in header['packages']:
            path = self.v2 / 'ingestion' / item['FileName']
            with zipfile.ZipFile(path) as archive:
                manifest = json.loads(archive.read('manifest.json'))
                self.assertEqual(7, manifest['pessoaSchemaVersao'])
                self.assertEqual(f"ENTREGA_{item['GestorCodigo']}_{manifest['codigoSistemaOrigem']}_v2_{MODULE.file_digest(path)}.zip", path.name)
                for raw in archive.read('pessoas.jsonl').splitlines():
                    self.assertEqual(REFERENCE, json.loads(raw)['dataReferenciaCadastral'])
        with self.assertRaises(ValueError):self.convert()

    def test_rehashed_person_relationship_stamp_manifest_and_records_tampering_rejected(self):
        for field, value in [('codigoPessoaOrigem', 'DIFFERENT_SOURCE'), ('dataReferenciaCadastral', '2026-11-23T00:00:00Z'),
                             ('nomeCompleto', 'CHANGED'), ('manifest', '2026-11-23T00:00:00Z'), ('records', b'{}\n')]:
            with self.subTest(field=field):
                if self.v2.exists():__import__('shutil').rmtree(self.v2)
                self.convert();self.mutate_zip(field, value)
                with self.assertRaises(ValueError):MODULE.verify(self.v1, self.v2)

    def test_multiple_versions_keep_1000_bases_and_full_version_denominator(self):
        import copy
        import csv
        folder = self.v1 / 'ingestion'
        hpath = folder / 'bridge-manifest.json';header = json.loads(hpath.read_bytes())
        truth_path = folder / 'bridge-truth.jsonl'
        truth = [json.loads(row) for row in truth_path.read_text().splitlines()]
        csv_path = self.v1 / 'corpus/observacoes.csv'
        with csv_path.open('a', newline='') as output:
            writer = csv.writer(output)
            for item in header['packages']:
                row = copy.deepcopy(next(r for r in truth if r['GestorCodigo'] == item['GestorCodigo']))
                row['ObservationId'] += '-SECOND'
                row['OpaquePersonId'] += '-SECOND'
                truth.append(row)
                writer.writerow((row['ObservationId'], row['BasePersonId'], row['Partition'], row['SyntheticGestor']))
                package = folder / item['FileName']
                with zipfile.ZipFile(package) as archive:data = {n: archive.read(n) for n in archive.namelist()}
                data['pessoas.jsonl'] += (json.dumps(dict(idPessoaEntrega=row['OpaquePersonId'],
                    codigoPessoaOrigem=row['OpaquePersonId'])) + '\n').encode()
                with zipfile.ZipFile(package, 'w') as archive:
                    for name, raw in data.items():archive.writestr(name, raw)
                item.update(PeopleCount=item['PeopleCount'] + 1, sha256=MODULE.file_digest(package).upper())
        truth_path.write_text(''.join(json.dumps(row) + '\n' for row in truth))
        header.update(sourceObservationCount=1004, materializedObservationCount=1004)
        header['truthSidecar']['sha256'] = MODULE.file_digest(truth_path).upper();dump(hpath, header)
        oracle_path = self.v1 / 'corpus/gabarito.json';oracle = json.loads(oracle_path.read_bytes())
        oracle['observations'] = 1004;dump(oracle_path, oracle)
        meta_path = self.v1 / 'corpus/generation-manifest.json';meta = json.loads(meta_path.read_bytes())
        for item in meta['outputs']:item['sha256'] = MODULE.file_digest(self.v1 / 'corpus' / item['path']).upper()
        dump(meta_path, meta)
        PREFLIGHT.verify(self.v1)
        result = self.convert()
        self.assertEqual((1000, 1004), (result['baseIdentities'], result['versions']))
        self.assertEqual(1004, PREFLIGHT.verify(self.v2)['materializedObservations'])

    def test_truth_semantics_or_order_rejected_even_with_updated_truth_digest(self):
        for reorder in (False, True):
            with self.subTest(reorder=reorder):
                if self.v2.exists():__import__('shutil').rmtree(self.v2)
                self.convert()
                path = self.v2 / 'ingestion/bridge-truth.jsonl'
                rows = path.read_text().splitlines()
                if reorder:rows[0], rows[1] = rows[1], rows[0]
                else:
                    row = json.loads(rows[0]);row['BasePersonId'] = 'CHANGED';rows[0] = json.dumps(row)
                path.write_text('\n'.join(rows) + '\n')
                hpath = self.v2 / 'ingestion/bridge-manifest.json';header = json.loads(hpath.read_bytes())
                header['truthSidecar']['sha256'] = MODULE.file_digest(path).upper();dump(hpath, header)
                with self.assertRaises(ValueError):MODULE.verify(self.v1, self.v2)

    def test_oracle_metadata_package_count_and_version_tampering_rejected(self):
        for mutation in ('oracle', 'metadata', 'count', 'boolean', 'missing'):
            with self.subTest(mutation=mutation):
                if self.v2.exists():__import__('shutil').rmtree(self.v2)
                self.convert()
                hpath = self.v2 / 'ingestion/bridge-manifest.json';header = json.loads(hpath.read_bytes())
                if mutation == 'oracle':(self.v2 / 'corpus/gabarito.json').write_text('{}')
                elif mutation == 'metadata':header['additionalMetadata'] = {'unexpected': True}
                elif mutation == 'count':header['packages'][0]['PeopleCount'] -= 1
                elif mutation == 'boolean':header['pessoaSchemaVersao'] = True
                else:header['packages'].pop()
                dump(hpath, header)
                with self.assertRaises(ValueError):MODULE.verify(self.v1, self.v2)

    def test_public_receipt_rejects_mismatched_digests_counts_types_and_private_fields(self):
        import copy
        receipt = self.convert()
        for field, value in [('versions', True), ('sourceSchema', True), ('oracleUnchanged', False),
                             ('unexpectedPrivateField', 'PRIVATE_PAYLOAD')]:
            bad = copy.deepcopy(receipt);bad[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):MODULE.validate_receipt(bad)
        for field, value in [('people', -1), ('people', True), ('peopleV2WithoutStampSha256', 'b' * 64),
                             ('manager', 'PRIVATE_DATA')]:
            bad = copy.deepcopy(receipt);bad['packages'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):MODULE.validate_receipt(bad)
        bad = copy.deepcopy(receipt);bad['corpusFilesSha256']['PRIVATE_NAME'] = 'a' * 64
        with self.assertRaises(ValueError):MODULE.validate_receipt(bad)

    def test_F1_requires_valid_transport_and_legacy_scope_remains_supported(self):
        import copy
        import e2e_accepted2099
        spec = importlib.util.spec_from_file_location('f1_evidence', ROOT / 'scripts/e2e-integral-dev-evidence.py')
        evidence = importlib.util.module_from_spec(spec);spec.loader.exec_module(evidence)
        temp, out = self.root / 'runner', self.root / 'output'
        temp.mkdir();out.mkdir()
        sha, run, attempt = 'a' * 40, '123', '1'
        (temp / 'harness-resources').write_text('1 1 1')
        dump(out / 'apoio-tipo.json', {})
        repeat = dict(schema='V9_DEV_INCREMENTAL_REPEAT_1K_V2', run=run, attempt=attempt,
            rounds=[dict(attempt='bank-1', plan=dict(commit=sha)), dict(attempt='bank-2', plan=dict(commit=sha))],
            acceptedDevProfiles=['proof'], functionalStatus='PASS', p3Passed=True,
            acceptanceEvaluated=True, reproducible=True, divergentCuts=[], diagnosticCuts=list(range(8)))
        dump(temp / 'v9-incremental-repeat.json', repeat)
        env = dict(RUNNER_TEMP=str(temp), GITHUB_SHA=sha, GITHUB_RUN_ID=run, GITHUB_RUN_ATTEMPT=attempt)
        env.update({name + '_STEP': 'success' for name in ('ADMISSION', 'CHECKOUT', 'CUSTODY',
            'ISOLATION', 'HTTP', 'CONTRACTS', 'APOIO', 'RUNTIME', 'CLEANUP', 'REPEAT')})
        transport = self.convert()
        with patch.dict(__import__('os').environ, env), patch.object(evidence, 'OUT', out), \
             patch.object(evidence, 'inspect_run', return_value={'other': True}), \
             patch.object(evidence, 'typed_apoio_receipt', return_value=True), \
             patch.object(e2e_accepted2099, 'selected', return_value=True), \
             patch.object(e2e_accepted2099, 'read_reports', return_value=['proof']):
            self.assertEqual(1, evidence.incremental_1k())
            dump(out / 'ibge-cadastral-transport-parity.json', transport)
            self.assertEqual(1, evidence.incremental_1k())
            from accepted2099_states import aggregate, record
            counts = aggregate({1:'PROVISORIA', 2:'REFERENCIA'}, {1:'REFERENCIA', 2:'REFERENCIA'})
            for base in (1, 2):
                record(base, counts)
            self.assertEqual(0, evidence.incremental_1k())
            receipt = json.loads((temp / 'e2e-integral-dev.json').read_bytes())
            self.assertEqual(receipt['progressiveStatesByBase'], {'1':counts, '2':counts})
            self.assertEqual(receipt['acceptedDevProfiles'], ['proof'])
            self.assertEqual(transport, json.loads((temp / 'e2e-integral-dev.json').read_bytes())['ibgeCadastralTransport'])
            invalid = copy.deepcopy(transport);invalid['versions'] += 1
            dump(out / 'ibge-cadastral-transport-parity.json', invalid)
            self.assertEqual(1, evidence.incremental_1k())
            (out / 'ibge-cadastral-transport-parity.json').unlink()
            repeat.pop('acceptedDevProfiles');dump(temp / 'v9-incremental-repeat.json', repeat)
            with patch.object(e2e_accepted2099, 'selected', return_value=False):
                self.assertEqual(0, evidence.incremental_1k())


if __name__ == '__main__':unittest.main()
