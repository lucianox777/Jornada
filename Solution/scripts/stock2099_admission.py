"""One-shot admission for the PO-authorized #2099 experiment before master.

No permissions are written and no workflow is dispatched by this module.
The ordinary protected-master admission remains unchanged when the flag is off.
"""
import hashlib
import json
import os
import re
import subprocess
import urllib.request
from pathlib import Path

REPOSITORY = 'lucianox777/Jornada'
BRANCH = 'feat/2099-gold-cpf'
PR = None
SOURCE_BODY_SHA256 = 'a4c1d692329ae213ffaa1b835b6496531fcc58213f5002b44dc6c87f9dadf13c'
COMMENT_HASHES = {7754244294: '07347bc092a7672e0c1ebca8e1a39eaf43c18efb3fc5b89d85ffc6e1bf530d52', 7760432702: '8c1d4b6b96e105e1f7a43c531a326b0ecb318f68f490eb2e8f32f5efab9ca68a', 7761292889: '6a29ebeef7eb679535754eaa4b58bee1178d1859acbb426a79b75066e8bab6d3', 7766058924: 'bca4878a0f24f0515aa0f44c8f79cff879e6d44e6f35df98d2935a60ab84b385', 7772325416: '7d0e5775faca49db78ac6d4464cd5f2116d5f8dbff8331a6de6b22e6dbf8c306', 7774472417: '5dfbec66a5c00cbc9a517932dbabf68afdcee3530b1af4b16a9fab635d6238f3', 7776095884: 'd68b60a5c4dad147b6bf2bd2d097d8bffcf76365713b77a25e565511f0dbc9c2'}
FAST = {'classify-impact', 'premerge-integrity', 'unit-runtime', 'deterministic-build', 'security-guards'}
WORKFLOWS = {'.github/workflows/ci.yml', '.github/workflows/schema-consolidation-370.yml'}


def require(ok, code):
    if not ok:
        raise ValueError('STOCK2099_ADMISSION_' + code)


def boolean(value):
    require(type(value) is bool or type(value) is str and value in ('true', 'false'), 'BOOLEAN')
    return value is True or value == 'true'


def context(env, inputs):
    require(env.get('GITHUB_ACTIONS') == 'true' and env.get('RUNNER_ENVIRONMENT') == 'github-hosted'
            and env.get('GITHUB_REPOSITORY') == REPOSITORY
            and env.get('GITHUB_EVENT_NAME') == 'workflow_dispatch'
            and env.get('GITHUB_REF') == 'refs/heads/' + BRANCH and env.get('GITHUB_REF_TYPE') == 'branch'
            and env.get('GITHUB_ACTOR') == env.get('GITHUB_TRIGGERING_ACTOR') == 'lucianox777'
            and env.get('GITHUB_REPOSITORY_OWNER') == 'lucianox777', 'CONTEXT')
    require(boolean(inputs.get('stock2099', False)) and inputs.get('causal_order') == 'lower38-20k', 'MODE')
    for key in ('stock2097', 'http_cohort_10k', 'incremental_1k', 'incremental_10k_orders', 'p3_causal',
                'paired_processor', 'paired_2011', 'incremental_order_a_diagnostic', 'incremental_rank_diagnostic'):
        require(not boolean(inputs.get(key, False)), 'INCOMPATIBLE_MODE')
    sha = env.get('GITHUB_SHA', '')
    require(re.fullmatch('[0-9a-f]{40}', sha) and inputs.get('expected_sha') == sha
            and env.get('GITHUB_WORKFLOW_SHA') == sha, 'SHA')
    return sha


def metadata(env, inputs, issue, pr, master, checks, runs, comments):
    sha = context(env, inputs)
    require(hashlib.sha256(issue['body'].encode()).hexdigest() == SOURCE_BODY_SHA256
            and issue['number'] == 2099 and issue['state'] == 'open', 'SOURCE')
    require(comments == COMMENT_HASHES, 'SOURCE_COMMENTS')
    require(type(pr['number']) is int and pr['number'] > 2098 and pr['state'] == 'open' and not pr['merged']
            and pr['head']['sha'] == sha and pr['head']['ref'] == BRANCH
            and pr['head']['repo']['full_name'] == REPOSITORY
            and pr['base']['ref'] == 'master' and pr['base']['repo']['full_name'] == REPOSITORY
            and pr['base']['sha'] == master['commit']['sha'] and master['protected'] is True, 'PR_OR_BASE')
    latest = {}
    for row in checks:
        if row['name'] in FAST and row.get('app', {}).get('slug') == 'github-actions':
            if row['name'] not in latest or row['id'] > latest[row['name']]['id']:
                latest[row['name']] = row
    require(set(latest) == FAST and all(row['status'] == 'completed' and row['conclusion'] == 'success'
            and row['head_sha'] == sha for row in latest.values()), 'FAST_GATES')
    selected = {}
    for row in runs:
        path = row['path'].split('@', 1)[0]
        if path in WORKFLOWS and row['head_sha'] == sha:
            if path not in selected or (row['id'], row['run_attempt']) > (selected[path]['id'], selected[path]['run_attempt']):
                selected[path] = row
    require(set(selected) == WORKFLOWS and all(row['status'] == 'completed' and row['conclusion'] == 'success'
            for row in selected.values()), 'FULL_OR_SCHEMA_GATES')
    return dict(schema='STOCK2099_CANDIDATE_ADMISSION_V1', repository=REPOSITORY, pr=pr['number'], sha=sha,
                branch=BRANCH, baseSha=master['commit']['sha'], sourceBodySha256=SOURCE_BODY_SHA256,
                run=env['GITHUB_RUN_ID'], attempt=env['GITHUB_RUN_ATTEMPT'], comments=comments,
                fastChecks={key:row['id'] for key,row in latest.items()},
                workflowRuns={key:dict(id=row['id'], attempt=row['run_attempt']) for key,row in selected.items()})


def read_admission(env=None):
    env = os.environ if env is None else env
    path = Path(env['RUNNER_TEMP'])/'stock2099-admission.json'
    require(path.is_file() and not path.is_symlink() and path.stat().st_mode & 0o077 == 0, 'PROOF_FILE')
    proof = json.loads(path.read_bytes())
    require(env.get('JORNADA_STOCK2099') == 'true' and proof['schema'] == 'STOCK2099_CANDIDATE_ADMISSION_V1'
            and proof['repository'] == env['GITHUB_REPOSITORY'] == REPOSITORY
            and proof['sha'] == env['GITHUB_SHA'] == env['GITHUB_WORKFLOW_SHA']
            and env['GITHUB_REF'] == 'refs/heads/' + proof['branch'] == 'refs/heads/' + BRANCH
            and type(proof['pr']) is int and proof['pr'] > 2098 and proof['sourceBodySha256'] == SOURCE_BODY_SHA256
            and {int(k):v for k,v in proof['comments'].items()} == COMMENT_HASHES
            and proof['run'] == env['GITHUB_RUN_ID'] and proof['attempt'] == env['GITHUB_RUN_ATTEMPT'], 'PROOF_BINDING')
    return proof


def _get(path):
    # Public, read-only metadata. No new token permission or private package
    # capability is requested for candidate admission.
    request = urllib.request.Request('https://api.github.com/repos/' + REPOSITORY + '/' + path,
                                    headers={'Accept':'application/vnd.github+json', 'User-Agent':'Jornada-2099-admission'})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def _pages(path, field):
    rows = []
    for page in range(1, 11):
        value = _get(path + ('&' if '?' in path else '?') + f'per_page=100&page={page}')
        rows.extend(value[field])
        if len(rows) >= value['total_count']:
            return rows
    raise ValueError('STOCK2099_ADMISSION_PAGINATION_INCOMPLETE')


def main():
    env = os.environ
    inputs = json.loads(Path(env['GITHUB_EVENT_PATH']).read_bytes())['inputs']
    sha = context(env, inputs)
    require(subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip() == sha, 'CHECKOUT')
    comments = {}
    for page in range(1, 11):
        rows = _get(f'issues/2099/comments?per_page=100&page={page}')
        comments.update({r['id']:hashlib.sha256(r['body'].encode()).hexdigest() for r in rows})
        if len(rows) < 100: break
    else: raise ValueError('STOCK2099_ADMISSION_COMMENTS_INCOMPLETE')
    prs = _get('pulls?state=open&head=lucianox777:' + BRANCH)
    require(isinstance(prs, list) and len(prs) == 1, 'UNIQUE_OPEN_PR')
    pr = _get('pulls/' + str(prs[0]['number']))
    proof = metadata(env, inputs, _get('issues/2099'), pr, _get('branches/master'),
        _pages(f'commits/{sha}/check-runs', 'check_runs'), _pages(f'actions/runs?head_sha={sha}', 'workflow_runs'), comments)
    proof['runtimeTree'] = subprocess.check_output(['git','rev-parse','HEAD:Solution/src'], text=True).strip()
    os.umask(0o077)
    with (Path(env['RUNNER_TEMP'])/'stock2099-admission.json').open('x') as stream:
        json.dump(proof, stream, sort_keys=True)
    print('STOCK2099_CANDIDATE_ADMITTED_NO_MERGE')


if __name__ == '__main__':
    main()
