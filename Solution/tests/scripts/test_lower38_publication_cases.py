import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

SOLUTION=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(SOLUTION/'scripts'),str(SOLUTION/'tests/lower38')]
from publication_cases import materialize,CASES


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
            for name,(stock,queries,unscoreable) in CASES.items():
                out=root/name;out.mkdir()
                meta=materialize(fake,out,name)
                seal=json.loads((out/'sealed.json').read_bytes())
                self.assertEqual((seal['people'],len(seal['cuts']),sum(c['versions'] for c in seal['cuts'])),(1000,16,1000))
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
                self.assertEqual(len(all_bases),1000)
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

    def test_unknown_case_or_template_is_rejected_before_input_access(self):
        for case,template in (('unknown',8),('P8',9)):
            with self.assertRaises(ValueError):materialize(Path('/nonexistent'),Path('/nonexistent'),case,template)


if __name__=='__main__':unittest.main()
