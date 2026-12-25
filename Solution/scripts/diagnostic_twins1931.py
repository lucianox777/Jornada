"""Offline diagnostic only for synthetic DEV 51543525024/1. Never publishes identities."""
import gzip
import hashlib
import json
import runpy
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict
from itertools import combinations
from math import log
from pathlib import Path
from tempfile import TemporaryDirectory

from decision_aggregate1931 import CHOICES, classify
from decision_archive1931 import replay, twins
from incremental_p5_corpus import aggregate_digest


CONTROLS = ('', *CHOICES)
RULES = ('G1', 'G2', 'G3', 'G4', 'G5', 'G6', 'G7')
SCENARIOS = CONTROLS + RULES


def exclusions(pair, a, b):
    """Ordering follows the six archived scenarios, then the seven static contrasts."""
    same_date = pair['Mask'] == 7
    veto_date = pair['Mask'] == 0
    exact = pair['Mother'] == 'ExactFull'
    similar = exact or pair['Mother'] == 'HighFull'
    differs = bool(a and b and a != b and same_date)
    # The second family is defined by the archived nominal level alone.
    weak = same_date and pair['Person'] in ('ExactLast', 'Other')
    g1 = differs and exact
    g4 = weak and exact
    return (False, False, False, False, veto_date, False,
            g1, differs and similar, g1 or veto_date,
            g4, weak and similar, g4 or veto_date, weak and pair['Mother'] == 'Missing')


def read(doc, archive, k):
    q = doc['cuts'][k-1]['quality']
    meta = q['decisionArchive']
    assert meta['file'] == f'cut-{k:02d}.json.gz'
    data = archive.read(meta['file'])
    assert hashlib.sha256(data).hexdigest() == meta['sha256'] and len(data) == meta['bytes']
    x = json.loads(gzip.decompress(data))
    assert x['variants'] == ['observed', *CHOICES]
    assert x['cut'] == k and all(value == doc[key] for key,value in x['header'].items())
    assert all(q['decision1931'][key] == value for key,value in replay(x).items())
    return x


def norm(s):
    if not s:
        return ''
    return ' '.join(''.join((c for c in unicodedata.normalize('NFD', s.upper()) if unicodedata.category(c) != 'Mn')).split())


titles = set('DR DRA DOUTOR DOUTORA SGTO SARGENTO TENENTE MAJOR CAPITAO CORONEL GENERAL GOVERNADOR GOVERNADORA'.split())


def first(name):
    t = norm(name).split()
    return t[int(len(t) > 2 and t[0].strip('.,') in titles)].strip('.,') if t else None


def corpus(doc):
    with TemporaryDirectory() as t:
        root = Path(t)
        cuts, p = runpy.run_path('scripts/incremental-p5-groups.py')['materialize'](root, False, blocks=4, decades=True)
        assert [aggregate_digest([d['content'] for d in block['deliveries']]) for block in p['proofs']] == doc['logicalDeliveries']
        families = twins(root / 'fixture-v1/twins1931.txt', {i for c in cuts for i in c['origins'].values()})
        labels = {}
        table = []
        for cut in cuts:
            with zipfile.ZipFile(root / 'packages' / cut['file']) as z:
                for line in z.open('pessoas.jsonl'):
                    row = json.loads(line)
                    b = cut['origins'][row['codigoPessoaOrigem']]
                    n = first(row.get('nomeCompleto'))
                    table.append((b, cut['ordinal'], labels.setdefault(n, len(labels) + 1) if n else None, bool(row.get('cpf')), cut['manager']))
        return (table, families)


def index(s):
    return int(s[:8], 16)


def groups(x, j):
    """Rebuild complete-link Silver from the original compatible, bidirectional edges."""
    silver = x['silver']
    people = {i: i for i in range(1, len(silver) + 1)}
    team = {i: {i} for i in people}
    p = x['criteria']['MinimumPair']
    minimum = log(p / (1 - p))
    edges = {(i, index(r['Owner'])): r for i, row in enumerate(silver, 1) for r in row['Records']}
    valid = set()
    order = []
    for a, b in x['edges']:
        ab, ba = (edges[a, b], edges[b, a])
        if ab['drop'][j] or not ab['Compatible']:
            continue
        value = min(ab['Scores'][j if j < len(CONTROLS) else 0]['LogOdds'], ba['Scores'][j if j < len(CONTROLS) else 0]['LogOdds'])
        if value >= minimum:
            order.append((-value, a, b))
            valid.update([(a, b), (b, a)])
    for _, a, b in sorted(order):
        i, k = sorted((people[a], people[b]))
        if i == k or len(team[i]) + len(team[k]) > x['criteria']['MaximumGroup']:
            continue
        if all(((v, w) in valid for v in team[i] for w in team[k])):
            for v in team.pop(k):
                people[v] = i
                team[i].add(v)
    return people


def evaluate(row, j, c, group, route):
    """Rank only eligible evidence. Check b1 coverage on the original, unfiltered roster."""
    col = j if j < len(CONTROLS) else 0
    silver = route == 'silver'
    ranked = {}
    for r in row['Records']:
        if r['drop'][j]:
            continue
        owner = r['Owner']
        key = group[index(owner)] if silver else owner
        score = r['Scores'][col]
        item = (-round(score['LogOdds'] * 10 ** 8), owner, score['Score'])
        if key not in ranked or item < ranked[key]:
            ranked[key] = item
    if not ranked:
        return (None, None)
    order = sorted(ranked, key=lambda k: (ranked[k][0], k))
    f, win, s = ranked[order[0]]
    if s < c['Threshold'] or (len(order) > 1 and ranked[order[1]][0] - f < round(c['ConflictMargin'] * 10 ** 8)):
        return (win, None)
    if not silver and len({r['Owner'] for r in row['Records']}) < row['n']:
        return (win, None)
    if route == 'cpf':
        g = next((a for a in row['CpfChecks'] if a['Candidate'] == win))
        if g['Anchored'] or g['Conflict'] or (not g['Complete']) or g['ConflictingRecords']:
            return (win, None)
        ok = {r['Id'] for r in row['Records'] + g['OutsideB1'] if r['Owner'] == win and (not r['drop'][j]) and (r['Scores'][col]['Score'] >= c['Threshold'])}
        if not set(g['Current']) <= ok:
            return (win, None)
    return (win, win)


def annotate(x, names):
    """Scenarios 0..5 are archive controls. 6..12 reuse observed scores for G1..G7."""
    v = x['versions']

    def first(i):
        t = v[str(i)]
        return names[t['base'], t['ordinal']]
    for route in ['cpf', 'silver', 'runner']:
        for row in x[route]:
            a = first(row['Id'])
            for p in row['Records'] + [r for g in row['CpfChecks'] for r in g['OutsideB1']]:
                b = first(p['Id'])
                if p['Person'] in ('ExactFull', 'ExactFirstLast', 'ExactFirst'):
                    assert a == b
                if p['Person'] == 'ExactLast':
                    assert a != b
                p['drop'] = exclusions(p, a, b)
            row['out'] = []
    ctx = {r['Id']: r for r in x['context']}
    for j in range(len(SCENARIOS)):
        group = groups(x, j)
        byid = {r['Id']: group[i] for i, r in enumerate(x['silver'], 1)}
        targets = defaultdict(set)
        if j < len(CONTROLS):
            assert all((index(r['Groups'][j]) == byid[r['Id']] for r in ctx.values())), ('groups', j)
        for route in ['cpf', 'silver', 'runner']:
            for row in x[route]:
                win, link = evaluate(row, j, x['criteria'], group, route)
                if j < len(CONTROLS):
                    d = row['Decisions'][j]
                    assert win == d['MelhorCandidatoUuid'] and (route == 'cpf' or link == d['PessoaUuidResolvido']), ('raw', j, route)
                row['out'].append([win, link])
                if route == 'runner':
                    t = ctx[row['Id']]
                    targets[byid[row['Id']]].update((z for z in (link, t['Established'] if not t['Review'] else None) if z))
            for row in x[route]:
                if route == 'runner' and len(targets[byid[row['Id']]]) > 1:
                    row['out'][j][1] = None
                if j < len(CONTROLS):
                    assert row['out'][j][1] == row['Links'][j], ('links', j, route)


def check_exposure(q, ep, c, bro):
    result = {}
    for route, cat in (('runner', 'PROBABILISTIC'), ('cpf', 'CPF_FIRST')):
        vals = q['decision1931']['activeExposure'].get(cat, {})
        for j, label in enumerate(SCENARIOS):
            subset = [(int(bro.get(a) == b), v) for (d, a, b), v in c.items() if (ev := ep[d, a, b][1]) and ev[0][0] == route and (not j or all((y[j] != d for r, y in ev)))]
            n = len(subset)
            fp = sum((v for _, v in subset))
            if j < len(CONTROLS):
                want = (vals.get(label + 'DisplacedEpisodes' if j else 'episodes', 0), vals.get(label + 'ExposedFP' if j else 'fp', 0))
                assert want == (n, fp)
            else:
                result[cat, label] = (n, fp, sum((t for t, _ in subset)), sum((t * v for t, v in subset)))
    return result


def analyze(doc, archive):
    tab, twins = corpus(doc)
    bro = {a: b for pair in twins for a, b in (pair, pair[::-1])}
    names = {(b, o): n for b, o, n, c, m in tab}
    assert len(names) == len(tab) == 93421
    result = defaultdict(Counter)
    lost = {'G1': Counter(), 'G4': Counter()}
    joint = Counter()
    alladmitted = {}
    before = defaultdict(set)
    ep = {}
    ver = defaultdict(set)
    cpf = set()
    anchors = {}
    man = {(b, o): m for b, o, n, c, m in tab}
    for k in range(1, 33):
        x = read(doc, archive, k)
        vs = x['versions']
        q = doc['cuts'][k - 1]['quality']
        f = q['fusion1931']
        events = defaultdict(list)
        annotate(x, names)
        for b, o, n, c, m in tab:
            if o == k:
                ver[b, m].add(o)
                if c:
                    cpf.add(b)
        for i, item in x['cpfResults'].items():
            if item['anchor']:
                base = vs[i]['base']
                anchors[base] = item['anchor'].lower()
        for v in vs.values():
            b = v['base']
            o = v['ordinal']
            m = man[b, o]
            if v['currentUuid']:
                alladmitted[b, m] = v['currentUuid'].lower()
        for route in ['runner', 'cpf', 'silver']:
            for row in x[route]:
                t = vs[str(row['Id'])]
                b = t['base']
                targets = {u: {vs[str(i)]['base'] if route == 'silver' else x['origins'][str(i)] for i in ids} for u, ids in zip(row['People'], row['Membership'], strict=True)}
                w, l = row['out'][0]
                a = classify(b, targets, l)
                if l:
                    p = max((r for r in row['Records'] if r['Owner'] == l), key=lambda r: r['Scores'][0]['LogOdds'])
                    if route == 'runner' and a == 'false':
                        joint[p['Person'], p['Mother'], p['Mask']] += 1
                    if route != 'silver' and t['currentUuid'] and (l == t['currentUuid'].lower()):
                        events[l, b].append((route, [d[1] for d in row['out']]))
                for j, rule in enumerate(RULES, start=len(CONTROLS)):
                    w1, l1 = row['out'][j]
                    after = classify(b, targets, l1)
                    family = 'twin' if b in bro else 'other'
                    ct = result[j, route, family]
                    avoided = a == 'false' and after != 'false'
                    added = after == 'false' and a != 'false'
                    changes = (avoided, a == 'true' and after != 'true', added,
                               after == 'true' and a != 'true', w and w1 and w1 != w,
                               l and l1 and l1 != l, avoided and bro.get(b) in targets[l],
                               added and bro.get(b) in targets[l1])
                    for z, v in enumerate(changes):
                        ct[z] += int(bool(v))
                    if rule in lost and a == 'true' and after != 'true':
                        lost[rule][route, p['Person'], *row['Bands'], p['Mother'], bool(l1)] += 1
        members = defaultdict(Counter)
        for (b, m), d in alladmitted.items():
            members[d][b] += len(ver[b, m])
        # CPF-only confirmations may lack a scored row. Use an observed anchor,
        # never the truth label alone, to complete that base's published multiplicity.
        anchored = defaultdict(set)
        for dest, by_base in members.items():
            for b in by_base:
                anchored[b].add(dest)
        for b, o, n, c, m in tab:
            if c and o <= k and ((b, m) not in alladmitted) and (len(anchored[b]) == 1):
                destination = next(iter(anchored[b]))
                if len(members[destination]) > 1:
                    assert anchors.get(b) == destination
                    members[destination][b] += 1
        current = {}
        for d, s in members.items():
            if len(s) < 2:
                continue
            for a, b in combinations(sorted(s), 2):
                key = (d, a, b)
                pairs = s[a] * s[b]
                if key not in ep:
                    es = [e for v in (a, b) if v not in before[d] for e in events[d, v]]
                    if any((e[0] == 'runner' for e in es)):
                        es = [e for e in es if e[0] == 'runner']
                    ep[key] = (k, es, sum((v in cpf for v in (a, b))))
                current[key] = pairs
        assert len(current) == f['activeEpisodes'] and sum(current.values()) == f['falsePairs']
        assert len({v for d, a, b in current for v in (a, b)}) == q['versionPairs']['fusedBases']
        assert sum((v for (d, a, b), v in current.items() if b == bro.get(a))) == f['twins']['activeFP']
        assert sum((b == bro.get(a) for d, a, b in current)) == f['twins']['activeEpisodes']
        exposure = check_exposure(q, ep, current, bro)
        before = members
    print('joint', joint.most_common())
    for key, counts in sorted(result.items()):
        print(key, *[counts[i] for i in range(8)])
    for rule, counts in lost.items():
        print('lost' if rule == 'G1' else 'lostG4', sorted(counts.items()))
    print('twins', Counter((sum((v in cpf for v in pair)) for pair in twins)))
    print('merged', Counter(((ep[e][2], sum((v in cpf for v in e[1:]))) for e in current if bro.get(e[1]) == e[2])))
    print('distinct', len({(a, b) for d, a, b in current if bro.get(a) == b}))
    print('exposure', exposure)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Use python3 scripts/diagnostic_twins1931.py receipt.zip decisions.zip")
    receipt, decisions = map(Path,sys.argv[1:])
    assert hashlib.sha256(receipt.read_bytes()).hexdigest() == "8f4897fb6885591f3c858fda67e54ee888cf2b3958e8ca67c2d182d5e86ca3e8"
    assert hashlib.sha256(decisions.read_bytes()).hexdigest() == "efea5e790bafe18bd9cfe963a850528d32946db43a833bc33803e2ddf21f837c"
    with zipfile.ZipFile(receipt) as summary, zipfile.ZipFile(decisions) as archive:
        analyze(json.loads(summary.read("accepted-40k.json")),archive)
