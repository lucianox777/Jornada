"""Closed, aggregate diagnostics for the existing initial HTTP chain.

No arbitrary log message, command, path, response body or identifier is exported.
Diagnostics never participate in the functional acceptance decision.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

SOLUTION = Path(__file__).resolve().parents[1]
PHASES = frozenset(('setup', 'database', 'build', 'api', 'authorization',
    'delivery', 'routes', 'replay', 'resultado', 'contracts', 'volume', 'ibge', 'apoio', 'unknown'))
MODULES = frozenset(('local-db.sh', 'local-e2e.sh', 'v9-e2e-ibge-http.sh', 'e2e-apoio-tipo.sh'))
REASONS = frozenset(('PACOTE_OU_CONTRATO_INVALIDO', 'CODIGO_PESSOA_ORIGEM_DUPLICADO'))


def sanitize(log, worker=''):
    events=[]
    for phase,module,line,code in re.findall(
            r'^E2E_HTTP_ERROR_V1\|([^|\n]+)\|([^|\n]+)\|([0-9]{1,6})\|([0-9]{1,3})$', log, re.M):
        if phase in PHASES and module in MODULES and 0<int(code)<=255:
            row=dict(phase=phase,module=module,line=int(line),exit=int(code))
            if row not in events:events.append(row)
    sql=[dict(number=int(n),level=int(l),state=int(s)) for n,l,s in re.findall(
        r'^Msg ([0-9]{1,10}), Level ([0-9]{1,2}), State ([0-9]{1,3})(?:,|$)',log,re.M)]
    reasons=sorted({code for code in REASONS if re.search(r'\b'+code+r'\b',worker)})
    phases=[p for p in re.findall(r'^E2E_HTTP_PHASE_V1\|([^\n]+)$',log,re.M) if p in PHASES]
    return dict(lastPhase=phases[-1] if phases else 'unknown',events=events[-16:],sql=sql[-16:],processorReasons=reasons)


def validate(value,sha,run,attempt):
    if (value.get('schema')!='E2E_HTTP_DIAGNOSTIC_V1' or
            (value.get('sha'),value.get('run'),value.get('attempt'))!=(sha,run,attempt)
            or type(value.get('exit')) is not int or not 0<=value['exit']<=255):
        raise ValueError('E2E_HTTP_DIAGNOSTIC_BINDING')
    if set(value)!={'schema','sha','run','attempt','exit','lastPhase','events','sql','processorReasons'}:
        raise ValueError('E2E_HTTP_DIAGNOSTIC_FIELDS')
    if value.get('lastPhase') not in PHASES:raise ValueError('E2E_HTTP_DIAGNOSTIC_PHASE')
    if not all(type(value[k]) is list and len(value[k])<=16 for k in ('events','sql','processorReasons')):
        raise ValueError('E2E_HTTP_DIAGNOSTIC_COVERAGE')
    for row in value['events']:
        if (set(row)!={'phase','module','line','exit'} or row['phase'] not in PHASES or row['module'] not in MODULES
                or type(row['line']) is not int or not 0<=row['line']<1000000
                or type(row['exit']) is not int or not 0<row['exit']<=255):
            raise ValueError('E2E_HTTP_DIAGNOSTIC_EVENT')
    for row in value['sql']:
        if (set(row)!={'number','level','state'} or
                not all(type(row[k]) is int and 0<=row[k]<=limit for k,limit in
                        (('number',9999999999),('level',99),('state',999)))):
            raise ValueError('E2E_HTTP_DIAGNOSTIC_SQL')
    if not all(r in REASONS for r in value['processorReasons']):
        raise ValueError('E2E_HTTP_DIAGNOSTIC_REASON')
    return value


def run_chain(command,raw,env):
    # BASH_ENV installs an ERR observer only; it changes no command or guard.
    with raw.open('xb') as output:
        raw.chmod(0o600)
        result=subprocess.run(command,env={**env,'BASH_ENV':str(SOLUTION/'scripts/e2e-http-error-trap.sh'),'JORNADA_E2E_DIAGNOSTICS':'true'},
                              stdout=output,stderr=subprocess.STDOUT)
    code=result.returncode if result.returncode>=0 else 128-result.returncode
    return min(code,255)


def main():
    if sys.argv[1:]!=['--profile','e2e','--allow-reset','e2e']:
        raise ValueError('E2E_HTTP_DIAGNOSTIC_MODE')
    os.umask(0o077)
    temp=Path(os.environ['RUNNER_TEMP']);root=Path(os.environ['JORNADA_V9_E2E_PRIVATE_ROOT'])
    if (os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('RUNNER_ENVIRONMENT')!='github-hosted'
            or root.parent!=temp or not root.name.startswith('winner38.') or root.is_symlink()
            or not root.is_dir() or root.stat().st_mode&0o077):
        raise ValueError('E2E_HTTP_DIAGNOSTIC_SCOPE')
    raw=root/'http-internal.log'
    code=run_chain([sys.executable,str(SOLUTION/'scripts/jornada-runner.py'),
                    *sys.argv[1:]],raw,dict(os.environ))
    worker=SOLUTION/'.local/e2e/processor.log'
    value=dict(schema='E2E_HTTP_DIAGNOSTIC_V1',sha=os.environ['GITHUB_SHA'],
        run=os.environ['GITHUB_RUN_ID'],attempt=os.environ['GITHUB_RUN_ATTEMPT'],exit=code,
        **sanitize(raw.read_text(errors='replace'),worker.read_text(errors='replace') if worker.is_file() else ''))
    validate(value,value['sha'],value['run'],value['attempt'])
    (temp/'e2e-http-diagnostic.json').write_text(json.dumps(value,sort_keys=True))
    if code:print('E2E_HTTP_FAILED '+json.dumps(value,sort_keys=True),flush=True)
    return code


if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,OSError,KeyError):raise SystemExit('E2E_HTTP_DIAGNOSTIC_UNAVAILABLE') from None
