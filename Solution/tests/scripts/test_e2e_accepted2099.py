"""Instrumental admission, provenance pins and no self-issued grant tests."""
import copy
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
S=Path(__file__).resolve().parents[2];sys.path.insert(0,str(S/'scripts'))
import e2e_accepted2099 as profile
class AcceptedProfileTests(unittest.TestCase):
    def environment(self):return dict(JORNADA_E2E_ACCEPTED_2099='true',GITHUB_ACTIONS='true',RUNNER_ENVIRONMENT='github-hosted',GITHUB_REPOSITORY='lucianox777/Jornada',GITHUB_REF='refs/heads/master',GITHUB_REF_PROTECTED='true',GITHUB_EVENT_NAME='workflow_dispatch',JORNADA_RUNTIME_MODE='DEV',GITHUB_ACTOR='lucianox777',GITHUB_TRIGGERING_ACTOR='lucianox777',GITHUB_REPOSITORY_OWNER='lucianox777',JORNADA_P3_TARGET_ORDER='none',JORNADA_E2E_ACCEPTED_PROFILE_MODE='F1',DOTNET_ENVIRONMENT='Development')
    def test_default_is_off_and_preserves_original_winner_without_side_effects(self):
        with patch.dict(os.environ,{},clear=True),patch.object(profile,'sql') as sql:
            self.assertFalse(profile.enabled());self.assertEqual(profile.operational_winner(),profile.PARENT)
            profile.before_package();sql.assert_not_called()
    def test_selected_profile_does_not_modify_the_independent_legacy_HTTP_chain(self):
        with patch.dict(os.environ,self.environment(),clear=True),patch.object(profile,'state') as state:
            self.assertTrue(profile.selected());self.assertFalse(profile.enabled())
            self.assertEqual(profile.operational_winner(),profile.PARENT);profile.before_package();state.assert_not_called()
            os.environ['JORNADA_ACCEPTED_2099_CHAIN_ACTIVE']='true'
            self.assertTrue(profile.enabled());self.assertEqual(profile.operational_winner(),profile.CHILD)
    def test_only_accepted_master_DEV_custody_context(self):
        env=self.environment();self.assertTrue(profile.admission(env))
        for key,value in [('GITHUB_REF','refs/heads/feat/2099-gold-cpf'),('GITHUB_REF_PROTECTED','false'),('RUNNER_ENVIRONMENT','self-hosted'),('GITHUB_EVENT_NAME','pull_request'),('JORNADA_RUNTIME_MODE','PROD'),('JORNADA_E2E_ACCEPTED_2099','false'),('JORNADA_STOCK2099','true'),('JORNADA_STOCK2097','true'),('JORNADA_PAIRED_2011','true'),('JORNADA_P3_CAUSAL','true'),('JORNADA_P3_TARGET_ORDER','lower38-20k'),('GITHUB_TRIGGERING_ACTOR','other')]:
            with self.subTest(key=key),self.assertRaises(ValueError):profile.admission({**env,key:value})
    def test_connections_keep_disposable_endpoint_and_do_not_leak_old_credentials(self):
        value=profile.connection('Server=localhost,1433;Database=JornadaV9Dev_'+32*'a'+';User Id=sa;Password=CHANGE_ME_SYNTHETIC_OLD;Encrypt=Mandatory;',dict(user='e2e2099_runner',password='PRIVATE_NEW'))
        self.assertNotIn('CHANGE_ME_SYNTHETIC_OLD',value);self.assertNotIn('User Id=sa',value);self.assertIn('Database=JornadaV9Dev_',value);self.assertIn('Server=localhost,1433',value)
        with self.assertRaises(ValueError):profile.connection('Server=localhost;Integrated Security=true;',dict(user='a',password='b'))
    def test_parameters_and_model_pins_match_frozen_accepted_artifacts(self):
        d=json.loads((S/'config/release/e2e-accepted2099-v1.json').read_bytes());self.assertEqual((d['parent'],d['child'],d['configuration']),(profile.PARENT,profile.CHILD,profile.CONFIGURATION));self.assertIs(d['defaultEnabled'],False)
        with patch.dict(os.environ,self.environment(),clear=True),patch.object(profile.subprocess,'check_output',return_value=d['runtimeTree']+'\n'):profile.verify_runtime()
        with patch.dict(os.environ,self.environment(),clear=True),patch.object(profile.subprocess,'check_output',return_value='0'*40+'\n'),self.assertRaises(ValueError):profile.verify_runtime()
    def test_only_operator_issues_then_Runner_prepares_index_no_private_consume(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'selection.json';statepath=Path(d)/'state.json'
            state=dict(attempt='11111111-1111-4111-8111-111111111111',selection=str(path),parent='parent.json',child='child.json',configuration='config.json',principals={'operator':{'user':'operator','password':'private'}})
            grant='22222222-2222-4222-8222-222222222222'
            with patch.object(profile,'enabled',return_value=True),patch.object(profile,'state',return_value=state),patch.object(profile,'state_path',return_value=statepath),patch.object(profile,'sql',return_value=grant) as sql,patch.object(profile,'runner_env',return_value={'scope':'consumer'}),patch.object(profile,'run_probe') as probe:
                profile.before_package()
                self.assertIn('runner_dev.issue_stock2097_grant',sql.call_args.args[0]);self.assertEqual(sql.call_args.args[1],state['principals']['operator'])
                self.assertEqual(json.loads(path.read_bytes())['RunnerThresholdGrant'],grant);self.assertIs(json.loads(path.read_bytes())['Stock2097'],True)
                probe.assert_called_once_with(['stock2099-index'],{'scope':'consumer'})
    def test_unconsumed_previous_grant_prevents_next_package(self):
        state=dict(attempt='11111111-1111-4111-8111-111111111111',grant='22222222-2222-4222-8222-222222222222')
        with patch.object(profile,'enabled',return_value=True),patch.object(profile,'state',return_value=state),patch.object(profile,'sql',return_value='0') as sql,patch.object(profile,'run_probe') as probe,self.assertRaises(ValueError):profile.before_package()
        self.assertEqual(sql.call_count,1);probe.assert_not_called()
    def test_profile_receipts_fail_closed_for_missing_cut_pin_consumption_or_type(self):
        rows=[dict(ordinal=i,grantConsumedByRunner=True,d7CoverageVerified=True,d7Observations=0,parent=profile.PARENT,child=profile.CHILD,configuration=profile.CONFIGURATION) for i in range(1,12)]
        profile.verify_rows(rows,11)
        for key,value in [('d7CoverageVerified',False),('d7Observations',True),('d7Observations',-1),('ordinal',True),('grantConsumedByRunner',False),('child',profile.PARENT),('configuration','0'*64)]:
            changed=copy.deepcopy(rows);changed[0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):profile.verify_rows(changed,11)
        with self.assertRaises(ValueError):profile.verify_rows(rows[:8],11)
    def test_exact_F1_admission_and_step_selection_preserve_functional_chain(self):
        from test_stock2099_workflow import steps,Stock2099WorkflowTests
        import re
        import subprocess
        import tempfile
        from types import SimpleNamespace
        actual=steps();script=next(x['script'] for x in actual if x.get('id')=='admission')
        with tempfile.NamedTemporaryFile() as target:
            env=Stock2099WorkflowTests().env(target.name)
            env.update(JORNADA_E2E_ACCEPTED_2099='true',JORNADA_STOCK2099='false',JORNADA_STOCK2097='false',
                JORNADA_P3_TARGET_ORDER='none',GITHUB_REF='refs/heads/master',GITHUB_REF_PROTECTED='true')
            result=subprocess.run(['bash','-euo','pipefail'],input=script,text=True,env=env,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            for key in ('INCREMENTAL','HTTP_10K','JORNADA_P3_CAUSAL','JORNADA_STOCK2099','JORNADA_STOCK2097'):
                result=subprocess.run(['bash','-euo','pipefail'],input=script,text=True,env={**env,key:'true'},capture_output=True)
                self.assertNotEqual(result.returncode,0,key)
            result=subprocess.run(['bash','-euo','pipefail'],input=script,text=True,env={**env,'ORDERS':'true'},capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
        inputs=SimpleNamespace(accepted2099=True,expected_sha='a'*40,stock2099=False,stock2097=False,causal_order='none',
            incremental_1k=False,incremental_10k_orders=False,incremental_order_a_diagnostic=False,
            incremental_rank_diagnostic=False,paired_2011=False,paired_processor=False,p3_causal=False,http_cohort_10k=False)
        state=SimpleNamespace();selected=[]
        for step in actual:
            expression=step.get('if','true').removeprefix('${{').removesuffix('}}').strip().replace('&&',' and ').replace('||',' or ')
            expression=re.sub(r'!(?!=)',' not ',expression)
            for name,value in [('success()','True'),('always()','True'),('failure()','False'),('cancelled()','False')]:expression=expression.replace(name,value)
            expression=re.sub(r'\btrue\b','True',expression);expression=re.sub(r'\bfalse\b','False',expression)
            active=bool(eval(expression,{'__builtins__':{}},{'inputs':inputs,'steps':state}))
            if 'id' in step:setattr(state,step['id'],SimpleNamespace(outcome='success' if active else 'skipped'))
            if active:selected.append(step)
        names='\n'.join(x.get('name','') for x in selected)
        self.assertIn('Comparar os oito cortes e publicar o recibo de reprodutibilidade',names)
        self.assertIn('Conferir o recibo funcional incremental e as evidências da cadeia HTTP',names)
        self.assertIn('Compilar o runtime admitido',names)
        self.assertIn('Descartar a cópia privada da tentativa',names)
        self.assertFalse({'threshold_contrast','threshold_parity','lower_proof','lower_panel','group_study','contrast'} & {x.get('id') for x in selected})
    def test_V10_accepts_historical_differences_only_under_the_adopted_profile(self):
        env={**self.environment(),'JORNADA_E2E_ACCEPTED_PROFILE_MODE':'V10','GITHUB_SHA':'a'*40,'GITHUB_RUN_ID':'123','GITHUB_RUN_ATTEMPT':'1'}
        rows=lambda:[dict(ordinal=i,grantConsumedByRunner=True,d7CoverageVerified=True,d7Observations=0,parent=profile.PARENT,child=profile.CHILD,configuration=profile.CONFIGURATION) for i in range(1,9)]
        profiles=[dict(cuts=rows(),profile=dict(version="9.2.0",g4=True)) for _ in range(3)]
        cut=lambda i:dict(ordinal=i,quality=dict(people=10000,versions=23204,tp=1000,fp=1,fn=10,truePairs=1010,predictedPairs=1001),
            individual=dict(source=dict(trueAccepted=1000,falseAccepted=1,accepted=1001),publicationProof=dict(confirmationDifferences=0,precedenceDifferences=0,publicationDifferences=0),historicalPairParity=False),
            p3Comparison=dict(differentComponents=['gold']))
        rounds=[dict(plan=dict(order=o,attempt=str(i),winner=profile.CHILD),acceptedDevProfile=profiles[i],cuts=[cut(c) for c in range(1,9)]) for i,o in enumerate('ABC')]
        from accepted2099_states import aggregate
        for order in rounds:
            for row in order["cuts"]:
                row["quality"].update(splitBases=1, fusedBases=0, fusedGold=0)
                row["indefinidaOrigins"] = 1
                row["splitCategories"] = dict(splitBases=1, cpfVersusNoCpfDestinations=1,
                                              withoutCpf=0, involvingD1=0, involvingD2=0)
            order["cuts"][-1]["progressiveStates"] = aggregate(
                {1:"PROVISORIA", 2:"REFERENCIA"}, {1:"INDEFINIDA", 2:"REFERENCIA"})
        reference = {(order["plan"]["order"], row["ordinal"]): {"pair":dict(row["quality"])}
                     for order in rounds for row in order["cuts"]}
        for order in rounds:
            order["p1CategoryContrast"] = profile.order_contrast(order, reference)
        value=dict(schema='V9_DEV_INCREMENTAL_10K_ORDERS_P3_V1',sha='a'*40,run='123',attempt='1',measured=True,
            acceptanceBasis='ADOPTED_DEV_2099_ORACLE',p1Role='HISTORICAL_DIAGNOSTIC',rounds=rounds,acceptedDevProfiles=profiles,
            sourceFdrWithinLimit=True,historicalPairParity=False,requiresCausalComparison=True)
        with patch.dict(os.environ,env,clear=True),patch.object(profile,'read_reports',return_value=profiles), patch('incremental_p3_baseline.load_reference', return_value=reference):
            profile.verify_orders(value)
            for key,bad in [('sourceFdrWithinLimit',False),('acceptanceBasis','LEGACY'),('p1Role','OMITTED'),('sha','b'*40)]:
                with self.subTest(key=key),self.assertRaises(ValueError):profile.verify_orders({**value,key:bad})
            for mutate in (lambda c:c['quality'].update(fp=12,predictedPairs=1012),
                           lambda c:c['quality'].update(tp=True),
                           lambda c:c['individual']['publicationProof'].update(publicationDifferences=1)):
                bad=copy.deepcopy(value);mutate(bad['rounds'][0]['cuts'][0])
                with self.assertRaises(ValueError):profile.verify_orders(bad)
            bad=copy.deepcopy(value);bad['rounds'][0]['cuts'].pop()
            with self.assertRaises(ValueError):profile.verify_orders(bad)
        with patch.dict(os.environ,{**env,'JORNADA_E2E_ACCEPTED_2099':'false'},clear=True),self.assertRaises(ValueError):profile.verify_orders(value)
        for field, delta in (("splitBases", -1), ("fp", -1), ("tp", 1)):
            order = copy.deepcopy(rounds[0])
            older = copy.deepcopy(reference)
            older["A", 8]["pair"][field] += delta
            order["p1CategoryContrast"] = profile.order_contrast(order, older)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "P1_QUALITY_REGRESSION_STOP"):
                profile.verify_order_policy(order, older)

    def test_extra_deliveries_keep_the_same_round_scope_as_the_eight_cuts(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            private=Path(folder);round2=private/'round-2';round2.mkdir()
            with patch.dict(os.environ,{'INCREMENTAL_ROUND':'2'},clear=True),patch.object(profile,'enabled',return_value=True),patch.object(profile,'root',return_value=private),patch.object(profile,'runner_env',return_value={'ConnectionStrings__Jornada':'private-consumer'}):
                actual=profile.drain_env()
                self.assertEqual(actual['JORNADA_V9_E2E_PRIVATE_ROOT'],str(round2))
                self.assertEqual(actual['ConnectionStrings__Jornada'],'private-consumer')
    def test_permission_preflight_inspects_each_dedicated_principal_and_fails_closed(self):
        principals={role:{'user':role,'password':'private'} for role in ('runner','operator','services')}
        with patch.object(profile,'sql',return_value='1') as sql:
            profile.verify_permissions(principals,('identidade.sp_publicar_resolucao_progressiva_linkage_lote',))
            self.assertEqual([c.args[1]['user'] for c in sql.call_args_list],['runner','operator','services'])
            runner=sql.call_args_list[0].args[0]
            self.assertIn("qualidade.sp_registrar_conflitos_linkage_publicados",runner)
            self.assertIn("runner_dev.consume_threshold_grant',N'OBJECT',N'EXECUTE'),0)=0",runner)
            self.assertIn("runner_dev.issue_stock2097_grant',N'OBJECT',N'EXECUTE'),0)=0",runner)
            self.assertIn("'qualidade','SCHEMA','EXECUTE'),0)=0",runner)
            self.assertNotIn('GRANT ',runner)
            service = sql.call_args_list[2].args[0]
            for permission in ("SELECT", "INSERT", "UPDATE"):
                self.assertIn(f"'controle.runtime_componente',N'OBJECT',N'{permission}'),0)=1", service)
            self.assertIn("'controle.runtime_componente',N'OBJECT',N'DELETE'),0)=0", service)

        with patch.object(profile,'sql',side_effect=['1','0']) as sql,self.assertRaises(ValueError):
            profile.verify_permissions(principals,())
        self.assertEqual(sql.call_count,2)
    def test_SQL_failure_exposes_only_numeric_header_and_closed_phase(self):
        from types import SimpleNamespace
        env={**self.environment(),'JORNADA_V9_DEV_ATTEMPT':'11111111-1111-4111-8111-111111111111','GITHUB_RUN_ID':'123','GITHUB_RUN_ATTEMPT':'1'}
        failed=SimpleNamespace(returncode=1,stdout='',stderr='Msg 229, Level 14, State 5, Server PRIVATE_ENDPOINT\nPRIVATE_VALUE credential=DO_NOT_PRINT')
        with patch.dict(os.environ,env,clear=True),patch.object(profile.subprocess,'run',return_value=failed):
            profile.phase('permissions')
            with self.assertRaisesRegex(ValueError,r'^ACCEPTED2099_SQL_FAILED phase=permissions exit=1 msg=229 level=14 state=5$'):
                profile.sql('PRIVATE_QUERY')
        with self.assertRaises(ValueError):profile.phase('PRIVATE_VALUE')
    def test_permanent_best_tie_comparator_controls_remain_in_official_suite(self):
        source=(S/'tests/scripts/test_cpf2099_engineering_equivalence.py').read_text()
        self.assertIn('test_approved_anchor_rejects_distinct_people_tied_in_best_even_without_role_change',source)
        self.assertIn('test_approved_unique_best_allows_full_second_tie_set_permutation',source)

    def test_d7_private_receipt_is_bound_and_reconciled_before_public_summary(self):
        import tempfile
        import uuid
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);delivery=str(uuid.uuid4());run=str(uuid.uuid4())
            state=dict(attempt=str(uuid.uuid4()),grant=str(uuid.uuid4()),principals={'operator':{'user':'issuer'}})
            good=dict(run=run,delivery=delivery,cut=1,evaluated=2,coverageVerified=True,
                      observations=[dict(id=11,receipt={}),dict(id=12,receipt={})])
            path=folder/'stock-d7-1.json'
            with patch.object(profile,'enabled',return_value=True),patch.object(profile,'phase'),patch.object(profile,'root',return_value=folder),patch.object(profile,'state',return_value=state),patch.object(profile,'sql',return_value='1') as sql:
                path.write_text(json.dumps(good));profile.after_package(delivery,1,folder)
                self.assertEqual(sql.call_count,2)
                for key,value in [('delivery',str(uuid.uuid4())),('cut',2),('coverageVerified',False),('evaluated',True),('evaluated',3),('observations',[dict(id=11),dict(id=11)]),('observations',[dict(id=True),dict(id=12)])]:
                    bad=copy.deepcopy(good);bad[key]=value;path.write_text(json.dumps(bad))
                    with self.subTest(key=key),self.assertRaises(ValueError):profile.after_package(delivery,1,folder)
                path.write_text(json.dumps(good));sql.return_value='0'
                with self.assertRaises(ValueError):profile.after_package(delivery,1,folder)

if __name__=='__main__':unittest.main()
