"""Individual engineering equivalence, using exact b1 record-score witnesses.

Raw historical receipts remain untouched. UUID membership hashes are technical;
full graph digests are compared separately. Exact record membership/log-odds
reconstruction covers B1–B16; paired observer replay also covers B1–B4.
This is public-control engineering, never scientific certification.
"""
import json, hashlib, copy
from decimal import Decimal
from pathlib import Path
from collections import Counter
import argparse, os
R = None

def require(value, message='CPF_ENGINEERING_EQUIVALENCE_REQUIRED'):
    if not value:
        raise ValueError(message)

def load(v, i):
    d = json.loads((R / v / f'round-2/cpf2099-{i}.json').read_text(), parse_float=Decimal)
    for r in d['decisions']:
        require(r['winner'] == '59283117aed75aa4968e5a69d7ab5a90c94f3e37187bee0ec58a4952ba20a00c', 'CPF2099_PUBLIC_CONTROL_REQUIRED')
        require(r['configuration'] == '0c828d55472505ace9f06645f69c226ae9871aa8e76afa1cafa5de198efc173d', 'CPF2099_PUBLIC_CONFIGURATION_REQUIRED')
    return d

def roster(row):
    d = {}
    for r in row['evidence']['currentRoster']:
        d.setdefault(r['Person'], set()).add(r['Origin'])
    return {p: tuple(sorted(ids)) for p, ids in d.items()}

def trace(w):
    a = w['evidence']['assessment']
    p = roster(w)
    r = a['B1RecordScores']
    c = a['Census']
    require(len(r) == c['ComparedRecords'] == c['SecureRecords'], 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
    ids = {v['Observation']: v['Origin'] for v in w['evidence']['currentRoster'] if v['Observation'] is not None}
    require(all(('OriginId' in v or v['ObservationId'] in ids for v in r)), 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
    rows = [(p[v['Person']], v['OriginId'] if 'OriginId' in v else ids[v['ObservationId']], v['ObservationId'], v['Posterior'], v['LogOdds']) for v in r]
    require(len({v[2] for v in rows}) == len(rows), 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
    require(sum((v[4] is not None for v in rows)) == c['ScoreableRecords'], 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
    require(len([person for person in p.values() if not any((v[0] == person and v[4] is not None for v in rows))]) == c['PeopleWithoutScoreableEvidence'], 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
    return (sorted(rows), set(p.values()))

def verify_membership(primary, w):
    records, people = trace(w)
    by_canon = {v: k for k, v in roster(primary).items()}
    require(people == set(by_canon), 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
    pairs = [(by_canon[p], origin, obs) for p, origin, obs, _, _ in records]
    c = primary['evidence']['assessment']['Census']
    require(len(pairs) == c['ComparedRecords'] == c['SecureRecords'], 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
    body = c['Policy'] + '\n' + ''.join(('P:' + p + '\n' for p in sorted(by_canon.values())))
    body += ''.join((f'E:{p}:{origin}:{obs}\n' for p, origin, obs in sorted(pairs)))
    require(hashlib.sha256(body.encode()).hexdigest() == c['EvidenceMembershipSha256'], 'CPF_MEMBERSHIP_NOT_JUST_UUID')

def norm(row):
    people = roster(row)

    def cv(x):
        if isinstance(x, str) and x in people:
            return people[x]
        if isinstance(x, dict):
            return {k: cv(v) for k, v in x.items()}
        if isinstance(x, list):
            return [cv(v) for v in x]
        return x
    e = row['evidence']
    a = cv(e['assessment'])
    a.pop('B1RecordScores', None)
    a['Census'].pop('EvidenceMembershipSha256')
    a['CurrentScores'] = sorted(a['CurrentScores'], key=lambda r: (r['Origin'], r['Observation']))
    require(row['anchor'] is not None, 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
    if row['proposed'] is not None:
        require(row['anchor'] == row['proposed'] and row['proposed'] in people, 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
    else:
        require(row['anchor'] not in people, 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
    return dict(proposed=people[row['proposed']] if row['proposed'] is not None else None, source=(row['manager'], row['source'], row['version']), winner=row['winner'], configuration=row['configuration'], target=tuple(sorted(e['destinationOrigins'])), assessment=a, current=sorted(cv(e['currentRoster']), key=lambda r: r['Origin']))

def score_bands(w):
    records, _ = trace(w)
    logs = {}
    for person, _, _, _, score in records:
        if score is not None:
            logs[person] = max(logs.get(person, score), score)
    return {person: frozenset(p for p in logs if logs[p] == score)
            for person, score in logs.items()}, logs

def approved_best_is_safe(row, w, true_bases):
    # This is an evaluator-only guard. It never influences linkage/scoring.
    if row['proposed'] is None:
        return True
    if w is None:
        return False
    bands, logs = score_bands(w)
    best = norm(row)['assessment']['Raw']['MelhorCandidatoUuid']
    if best not in logs or logs[best] != max(logs.values()):
        return False
    tied = bands[best]
    if len(tied) == 1:
        return True
    # Distinct UUIDs may represent the same true person; the external oracle
    # must establish that all origins in the complete tied band are that base.
    if true_bases is None:
        return False
    origins = {origin for person in tied for origin in person}
    return all(origin in true_bases for origin in origins) and len({true_bases[o] for o in origins}) == 1

def eq(a, b, w=None, true_bases=None):
    if not all(approved_best_is_safe(row, w, true_bases) for row in (a, b)):
        return False
    x, y = (norm(a), norm(b))
    for k in x:
        if k != 'assessment' and x[k] != y[k]:
            return False
    ax, ay = (x['assessment'], y['assessment'])
    if ax.keys() != ay.keys():
        return False
    for k in ax:
        if k != 'Raw' and ax[k] != ay[k]:
            return False
    if ax['Raw'].keys() != ay['Raw'].keys():
        return False
    for k in ax['Raw']:
        v, z = (ax['Raw'][k], ay['Raw'][k])
        if v == z:
            continue
        if k not in ('MelhorCandidatoUuid', 'SegundoCandidatoUuid') or w is None:
            return False
        bands, _ = score_bands(w)
        # Compare the complete exact-LogOdds band at either position,
        # rather than choosing an arbitrary label within the band.
        if v not in bands or z not in bands or bands[v] != bands[z]:
            return False
    return True

def run(root):
    global R
    R = root
    sealed = json.loads((R / 'inputs1000/sealed.json').read_text())
    oracle = {(cut['manager'], source): base for cut in sealed['cuts']
              for source, base in cut['origins'].items()}
    result = dict(scope='ENGINEERING_B_PUBLIC_CONTROL_NOT_SCIENTIFIC_ACCEPTANCE', cuts=16, individualCpfRows=0, exactLogOddsWitnessCuts=16, pairedObserverPrefixCuts=4, exactTiedRolePermutations=0, exactTiedDecisionRows=0, technicalMembershipHashDifferences=0, rawMembershipDigestIsUuidDependent=True, membershipWitnessRows=0, semanticDifferences=0, negativeControls={})
    for i in range(1, 17):
        a, b = (load('baseline-on', i)['decisions'], load('final-on', i)['decisions'])
        require(len(a) == len(b), 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
        full = load('final-full-records-capture', i)['decisions']
        origin_rows = load('final-full-records-capture', i)['origins']
        true_bases = {r['id']: oracle[r['manager'], r['source']] for r in origin_rows}
        require(len(full) == len(a), 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
        witnesses = {}
        for old, new, w in zip(a, b, full, strict=True):
            verify_membership(old, w)
            verify_membership(new, w)
            result['membershipWitnessRows'] += 1
            witnesses[old['manager'], old['source'], old['version']] = w
        if i <= 4:
            wa, wb = (load('baseline-rank-capture', i)['decisions'], load('final-rank-capture', i)['decisions'])
            require(len(wa) == len(wb) == len(a), 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
            for old, new, left, right in zip(a, b, wa, wb, strict=True):
                require(trace(left) == trace(right), 'CPF_ACTUAL_RECORD_SCORES_DIFFER')
                verify_membership(old, left)
                verify_membership(new, right)
                require(trace(right) == trace(witnesses[old['manager'], old['source'], old['version']]), 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
        for old, new in zip(a, b, strict=True):
            w = witnesses.get((old['manager'], old['source'], old['version']))
            result['individualCpfRows'] += 1
            result['technicalMembershipHashDifferences'] += old['evidence']['assessment']['Census']['EvidenceMembershipSha256'] != new['evidence']['assessment']['Census']['EvidenceMembershipSha256']
            result['exactTiedDecisionRows'] += norm(old)['assessment']['Raw'] != norm(new)['assessment']['Raw']
            require(eq(old, new, w, true_bases), 'CPF_SEMANTIC_EQUIVALENCE_STOP')
            x, y = (norm(old)['assessment']['Raw'], norm(new)['assessment']['Raw'])
            result['exactTiedRolePermutations'] += sum((x[k] != y[k] for k in ('MelhorCandidatoUuid', 'SegundoCandidatoUuid')))
    a = load('baseline-on', 3)['decisions'][0]
    for name, mutate in [('rawScore', lambda r: r['evidence']['assessment']['Raw'].__setitem__('MelhorScore', Decimal('.123456'))), ('census', lambda r: r['evidence']['assessment']['Census'].__setitem__('CandidatePeople', 999)), ('destination', lambda r: r['evidence'].__setitem__('destinationOrigins', [999]))]:
        b = copy.deepcopy(a)
        mutate(b)
        require(not eq(a, b), 'CPF_ENGINEERING_EQUIVALENCE_REQUIRED')
        result['negativeControls'][name] = 'REJECTED'
    for cut in (3, 4):
        lefts, rights = (load('baseline-on', cut)['decisions'], load('final-on', cut)['decisions'])
        witnesses = load('final-rank-capture', cut)['decisions']
        for left, right, w in zip(lefts, rights, witnesses, strict=True):
            x, y = (norm(left)['assessment']['Raw'], norm(right)['assessment']['Raw'])
            for field in ('MelhorCandidatoUuid', 'SegundoCandidatoUuid'):
                if x[field] == y[field]:
                    continue
                changed = copy.deepcopy(w)
                mapping = roster(changed)
                for r in changed['evidence']['assessment']['B1RecordScores']:
                    if mapping[r['Person']] == x[field] and r['LogOdds'] is not None:
                        r['LogOdds'] += Decimal('0.00000000000000000001')
                require(not eq(left, right, changed), 'CPF_NON_TIED_RANKING_NOT_REJECTED')
                result['negativeControls']['nonTiedRanking'] = 'REJECTED'
    return result
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Compare private public-control receipts; emit only aggregate evidence.')
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if os.environ.get('GITHUB_ACTIONS') is not None or not args.root.is_absolute() or args.root.stat().st_mode & 63:
        raise SystemExit('CPF2099_LOCAL_PRIVATE_ENGINEERING_REQUIRED')
    result = run(args.root)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
