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
    if data['cut'] != cut['cut'] or not data['g4'] or data.get('g4c') or data.get('blockRule','v9.2.0') != 'v9.2.0':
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
        return labels[uid.lower()] if uid else None

    def version(v):
        p = v['publication']
        return (v['estado'], v['metodo'], target(v['currentUuid']),
                p and (p['resultado_publicacao'],p['motivo_publicacao'],target(p['publishedUuid'])))

    def decision(d, resolve, *, cpf=False):
        # PessoaUuidResolvido does NOT end in Uuid. Never commit it twice.
        # CPF reads a moving intra-package snapshot. A different losing
        # comparison or confidence is not a different identity decision.
        out = dict(status=d['Status'], reason=d['Motivo'], destination=resolve(d['PessoaUuidResolvido']))
        if not cpf:
            out.update(best=d['MelhorScore'], second=d['SegundoScore'], margin=d['Margem'])
        return out

    def observed(row, silver, cpf):
        def resolve(uid):
            if not silver or not uid:
                return target(uid)
            members = row['Membership'][row['People'].index(uid)]
            if not members:
                raise ValueError('PARITY_SILVER')
            return sorted(keys[str(i)] for i in members)
        raw = row['Decisions'][0]
        # The archive groups exact LogOdds ties after G4. Gold and Silver
        # rank a frozen universe, unlike the successive CPF assessments.
        def tied(uid):
            if not uid:
                return None
            group, = (g for g in row['TieGroups'] if uid in g)
            return sorted(resolve(member) for member in group)
        ranks = None if cpf else (tied(raw['MelhorCandidatoUuid']), tied(raw['SegundoCandidatoUuid']))
        return (keys[str(row['Id'])], decision(raw, resolve, cpf=cpf),
                resolve(row['Links'][0]), ranks)

    def translated(row):
        return dict(row, Translated=decision(row['Translated'], target))

    def assessment(row):
        return dict(outcome=row['outcome'], anchor=target(row['anchor']), proposed=target(row['proposed']))

    q = {k:v for k,v in quality.items() if k not in (
        'decisionArchive','timing','historicalTimingWindowSeconds','observerMilliseconds',
        'processorInternal','processorPerformanceOver1200Seconds','resources')}
    q['stock'] = {k:quality['resources'][k] for k in ('stockBefore','stockAfter')}
    q['pairSafety'] = {k:v for k,v in q['pairSafety'].items() if k!='enforcement'}
    transient = {'cost','b1ComparedRecords','b1ScoreableRecords','currentComparedRecords',
                 'currentScoreableRecords','bestTies'}
    q['cpf2099'] = {k:v for k,v in q['cpf2099'].items() if not k.endswith('Ms') and k not in transient}
    # Retain outcomes of observed variant 0. Strata of arbitrary tied winners
    # and static counterfactuals remain available in the unmodified receipt.
    report = q['decision1931']
    q['decision1931'] = {k:report[k] for k in ('schema','cut')}
    q['criteria'] = data['criteria']
    for route in ('runner','cpf','silver'):
        totals = report[route]['totals']
        q['decision1931'][route] = {k:v for k,v in totals.items()
            if route != 'cpf' or k in ('evaluations','true','false','linkedMixed','withTrue','withoutTrue')}
        rows = data[route]
        ids = {str(r['Id']) for r in rows}
        source = 'runner' if route == 'silver' else route
        if len(ids) != len(rows) or ids != data[source+'Results'].keys() or len(ids) != totals.get('evaluations',0):
            raise ValueError('PARITY_SOURCES')
        q[route+'Observed'] = sorted(observed(r,route=='silver',route=='cpf') for r in rows)
    q['admission'] = {k:v for k,v in cut.items() if k not in ('quality','publication')}
    q['publication'] = {k:v for k,v in cut['publication'].items() if k!='stockDigests'}
    q['versions'] = sorted((keys[i],version(v)) for i,v in values.items())
    for route,result in (('runnerResults',translated),('cpfResults',assessment)):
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
