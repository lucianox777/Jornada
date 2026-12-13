import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('snapshot_micro',ROOT/'Solution/scripts/winner38_snapshot_microprofile.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def sample():
    return dict(SchemaVersion='V9_FITTED_SNAPSHOT_V3',FitFingerprintSha256='a'*64,Threshold=0.95,
        CandidateGrouping=dict(CandidateGrouping='BLIND_FS_COMPLETE_LINK_CANDIDATES'),
        UnitTfCalibrations=[dict(Calibration=dict(Frequencies={'PRIVATE_TERM':.1},TrainUnitUByValue={'PRIVATE_UNIT':1}))],
        JointCells=[{}],BlockingPasses=[{}])


def measured(body):
    return dict(sqlErrorNumber=0,serverBodyMilliseconds=10,serverMaterializationMilliseconds=2,
        maxReportedSqlCpuMilliseconds=10,maxReportedSqlElapsedMilliseconds=11,
        logicalReads=3,physicalReads=0,lobLogicalReads=4,lobPhysicalReads=0,
        materializedPolicyRows=1 if body=='B' else None,clientWallSeconds=.03,clientCollectionSeconds=.001,
        clockScope='SQL_REPORTED_INCLUSIVE_MAX_AND_CLIENT_WALL_NOT_ADDITIVE')


class SnapshotMicroprofileTests(unittest.TestCase):
    def profile(self,root,failure=None):
        fake=root/'repo';raw=json.dumps(sample()).encode();digest=m.sha(raw)
        fixture=fake/'Solution/.local/threshold-control-b/abstain-control'/f'{digest}.operational.json'
        fixture.parent.mkdir(parents=True);fixture.write_bytes(raw);run=root/'run';run.mkdir()
        template=m.blank(False);bodies,proof=m.sources()
        closed=[]
        class Box:
            def __init__(self,*a):pass
            def start(self,*a):pass
            def execute(self,body,*args,**kw):
                if failure=='timeout':raise m.Rejected('BLOCK_TIMEOUT')
                if failure=='diagnostic':raise m.Rejected('DIAGNOSTIC_UNAVAILABLE')
                if failure=='raw':raise ValueError('PRIVATE_ERROR /private/SECRET')
                scenario=args[-1]
                if kw.get('measured',True):return measured(body)
                return dict(sqlErrorNumber=0 if scenario in m.SCENARIOS[:4] else 51830)
            def close(self):
                closed.append(True)
                if failure=='cleanup':raise OSError('PRIVATE_PATH')
        with patch.object(m,'REPO',fake),patch.object(m,'CONTROL',digest),\
             patch.object(m,'sources',return_value=({'A':'A','B':'B'},proof)),\
             patch.object(m,'blank',side_effect=lambda _:copy.deepcopy(template)),\
             patch.object(m,'SqlBox',Box),patch.dict(os.environ,{'RUNNER_TEMP':str(run)},clear=True):
            error=None
            try:m.run_profile(fixture)
            except m.Rejected as e:error=e.code
            result=json.loads((run/'micro38-public/receipt.json').read_text())
            m.validate(result)
        return result,error,closed,run

    def test_same_abba_and_controls_without_pipeline_or_private_output(self):
        with tempfile.TemporaryDirectory() as folder:
            result,error,closed,run=self.profile(Path(folder))
            self.assertIsNone(error);self.assertEqual(closed,[True]);self.assertEqual(result['status'],'PASS')
            self.assertEqual([r['label'] for r in result['trials']],list(m.ORDER))
            self.assertEqual(len(result['controls']),len(m.SCENARIOS));self.assertTrue(result['equivalent'])
            self.assertFalse((run/'micro38-private').exists());self.assertNotIn('PRIVATE_TERM',json.dumps(result))
            self.assertNotIn('PRIVATE_UNIT',json.dumps(result));self.assertNotIn('SECRET',json.dumps(result))
            self.assertFalse(result['scoringExecuted']);self.assertFalse(result['publicationExecuted'])

    def test_timeout_censored_diagnostics_and_cleanup_do_not_turn_missing_into_zero(self):
        for fault,expected in [('timeout','BLOCK_TIMEOUT'),('diagnostic','DIAGNOSTIC_UNAVAILABLE'),
                               ('raw','INSTRUMENT_FAILED'),('cleanup','CLEANUP_FAILED')]:
            with self.subTest(fault=fault),tempfile.TemporaryDirectory() as folder:
                result,error,closed,run=self.profile(Path(folder),fault)
                self.assertEqual(error,expected);self.assertEqual(result['status'],'FAIL');self.assertEqual(closed,[True])
                self.assertNotIn('PRIVATE_ERROR',json.dumps(result));self.assertNotIn('/private/',json.dumps(result))
                if fault=='timeout':
                    self.assertEqual(len(result['trials']),1);self.assertEqual(result['trials'][0]['status'],'CENSORED')
                    self.assertIsNone(result['trials'][0]['metrics'])
                if fault!='cleanup':self.assertFalse((run/'micro38-private').exists())
                else:self.assertFalse(result['cleanup']['sqlDiscarded']);self.assertFalse(result['cleanup']['privateDiscarded'])

    def test_closed_schema_rejects_payloads_parameters_invalid_counters_and_false_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            good,_,_,_=self.profile(Path(folder))
        for change in [dict(rawError='SECRET'),dict(sourceSha='/private/path'),dict(scoringExecuted=True),
                       dict(equivalent=False),dict(order=['B1','A1','B2','A2'])]:
            bad={**good,**change}
            with self.subTest(change=change),self.assertRaises(m.Rejected):m.validate(bad)
        for key,value in [('logicalReads',True),('logicalReads',1.2),('serverBodyMilliseconds',-1),('clientWallSeconds',float('nan'))]:
            bad=copy.deepcopy(good);bad['trials'][0]['metrics'][key]=value
            with self.subTest(key=key),self.assertRaises(m.Rejected):m.validate(bad)
        bad=copy.deepcopy(good);bad['metadata']['dictionaries'][0]['terms']=['SECRET']
        with self.assertRaises(m.Rejected):m.validate(bad)

    def test_scope_rejects_local_real_access_retries_owners_modes_and_branches(self):
        with patch.dict(os.environ,{},clear=True),self.assertRaises(m.Rejected):m.scope(True)
        with patch.dict(os.environ,{'GITHUB_ACTIONS':'true'},clear=True),self.assertRaises(m.Rejected):m.scope(False)
        with tempfile.TemporaryDirectory() as folder:
            event=Path(folder)/'event.json';event.write_text(json.dumps(dict(inputs=dict(operation='snapshot-microprofile'))))
            env=dict(GITHUB_ACTIONS='true',GITHUB_REPOSITORY='lucianox777/Jornada',GITHUB_ACTOR='lucianox777',
                     GITHUB_TRIGGERING_ACTOR='lucianox777',GITHUB_EVENT_NAME='workflow_dispatch',GITHUB_REF='refs/heads/master',
                     GITHUB_RUN_ATTEMPT='1',GITHUB_EVENT_PATH=str(event))
            with patch.dict(os.environ,env,clear=True):m.scope(True)
            for key,value in [('GITHUB_ACTOR','someone'),('GITHUB_RUN_ATTEMPT','2'),('GITHUB_REF','refs/heads/branch')]:
                with patch.dict(os.environ,{**env,key:value},clear=True),self.assertRaises(m.Rejected):m.scope(True)
            event.write_text(json.dumps(dict(inputs=dict(operation='lower38-20k'))))
            with patch.dict(os.environ,env,clear=True),self.assertRaises(m.Rejected):m.scope(True)

    def test_deadline_has_one_origin_and_reserves_three_minutes(self):
        d=m.Deadline(100,clock=lambda:775);d.admit(45)
        with self.assertRaises(m.Rejected):m.Deadline(100,clock=lambda:776).admit(45)

    def test_original_predicate_is_identical_and_only_temp_aliases_are_used(self):
        bodies,proof=m.sources();self.assertEqual(m.predicate(bodies['A']),m.predicate(bodies['B']))
        for body in bodies.values():
            self.assertNotIn('identidade.',body);self.assertNotIn('runner_dev.',body)
            self.assertIn('THROW 51830',body);self.assertIn('#micro_model',body);self.assertIn('#micro_result',body)
        malicious=(ROOT/m.SOURCE).read_text().replace('        -- The DT-15 approval','        EXEC dbo.forbidden;\n        -- The DT-15 approval')
        with self.assertRaises(m.Rejected):m.extract(malicious)
        self.assertNotEqual(proof['A']['executedBlockSha256'],proof['B']['executedBlockSha256'])

    def test_metadata_has_counts_but_no_terms_or_parameter_values(self):
        raw=json.dumps(sample()).encode();public,fit=m.metadata(raw)
        self.assertEqual(public['snapshotBytes'],len(raw));self.assertEqual(public['dictionaries'][0]['publishedTerms'],1)
        for private in ['PRIVATE_TERM','PRIVATE_UNIT','Threshold','FitFingerprintSha256']:self.assertNotIn(private,json.dumps(public))
        for key,value in [('SchemaVersion','bad'),('Threshold',.96),('FitFingerprintSha256','bad')]:
            with self.assertRaises(m.Rejected):m.metadata(json.dumps({**sample(),key:value}).encode())

    def test_sql_metrics_do_not_add_nested_execution_clocks(self):
        raw="""SQL Server parse and compile time: CPU time = 999 ms, elapsed time = 1000 ms.
        SQL Server Execution Times: CPU time = 4 ms, elapsed time = 5 ms.
        SQL Server Execution Times: CPU time = 10 ms, elapsed time = 11 ms.
        Table '#t'. Scan count 1, logical reads 3, physical reads 0, read-ahead reads 0, lob logical reads 4, lob physical reads 0.
        MICRO38_RESULT|0|12|2|1"""
        result=m.metrics(raw);self.assertEqual(result['maxReportedSqlCpuMilliseconds'],10)
        self.assertEqual(result['logicalReads'],3);self.assertEqual(result['materializedPolicyRows'],1)
        with self.assertRaises(m.Rejected):m.metrics('PRIVATE_ERROR')

    def test_engine_query_failure_is_not_proof_of_cleanup(self):
        box=object.__new__(m.SqlBox);box.name='micro38-'+'a'*32;box.owner='1-1'
        box.call=lambda *a,**kw:subprocess.CompletedProcess([],1,'','PRIVATE_ERROR')
        with self.assertRaises(m.Rejected):box.close()
        box.call=lambda *a,**kw:subprocess.CompletedProcess([],0,'','')
        box.close()

    def test_public_verification_replaces_corrupt_output_with_closed_unavailable_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            r=Path(folder);public=r/'micro38-public';public.mkdir();(public/'receipt.json').write_text('{"raw":"SECRET"}')
            template=m.blank(False);template.update(scope='REAL38_CUSTODY',runId=1,runAttempt=1)
            with patch.dict(os.environ,{'RUNNER_TEMP':folder,'GITHUB_OUTPUT':str(r/'output')},clear=True),\
                 patch.object(m,'blank',side_effect=lambda _:copy.deepcopy(template)):
                with self.assertRaises(m.Rejected):m.verify_public()
            safe=json.loads((public/'receipt.json').read_text());self.assertEqual(safe['code'],'DIAGNOSTIC_UNAVAILABLE')
            self.assertNotIn('SECRET',json.dumps(safe));self.assertIn('receipt_safe=true',(r/'output').read_text())

    def test_corrupt_receipt_cannot_prevent_independent_private_cleanup(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder);private=base/'micro38-private';private.mkdir();(private/'private-material').write_text('PRIVATE')
            public=base/'micro38-public';public.mkdir();(public/'receipt.json').write_text('invalid')
            template=m.blank(False);template.update(scope='REAL38_CUSTODY',runId=1,runAttempt=1)
            with patch.dict(os.environ,{'RUNNER_TEMP':folder},clear=True),patch.object(m,'blank',side_effect=lambda _:copy.deepcopy(template)):
                m.cleanup_fallback()
            self.assertFalse(private.exists())
            result=json.loads((public/'receipt.json').read_text())
            self.assertEqual(result['code'],'DIAGNOSTIC_UNAVAILABLE');self.assertTrue(all(result['cleanup'].values()))

    def test_sql_client_options_and_ephemeral_password_are_compatible(self):
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,{},clear=True):
            box=m.SqlBox(Path(folder),m.Deadline(0),False)
            self.assertNotIn('-h',box.command())
            self.assertIn('-y',box.command())
            self.assertTrue(any(c.isupper() for c in box.password))
            self.assertTrue(any(c.islower() for c in box.password))
            self.assertTrue(any(not c.isalnum() for c in box.password))
            self.assertGreaterEqual(len(box.password),64)

    def test_incompatible_copies_preserve_hash_checks_and_original_snapshot(self):
        bodies,_=m.sources()
        for scenario in m.SCENARIOS:
            sql=m.sql_input(bodies['A'],'a'*64,'b'*64,scenario)
            self.assertIn('THROW 51830',sql)
            if scenario in m.SCENARIOS[8:]:
                self.assertIn("snapshot_sha256=HASHBYTES('SHA2_256',snapshot_bytes)",sql)
            self.assertNotIn('UPDATE identidade.',sql)
        with self.assertRaises(m.Rejected):m.sql_input(bodies['A'],'invalid','b'*64,'valid')
        with self.assertRaises(m.Rejected):m.sql_input(bodies['A'],'a'*64,'b'*64,'unknown')

    def test_workflow_modes_cannot_dispatch_a_campaign_or_export_private_material(self):
        text=(ROOT/'.github/workflows/jornada-v9-winner38-custody.yml').read_text()
        self.assertIn('options: [renewal, snapshot-microprofile]',text)
        job=text.split('  microprofile:',1)[1]
        self.assertIn('timeout-minutes: 15',job)
        self.assertIn('      contents: read\n      actions: read',job)
        for term in ["github.ref == 'refs/heads/master'",'github.repository_owner','github.run_attempt == 1',"inputs.operation == 'snapshot-microprofile'"]:
            self.assertIn(term,job)
        self.assertEqual(job.count('uses: actions/upload-artifact@'),1)
        self.assertIn('path: ${{ runner.temp }}/micro38-public/receipt.json',job)
        self.assertIn('receipt_safe',job);self.assertNotIn('jornada-e2e',job)
        self.assertIn("inputs.operation == 'renewal'",text.split('  microprofile:',1)[0])
        fast=(ROOT/'.github/workflows/jornada-pr-required-fast.yml').read_text().split('  unit-runtime:',1)[1]
        checkout=fast.split('uses: actions/checkout@',1)[1].split('      - ',1)[0]
        self.assertIn('fetch-depth: 0',checkout)



if __name__=='__main__':unittest.main()
