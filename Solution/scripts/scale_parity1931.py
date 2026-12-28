"""Semantic receipt commitments. Source ZIPs from 51688739647, attempt 1."""
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import zipfile

BASE = 'ba9ba44c97781e1f8d870425073823eb13b72eec960dea4e2afd043cd561ca72'
DECISIONS = '4eb49543832e2dbfb4c91c1d454eca0143e0c23a38972f886214342b501d9ee5'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(value):
    return sha(json.dumps(value, sort_keys=True, separators=(',',':'), allow_nan=False).encode())


def commitments(cut, raw):
    quality = cut['quality']
    if sha(raw) != quality['decisionArchive']['sha256']:
        raise ValueError('PARITY_ARCHIVE')
    data = json.loads(gzip.decompress(raw))
    if data['cut'] != cut['cut'] or not data['g4'] or data.get('g4c'):
        raise ValueError('PARITY_CUT')
    values = data['versions']
    keys = {i:(v['base'], v['ordinal'], v['versao']) for i,v in values.items()}
    if len(keys) != len(set(keys.values())) or len(keys) != quality['versionPairs']['versions']:
        raise ValueError('PARITY_VERSIONS')
    groups = defaultdict(list)
    for i,v in values.items():
        if v['currentUuid']:
            groups[v['currentUuid'].lower()].append(keys[i])
    labels = {uid:digest(sorted(members)) for uid,members in groups.items()}

    def target(uid):
        return labels.get(uid.lower(),'retired') if uid else None

    def version(v):
        p = v['publication']
        return (v['estado'], v['metodo'], target(v['currentUuid']),
                p and (p['resultado_publicacao'],p['motivo_publicacao'],target(p['publishedUuid'])))

    def result(row):
        if 'Translated' in row:
            d = row['Translated']
            # Winner / runner-up roles within tied sets are not stable identifiers.
            return dict(row, Translated={k:v for k,v in d.items() if not k.endswith('Uuid')},
                        published=target(d['PessoaUuidResolvido']))
        return dict(row, anchor=target(row['anchor']), proposed=target(row['proposed']))

    q = {k:v for k,v in quality.items() if k not in (
        'decisionArchive','timing','historicalTimingWindowSeconds','observerMilliseconds',
        'processorInternal','processorPerformanceOver1200Seconds','resources')}
    q['stock'] = {k:quality['resources'][k] for k in ('stockBefore','stockAfter')}
    q['pairSafety'] = {k:v for k,v in q['pairSafety'].items() if k!='enforcement'}
    q['cpf2099'] = {k:v for k,v in q['cpf2099'].items() if not k.endswith('Ms') and k!='cost'}
    q['admission'] = {k:v for k,v in cut.items() if k not in ('quality','publication')}
    q['publication'] = {k:v for k,v in cut['publication'].items() if k!='stockDigests'}
    q['versions'] = sorted((keys[i],version(v)) for i,v in values.items())
    for route in ('runnerResults','cpfResults'):
        q[route] = sorted((keys[i],result(r)) for i,r in data[route].items())
    return {k:digest(v) for k,v in q.items()}


def compare(cut, archive):
    golden = json.loads(Path(__file__).with_name('scale_parity1931.json').read_bytes())
    expected = golden[cut['cut']-1]
    actual = commitments(cut, archive.read_bytes())
    return sorted(k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k))


if __name__ == '__main__':
    import sys
    receipt, archive = map(Path, sys.argv[1:])
    if sha(receipt.read_bytes()) != BASE or sha(archive.read_bytes()) != DECISIONS:
        raise ValueError('PARITY_REFERENCE')
    with zipfile.ZipFile(receipt) as z, zipfile.ZipFile(archive) as a:
        cuts = json.loads(z.read('accepted-40k.json'))['cuts']
        if [c['cut'] for c in cuts] != list(range(1,33)):
            raise ValueError('PARITY_REFERENCE')
        print(json.dumps([commitments(c,a.read(c['quality']['decisionArchive']['file'])) for c in cuts],sort_keys=True,indent=1))
