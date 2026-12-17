"""Apply the existing v1/v7 cadastral transport to the auxiliary flat IBGE bridge.

The frozen producer and its original files are never modified. No identity field,
oracle, ordering, business date or factual record may change.
"""
import argparse
import copy
import hashlib
from itertools import zip_longest
from pathlib import Path
import shutil
import re
import tempfile
import zipfile

from v9_corpus_parity import canonical, compare_packages, file_digest, parse, require
from v9_prepare_cadastral_corpus import stamp_package, write_json


def validate_receipt(value):
    require(set(value) == {'schema', 'sourceSchema', 'targetSchema', 'packages', 'versions', 'baseIdentities',
        'corpusFilesSha256', 'truthWithoutTransportSha256', 'oracleUnchanged',
        'otherPersonFieldsUnchanged', 'recordsUnchanged', 'orderingUnchanged'}, 'FLAT_RECEIPT_FIELDS')
    require(value['schema'] == 'IBGE_FLAT_CADASTRAL_TRANSPORT_V1'
        and type(value['sourceSchema']) is int and value['sourceSchema'] == 1
        and type(value['targetSchema']) is int and value['targetSchema'] == 7
        and type(value['baseIdentities']) is int and value['baseIdentities'] == 1000
        and type(value['versions']) is int and 1000 <= value['versions'] <= 4000, 'FLAT_RECEIPT_VERSION')
    require(all(value[k] is True for k in ('oracleUnchanged', 'otherPersonFieldsUnchanged',
        'recordsUnchanged', 'orderingUnchanged')), 'FLAT_RECEIPT_PARITY')
    sha = lambda x: isinstance(x, str) and re.fullmatch('[0-9a-f]{64}', x)
    require(sha(value['truthWithoutTransportSha256']), 'FLAT_RECEIPT_TRUTH')
    corpus = value['corpusFilesSha256']
    require(isinstance(corpus, dict) and set(corpus) == {'gabarito.json', 'observacoes.csv',
        'pessoas_verdade.csv', 'generation-manifest.json'} and all(sha(v) for v in corpus.values()),
        'FLAT_RECEIPT_CORPUS')
    packages = value['packages']
    require(isinstance(packages, list) and len(packages) == 4, 'FLAT_RECEIPT_PACKAGES')
    managers = set()
    for p in packages:
        require(set(p) == {'manager', 'people', 'peopleV1Sha256', 'peopleV2WithoutStampSha256',
            'recordsSha256', 'manifestWithoutSchemaVersionSha256'}
            and p['manager'] in ('SEHAB', 'SMADS', 'SMDET', 'SMS') and p['manager'] not in managers
            and type(p['people']) is int and 0 < p['people'] <= 1000
            and all(sha(p[k]) for k in ('peopleV1Sha256', 'peopleV2WithoutStampSha256',
                'recordsSha256', 'manifestWithoutSchemaVersionSha256'))
            and p['peopleV1Sha256'] == p['peopleV2WithoutStampSha256'], 'FLAT_RECEIPT_PACKAGE')
        managers.add(p['manager'])
    require(sum(p['people'] for p in packages) == value['versions'], 'FLAT_RECEIPT_COUNT')
    return value


def checked_file(folder, name):
    require(isinstance(name, str) and Path(name).name == name and name not in ('', '.', '..')
            and '/' not in name and '\\' not in name, 'FLAT_PATH')
    path = folder / name
    require(path.is_file() and not path.is_symlink(), 'FLAT_FILE')
    return path


def corpus_hashes(root):
    require(root.is_dir() and not root.is_symlink(), 'FLAT_CORPUS')
    result = {}
    for path in root.rglob('*'):
        require(not path.is_symlink(), 'FLAT_SYMLINK')
        if path.is_file():result[path.relative_to(root).as_posix()] = file_digest(path)
    require({'gabarito.json', 'observacoes.csv', 'pessoas_verdade.csv', 'generation-manifest.json'} <= result.keys(), 'FLAT_ORACLE')
    return result


def verify(v1, v2):
    source = corpus_hashes(v1 / 'corpus')
    require(source == corpus_hashes(v2 / 'corpus'), 'FLAT_ORACLE_CHANGED')
    folders = [root / 'ingestion' for root in (v1, v2)]
    headers = [parse(checked_file(folder, 'bridge-manifest.json').read_bytes()) for folder in folders]
    normalized = copy.deepcopy(headers)
    groups = []
    for folder, header, norm, version in zip(folders, headers, normalized, (1, 7)):
        require(type(norm.pop('pessoaSchemaVersao')) is int and header['pessoaSchemaVersao'] == version, 'FLAT_VERSION')
        truth = checked_file(folder, header['truthSidecar']['path'])
        require(header['truthSidecar']['sha256'].lower() == file_digest(truth), 'FLAT_TRUTH_SHA')
        norm['truthSidecar'].pop('sha256')
        require(isinstance(header['packages'], list) and len(header['packages']) == 4, 'FLAT_MANAGERS')
        group = {}
        for item, normalized_item in zip(header['packages'], norm['packages']):
            manager = item['GestorCodigo']
            require(manager in ('SEHAB', 'SMADS', 'SMDET', 'SMS') and manager not in group, 'FLAT_MANAGER')
            package = checked_file(folder, item['FileName'])
            require(item['sha256'].lower() == file_digest(package), 'FLAT_ZIP_SHA')
            require(type(item['PessoaSchemaVersao']) is int and item['PessoaSchemaVersao'] == version, 'FLAT_PACKAGE_VERSION')
            for field in ('FileName', 'sha256', 'PessoaSchemaVersao'):normalized_item.pop(field)
            group[manager] = package
        require(set(group) == {'SEHAB', 'SMADS', 'SMDET', 'SMS'}, 'FLAT_MANAGER_COVERAGE')
        groups.append(group)
    require(canonical(normalized[0]) == canonical(normalized[1]), 'FLAT_METADATA')
    packages = [dict(manager=manager, **compare_packages(groups[0][manager], groups[1][manager]))
                for manager in sorted(groups[0])]
    transport = {groups[0][manager].name: groups[1][manager].name for manager in groups[0]}
    counts = 0
    bases = set()
    truth_digest = hashlib.sha256()
    paths = [checked_file(folder, header['truthSidecar']['path']) for folder, header in zip(folders, headers)]
    with paths[0].open('rb') as left, paths[1].open('rb') as right:
        for a, b in zip_longest(left, right):
            require(a is not None and b is not None, 'FLAT_TRUTH_COUNT')
            before, after = parse(a), parse(b)
            name = before['PackageFileName']
            require(name in transport and after['PackageFileName'] == transport[name], 'FLAT_TRUTH_TRANSPORT')
            after['PackageFileName'] = name
            require(canonical(before) == canonical(after), 'FLAT_TRUTH_FIELDS')
            truth_digest.update(canonical(before).encode() + b'\n')
            bases.add(before['BasePersonId'])
            counts += 1
    oracle = parse((v1 / 'corpus/gabarito.json').read_bytes())
    require(counts == sum(item['people'] for item in packages) == headers[0]['materializedObservationCount']
        == oracle['observations'] and len(bases) == oracle['people'], 'FLAT_MULTIPLICITY')
    return dict(schema='IBGE_FLAT_CADASTRAL_TRANSPORT_V1', sourceSchema=1, targetSchema=7,
                packages=packages, versions=counts, baseIdentities=len(bases), corpusFilesSha256=source,
                truthWithoutTransportSha256=truth_digest.hexdigest(), oracleUnchanged=True,
                otherPersonFieldsUnchanged=True, recordsUnchanged=True, orderingUnchanged=True)


def materialize(v1, v2):
    require(v1.is_dir() and not v1.is_symlink() and not v2.exists() and not v2.is_symlink(), 'FLAT_DESTINATION')
    old = v1 / 'ingestion'
    header = parse(checked_file(old, 'bridge-manifest.json').read_bytes())
    require(header['pessoaSchemaVersao'] == 1, 'FLAT_SOURCE_VERSION')
    with tempfile.TemporaryDirectory(dir=v2.parent) as work:
        staging = Path(work) / 'v2'
        new = staging / 'ingestion'
        new.mkdir(mode=0o700, parents=True)
        shutil.copytree(v1 / 'corpus', staging / 'corpus')
        transport = {}
        for item in header['packages']:
            name = item['FileName']
            original = checked_file(old, name)
            require(file_digest(original) == item['sha256'].lower(), 'FLAT_SOURCE_SHA')
            current, sha = stamp_package(original, new / 'candidate.zip', item['GestorCodigo'], header['dataReferencia'])
            transport[name] = current
            item.update(FileName=current, sha256=sha, PessoaSchemaVersao=7)
        sidecar = checked_file(old, header['truthSidecar']['path'])
        require(file_digest(sidecar) == header['truthSidecar']['sha256'].lower(), 'FLAT_SOURCE_TRUTH_SHA')
        with sidecar.open('rb') as source, (new / 'bridge-truth.jsonl').open('xb') as target:
            for raw in source:
                row = parse(raw)
                row['PackageFileName'] = transport[row['PackageFileName']]
                target.write((canonical(row) + '\n').encode())
        header.update(pessoaSchemaVersao=7)
        header['truthSidecar']['sha256'] = file_digest(new / 'bridge-truth.jsonl').upper()
        write_json(new / 'bridge-manifest.json', header)
        receipt = validate_receipt(verify(v1, staging))
        write_json(staging / 'cadastral-transport-parity.json', receipt)
        staging.rename(v2)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('v1', type=Path)
    parser.add_argument('v2', type=Path)
    args = parser.parse_args()
    try:materialize(args.v1, args.v2)
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile):
        raise SystemExit('IBGE_CADASTRAL_TRANSPORT_FAILED') from None
