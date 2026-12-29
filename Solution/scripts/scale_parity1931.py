"""Strict comparison of concurrent single-job and chained 40k trajectories."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import os
import sys

from fixed_inputs1931 import TAG, PINS

from stock2099_receipts import OUTCOMES

def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(value):
    return sha(json.dumps(value, sort_keys=True, separators=(',',':'), allow_nan=False).encode())


def commitments(cut, raw, receipt=None):
    quality = cut['quality']
    if sha(raw) != quality['decisionArchive']['sha256']:
        raise ValueError('PARITY_ARCHIVE')
    data = json.loads(gzip.decompress(raw))
    if data['cut'] != cut['cut'] or not data['g4'] or data.get('g4c') or data.get('blockRule','v9.2.0') != 'v9.2.0':
        raise ValueError('PARITY_CUT')
    if receipt is not None:
        fields = "run attempt sha seed order parent child configuration runtime decisionProfile seal".split()
        if data['header'] != {k:receipt[k] for k in fields} or data['blockRule'] != receipt['blockRule']:
            raise ValueError('PARITY_HEADER')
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
        # Only exact LogOdds ties after G4 share a rank. Keep every member.
        def tied(uid):
            if not uid:
                return None
            group, = (g for g in row['TieGroups'] if uid in g)
            return sorted(resolve(member) for member in group)
        ranks = (tied(raw['MelhorCandidatoUuid']), tied(raw['SegundoCandidatoUuid']))
        def observations(ids):
            return sorted(keys[str(i)] for i in ids)

        def origins(ids):
            return sorted(data['origins'][str(i)] for i in ids)

        def record(item):
            score = item['Scores'][0]
            return digest(dict(item, Id=keys[str(item['Id'])], Owner=resolve(item['Owner']),
                               OriginId=None if silver else origins([item['OriginId']]),
                               Scores=[dict(score, PessoaUuid=resolve(score['PessoaUuid']))]))

        members = sorted((resolve(u), (observations if silver else origins)(m))
                         for u,m in zip(row['People'], row['Membership'], strict=True))
        checks = sorted(digest(dict(c, Candidate=resolve(c['Candidate']),
                                    Current=observations(c['Current']),
                                    ConflictingRecords=observations(c['ConflictingRecords']),
                                    OutsideB1=sorted(map(record,c['OutsideB1'])))) for c in row['CpfChecks'])
        return (keys[str(row['Id'])], decision(raw, resolve), resolve(row['Links'][0]), ranks,
                members, checks, origins(row['SecureOrigins'] or []), row['Bands'], row['n'],
                row['distinctRecords'], sorted(map(record,row['Records'])))

    def translated(row):
        return dict(row, Translated=decision(row['Translated'], target))

    def cpf_results():
        # Validate each refusal and bind the entire result to its source.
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
        return sorted((keys[i], dict(r, anchor=target(r['anchor']), proposed=target(r['proposed'])))
                      for i,r in data['cpfResults'].items())

    q = {k:v for k,v in quality.items() if k not in (
        'decisionArchive','timing','historicalTimingWindowSeconds','observerMilliseconds',
        'processorInternal','processorPerformanceOver1200Seconds','resources')}
    q['stock'] = {k:quality['resources'][k] for k in ('stockBefore','stockAfter')}
    q['cpf2099'] = {k:v for k,v in q['cpf2099'].items() if not k.endswith('Ms')}
    if 'cost' in q['cpf2099']:
        q['cpf2099']['cost'] = {k:v for k,v in q['cpf2099']['cost'].items()
                                if not k.endswith(('Ms','Phases'))}
    # Compare the observed variant, including every candidate and its evidence.
    # Alternative simulations and UUID tie-winner histograms are not decisions.
    report = q['decision1931']
    q['decision1931'] = {k:report[k] for k in ('schema','cut')}
    q['criteria'] = data['criteria']
    for route in ('runner','cpf','silver'):
        totals = report[route]['totals']
        q['decision1931'][route] = totals
        rows = data[route]
        ids = {str(r['Id']) for r in rows}
        source = 'runner' if route == 'silver' else route
        if len(ids) != len(rows) or ids != data[source+'Results'].keys() or len(ids) != totals.get('evaluations',0):
            raise ValueError('PARITY_SOURCES')
        if route == 'cpf':
            q['cpfResults'] = cpf_results()
        q[route+'Observed'] = sorted(observed(r,route=='silver') for r in rows)
    q['admission'] = {k:v for k,v in cut.items() if k not in ('quality','publication')}
    q['publication'] = cut['publication']
    q['versions'] = sorted((keys[i],version(v)) for i,v in values.items())
    q['runnerResults'] = sorted((keys[i],translated(r)) for i,r in data['runnerResults'].items())
    return {k:digest(v) for k,v in q.items()}


def load(root, lane, env):
    source = root/f'receipt-{lane}-32'/'accepted-40k.json'
    r = json.loads(source.read_bytes())
    expected = dict(lane=lane, run=env['GITHUB_RUN_ID'], attempt='1', sha=env['GITHUB_SHA'],
                    complete=True, phase='complete', inputRelease=TAG, inputSha256=PINS[4],
                    seed=41709, order='B', expectedVersions=93421, expectedBases=40000,
                    decisionProfile='decades', blockRule='v9.2.0')
    blocks = [(1,32)] if lane == 'reference' else [(1,16),(17,24),(25,32)]
    if (any(r[k]!=v for k,v in expected.items()) or r.get('failure')
            or [(b['first'],b['last']) for b in r['blocks']]!=blocks
            or any(b['restoredStock']!='PASS' for b in r['blocks'][1:])
            or [c['cut'] for c in r['cuts']]!=list(range(1,33))
            or r['cuts'][-1]['completeBases']!=40000):
        raise ValueError('PARITY_TRAJECTORY')
    return r


def sign(root, receipt, cut):
    name = f"cut-{cut['cut']:02d}.json.gz"
    info = cut['quality']['decisionArchive']
    if info['file']!=name or info['replay']!='PASS':
        raise ValueError('PARITY_REPLAY')
    raw = (root/f"decisions-{receipt['lane']}-32"/name).read_bytes()
    return commitments(cut, raw, receipt)


def compare(root, report, env):
    if env['REFERENCE']!='success' or env['PARITY']!='success':
        raise ValueError('PARITY_INCOMPLETE')
    a, b = (load(root, lane, env) for lane in ('reference','parity'))
    for field in ('parent','child','configuration','runtime','observerSha256','seal',
                  'experiment1931','logicalDeliveries','prefixLogicalProfile','prefixVersions'):
        if a[field]!=b[field]:
            raise ValueError('PARITY_BINDING')
    for left,right in zip(a['cuts'],b['cuts'],strict=True):
        x,y = sign(root,a,left),sign(root,b,right)
        diff = sorted(k for k in x.keys() | y.keys() if x.get(k)!=y.get(k))
        report['cuts'].append(dict(cut=left['cut'], differences=diff, reference=x, parity=y))
        print('Cut', left['cut'], diff or 'PASS', flush=True)
    if any(c['differences'] for c in report['cuts']):
        raise ValueError('CHAIN_PARITY_DIVERGENCE')


def main():
    root, output = map(Path, sys.argv[1:])
    report = dict(run=os.environ['GITHUB_RUN_ID'], sha=os.environ['GITHUB_SHA'],
                  inputSha256=PINS[4], cuts=[], parity='FAIL', hundredAB='INVALID')
    try:
        compare(root,report,os.environ)
        report.update(parity='PASS', hundredAB='SUBJECT_TO_OWN_GATES')
    except Exception as exc:
        report['failure'] = str(exc) if isinstance(exc,ValueError) else type(exc).__name__
        raise
    finally:
        output.write_text(json.dumps(report,sort_keys=True,indent=1)+'\n')
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as summary:
            print('Strict parity',report['parity'],'— 100k A/B',report['hundredAB'],file=summary)


if __name__ == '__main__':
    main()
