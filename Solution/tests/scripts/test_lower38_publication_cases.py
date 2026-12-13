import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

SOLUTION=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(SOLUTION/'scripts'),str(SOLUTION/'tests/lower38')]
from publication_cases import materialize,CASES,LOAD_CASES


class PublicationCasesTests(unittest.TestCase):
    def test_all_predeclared_cases_have_exact_sealed_counts_and_no_labeled_zip(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);fake=root/'solution';source=fake/'.local/threshold-control-b/input';(source/'packages').mkdir(parents=True)
            (fake/'scripts').symlink_to(SOLUTION/'scripts',target_is_directory=True)
            seed=[]
            for n,manager,system in ((1,'SMS','SAUDE'),(2,'SME','EDUCACAO')):
                name=f'{n}.zip'
                with zipfile.ZipFile(source/'packages'/name,'w') as z:
                    z.writestr('manifest.json',json.dumps(dict(formatoVersao=2,pessoaSchemaVersao=7,codigoSistemaOrigem=system,dataReferencia='2026-11-22T00:00:00+00:00')))
                    z.writestr('pessoas.jsonl',json.dumps(dict(cpf=None,cpfAusenteMotivo='NAO_INFORMADO',identificadores=None))+'\n')
                seed.append(dict(file=name,manager=manager))
            (source/'sealed.json').write_text(json.dumps(dict(cuts=seed)))
            for name,(stock,queries,unscoreable) in {**CASES,**LOAD_CASES}.items():
                population=1000 if name in CASES else 8000
                out=root/name;out.mkdir()
                meta=materialize(fake,out,name)
                seal=json.loads((out/'sealed.json').read_bytes())
                self.assertEqual((seal['people'],len(seal['cuts']),sum(c['versions'] for c in seal['cuts'])),(population,16,population))
                self.assertEqual([c['versions'] for c in seal['cuts'][:2]],[stock,queries])
                all_bases=set()
                for cut in seal['cuts']:
                    with zipfile.ZipFile(out/'packages'/cut['file']) as z:
                        self.assertEqual(set(z.namelist()),{'manifest.json','pessoas.jsonl','registros.jsonl'})
                        self.assertFalse(z.read('registros.jsonl'))
                        rows=[json.loads(x) for x in z.read('pessoas.jsonl').splitlines()]
                        self.assertTrue(all('base_person_id' not in r for r in rows))
                        self.assertEqual(len(rows),cut['versions'])
                        if name=='U32' and cut['ordinal']<=2:
                            expected='BEAXZZ ROCHA' if cut['ordinal']==2 else 'BEAXZZ ALMEIDA FERREIRA'
                            self.assertTrue(all(r['nomeCompleto']==expected for r in (rows if cut['ordinal']==2 else rows[1:])))
                        self.assertEqual(set(cut['origins']),{r['codigoPessoaOrigem'] for r in rows})
                    all_bases.update(cut['origins'].values())
                self.assertEqual(len(all_bases),population)
                self.assertEqual(meta['parameters']['unscoreable'],unscoreable)

    def test_incomplete_guard_does_not_confuse_later_complete_eligibility(self):
        from publication_benchmark import incomplete_summary
        def row(region,people,complete):
            return dict(Region=region,CompleteEvidence=complete,Census=dict(CandidatePeople=people))
        cuts=[dict(observations=[row('INDEFINIDA',33,False)]),
              dict(observations=[row('ELEGIVEL_NOVA_IDENTIDADE',1,True),row('SEM_CANDIDATO',0,False)])]
        result=incomplete_summary(cuts)
        self.assertEqual(result,dict(eligibleLower=1,incompleteObservations=1,incompleteEligibleLower=0,lowerByCut=[0,1]))
        cuts[0]['observations'][0]['Region']='ELEGIVEL_NOVA_IDENTIDADE'
        self.assertEqual(incomplete_summary(cuts)['incompleteEligibleLower'],1)

    def test_load_budget_counts_failed_paths_and_preserves_window(self):
        from unittest.mock import patch
        import load_representativeness as load
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'.local').mkdir()
            (root/'.local/load-representativeness-start.json').write_text(json.dumps(dict(startedMonotonic=0,maxWallSeconds=21600,maxTraversals=16)))
            with patch.object(load,'SOLUTION',root),patch.object(load.time,'monotonic',return_value=1):
                budget=load.Budget()
                for i in range(16):
                    token=budget.begin(str(i));budget.record(dict(event='finish',token=token,status='FAIL'))
                with self.assertRaisesRegex(ValueError,'LOAD_TRAVERSAL_LIMIT'):budget.begin('extra')
            with patch.object(load,'SOLUTION',root),patch.object(load.time,'monotonic',return_value=21000):
                with self.assertRaisesRegex(ValueError,'LOAD_WINDOW_SAFE_CLOSURE'):load.Budget().check()

    def test_candidate_census_separates_empty_evidence_from_tf_abstention(self):
        from load_representativeness import census
        rows=[dict(ObservationId=1,RankWitnesses=[dict(Person='a',Records=0,ScoreableRecords=0),dict(Person='b',Records=2,ScoreableRecords=0)]),
              dict(ObservationId=2,RankWitnesses=[dict(Person='a',Records=0,ScoreableRecords=0),dict(Person='c',Records=2,ScoreableRecords=1)])]
        r=census(rows,{1})
        self.assertEqual((r['newObservations'],r['reevaluatedObservations'],r['candidateIncidences'],r['distinctCandidatePeople']),(1,1,4,3))
        self.assertEqual((r['withoutSecureRecords'],r['withOnlyUnscoreableRecords'],r['withPartialScoreableRecords']),(2,1,1))

    def test_retained_statement_catalog_never_exports_sql_text(self):
        from sql_profile import costly_statements,load_counters
        raw=json.dumps(dict(hash='A'*16,template='PRIVATE_SQL_FROM_query_store',executions=1,logicalReads=2,cpuUs=3,durationUs=4))
        public,private=costly_statements(lambda *a,**k:raw,'unused')
        self.assertNotIn('PRIVATE',json.dumps(public));self.assertIn('PRIVATE',json.dumps(private))
        self.assertEqual(public['statements'][0]['operation'],'instrument-query-store')
        self.assertIsNone(load_counters(lambda *a,**k:json.dumps(dict(versions=1,snapshotBytes=None)),'unused')['counters']['snapshotBytes'])
        with self.assertRaisesRegex(ValueError,'ENGINEERING_LOAD_COUNTER_SCHEMA'):
            load_counters(lambda *a,**k:json.dumps(dict(versions=True)),'unused')

    def test_unknown_case_or_template_is_rejected_before_input_access(self):
        for case,template in (('unknown',8),('P8',9)):
            with self.assertRaises(ValueError):materialize(Path('/nonexistent'),Path('/nonexistent'),case,template)

    def test_gold_comparison_uses_whole_partitioned_phase_family(self):
        from summarize_load_representativeness import gold_read_ms
        self.assertEqual(gold_read_ms({'read-gold-candidates':4812,'read-blocking-maintenance':2000}),4812)
        self.assertEqual(gold_read_ms({'read-gold-candidates':2,'read-gold-plan':19,
            'read-gold-open':51,'read-gold-stream':1,'read-gold-independent':2,
            'read-gold-hydrate':9,'read-gold-membership-guard':0,'read-gold-remount':7,
            'read-secure-origins':124}),91)

    def test_forecast_preserves_missing_cuts_margin_and_unallocated_cost(self):
        from summarize_load_representativeness import forecast
        historical=dict(stages={str(s):dict(quality=[dict(timing=dict(cutSeconds=100))
            for _ in range(16 if s==3 else 13)]) for s in (3,4)})
        digest='189a107f048ea20431f853d18ee931e43853cead2289cac48be8d27db5c1315a'
        f=forecast(historical,digest)
        self.assertEqual(f['preservedUnallocatedSeconds'],2525)
        self.assertEqual(f['noTransferRangeMinutes'],[(5725*1.25+900)/60]*2)
        self.assertIsNone(f['newInstrumentationIncrementSeconds'])
        with self.assertRaisesRegex(ValueError,'LOAD_FORECAST_HISTORICAL_SHA'):forecast(historical,'0'*64)

    def test_failure_census_exports_no_private_state_or_message(self):
        from summarize_load_representativeness import processor_failure
        raw=json.dumps(dict(Category='Jornada.Processor.Worker.IngestionProcessor',State={
            '{OriginalFormat}':'Lease perdido para o lote {LoteId}; cancelando processamento local.',
            'LoteId':'PRIVATE_IDENTIFIER','Message':'PRIVATE_CREDENTIAL'})).encode()
        result=processor_failure(raw)
        self.assertEqual((result['leaseLossEvents'],result['successEvents']),(1,0))
        self.assertNotIn('PRIVATE',json.dumps({k:v for k,v in result.items() if k!='scope'}))

    def test_publication_export_keeps_all_stocks_and_rejects_missing_or_private_fields(self):
        from summarize_load_representativeness import publication_export
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'B1').mkdir();p=root/'B1/aggregate.jsonl'
            row=dict(cut=1,evaluated=2,lowerPublications=2,grantConsumed=True,
                stockDigests={k:'a'*64 for k in ('versions','origins','gold','facts','index')})
            report=dict(arms=[dict(label='B1',cuts=[dict(cut=1)])])
            p.write_text(json.dumps(row)+'\n');result=publication_export(report,root)
            self.assertEqual(result['arms'][0]['publications'],[row])
            self.assertNotIn('publications',report['arms'][0])
            for bad in ({**row,'PRIVATE_FIELD':'x'}, {**row,'stockDigests':{}},
                        {**row,'lowerPublications':True}):
                p.write_text(json.dumps(bad)+'\n')
                with self.assertRaises(ValueError):publication_export(report,root)
            p.write_text('')
            with self.assertRaisesRegex(ValueError,'LOAD_EXPORT_CUT_COVERAGE'):publication_export(report,root)

    def test_load_profiler_cannot_enter_hosted_or_unscoped_modes(self):
        from engineering_trajectory import trajectory
        base=dict(build=Path('/nonexistent'),root=Path('/nonexistent'),stage=3,
            profile_input=Path('/nonexistent'),combined_check=True,engineering_load_profile=True)
        for change in (dict(custody=object()),dict(profile_input=None),dict(combined_check=False)):
            with self.assertRaisesRegex(RuntimeError,'ENGINEERING_LOAD_PROFILE_SCOPE'):
                trajectory(**{**base,**change})

    def test_public_ledger_uses_ordinals_preserving_begin_finish_pairing(self):
        from summarize_load_representativeness import ledger_export
        rows=[dict(event='begin',token='PRIVATE_CORRELATION',label='case/path',monotonic=1),
              dict(event='finish',token='PRIVATE_CORRELATION',label='case/path',seconds=2,status='FAIL')]
        result=ledger_export(rows)
        self.assertEqual([r['traversalOrdinal'] for r in result],[1,1])
        self.assertNotIn('PRIVATE_CORRELATION',json.dumps(result));self.assertNotIn('monotonic',json.dumps(result))
        for bad in (rows[:1],rows+rows,[rows[1]],rows+[rows[1]]):
            with self.assertRaises(ValueError):ledger_export(bad)


if __name__=='__main__':unittest.main()
