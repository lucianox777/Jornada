"""Run the actual build orchestrator with isolated command doubles, no custody."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SOLUTION = Path(__file__).resolve().parents[2]


class OfflineScopeTests(unittest.TestCase):
    def execute(self, selected='true', guard_exit=0):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = root / 'commands.jsonl'
            executable = root / 'command'
            executable.write_text(f'#!{sys.executable}\n' + '''import json,os,sys
from pathlib import Path
name=Path(sys.argv[0]).name
with open(os.environ['SCOPE_TEST_LOG'],'a') as output:
 output.write(json.dumps(dict(command=name,args=sys.argv[1:],selected=os.environ.get('JORNADA_E2E_ACCEPTED_2099'),active=os.environ.get('JORNADA_ACCEPTED_2099_CHAIN_ACTIVE')))+'\\n')
if name=='git':print('cd15cda528ed329f150d79d92cc6aac750ebc265')
if name=='python3' and sys.argv[1:2]==['-c']:
 assert 'prepare_profile' in sys.argv[2]
 raise SystemExit(int(os.environ['SCOPE_TEST_GUARD_EXIT']))
''')
            executable.chmod(0o755)
            for name in ('python3', 'dotnet', 'git'):(root / name).symlink_to(executable)
            env={**os.environ, 'PATH':str(root)+os.pathsep+os.defpath,
                'SCOPE_TEST_LOG':str(log), 'SCOPE_TEST_GUARD_EXIT':str(guard_exit),
                'JORNADA_E2E_ACCEPTED_2099':selected, 'JORNADA_ACCEPTED_2099_CHAIN_ACTIVE':'true',
                'JORNADA_PAIRED_2011':'false'}
            result=subprocess.run(['bash', str(SOLUTION/'scripts/incremental-admitted-build.sh')],
                cwd=SOLUTION, env=env, text=True, capture_output=True)
            records=[json.loads(line) for line in log.read_text().splitlines()]
            return result,records

    def test_actual_test_process_is_isolated_and_real_build_keeps_selected_mode(self):
        result,records=self.execute()
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual([r['command'] for r in records],['python3','python3','dotnet','dotnet'])
        self.assertEqual((records[0]['selected'],records[0]['active']),('true','true'))
        self.assertEqual(records[1]['args'],['-m','unittest','discover','-s','tests/scripts','-p','test_*incremental*.py'])
        self.assertEqual((records[1]['selected'],records[1]['active']),(None,None))
        self.assertTrue(all((r['selected'],r['active'])==('true','true') for r in records[2:]))
        self.assertIn('-p:IncrementalRankProbe=true',records[-1]['args'])

    def test_runtime_guard_failure_still_stops_before_tests_or_build(self):
        result,records=self.execute(guard_exit=37)
        self.assertEqual(result.returncode,37)
        self.assertEqual(len(records),1)
        self.assertEqual(records[0]['selected'],'true')

    def test_legacy_runtime_guard_and_build_path_are_preserved(self):
        result,records=self.execute(selected='false')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual([r['command'] for r in records],['git','python3','dotnet','dotnet'])
        self.assertEqual(records[1]['selected'],None)
        self.assertTrue(all(r['selected']=='false' for r in records[2:]))


if __name__=='__main__':unittest.main()
