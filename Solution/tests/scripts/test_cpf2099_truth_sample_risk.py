"""Execute the real truth-sample predicates against an append-only provenance fixture.

No TRAIN/VALIDATION/TEST or recalibration; closed maps and later deterministic
rows must not turn a model-chosen anchor into independent truth.
"""
import re
from contextlib import closing
import sqlite3
import unittest
from pathlib import Path
S=Path(__file__).resolve().parents[2]
class TruthSampleRisk(unittest.TestCase):
    def test_model_chosen_anchor_and_later_rows_are_never_independent_truth(self):
        for filename in ('LinkageParametersWorker.cs','BlockingCandidatePriorEstimator.cs','../Jornada.Linkage.Evaluation/Program.cs'):
            source=(S/'src/Jornada.Linkage.Parameters.Worker'/filename).read_text()
            method=re.search(r"vf\.metodo_resolucao\s*=\s*N?'CPF_DETERMINISTICO'",source)
            self.assertIsNotNone(method)
            exclusion=re.search(r'-- CPF2099_TRUTH_LINEAGE_BEGIN\s*(AND NOT EXISTS\s*\(.*?\))\s*-- CPF2099_TRUTH_LINEAGE_END',source,re.S)
            where=method[0]+(' '+exclusion[1] if exclusion else '')
            with closing(sqlite3.connect(':memory:')) as db:
                db.executescript("""
                ATTACH DATABASE ':memory:' AS identidade;
                CREATE TABLE links(pessoa_uuid TEXT,observation INT,metodo_resolucao TEXT);
                INSERT INTO links VALUES ('ordinary',1,'CPF_DETERMINISTICO'),
                ('model_origin',2,'CPF_DETERMINISTICO'),('model_origin',3,'CPF_DETERMINISTICO'),
                ('probabilistic',4,'LINKAGE_PROBABILISTICO'),('ordinary',5,'CPF_DETERMINISTICO');
                CREATE TABLE identidade.identity_map(identity_map_id INT,pessoa_uuid TEXT,tipo TEXT,estado_motivo TEXT,vigencia_fim TEXT);
                CREATE TABLE identidade.identity_map_estado_evento(identity_map_id INT,motivo TEXT);
                INSERT INTO identidade.identity_map VALUES(1,'ordinary','CPF','CPF_MAP_CRIADO',NULL),
                (2,'model_origin','CPF','ENCERRADO','2026-12-16'),
                (3,'ordinary','OUTRO','CPF_MAP_PRIMEIRA_ANCORA_GOLD_2099',NULL);
                INSERT INTO identidade.identity_map_estado_evento VALUES(1,'CPF_MAP_CRIADO'),
                (2,'CPF_MAP_PRIMEIRA_ANCORA_GOLD_2099'),(2,'ENCERRADO'),
                (3,'CPF_MAP_PRIMEIRA_ANCORA_GOLD_2099');
                """)
                actual=db.execute('SELECT observation FROM links vf WHERE '+where.replace("N'","'")+' ORDER BY observation').fetchall()
                self.assertEqual(actual,[(1,),(5,)],filename+' leaked model-selected anchor lineage')
                self.assertIsNotNone(exclusion)
                if filename=='LinkageParametersWorker.cs':
                    negative=re.search(r'-- CPF2099_TRUTH_NEGATIVE_BEGIN\s*(AND NOT EXISTS\s*\(.*?\))\s*-- CPF2099_TRUTH_NEGATIVE_END',source,re.S)
                    self.assertIsNotNone(negative,'negative-pair pool must not label model anchors as truth either')
                    actual=db.execute('SELECT observation FROM links g WHERE 1=1 '+negative[1].replace("N'","'")+' ORDER BY observation').fetchall()
                    self.assertEqual(actual,[(1,),(4,),(5,)])

if __name__=='__main__':unittest.main()
