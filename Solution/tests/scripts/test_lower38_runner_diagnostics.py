from copy import deepcopy
import json
import re
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from lower38_runner_diagnostics import read, summarize, GUARDS, POINTS, SQL_NUMBERS


def row(ms=0,operation="read-gold-open",**changes):
    return dict(Schema=1,Arm=4,Cut=14,Sequence=1,ElapsedMs=ms,Operation=operation,Category="ok",Code="OK",
                SqlNumber=None,Guard=None,Transaction="INDETERMINADO",Publication="INDETERMINADO",**changes)


def raw(*rows):
    return b"".join((json.dumps(r)+"\n").encode() for r in rows)


class RunnerDiagnosticTests(unittest.TestCase):
    def test_stock2097_distinct_sites_survive_reader_and_crossed_or_missing_codes_are_rejected(self):
        for number,guard in [(53071,'STOCK2097_PROPOSAL_MEMBERSHIP'),
                             (53072,'STOCK2097_FROZEN_PARAMETERS'),(53073,'STOCK2097_CENSUS_MEMBERSHIP')]:
            error={**row(100,'publish-threshold-proposal'),'Cut':5,'Category':'contract_guard','Code':'GUARD_REJECTED',
                'SqlNumber':number,'Guard':guard,'Transaction':'ROLLBACK_CONFIRMADO'}
            measured=summarize(raw(error),4,5,.2,failed=True)
            self.assertEqual((measured['sqlNumber'],measured['guard']),(number,guard))
            for bad in ({**error,'SqlNumber':None},{**error,'SqlNumber':53074},
                        {**error,'SqlNumber':53072 if number!=53072 else 53071},
                        {**error,'Guard':None,'Category':'sql_other','Code':'SQL_ERROR'}):
                with self.subTest(number=number,bad=bad),self.assertRaises(ValueError):summarize(raw(bad),4,5,.2,failed=True)
        historical={**row(100,'publish-threshold-proposal'),'Cut':5,'Category':'sql_other','Code':'SQL_ERROR','SqlNumber':52971,
            'Transaction':'ROLLBACK_CONFIRMADO'}
        self.assertEqual(summarize(raw(historical),4,5,.2,failed=True)['sqlNumber'],52971)

    def test_producer_and_independent_reader_keep_the_same_closed_vocabulary(self):
        producer=(Path(__file__).resolve().parents[1]/'Jornada.Integration.Tests/ThresholdCutDiagnostics.cs').read_text()
        guards=producer.split('HashSet<string> Guards',1)[1].split('};',1)[0]
        self.assertEqual(set(re.findall(r'"([A-Z][A-Z0-9_]+)"',guards)),GUARDS)
        points=producer.split('Points = new Dictionary',1)[1].split('};',1)[0]
        self.assertEqual(dict(re.findall(r'\["([A-Z0-9_]+)"\]\s*=\s*"([a-z-]+)"',points)),POINTS)
        numbers=producer.split('SqlNumbers =',1)[1].split(';',1)[0]
        self.assertEqual(set(map(int,re.findall(r'-?\d+',numbers))),SQL_NUMBERS)

    def test_schema3_translation_guard_and_secondary_failure_survive_independent_reader(self):
        error={**row(100,"full-translation"),"Schema":3,"ServerUs":None,
            "Category":"contract_guard","Code":"GUARD_REJECTED",
            "Guard":"RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION","ExceptionType":"InvalidDataException",
            "CodePoint":"V9_THRESHOLD_RESOLUTION_GUARD","Phase":"full-translation","Subphase":"resolution-guard",
            "SecondaryExceptionType":"InvalidOperationException","SecondaryGuard":None}
        result=summarize(raw(error),4,14,.2,failed=True)
        self.assertEqual(result['guard'],error['Guard'])
        self.assertEqual(result['exceptionType'],'InvalidDataException')
        self.assertEqual(result['codePoint'],error['CodePoint'])
        self.assertEqual(result['secondaryExceptionType'],'InvalidOperationException')
        self.assertEqual(result['transaction'],'INDETERMINADO')
        for field,value in [('ExceptionType','private-type'),('CodePoint','private-point'),
                            ('Phase','publish-commit'),('Subphase','private-subphase'),
                            ('SecondaryGuard','private-guard'),('Guard',None)]:
            with self.subTest(field=field),self.assertRaises(ValueError):
                summarize(raw({**error,field:value}),4,14,.2,failed=True)
        missing=error.copy();del missing['ExceptionType']
        with self.assertRaises(ValueError):summarize(raw(missing),4,14,.2,failed=True)

    def test_schema3_does_not_admit_private_stack_or_additional_fields(self):
        error={**row(100),"Schema":3,"ServerUs":None,"Category":"other","Code":"UNCLASSIFIED",
            "ExceptionType":"unknown","CodePoint":"UNOBSERVED","Phase":"read-gold-open","Subphase":"unobserved",
            "SecondaryExceptionType":"none","SecondaryGuard":None}
        self.assertEqual(summarize(raw(error),4,14,.2,failed=True)['code'],'UNCLASSIFIED')
        with self.assertRaises(ValueError):summarize(raw({**error,'StackTrace':'private'}),4,14,.2,failed=True)

    def test_public_sql_codes_are_kept_without_admitting_unknown_numbers_or_messages(self):
        for number in (229,547,5304,51830,51957,51965):
            error={**row(100,"publish-progressive"),"Category":"sql_other","Code":"SQL_ERROR","SqlNumber":number}
            self.assertEqual(summarize(raw(row(),error),4,14,.2,failed=True)["sqlNumber"],number)
        error={**row(100),"Category":"sql_other","Code":"SQL_ERROR","SqlNumber":123456789}
        with self.assertRaises(ValueError):summarize(raw(error),4,14,.2,failed=True)

    def test_sql_clock_jump_beyond_parent_is_inconclusive_not_a_sql_duration(self):
        line={**row(100,"publish-sql-end"),"Schema":2,"ServerUs":999_000_000}
        result=summarize((json.dumps(line)+"\n").encode(),4,14,1)
        self.assertEqual(result["sqlServer"]["status"],"CLOCK_INVALID")
        self.assertIsNone(result["sqlServer"]["phaseUs"])
        self.assertFalse(result["sqlServer"]["complete"])

    def test_failure_without_a_final_receipt_preserves_last_phase_and_balances_observed_time(self):
        result=summarize(raw(row(),row(100,"read-gold-independent"),row(250,"read-gold-hydrate")),4,14,.4,failed=True)
        self.assertEqual(result["lastOperation"],"read-gold-hydrate")
        self.assertEqual(result["code"],"CHILD_FAILED")
        self.assertEqual(sum(result["phaseMs"].values()),250)
        self.assertEqual(result["parentMinusLastMarkerMs"],150)
        self.assertEqual(result["transaction"],"INDETERMINADO")

    def test_timeout_is_not_assumed_to_be_sql_and_cleanup_is_not_rollback(self):
        result=summarize(raw(row(),row(120000)),4,14,121,failed=True,timed_out=True)
        self.assertEqual(result["code"],"PROCESS_TIMEOUT")
        self.assertIsNone(result["sqlNumber"])
        self.assertEqual(result["transaction"],"INDETERMINADO")

    def test_sql_timeout_has_an_explicit_allowed_number_and_confirmed_publication_rollback(self):
        error={**row(100,"publish-progressive-ledger"),"Category":"sql_timeout","Code":"SQL_TIMEOUT",
               "SqlNumber":-2,"Transaction":"ROLLBACK_CONFIRMADO"}
        result=summarize(raw(row(),error),4,14,.2,failed=True)
        self.assertEqual(result["sqlNumber"],-2)
        self.assertEqual(result["transaction"],"ROLLBACK_CONFIRMADO")
        self.assertEqual(result["publication"],"INDETERMINADO")

    def test_commit_without_receipt_is_distinct_from_no_confirmed_commit(self):
        commit={**row(100,"publication-returned"),"Transaction":"COMMIT_CONFIRMADO","Publication":"CONFIRMADA"}
        failure={**commit,"ElapsedMs":150,"Category":"other","Code":"GUARD_REJECTED",
                 "Guard":"ENGINEERING_AFTER_COMMIT_BEFORE_RECEIPT"}
        result=summarize(raw(row(),commit,failure),4,14,.2,failed=True)
        self.assertEqual(result["publication"],"CONFIRMADA")
        self.assertEqual(result["code"],"GUARD_REJECTED")
        with self.assertRaises(ValueError):
            summarize(raw(row(),commit,row(160)),4,14,.2)

    def test_wrong_scope_replay_sequence_invalid_types_and_private_fields_are_rejected(self):
        for key,value in (("Arm",3),("Cut",13),("Sequence",2),("ElapsedMs",True),("ElapsedMs",-1),
                          ("SqlNumber",True),("SqlNumber",123456),("Operation","private-person"),
                          ("Code","private-message"),("Message","private-password"),
                          ("Guard","arbitrary SQL or credential")):
            bad={**row(),key:value}
            with self.subTest(key=key),self.assertRaises((ValueError,TypeError)):
                summarize(raw(bad),4,14,1)

    def test_truncated_tail_cannot_export_private_bytes_or_fake_a_final_result(self):
        data=raw(row())+b'{"Message":"PRIVATE-NEVER-EXPORT'
        result=summarize(data,4,14,1,failed=True)
        self.assertTrue(result["truncatedTail"])
        self.assertNotIn("PRIVATE",json.dumps(result))
        self.assertEqual(result["code"],"CHILD_FAILED")

    def test_unknown_or_missing_journal_is_sanitized_and_does_not_require_cleanup_to_succeed(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"journal"
            for value in (None,b"private-connection-string",raw({**row(),"Message":"private"})):
                if value is not None:path.write_bytes(value)
                result=read(path,4,14,1,failed=True)
                self.assertEqual(result["code"],"DIAGNOSTIC_UNAVAILABLE")
                self.assertEqual(result["transaction"],"INDETERMINADO")
                self.assertNotIn("private",json.dumps(result))

    def test_clock_regression_or_a_child_clock_beyond_parent_wall_is_rejected(self):
        for data in (raw(row(100),row(90)),raw(row(2000))):
            with self.assertRaises(ValueError):summarize(data,4,14,1)

    def test_batched_info_messages_use_server_durations_separately_from_arrival_time(self):
        def server(us,operation):return {**row(1000,operation),"Schema":2,"ServerUs":us}
        result=summarize(raw(row(),server(10,"publish-lock"),server(200010,"publish-counts"),
                             server(900010,"publish-sql-end")),4,14,2)
        self.assertEqual(result["sqlServer"]["phaseUs"],{"publish-lock":200000,"publish-counts":700000})
        self.assertTrue(result["sqlServer"]["complete"])
        self.assertEqual(sum(result["phaseMs"].values()),1000)

    def test_sql_server_clock_regression_is_inconclusive_not_a_negative_or_zero_duration(self):
        a={**row(100,"publish-lock"),"Schema":2,"ServerUs":10}
        b={**row(200,"publish-counts"),"Schema":2,"ServerUs":5}
        result=summarize(raw(a,b),4,14,1)
        self.assertEqual(result["sqlServer"]["status"],"CLOCK_INVALID")
        self.assertIsNone(result["sqlServer"]["phaseUs"])
        self.assertFalse(result["sqlServer"]["complete"])

    def test_duplicate_fields_or_contradictory_failure_codes_are_rejected(self):
        with self.assertRaises(ValueError):summarize(b'{"Schema":1,"Schema":1}\n',4,14,1)
        with self.assertRaises(ValueError):summarize(raw({**row(),"Code":"GUARD_REJECTED"}),4,14,1)


if __name__=="__main__":unittest.main()
