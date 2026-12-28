"""Independent allowlist for the probe's private progressive journal. No stderr export."""
from collections import Counter
import json
import math

OPERATIONS = set("""unobserved model-load runner-prepare calibrator-model-load calibrator-replay
candidate-reference-audit runner-post-candidate-audit runner-post-replay instrument-census runner-post-census
full-admission full-lease full-freeze-universe full-read-frozen full-prepare full-persist-batches full-publication
full-grouping full-gold-scoring full-translation read-snapshot-authentication read-blocking-maintenance
read-gold-candidates read-secure-origins read-silver-graph publish-progressive-ledger publish-recompose-gold
publish-serving publish-blocking publish-blocking-v9-maintenance publish-commit read-gold-plan read-gold-open
read-gold-stream read-gold-independent read-gold-hydrate read-gold-membership-guard read-gold-remount
publish-lock publish-counts publish-integrity publish-cpf-review publish-threshold-proposal publish-progressive
publish-conflicts publish-transitions publish-run-update publish-sql-end publication-returned receipt-written""".split())
GUARDS = set("""ENGINEERING_PUBLICATION ENGINEERING_CENSUS CALIBRATOR_INDEPENDENT_PARITY
RUNNER_V9_THRESHOLD_GRANT_UNAVAILABLE RUNNER_V9_THRESHOLD_PUBLICATION_CONTRACT
RUNNER_V9_DEV_CANDIDATE_SET_MISMATCH RUNNER_V9_CANDIDATE_RESULT_SET_MISMATCH
RUNNER_V9_DEV_GOLD_REFERENCE_MISSING RUNNER_V9_DEV_GOLD_REFERENCE_STALE
RUNNER_V9_DEV_FROZEN_UNIVERSE_INVALID ENGINEERING_INJECT_BEFORE_COMMIT
ENGINEERING_POSITIVE_BEFORE_COMMIT ENGINEERING_AFTER_COMMIT_BEFORE_RECEIPT RUNNER_V9_DIAGNOSTIC_SQL_SHAPE""".split())
GUARDS.update("""RUNNER_V9_BLOCKING_COVERAGE_STALE_OR_INCOMPLETE RUNNER_V9_BLOCKING_COVERAGE_RECEIPT_MISSING
RUNNER_V9_CPF_REVIEW_ORIGIN_MISMATCH RUNNER_V9_DEV_RAW_DECISIONS_INCOMPLETE
RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION RUNNER_V9_DEV_GOLD_LINKS_NOT_READ
RUNNER_V9_DEV_BLOCKING_PASS_CENSUS_MISSING RUNNER_V9_THRESHOLD_DIAGNOSTIC_WITH_GRANT
RUNNER_V9_E2E_DIAGNOSTIC_MISSING RUNNER_V9_R1_BLOCKING_PASS_OUTSIDE_UNIVERSE
RUNNER_V9_R1_SILVER_GRAPH_OUTSIDE_UNIVERSE RUNNER_V9_R1_UNIVERSE_MISMATCH RUNNER_V9_R1_GROUP_INVALID
RUNNER_V9_R1_GOLD_CANDIDATE_INVALID RUNNER_V9_R1_CANDIDATE_WITHOUT_PASS RUNNER_V9_R1_RESOLVED_WITHOUT_PASS
RUNNER_V9_R1_RESOLVED_GOLD_UNAUTHENTICATED RUNNER_V9_R1_UNRESOLVED_HAS_DESTINATION
RUNNER_V9_R1_GOLD_LINK_INVALID RUNNER_V9_R1_CANDIDATE_NOT_AUTHENTICATED RUNNER_V9_R1_FALSE_NO_CANDIDATE
RUNNER_V9_R1_DECISIONS_INCOMPLETE ENGINEERING_COVERAGE""".split())
GUARDS.update("""STOCK2097_D7_CENSUS_INCONSISTENT_STOP STOCK2097_D7_CENSUS_MISSING
STOCK2097_D7_DIAGNOSTIC_REQUIRED STOCK2097_D7_RECEIPT_COVERAGE STOCK2097_D7_DUPLICATE_SOURCE
STOCK2097_PAIR_CENSUS_MISSING STOCK2097_INPUT_CONTRACT STOCK2097_GRAPH_CONTRACT STOCK2097_PAIR_CONTRACT""".split())
STOCK2097_SQL_SITES = {
    53071: "STOCK2097_PROPOSAL_MEMBERSHIP",
    53072: "STOCK2097_FROZEN_PARAMETERS",
    53073: "STOCK2097_CENSUS_MEMBERSHIP",
}
GUARDS.update(STOCK2097_SQL_SITES.values())
GUARDS.update("""ENGINEERING_SCOPE ENGINEERING_HEAD ENGINEERING_CANDIDATE_AUDIT_SCOPE
ENGINEERING_PRIVATE_RANK_SCOPE ENGINEERING_DIAGNOSTIC_FAULT_SCOPE""".split())
POINTS = {"UNOBSERVED":"unobserved", "V9_PREPARE_CPF_TRANSLATION":"translation-cpf",
    "V9_PREPARE_TRANSLATED_COVERAGE":"translation-coverage", "V9_THRESHOLD_REGION":"threshold-region",
    "V9_THRESHOLD_DIAGNOSTIC_OBSERVER":"diagnostic-observer", "V9_THRESHOLD_GRANTED_OBSERVER":"granted-observer",
    "V9_THRESHOLD_LOWER_WITNESS":"lower-witness", "V9_THRESHOLD_RESOLUTION_GUARD":"resolution-guard",
    "V9_PREPARE_FINAL_COVERAGE":"final-coverage", "V9_PREPARE_TIMING_OBSERVER":"timing-observer",
    "V9_PREPARE_DIAGNOSTIC_OBSERVER":"prepare-observer"}
EXCEPTION_TYPES = {"none","unknown","InvalidDataException","SqlException","OperationCanceledException",
    "TimeoutException","OutOfMemoryException","IOException","ArgumentException","InvalidOperationException",
    "NullReferenceException","AggregateException"}
EXTENDED_FIELDS = {"ExceptionType","CodePoint","Phase","Subphase","SecondaryExceptionType","SecondaryGuard"}
SQL_NUMBERS = {-2, 102, 156, 207, 208, 229, 245, 515, 547, 701, 1101, 1105,
    1205, 1222, 53023, 2601, 2627, 2628, 3930, 3960, 5304, 8115, 8152, 8645, 9002,
    51100, 51101, 51103, 51104, 51105, 51106, 51107, 51108, 51109, 51110, 51801, 51803,
    51804, 51805, 51806, 51807, 51808, 51809, 51810, 51811, 51812, 51813, 51814, 51815,
    51816, 51817, 51818, 51819, 51820, 51821, 51822, 51825, 51826, 51830, 51831, 51832,
    51835, 51940, 51941, 51956, 51957, 51960, 51965, 52980, 52981, 52982, 52983, 52984,
    52970, 52971, 52972, 52973, 52985, 52990, 53005, 53071, 53072, 53073}
CATEGORIES = {"ok","sql_timeout","deadlock","memory","disk","instrument_assertion","other",
              "sql_other","cancelled","timeout","contract_guard"}
CODES = {"OK","GUARD_REJECTED","SQL_TIMEOUT","SQL_DEADLOCK","CANCELLED","TIMEOUT",
         "MEMORY","DISK","SQL_ERROR","INSTRUMENT_ASSERTION","UNCLASSIFIED"}
FIELDS = {"Schema","Arm","Cut","Sequence","ElapsedMs","Operation","Category","Code","SqlNumber",
          "Guard","Transaction","Publication"}
SQL_PHASES={"publish-lock","publish-counts","publish-integrity","publish-cpf-review","publish-threshold-proposal",
            "publish-progressive","publish-conflicts","publish-transitions","publish-run-update","publish-sql-end"}
CODE_BY_CATEGORY={"ok":"OK","sql_timeout":"SQL_TIMEOUT","deadlock":"SQL_DEADLOCK","cancelled":"CANCELLED",
                  "timeout":"TIMEOUT","memory":"MEMORY","disk":"DISK","sql_other":"SQL_ERROR",
                  "instrument_assertion":"INSTRUMENT_ASSERTION","other":"UNCLASSIFIED","contract_guard":"GUARD_REJECTED"}


def unique_fields(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError("RUNNER_DIAGNOSTIC_INVALID")
        result[key]=value
    return result


def unavailable(arm, cut):
    return dict(schema=1,arm=arm,cut=cut,status="DIAGNOSTIC_UNAVAILABLE",lastOperation="unobserved",
                category="other",code="DIAGNOSTIC_UNAVAILABLE",sqlNumber=None,guard=None,
                transaction="INDETERMINADO",publication="INDETERMINADO")


def summarize(raw, arm, cut, parent_seconds, *, failed=False, timed_out=False, sequence=1, max_cut=16):
    if (not isinstance(raw, bytes) or len(raw)>64*1024**2 or type(arm) is not int or arm not in (3,4)
            or type(cut) is not int or max_cut not in (16,32,80) or not 1<=cut<=max_cut or type(parent_seconds) not in (int,float)
            or not math.isfinite(parent_seconds) or parent_seconds<0):
        raise ValueError("RUNNER_DIAGNOSTIC_INVALID")
    lines=raw.splitlines(keepends=True)
    truncated=bool(lines and not lines[-1].endswith(b"\n"))
    if truncated:lines.pop()
    if not lines: return unavailable(arm,cut)
    phases=Counter(); prior=None; committed=False; sql_phases=Counter(); sql_prior=None; sql_invalid=False
    for line in lines:
        if len(line)>4096:raise ValueError("RUNNER_DIAGNOSTIC_INVALID")
        row=json.loads(line,object_pairs_hook=unique_fields)
        if not isinstance(row,dict):raise ValueError("RUNNER_DIAGNOSTIC_INVALID")
        expected = FIELDS if row.get("Schema")==1 else FIELDS|{"ServerUs"}
        if row.get("Schema")==3: expected |= EXTENDED_FIELDS
        if (set(row)!=expected
                or any(type(row[k]) is not int for k in ("Schema","Arm","Cut","Sequence","ElapsedMs"))
                or row["Schema"] not in (1,2,3) or row["Arm"]!=arm or row["Cut"]!=cut or row["ElapsedMs"]<0
                or type(sequence) is not int or not 1<=sequence<=10000 or row["Sequence"]!=sequence
                or row["Operation"] not in OPERATIONS or row["Category"] not in CATEGORIES or row["Code"] not in CODES
                or row["Guard"] is not None and row["Guard"] not in GUARDS
                or row["SqlNumber"] is not None and (type(row["SqlNumber"]) is not int or row["SqlNumber"] not in SQL_NUMBERS)
                or row["SqlNumber"] in STOCK2097_SQL_SITES and row["Guard"] != STOCK2097_SQL_SITES[row["SqlNumber"]]
                or row["Guard"] in STOCK2097_SQL_SITES.values() and row["SqlNumber"] != next(
                    n for n,g in STOCK2097_SQL_SITES.items() if g==row["Guard"])
                or row["Transaction"] not in {"INDETERMINADO","ROLLBACK_CONFIRMADO","COMMIT_CONFIRMADO"}
                or row["Publication"] not in {"INDETERMINADO","CONFIRMADA"}
                or (row["Transaction"]=="COMMIT_CONFIRMADO") != (row["Publication"]=="CONFIRMADA")
                or (row["Category"]=="ok") != (row["Code"]=="OK")
                or row["Category"]=="contract_guard" and row["Guard"] is None
                or row["Category"]=="ok" and (row["SqlNumber"] is not None or row["Guard"] is not None)
                or row["Transaction"]=="COMMIT_CONFIRMADO" and not (committed or row["Operation"]=="publication-returned")
                or committed and row["Transaction"]!="COMMIT_CONFIRMADO"):
            raise ValueError("RUNNER_DIAGNOSTIC_INVALID")
        if row["Schema"]==3:
            if (row["ExceptionType"] not in EXCEPTION_TYPES or row["CodePoint"] not in POINTS
                    or row["Phase"]!=row["Operation"] or row["Subphase"]!=POINTS[row["CodePoint"]]
                    or row["SecondaryExceptionType"] not in EXCEPTION_TYPES
                    or row["SecondaryGuard"] is not None and row["SecondaryGuard"] not in GUARDS
                    or (row["ExceptionType"]=="none") != (row["Category"]=="ok")
                    or row["SecondaryExceptionType"]=="none" and row["SecondaryGuard"] is not None
                    or row["Category"]=="contract_guard" and row["Guard"] is None):
                raise ValueError("RUNNER_DIAGNOSTIC_INVALID")
        if row["Code"] != ("GUARD_REJECTED" if row["Guard"] is not None else CODE_BY_CATEGORY[row["Category"]]):
            raise ValueError("RUNNER_DIAGNOSTIC_INVALID")
        if row.get("ServerUs") is not None:
            value=row["ServerUs"]
            if type(value) is not int or row["Operation"] not in SQL_PHASES:
                raise ValueError("RUNNER_DIAGNOSTIC_INVALID")
            sql_invalid |= value<0 or value>parent_seconds*1_000_000+1000 or sql_prior is not None and value<sql_prior["ServerUs"]
            if sql_prior and not sql_invalid:sql_phases[sql_prior["Operation"]]+=value-sql_prior["ServerUs"]
            sql_prior=row
        if prior:
            if row["ElapsedMs"]<prior["ElapsedMs"]:raise ValueError("RUNNER_DIAGNOSTIC_INVALID")
            phases[prior["Operation"]]+=row["ElapsedMs"]-prior["ElapsedMs"]
        prior=row
        committed |= row["Transaction"]=="COMMIT_CONFIRMADO"
    result=dict(schema=1,arm=arm,cut=cut,sequence=sequence,status="OBSERVED",lastOperation=prior["Operation"],
        category=prior["Category"],code=prior["Code"],sqlNumber=prior["SqlNumber"],guard=prior["Guard"],
        transaction=prior["Transaction"],publication=prior["Publication"],phaseMs=dict(phases),
        journalStartMs=json.loads(lines[0])["ElapsedMs"],journalEndMs=prior["ElapsedMs"],
        records=len(lines),truncatedTail=truncated,parentSeconds=parent_seconds,
        parentMinusLastMarkerMs=max(0,parent_seconds*1000-prior["ElapsedMs"]),
        residualScope="PARENT_STARTUP_LAST_UNCLOSED_PHASE_TEARDOWN_NOT_EXCLUSIVE_SQL")
    result["phaseMsScope"]="CLIENT_CALLBACK_ARRIVAL_INCLUDES_INSTRUMENTATION_NOT_SQL_SERVER_PHASE_DURATION"
    if prior["Schema"]==3:
        result.update(exceptionType=prior["ExceptionType"],codePoint=prior["CodePoint"],phase=prior["Phase"],
            subphase=prior["Subphase"],secondaryExceptionType=prior["SecondaryExceptionType"],secondaryGuard=prior["SecondaryGuard"])
    if prior["ElapsedMs"]>parent_seconds*1000+1:
        raise ValueError("RUNNER_DIAGNOSTIC_CLOCK")
    result["transactionScope"]="SERIALIZABLE_PUBLICATION_ONLY"
    result["sqlServer"]=dict(status="CLOCK_INVALID" if sql_invalid else "OBSERVED" if sql_prior else "NOT_OBSERVED",
        clock="SQL_SERVER_SYSUTCDATETIME_RELATIVE_NOT_MONOTONIC_GUARANTEED",
        phaseUs=None if sql_invalid else dict(sql_phases),lastOperation=sql_prior["Operation"] if sql_prior else None,
        observedEndUs=None if sql_invalid or sql_prior is None else sql_prior["ServerUs"],
        complete=bool(sql_prior and not sql_invalid and sql_prior["Operation"]=="publish-sql-end"),
        scope="SUBSET_OF_CLIENT_PROGRESSIVE_LEDGER_DO_NOT_ADD_TO_PARENT")
    if failed and prior["Category"]=="ok":
        result.update(category="timeout" if timed_out else "process_child_failed",
                      code="PROCESS_TIMEOUT" if timed_out else "CHILD_FAILED")
    return result


def read(path, arm, cut, parent_seconds, *, failed=False, timed_out=False, sequence=1, max_cut=16):
    # Diagnostic failure is explicit and never prevents the caller's cleanup.
    try:
        if path.stat().st_size>64*1024**2: return unavailable(arm,cut)
        return summarize(path.read_bytes(),arm,cut,parent_seconds,failed=failed,timed_out=timed_out,sequence=sequence,max_cut=max_cut)
    except Exception:
        return unavailable(arm,cut)


def read_invocation(path, comparison_arm, runner_arm, cut, parent_seconds, *,
                    stock2099=False, failed=False, timed_out=False, sequence=1, max_cut=16):
    """Bind the journal to the actual invoked Runner mode, retaining the arm.

    #2099 runs publication mode 4 in both comparison arms. Do not relabel the
    private journal or relax its mode/cut/sequence validation to reconcile it.
    """
    if (type(comparison_arm) is not int or comparison_arm not in (3, 4)
            or type(runner_arm) is not int or runner_arm not in (3, 4)
            or type(stock2099) is not bool
            or runner_arm != (4 if stock2099 else comparison_arm)):
        raise ValueError("RUNNER_DIAGNOSTIC_INVOCATION_BINDING")
    result = read(path, runner_arm, cut, parent_seconds, failed=failed,
                  timed_out=timed_out, sequence=sequence, max_cut=max_cut)
    if stock2099:
        result = {**result, "comparisonArm": comparison_arm, "runnerArm": runner_arm}
    return result
