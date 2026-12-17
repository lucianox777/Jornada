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
    def environment(self):return dict(JORNADA_E2E_ACCEPTED_2099='true',GITHUB_ACTIONS='true',RUNNER_ENVIRONMENT='github-hosted',GITHUB_REPOSITORY='lucianox777/Jornada',GITHUB_REF='refs/heads/master',GITHUB_REF_PROTECTED='true',GITHUB_EVENT_NAME='workflow_dispatch',JORNADA_RUNTIME_MODE='DEV',GITHUB_ACTOR='lucianox777',GITHUB_TRIGGERING_ACTOR='lucianox777',GITHUB_REPOSITORY_OWNER='lucianox777',JORNADA_P3_TARGET_ORDER='none')
    def test_default_is_off_and_preserves_original_winner_without_side_effects(self):
        with patch.dict(os.environ,{},clear=True),patch.object(profile,'sql') as sql:
            self.assertFalse(profile.enabled());self.assertEqual(profile.operational_winner(),profile.PARENT)
            profile.before_package();sql.assert_not_called()
    def test_only_accepted_master_DEV_custody_context(self):
        env=self.environment();self.assertTrue(profile.admission(env))
        for key,value in [('GITHUB_REF','refs/heads/feat/2099-gold-cpf'),('GITHUB_REF_PROTECTED','false'),('RUNNER_ENVIRONMENT','self-hosted'),('GITHUB_EVENT_NAME','pull_request'),('JORNADA_RUNTIME_MODE','PROD'),('JORNADA_E2E_ACCEPTED_2099','false'),('JORNADA_STOCK2099','true'),('JORNADA_STOCK2097','true'),('JORNADA_PAIRED_2011','true'),('JORNADA_P3_CAUSAL','true'),('JORNADA_P3_TARGET_ORDER','lower38-20k'),('GITHUB_TRIGGERING_ACTOR','other')]:
            with self.subTest(key=key),self.assertRaises(ValueError):profile.admission({**env,key:value})
    def test_connections_keep_disposable_endpoint_and_do_not_leak_old_credentials(self):
        value=profile.connection('Server=localhost,1433;Database=JornadaV9Dev_'+32*'a'+';User Id=sa;Password=PRIVATE_OLD;Encrypt=False;',dict(user='e2e2099_runner',password='PRIVATE_NEW'))
        self.assertNotIn('PRIVATE_OLD',value);self.assertNotIn('User Id=sa',value);self.assertIn('Database=JornadaV9Dev_',value);self.assertIn('Server=localhost,1433',value)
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
    def test_permanent_best_tie_comparator_controls_remain_in_official_suite(self):
        source=(S/'tests/scripts/test_cpf2099_engineering_equivalence.py').read_text()
        self.assertIn('test_approved_anchor_rejects_distinct_people_tied_in_best_even_without_role_change',source)
        self.assertIn('test_approved_unique_best_allows_full_second_tie_set_permutation',source)
if __name__=='__main__':unittest.main()
