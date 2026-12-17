"""Execute the Bash observer and reject diagnostic data outside its closed schema."""
import copy
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
S=Path(__file__).resolve().parents[2];sys.path.insert(0,str(S/'scripts'))
import e2e_http_diagnostic as diag

class HttpDiagnosticTests(unittest.TestCase):
    def receipt(self):
        return dict(schema='E2E_HTTP_DIAGNOSTIC_V1',sha='a'*40,run='123',attempt='1',exit=1,
                    **diag.sanitize('E2E_HTTP_PHASE_V1|volume\nE2E_HTTP_ERROR_V1|volume|local-e2e.sh|641|1\n'))
    def test_real_Bash_exit_and_guard_line_are_preserved_without_exporting_messages(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);script=p/'local-e2e.sh';raw=p/'private.log'
            script.write_text('export JORNADA_E2E_PHASE=volume\nprintf "E2E_HTTP_PHASE_V1|volume\\n" >&2\nprintf "PRIVATE_PAYLOAD\\n" >&2\nfalse\n')
            self.assertEqual(diag.run_chain(['bash','-euo','pipefail',str(script)],raw,dict(os.environ)),1)
            value=diag.sanitize(raw.read_text());self.assertEqual(value['lastPhase'],'volume')
            self.assertEqual(value['events'],[dict(phase='volume',module='local-e2e.sh',line=4,exit=1)])
            self.assertNotIn('PRIVATE_PAYLOAD',json.dumps(value))
    def test_entry_point_refuses_other_profiles_and_non_hosted_execution(self):
        with tempfile.TemporaryDirectory() as d:
            temp=Path(d);private=temp/'winner38.test';private.mkdir(mode=0o700)
            env={'PATH':os.environ['PATH'],'RUNNER_TEMP':str(temp),'JORNADA_V9_E2E_PRIVATE_ROOT':str(private),
                 'GITHUB_ACTIONS':'false','RUNNER_ENVIRONMENT':'self-hosted'}
            for args in (['--profile','local','--allow-reset','e2e'],['--profile','e2e','--allow-reset','e2e']):
                result=subprocess.run([sys.executable,str(S/'scripts/e2e_http_diagnostic.py'),*args],env=env,capture_output=True,text=True)
                self.assertNotEqual(result.returncode,0);self.assertIn('E2E_HTTP_DIAGNOSTIC_UNAVAILABLE',result.stderr)
                self.assertFalse((private/'http-internal.log').exists())
    def test_zero_and_explicit_nonzero_exit_are_not_reclassified(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for code in (0,42):
                self.assertEqual(diag.run_chain(['bash','-c',f'exit {code}'],p/f'raw-{code}',dict(os.environ)),code)
    def test_both_actual_IBGE_explicit_exit_guards_keep_distinct_original_lines(self):
        source=(S/'scripts/v9-e2e-ibge-http.sh').read_text().splitlines()
        conditions=('  [[ "$http" == 202 ]] || {','  [[ "$entrega" =~ ^[0-9a-fA-F-]{36}$ ]] || {')
        observed=[]
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for index,condition in enumerate(conditions):
                start=source.index(condition);end=source.index('  }',start)
                script=root/'v9-e2e-ibge-http.sh'
                script.write_text('\n'*start+'\n'.join(source[start:end+1])+'\n')
                raw=root/f'raw-{index}'
                env={**os.environ,'JORNADA_E2E_DIAGNOSTICS':'true','OUT':str(root),
                     'gestor':'SEHAB','http':'400','entrega':'invalid'}
                self.assertEqual(diag.run_chain(['bash','-euo','pipefail',str(script)],raw,env),49)
                events=diag.sanitize(raw.read_text())['events'];self.assertEqual(len(events),1)
                self.assertEqual(events[0]['module'],'v9-e2e-ibge-http.sh')
                self.assertEqual(events[0]['phase'],'ibge');self.assertEqual(events[0]['exit'],49)
                observed.append(events[0]['line'])
            self.assertNotEqual(*observed)
    def test_only_numeric_SQL_header_and_enumerated_reason_can_leave_custody(self):
        text='Msg 15151, Level 16, State 1, Server PRIVATE_HOST\nPRIVATE_PAYLOAD\nE2E_HTTP_ERROR_V1|PRIVATE_DATA|../../secret.sh|1|1\n'
        value=diag.sanitize(text,'PRIVATE_PERSON CODIGO_PESSOA_ORIGEM_DUPLICADO\n')
        self.assertEqual(value['sql'],[dict(number=15151,level=16,state=1)])
        self.assertEqual(value['events'],[]);self.assertEqual(value['processorReasons'],['CODIGO_PESSOA_ORIGEM_DUPLICADO'])
        self.assertNotIn('PRIVATE',json.dumps(value));self.assertEqual(value['lastPhase'],'unknown')
    def test_receipt_binding_types_and_extra_fields_fail_closed(self):
        a=self.receipt();diag.validate(a,'a'*40,'123','1')
        for key,value in [('sha','b'*40),('exit',True),('lastPhase','PRIVATE_DATA'),('processorReasons',['PRIVATE_NAME']),('unexpected','PRIVATE_PAYLOAD')]:
            bad=copy.deepcopy(a);bad[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):diag.validate(bad,'a'*40,'123','1')
        for key,value in [('line',True),('module','../../private.sh'),('exit',0),('phase','PRIVATE_DATA')]:
            bad=copy.deepcopy(a);bad['events'][0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):diag.validate(bad,'a'*40,'123','1')
if __name__=='__main__':unittest.main()
