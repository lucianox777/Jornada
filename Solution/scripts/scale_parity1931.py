"""Semantic receipt commitments. Source ZIPs from 51688739647, attempt 1."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import zipfile

from stock2099_receipts import OUTCOMES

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

    def decision(d, resolve):
        return dict(status=d['Status'], reason=d['Motivo'], destination=resolve(d['PessoaUuidResolvido']),
                    best=d['MelhorScore'], second=d['SegundoScore'], margin=d['Margem'])

    def observed(row, silver):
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
        ranks = (tied(raw['MelhorCandidatoUuid']), tied(raw['SegundoCandidatoUuid']))
        return (keys[str(row['Id'])], decision(raw, resolve),
                resolve(row['Links'][0]), ranks)

    def translated(row):
        return dict(row, Translated=decision(row['Translated'], target))

    def cpf_results():
        # Validate each archive internally, including refusal reasons. Only
        # commit source coverage and outcome totals across package orders.
        summary = quality['cpf2099']
        outcomes = Counter()
        for row in data['cpf']:
            result = data['cpfResults'][str(row['Id'])]
            proposal = target(result['proposed'])
            anchor = target(result['anchor'])
            raw = row['Decisions'][0]
            approved = result['outcome'] == 'CPF_PRIMEIRA_ANCORA_GOLD_2099'
            if (result['outcome'] not in OUTCOMES or anchor is None
                    or target(row['Links'][0]) != proposal
                    or approved != (proposal is not None)
                    or approved and (proposal != anchor or raw['Status'] != 0
                                     or target(raw['PessoaUuidResolvido']) != proposal)):
                raise ValueError('PARITY_CPF_BINDING')
            outcomes[result['outcome']] += 1
        count = len(data['cpf'])
        accepted = outcomes['CPF_PRIMEIRA_ANCORA_GOLD_2099']
        if (summary['evaluations'] != count or summary['approved'] != accepted
                or summary['rejected'] != count - accepted
                or set(summary['outcomes']) != OUTCOMES
                or any(summary['outcomes'][k] != outcomes[k] for k in OUTCOMES)):
            raise ValueError('PARITY_CPF_TOTALS')
        return sorted(keys[i] for i in data['cpfResults'])

    q = {k:v for k,v in quality.items() if k not in (
        'decisionArchive','timing','historicalTimingWindowSeconds','observerMilliseconds',
        'processorInternal','processorPerformanceOver1200Seconds','resources')}
    q['stock'] = {k:quality['resources'][k] for k in ('stockBefore','stockAfter')}
    q['pairSafety'] = {k:v for k,v in q['pairSafety'].items() if k!='enforcement'}
    transient = {'cost','b1ComparedRecords','b1ScoreableRecords','currentComparedRecords',
                 'currentScoreableRecords','bestTies','outcomes'}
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
        if route == 'cpf':
            q['cpfSources'] = cpf_results()
        else:
            q[route+'Observed'] = sorted(observed(r,route=='silver') for r in rows)
    q['admission'] = {k:v for k,v in cut.items() if k not in ('quality','publication')}
    q['publication'] = {k:v for k,v in cut['publication'].items() if k!='stockDigests'}
    q['versions'] = sorted((keys[i],version(v)) for i,v in values.items())
    q['runnerResults'] = sorted((keys[i],translated(r)) for i,r in data['runnerResults'].items())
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
