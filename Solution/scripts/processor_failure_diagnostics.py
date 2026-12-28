"""Closed aggregate diagnostics from private client/Processor failure evidence.

Never return exception text, identifiers, rows, SQL, credentials or log excerpts.
Observations from the current isolated attempt are not a root-cause verdict.
"""
from collections import Counter
import json
import re

from lower38_runner_diagnostics import SQL_NUMBERS, GUARDS

CLIENT_CODES = {
    'P5_OBSERVE_HTTP_STATUS', 'P5_OBSERVE_REJECTED', 'P5_OBSERVE_QUARANTINE',
    'P5_OBSERVE_BODY',
}
CPF_CODES = set('''CPF2099_SERIALIZABLE_PUBLICATION_REQUIRED CPF2099_SOURCE_CPF_INVALID
CPF2099_OWN_UNPUBLISHED_SOURCE_NOT_AUTHENTICATED CPF2099_GRANT_UNAVAILABLE
CPF2099_SELECTION_INVALID CPF2099_SELECTION_CHANGED CPF2099_ATTEMPT_MODEL_CONFIGURATION_CHANGED
CPF2099_GRANT_MISSING CPF2099_CONFIGURATION_DRIFT CPF2099_PROJECTION_PIN
CPF2099_PACKAGE_NOT_INITIALIZED CPF2099_PACKAGE_INDEX_LOCK_UNAVAILABLE
CPF2099_RUNTIME_NOT_PINNED CPF2099_CANDIDATE_CENSUS_MISMATCH CPF2099_CURRENT_EVIDENCE_MISSING
CPF2099_CURRENT_EVIDENCE_DUPLICATE CPF2099_CURRENT_CENSUS_MISMATCH CPF2099_CURRENT_CENSUS_MISSING
CPF2099_FRAME_DUPLICATE CPF2099_FRAME_MISSING CPF2099_FROZEN_STATE_DRIFT_STOP'''.split())
EXCEPTIONS = {'InvalidDataException', 'SqlException', 'OperationCanceledException',
              'TimeoutException', 'IOException', 'InvalidOperationException', 'ArgumentException'}
VALIDATION_STAGES = {'PERSISTENCIA_ATRIBUTO', 'PERSISTENCIA_TERRITORIO', 'PERSISTENCIA_REGISTRO',
                     'PERSISTENCIA_PESSOA', 'PERSISTENCIA', 'PESSOAS', 'REGISTROS', 'ENVELOPE',
                     'MANIFEST', 'CONTRATO', 'PARSE', 'PACOTE'}


def summarize(stderr, lines, arm, cut, *, elapsed_seconds, max_cut=16):
    if (type(arm) is not int or arm not in (3, 4) or type(cut) is not int or max_cut not in (16,32,80) or not 1 <= cut <= max_cut
            or type(elapsed_seconds) not in (int, float) or not 0 <= elapsed_seconds < 24 * 3600
            or not isinstance(stderr, bytes)):
        raise ValueError('PROCESSOR_DIAGNOSTIC_SCOPE')
    client = {code for code in CLIENT_CODES if re.search(
        rb'(?m)^ValueError: ' + code.encode() + rb'\r?$', stderr)}
    codes, guards, numbers, types = Counter(), Counter(), Counter(), Counter()
    stages = Counter()
    errors = malformed = unclassified_numbers = 0
    for line in lines:
        if len(line) > 1024 * 1024:
            malformed += 1
            continue
        try:
            row = json.loads(line)
        except (ValueError, TypeError):
            malformed += 1
            continue
        if not isinstance(row, dict):
            malformed += 1
            continue
        if not isinstance(row.get('Category'), str) or row['Category'] not in {'Jornada.Processor.Worker.IngestionProcessor',
                                      'Jornada.Processor.Worker.ProcessorWorker'}:
            continue
        if row.get('LogLevel') not in ('Error', 'Critical', 'Warning'):
            continue
        errors += 1
        state = row.get('State')
        state = state if isinstance(state, dict) else {}
        if isinstance(state.get('ValidationStage'), str) and state['ValidationStage'] in VALIDATION_STAGES:
            stages[state['ValidationStage']] += 1
        rule = state.get('ValidationRule')
        rule = rule if isinstance(rule, str) else ''
        exception = row.get('Exception')
        exception = exception if isinstance(exception, str) else ''
        for code in (set(re.findall(r'\bCPF2099_[A-Z_]+\b', exception)) | {rule}) & CPF_CODES:
            codes[code] += 1
        for guard in (set(re.findall(r'\b[A-Z][A-Z0-9_]+\b', exception)) | {rule}) & GUARDS:
            guards[guard] += 1
        for number in re.findall(r'\bError Number:(-?\d+)\b', exception):
            value = int(number)
            if value in SQL_NUMBERS:
                numbers[str(value)] += 1
            else:
                unclassified_numbers += 1
        for name in set(re.findall(r'\b([A-Za-z]+Exception)\b', exception)) & EXCEPTIONS:
            types[name] += 1
    return dict(schema='PROCESSOR_FAILURE_V1', comparisonArm=arm, cut=cut,
                phase='processor-observe', elapsedSeconds=elapsed_seconds,
                scope='ISOLATED_ATTEMPT_LOG_WINDOW_NOT_PROVEN_DELIVERY_CAUSE',
                clientCode=next(iter(client)) if len(client) == 1 else 'UNCLASSIFIED',
                clientCodeConflict=len(client) > 1, processorErrorEvents=errors,
                cpfCodes=dict(sorted(codes.items())), runnerGuards=dict(sorted(guards.items())),
                sqlNumbers=dict(sorted(numbers.items())),
                exceptionTypes=dict(sorted(types.items())), unclassifiedSqlNumbers=unclassified_numbers,
                validationStages=dict(sorted(stages.items())),
                malformedLogRecords=malformed, rootCause='UNDETERMINED',
                transaction='INDETERMINADO', publication='INDETERMINADO')


def read(stderr, path, arm, cut, *, elapsed_seconds, max_cut=16):
    try:
        # Read only the final bounded private log window. Earlier events may be
        # absent; this cannot prove absence of errors or a transaction rollback.
        with path.open('rb') as stream:
            stream.seek(0, 2)
            truncated = stream.tell() > 2 * 1024 * 1024
            stream.seek(max(0, stream.tell() - 2 * 1024 * 1024))
            if truncated:
                stream.readline()
            result = summarize(stderr, stream, arm, cut, elapsed_seconds=elapsed_seconds, max_cut=max_cut)
            return {**result, 'logStatus': 'TAIL_WINDOW' if truncated else 'OBSERVED'}
    except Exception:
        return {**summarize(stderr, [], arm, cut, elapsed_seconds=elapsed_seconds, max_cut=max_cut),
                'logStatus': 'DIAGNOSTIC_UNAVAILABLE'}
