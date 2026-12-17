"""Closed diagnostics from a failed private Runner log; never changes its result."""
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import sys

SOLUTION = Path(__file__).resolve().parents[1]
TYPES = frozenset(('SqlException', 'InvalidOperationException', 'InvalidDataException',
    'UnauthorizedAccessException', 'SqlNullValueException', 'TimeoutException',
    'IOException', 'FileNotFoundException', 'FormatException', 'ArgumentException'))


@lru_cache(maxsize=1)
def public_catalog():
    codes, modules = set(), set()
    for folder in (SOLUTION / 'src', SOLUTION / 'tests/Jornada.Integration.Tests'):
        for path in folder.rglob('*.cs'):
            if path.is_symlink() or {'obj', 'bin'} & set(path.parts):continue
            modules.add(path.name)
            codes.update(re.findall(r'''["']((?:RUNNER_V9_|INCREMENTAL_|V9_|CPF_)[A-Z0-9_]{1,140})["']''',
                path.read_text(errors='replace')))
    return frozenset(codes), frozenset(modules)


def sanitize(text):
    codes, modules = public_catalog()
    types = sorted({name for name in TYPES if re.search(r'\b' + name + r'\b', text)})
    guards = []
    for line in text.splitlines():
        match = re.search(r'\b(' + '|'.join(sorted(TYPES)) + r')(?:\s+\(0x[0-9a-fA-F]+\))?:\s*([A-Z][A-Z0-9_]{1,160})\b', line)
        if match and match[2] in codes and match[2] not in guards:guards.append(match[2])
    sql = []
    for pattern in (r'Error Number:\s*(\d{1,10}),\s*State:\s*(\d{1,3}),\s*Class:\s*(\d{1,2})',
                    r'^Msg (\d{1,10}), Level (\d{1,2}), State (\d{1,3})(?:,|$)'):
        for match in re.finditer(pattern, text, re.M):
            a, b, c = map(int, match.groups())
            row = dict(number=a, state=b if pattern.startswith('Error') else c,
                       severity=c if pattern.startswith('Error') else b)
            if row not in sql:sql.append(row)
    frames = []
    for module, line in re.findall(r'([A-Za-z0-9_.-]+\.cs):line (\d{1,6})\b', text):
        row = dict(module=module, line=int(line))
        if module in modules and row not in frames:frames.append(row)
    return dict(exceptionTypes=types, publicGuardCodes=guards[:8], sql=sql[:8], frames=frames[:8])


def validate(value, sha, run, attempt):
    if (set(value) != {'schema', 'sha', 'run', 'attempt', 'mode', 'round', 'order', 'cut', 'nativeExit',
            'timedOut', 'stage', 'exceptionTypes', 'publicGuardCodes', 'sql', 'frames'}
            or value['schema'] != 'INCREMENTAL_RUNNER_DIAGNOSTIC_V1'
            or (value['sha'], value['run'], value['attempt']) != (sha, run, attempt)
            or not re.fullmatch('[0-9a-f]{40}', sha) or not re.fullmatch('[0-9]{1,20}', run)
            or not re.fullmatch('[1-9][0-9]{0,5}', attempt)
            or value['mode'] not in ('F1', 'V10') or value['stage'] != 'drain'
            or type(value['round']) is not int
            or value['mode'] == 'F1' and (value['round'] not in (1, 2) or value['order'] != '')
            or value['mode'] == 'V10' and (value['order'], value['round']) not in (('A', 1), ('B', 2), ('C', 3))
            or type(value['cut']) is not int or not 1 <= value['cut'] <= (11 if value['mode'] == 'F1' else 8)
            or type(value['nativeExit']) is not int or not -255 <= value['nativeExit'] <= 255
            or value['nativeExit'] == 0 or type(value['timedOut']) is not bool):
        raise ValueError('INCREMENTAL_RUNNER_DIAGNOSTIC_BINDING')
    codes, modules = public_catalog()
    for key in ('exceptionTypes', 'publicGuardCodes', 'sql', 'frames'):
        if type(value[key]) is not list or len(value[key]) > (len(TYPES) if key == 'exceptionTypes' else 8):
            raise ValueError('INCREMENTAL_RUNNER_DIAGNOSTIC_FIELDS')
    if not all(t in TYPES for t in value['exceptionTypes']) or not all(c in codes for c in value['publicGuardCodes']):
        raise ValueError('INCREMENTAL_RUNNER_DIAGNOSTIC_CODE')
    for row in value['sql']:
        if set(row) != {'number', 'state', 'severity'} or not all(type(row[k]) is int and 0 <= row[k] <= limit
                for k, limit in (('number', 9999999999), ('state', 999), ('severity', 99))):
            raise ValueError('INCREMENTAL_RUNNER_DIAGNOSTIC_SQL')
    for row in value['frames']:
        if (set(row) != {'module', 'line'} or row['module'] not in modules
                or type(row['line']) is not int or not 0 < row['line'] < 1000000):
            raise ValueError('INCREMENTAL_RUNNER_DIAGNOSTIC_FRAME')
    return value


def record_failure(log, native_exit, cut, timed_out=False):
    if os.environ.get('JORNADA_E2E_ACCEPTED_2099') != 'true':return False
    # Diagnostics cannot replace the original exception/failed return or publish
    # arbitrary messages, command arguments, paths, connections or identifiers.
    try:
        log = Path(log)
        if log.is_symlink() or not log.is_file():raise ValueError('PRIVATE_LOG_REQUIRED')
        with log.open('rb') as stream:
            stream.seek(max(0, log.stat().st_size - 65536))
            text = stream.read(65536).decode('utf-8', errors='replace')
        sha, run, attempt = (os.environ[k] for k in ('GITHUB_SHA', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT'))
        value = dict(schema='INCREMENTAL_RUNNER_DIAGNOSTIC_V1', sha=sha, run=run, attempt=attempt,
            mode=os.environ['JORNADA_E2E_ACCEPTED_PROFILE_MODE'], round=int(os.environ['INCREMENTAL_ROUND']),
            order=os.environ.get('JORNADA_INCREMENTAL_ORDER', ''), cut=cut, nativeExit=native_exit,
            timedOut=timed_out, stage='drain', **sanitize(text))
        validate(value, sha, run, attempt)
        target = Path(os.environ['RUNNER_TEMP']) / 'incremental-runner-diagnostic.json'
        with target.open('x', encoding='utf-8') as output:
            target.chmod(0o600)
            output.write(json.dumps(value, sort_keys=True))
        print('INCREMENTAL_RUNNER_FAILED ' + json.dumps(value, sort_keys=True), flush=True)
        return True
    except Exception:
        print('INCREMENTAL_RUNNER_DIAGNOSTIC_UNAVAILABLE', file=sys.stderr, flush=True)
        return False
