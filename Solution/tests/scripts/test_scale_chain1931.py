"""Local gates. No workflow, model, corpus generation or database required."""
import gzip
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import scale_chain1931 as chain
from decision_archive1931 import observational
from decision_profile1931 import overlays, large_block
from scale_parity1931 import commitments, sha


def settings(lane):
    big=lane.startswith("hundred")
    actor="github-actions[bot]" if big else "lucianox777"
    return dict(SCALE_LANE=lane,SCALE_LAST="16",GITHUB_JOB="through-16",JORNADA_P5_JOB_STARTED_AT="start",
        GITHUB_WORKFLOW_REF="lucianox777/Jornada/.github/workflows/v9-pipeline-1931.yml@refs/heads/master",
        GITHUB_RUN_ATTEMPT="1",GITHUB_EVENT_NAME="workflow_dispatch",GITHUB_REF_PROTECTED="true",
        GITHUB_ACTOR=actor,GITHUB_TRIGGERING_ACTOR=actor,
        SCALE_R1="true" if lane in ("hundred-b","control","decades") else "false",
        JORNADA_DECISION_PROFILE="control" if lane=="control" else "decades",
        JORNADA_SCALE_CUTS="80" if big else "32",
        JORNADA_G4_1931="true",JORNADA_G4C_1931="false",JORNADA_MITIGATION_C="false",
        JORNADA_DEV_PROFILE_VERSION="9.2.0",JORNADA_E2E_ACCEPTED_PROFILE_MODE="SCALE40K",
        JORNADA_P3_TARGET_ORDER="accepted-40k")


class Handoff(unittest.TestCase):
    def test_admission(self):
        for lane in chain.LANES:
            env=settings(lane)
            self.assertTrue(chain.admission(env))
            self.assertEqual(observational(env),lane in ("hundred-a","hundred-b"))
            for bad in (dict(SCALE_R1='x'),dict(GITHUB_RUN_ATTEMPT='2'),dict(JORNADA_G4_1931='false'),
                        dict(GITHUB_ACTOR='other'),dict(JORNADA_SCALE_CUTS='1')):
                with self.assertRaises(ValueError):
                    chain.admission(env|bad)

    def test_off_unchanged(self):
        base=overlays(ROOT,True)
        experimental=large_block(base)
        self.assertEqual(base,overlays(ROOT,True))
        for path in base:
            self.assertNotIn(b'ExperimentalLargeBlock',base[path])
            self.assertIn(b'ExperimentalLargeBlock',experimental[path])

    def test_seal_and_restore(self):
        state={(1,'a'):[frozenset({(1,2)}),{1:None},(),{2,4},True]}
        self.assertEqual(chain.decode(json.loads(json.dumps(chain.encode(state)))),state)
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,settings('parity')):
            p=Path(tmp)
            root=p/'one'
            row=dict(run='a',attempt='1',sha='b',runtime='c',parent='d',child='e',
                     configuration='f',complete=False,cuts=[])
            first=chain.Chain(root,row.copy() | {'cuts':[]})
            first.path.mkdir(parents=True)
            for name in ('packages','fixture-v1','stage-4'):
                (root/name).mkdir()
            for name in ('sealed.json','stage-4/aggregate.jsonl','stage-4/creation-metrics.json',
                         'handoff/database.bak','handoff/state.json'):
                (root/name).write_bytes(b'synthetic')
            (root/'credential').write_bytes(b'never')
            (p/'decisions-1931').mkdir()
            for i in range(1,17):
                f=p/'decisions-1931'/f'cut-{i:02d}.json.gz'
                f.write_bytes(bytes([i]))
                first.receipt['cuts'].append(dict(cut=i,quality=dict(decisionArchive=dict(sha256=chain.digest(f)))))
            first.seal()
            fresh=p/'host2'
            (fresh/'previous').mkdir(parents=True)
            (fresh/'two').mkdir()
            f=fresh/'previous/state.tar'
            (p/'state.tar').rename(f)
            os.environ.update(SCALE_LAST='24',SCALE_PREVIOUS_DIGEST='0'*64)
            with self.assertRaisesRegex(ValueError,'CHAIN_DIGEST'):
                chain.Chain(fresh/'two',row)
            os.environ.update(SCALE_PREVIOUS_DIGEST=chain.digest(f))
            second=chain.Chain(fresh/'two',row)
            self.assertEqual((second.previous,second.attempt),(16,first.attempt))
            self.assertFalse((second.path/'credential').exists())
            self.assertTrue((fresh/'decisions-1931/cut-16.json.gz').exists())

    def test_parity_excludes_technical_ids_and_time_only(self):
        def sign(target,other,clock):
            def version(b,t):
                return dict(base=b,ordinal=1,versao=1,estado='RESOLVIDO',metodo='M',currentUuid=t,publication=None)
            data=dict(cut=1,g4=True,versions={'1':version('a',target),'2':version('b',other)},
                      runnerResults={},cpfResults={})
            raw=gzip.compress(json.dumps(data).encode())
            q=dict(decisionArchive=dict(sha256=sha(raw)),versionPairs=dict(versions=2),
                   resources=dict(stockBefore={},stockAfter={}),cpf2099=dict(elapsedMs=clock),pairSafety={})
            return commitments(dict(quality=q,publication={},cut=1),raw)
        self.assertEqual(sign('a','b',1),sign('c','d',2))
        self.assertNotEqual(sign('a','b',1),sign('a','a',1))
        ref=json.loads((ROOT/'scripts/scale_parity1931.json').read_bytes())
        self.assertEqual(len(ref),32)
        self.assertTrue(all({'versions','runnerResults','cpfResults','decision1931','fusion1931',
                             'pairSafety','versionPairs','stock'}<=r.keys() for r in ref))

    def test_dispatch_graph(self):
        flow=(ROOT.parent/'.github/workflows/v9-pipeline-1931.yml').read_text()
        self.assertEqual(flow.count('timeout-minutes: 295'),len(chain.STEPS))
        for last in chain.STEPS:
            self.assertIn(f"last: '{last}'",flow)
        self.assertIn('dispatch-a:\n    needs: through-32',flow)
        self.assertIn('dispatch-b:\n    needs: [through-32, verify-decades]',flow)
        self.assertEqual(flow.count('actions: write'),3)
        self.assertEqual(flow.count('v9-pipeline-1931.yml/dispatches'),2)
        self.assertNotIn('secrets.',flow)
