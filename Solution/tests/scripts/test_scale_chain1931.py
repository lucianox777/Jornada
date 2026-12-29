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
from stock2099_receipts import OUTCOMES


def settings(lane):
    big=lane.startswith("hundred")
    actor="lucianox777"
    return dict(SCALE_LANE=lane,SCALE_LAST="16",GITHUB_JOB="through-16",JORNADA_P5_JOB_STARTED_AT="start",
        GITHUB_WORKFLOW_REF="lucianox777/Jornada/.github/workflows/v9-pipeline-1931.yml@refs/heads/master",
        GITHUB_RUN_ATTEMPT="1",GITHUB_EVENT_NAME="workflow_dispatch",GITHUB_REF_PROTECTED="true",
        GITHUB_ACTOR=actor,GITHUB_TRIGGERING_ACTOR=actor,
        SCALE_R1="true" if lane=="hundred-b" else "false",
        JORNADA_DECISION_PROFILE="decades",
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

    def test_parity_decisions_by_source(self):
        approved = 'CPF_PRIMEIRA_ANCORA_GOLD_2099'
        def sign(left, right, count, *, reverse=False, edit=lambda d,q: None):
            def version(b,t):
                return dict(base=b,ordinal=1,versao=1,estado='RESOLVIDO',metodo='M',currentUuid=t,publication=None)
            def row(i,t):
                decision=dict(Status=0, PessoaUuidResolvido=t, Motivo=None, MelhorScore=1,
                              SegundoScore=None, Margem=None, MelhorCandidatoUuid=t, SegundoCandidatoUuid=None)
                return dict(Id=i, Decisions=[decision], Links=[t], TieGroups=[[t]], People=[t],
                            Membership=[[i]], SecureOrigins=[i], Bands=[], n=1, Records=[],
                            distinctRecords=0, CpfChecks=[])
            rows=[row(1,left),row(2,right)]
            if reverse:
                rows.reverse()
            report=dict(cut=1,schema=1)
            for name in ('runner','cpf','silver'):
                report[name]=dict(totals=dict(evaluations=2,true=2,records=count if name=='cpf' else 2),
                                  strata=dict(mask=count))
            data=dict(cut=1,g4=True,versions={'1':version('a',left),'2':version('b',right)},
                      origins={"1":"a","2":"b"},criteria={'Threshold':0.95},runner=rows,cpf=[row(1,left),row(2,right)],
                      silver=[dict(row(i,t),People=[t],Membership=[[i]]) for i,t in [(1,left),(2,right)]],
                      runnerResults={str(r['Id']):dict(Translated=r['Decisions'][0].copy()) for r in rows},
                      cpfResults={str(i):dict(anchor=t,proposed=t,outcome=approved,Census=dict(ComparedRecords=count))
                                  for i,t in [(1,left),(2,right)]})
            q=dict(versionPairs=dict(versions=2,fp=1),decision1931=report,
                   resources=dict(stockBefore={},stockAfter={}),cpf2099=dict(
                       b1ComparedRecords=count,evaluations=2,approved=2,rejected=0,
                       outcomes={k:2 if k==approved else 0 for k in OUTCOMES}),pairSafety={})
            edit(data,q)
            raw=gzip.compress(json.dumps(data).encode())
            q['decisionArchive']=dict(sha256=sha(raw))
            return commitments(dict(quality=q,publication={},cut=1),raw)

        base=sign('a','b',357)
        self.assertEqual(base,sign('c','d',357,reverse=True))
        self.assertNotEqual(base,sign('c','d',356,reverse=True))
        for edit in (
            lambda d,q:(d['versions']['1'].update(currentUuid='b'),d['versions']['2'].update(currentUuid='a')),
            lambda d,q:d['versions']['1'].update(estado='PENDENTE'),
            lambda d,q:d['runnerResults']['1']['Translated'].update(PessoaUuidResolvido='b'),
            lambda d,q:d['runner'][0]['Decisions'][0].update(Motivo='other'),
            lambda d,q:d['silver'][0].update(Membership=[[2]]),
            lambda d,q:d['versions']['1'].update(metodo='other'),
            lambda d,q:d['versions']['1'].update(publication=dict(
                resultado_publicacao='X',motivo_publicacao='Y',publishedUuid='b')),
            lambda d,q:d['cpfResults']['1']['Census'].update(ComparedRecords=356),
            lambda d,q:d['cpf'][0]['Decisions'][0].update(Motivo='other'),
            lambda d,q:q['cpf2099'].update(wrongAttachments=1),
            lambda d,q:q['decision1931']['cpf']['totals'].update(true=1),
            lambda d,q:q['versionPairs'].update(fp=2),
        ):
            self.assertNotEqual(base,sign('a','b',357,edit=edit))
        # Cut 28: the twin's newer record can arrive before or after this
        # source. Both refusals leave the same final CPF identity.
        def refuse(reason):
            def edit(d,q):
                d['cpfResults']['1'].update(proposed=None,outcome=reason)
                d['cpf'][0]['Links'][0]=None
                if reason=='REGRA_LINKAGE_NAO_APROVADA':
                    d['cpf'][0]['Decisions'][0].update(Status=1,Motivo='ABAIXO_T_LINKAGE',
                                                       PessoaUuidResolvido=None)
                else:
                    d['cpf'][0]['Decisions'][0].update(PessoaUuidResolvido='b')
                q['cpf2099'].update(approved=1,rejected=1)
                q['cpf2099']['outcomes'].update({reason:1,approved:1})
                q['decision1931']['cpf']['totals'].update(true=1,withoutTrue=1)
            return edit
        refused=sign('a','b',1467,edit=refuse('CANDIDATA_COM_ANCORA'))
        self.assertNotEqual(refused,sign('a','b',1466,edit=refuse('REGRA_LINKAGE_NAO_APROVADA')))
        self.assertNotEqual(base,refused)
        for edit in (
            lambda d,q:d['cpf'][0].update(Links=['b']),
            lambda d,q:d['cpfResults']['2'].update(anchor='a'),
            lambda d,q:d['cpfResults']['2'].update(proposed=None),
            lambda d,q:q['cpf2099'].update(approved=1,rejected=1),
            lambda d,q:q['cpf2099']['outcomes'].update({approved:1}),
        ):
            with self.assertRaisesRegex(ValueError,'PARITY_CPF_'):
                sign('a','b',357,edit=edit)
        with self.assertRaisesRegex(ValueError,'PARITY_SOURCES'):
            sign('a','b',357,edit=lambda d,q:d['cpf'][0].update(Id=2))
        with self.assertRaisesRegex(ValueError,'PARITY_SOURCES'):
            sign('a','b',357,edit=lambda d,q:d['runner'][0].update(Id=2))
        with self.assertRaises(KeyError):
            sign('a','b',357,edit=lambda d,q:d['cpfResults']['1'].update(anchor='unknown'))

        ref=json.loads((ROOT/'scripts/scale_parity1931.json').read_bytes())
        self.assertEqual(len(ref),32)
        self.assertTrue(all({'versions','runnerResults','cpfSources','decision1931','fusion1931',
                             'pairSafety','versionPairs','stock'}<=r.keys() for r in ref))

    def test_dispatch_graph(self):
        workflows=ROOT.parent/'.github/workflows'
        flow=(workflows/'v9-pipeline-1931.yml').read_text()
        reusable=(workflows/'v9-pipeline-1931-chain.yml').read_text()
        self.assertEqual(reusable.count('timeout-minutes: 295'),len(chain.STEPS))
        for last in chain.STEPS:
            self.assertIn(f"last: '{last}'",reusable)
        self.assertIn('workflow_call:',reusable)
        self.assertIn("if: startsWith(inputs.lane, 'hundred-')",reusable)
        for lane in chain.LANES:
            self.assertIn(f'{lane}:\n    needs: admit',flow)
        self.assertIn('needs: [reference, parity]',flow)
        self.assertIn('needs: [compare, hundred-a, hundred-b]',flow)
        self.assertIn('100k A and B INVALID',flow)
        for token in ('actions: write','secrets.','/dispatches','workflow_dispatch:'):
            self.assertNotIn(token,reusable)
        self.assertNotIn('actions: write',flow)
        action=(ROOT.parent/'.github/actions/pipeline-1931/action.yml').read_text()
        self.assertNotIn('Homonimos409',action)
        self.assertIn("inputs.lane == 'hundred-b'",action)

    def test_one_job_and_resumption(self):
        from fixed_inputs1931 import PINS, load_inputs, unpack_inputs
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,settings('reference')):
            root=Path(tmp)
            os.environ['SCALE_LAST']='32'
            self.assertEqual(chain.Chain(root,{}).previous,0)
            (root/'sealed.json').write_text('{"cuts":[],"proof":{}}')
            with self.assertRaisesRegex(ValueError,'CHAIN_INPUT_DIGEST'):
                unpack_inputs(root/'sealed.json',root,4)
            with self.assertRaisesRegex(ValueError,'CHAIN_INPUT_DIGEST'):
                load_inputs(root,10,16,dict(inputSha256=PINS[4]))
            self.assertEqual(load_inputs(root,4,16,dict(inputSha256=PINS[4])),([],{}))

    def test_both_100k_invalidated_on_any_difference(self):
        import scale_parity1931 as parity
        def load(root,lane,env):
            return dict.fromkeys('parent child configuration runtime observerSha256 seal experiment1931 logicalDeliveries prefixLogicalProfile prefixVersions'.split(),'ok') | dict(
                lane=lane,cuts=[dict(cut=i) for i in range(1,33)])
        def sign(root,receipt,cut):
            return dict(versions='identical',cpfObserved=receipt['lane'] if cut['cut']==28 else 'same')
        report=dict(cuts=[])
        with patch.object(parity,'load',load),patch.object(parity,'sign',sign),patch('builtins.print'):
            with self.assertRaisesRegex(ValueError,'CHAIN_PARITY_DIVERGENCE'):
                parity.compare(None,report,dict(REFERENCE='success',PARITY='success'))
            self.assertEqual(len(report['cuts']),32)
            self.assertEqual(report['cuts'][27]['differences'],['cpfObserved'])
            with self.assertRaisesRegex(ValueError,'PARITY_INCOMPLETE'):
                parity.compare(None,report,dict(REFERENCE='failure',PARITY='success'))
