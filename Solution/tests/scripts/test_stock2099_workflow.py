"""Execute the actual Bash admission and check all step conditions offline."""
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT/'.github/workflows/jornada-e2e-integral-v9-dev.yml'


def steps():
    text = WORKFLOW.read_text().split('    steps:\n',1)[1]
    blocks = re.split(r'^      - ',text,flags=re.MULTILINE)[1:]
    result=[]
    for block in blocks:
        first,*rest=block.splitlines()
        fields={}
        for line in [first]+[r[8:] if r.startswith('        ') else r for r in rest]:
            match=re.match(r'^(name|id|if|uses): (.*)$',line)
            if match: fields[match[1]]=match[2]
        body=block.split('        run: |\n',1)
        if len(body)==2:
            commands=[]
            for line in body[1].splitlines():
                if line and not line.startswith('          '):break
                commands.append(line[10:])
            fields['script']='\n'.join(commands)+'\n'
        result.append(fields)
    return result


class Stock2099WorkflowTests(unittest.TestCase):
    def env(self, output):
        return dict(PATH=os.environ['PATH'],GITHUB_ENV=output,JORNADA_STOCK2099='true',JORNADA_STOCK2097='false',
            JORNADA_PAIRED_PROCESSOR='false',ORIGINAL_PAIR='false',HTTP_10K='false',INCREMENTAL='false',ORDERS='false',
            JORNADA_P3_CAUSAL='false',JORNADA_P3_TARGET_ORDER='lower38-20k',JORNADA_ORDER_A_DIAGNOSTIC='false',
            JORNADA_RANK_DIAGNOSTIC='false',JORNADA_PAIRED_2011='false',GITHUB_REPOSITORY='lucianox777/Jornada',
            GITHUB_ACTOR='lucianox777',GITHUB_TRIGGERING_ACTOR='lucianox777',GITHUB_REPOSITORY_OWNER='lucianox777',
            GITHUB_EVENT_NAME='workflow_dispatch',GITHUB_REF='refs/heads/feat/2099-gold-cpf',
            GITHUB_REF_TYPE='branch',GITHUB_REF_PROTECTED='false',EXPECTED_SHA='a'*40,GITHUB_SHA='a'*40)

    def test_full_Bash_guard_accepts_only_exact_experimental_mode(self):
        script=next(s['script'] for s in steps() if s.get('id')=='admission')
        with tempfile.NamedTemporaryFile() as target:
            env=self.env(target.name)
            result=subprocess.run(['bash','-euo','pipefail'],input=script,text=True,env=env,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            for key,value in [('JORNADA_STOCK2097','true'),('JORNADA_P3_CAUSAL','true'),('HTTP_10K','true'),('INCREMENTAL','true'),('ORDERS','true'),
                              ('ORIGINAL_PAIR','true'),('JORNADA_PAIRED_PROCESSOR','true'),('JORNADA_ORDER_A_DIAGNOSTIC','true'),
                              ('JORNADA_RANK_DIAGNOSTIC','true'),('JORNADA_PAIRED_2011','true'),
                              ('GITHUB_REF','refs/heads/master'),('EXPECTED_SHA','b'*40),('GITHUB_TRIGGERING_ACTOR','outsider')]:
                with self.subTest(key=key):
                    bad=dict(env);bad[key]=value
                    result=subprocess.run(['bash','-euo','pipefail'],input=script,text=True,env=bad,capture_output=True)
                    self.assertNotEqual(result.returncode,0)

    def test_default_mode_still_requires_protected_master(self):
        script=next(s['script'] for s in steps() if s.get('id')=='admission')
        with tempfile.NamedTemporaryFile() as target:
            env=self.env(target.name);env['JORNADA_STOCK2099']='false'
            result=subprocess.run(['bash','-euo','pipefail'],input=script,text=True,env=env,capture_output=True)
            self.assertNotEqual(result.returncode,0)
            env.update(GITHUB_REF='refs/heads/master',GITHUB_REF_PROTECTED='true')
            result=subprocess.run(['bash','-euo','pipefail'],input=script,text=True,env=env,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)

    def test_all_steps_select_only_the_paired_20k_and_custody_cleanup(self):
        inputs=SimpleNamespace(stock2099=True,causal_order='lower38-20k',incremental_1k=False,incremental_10k_orders=False,
            incremental_order_a_diagnostic=False,incremental_rank_diagnostic=False,paired_2011=False,
            paired_processor=False,p3_causal=False,http_cohort_10k=False)
        state=SimpleNamespace()
        selected=[]
        for step in steps():
            expression=step.get('if','true').removeprefix('${{').removesuffix('}}').strip()
            expression=expression.replace('&&',' and ').replace('||',' or ')
            expression=re.sub(r'!(?!=)',' not ',expression)
            for name,value in [('success()','True'),('always()','True'),('failure()','False'),('cancelled()','False')]:
                expression=expression.replace(name,value)
            expression=re.sub(r'\btrue\b','True',expression);expression=re.sub(r'\bfalse\b','False',expression)
            active=bool(eval(expression,{'__builtins__':{}},{'inputs':inputs,'steps':state}))
            if 'id' in step:setattr(state,step['id'],SimpleNamespace(outcome='success' if active else 'skipped'))
            if active:selected.append(step)
        ids={s['id'] for s in selected if 'id' in s}
        self.assertTrue({'admission','checkout','custody','threshold_budget','threshold_contrast'} <= ids,ids)
        self.assertFalse(ids & {'threshold_parity','lower_proof','lower_panel','group_study','contrast'})
        names='\n'.join(s.get('name','') for s in selected)
        self.assertIn('Descartar a cópia privada da tentativa',names)
        self.assertNotIn('Compilar o runtime admitido',names)
        self.assertNotIn('Comparar a segunda base',names)


if __name__=='__main__':unittest.main()
