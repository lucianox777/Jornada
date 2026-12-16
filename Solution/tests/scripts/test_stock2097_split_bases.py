import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from stock2097_split_bases import split_bases


class SplitBasesTests(unittest.TestCase):
    def setUp(self):
        self.cuts=[dict(manager='M',block=1,origins={'a':'X','b':'X','c':'Y','d':'Y','e':'Z'})]
        self.rows=dict(versions=[dict(gestor='M',origem=o,versao=1,estado='RESOLVIDO',currentUuid=t)
                                for o,t in [('a','cpf'),('b','new1'),('c','new1'),('d','new2'),('e','single')]],
                       decisions=[dict(resultado_publicacao='NOVA_IDENTIDADE',motivo_publicacao=reason,publishedUuid=t)
                                  for reason,t in [('NOVA_IDENTIDADE_ESTOQUE_2097_ISOLADO','new1'),
                                                   ('NOVA_IDENTIDADE_ESTOQUE_2097_GRUPO_COESO','new2')]])
        self.cpf=[dict(gestor='M',origem=r['origem'],versao=1,hasCpf=r['origem']=='a') for r in self.rows['versions']]

    def test_unique_bases_cpf_cross_and_overlapping_creation_types(self):
        r=split_bases(self.cuts,self.rows,self.cpf)
        self.assertEqual((r['denominator'],r['splitBases'],r['withCpf'],r['withoutCpf']),(3,2,1,1))
        self.assertEqual((r['cpfVersusNoCpfDestinations'],r['involvingD1'],r['involvingD2']),(1,2,1))
        self.assertEqual((r['neither'],r['onlyD1'],r['onlyD2'],r['bothD1D2']),(0,1,0,1))
        self.assertEqual(r['groups'][1]['splitBases'],2)

    def test_unresolved_version_is_not_a_second_identity_and_reordering_is_irrelevant(self):
        before=split_bases(self.cuts,self.rows,self.cpf)
        self.rows['versions'].reverse();self.cpf.reverse()
        self.assertEqual(split_bases(self.cuts,self.rows,self.cpf),before)
        self.rows['versions'][1]['estado']='NAO_RESOLVIDO'
        self.assertEqual(split_bases(self.cuts,self.rows,self.cpf)['splitBases'],1)

    def test_cpf_is_measured_even_in_reference_without_D1_D2_and_NO_CPF_is_not_missing_data(self):
        self.rows['decisions']=[]
        r=split_bases(self.cuts,self.rows,self.cpf)
        self.assertEqual((r['neither'],r['involvingD1'],r['involvingD2']),(2,0,0))
        self.assertEqual(r['cpfVersusNoCpfDestinations'],1)

    def test_missing_duplicate_or_non_boolean_CPF_census_is_rejected(self):
        for rows in (self.cpf[:-1],self.cpf+[self.cpf[0]],[{**r,'hasCpf':1} for r in self.cpf]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):split_bases(self.cuts,self.rows,rows)

    def test_multiple_versions_never_inflate_base_denominator(self):
        self.rows['versions'].append({**self.rows['versions'][0],'versao':2})
        self.cpf.append({**self.cpf[0],'versao':2})
        self.assertEqual(split_bases(self.cuts,self.rows,self.cpf)['denominator'],3)

if __name__=='__main__':unittest.main()
