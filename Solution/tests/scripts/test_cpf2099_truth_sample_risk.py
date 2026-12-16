"""Engineering counterexample and proposed truth-sample exclusion, NOT activated.

No calibrator/runtime modification. The provenance relation is a design proposal:
production adoption must persist and authenticate its complete model lineage.
"""
import re
from contextlib import closing
import sqlite3
import unittest
from pathlib import Path
S=Path(__file__).resolve().parents[2]
class TruthSampleRisk(unittest.TestCase):
    def test_real_current_method_filter_includes_model_chosen_CPF_link(self):
        for filename in ('LinkageParametersWorker.cs','BlockingCandidatePriorEstimator.cs'):
            source=(S/'src/Jornada.Linkage.Parameters.Worker'/filename).read_text()
            predicate=re.search(r"vf\.metodo_resolucao\s*=\s*N?'CPF_DETERMINISTICO'",source)
            self.assertIsNotNone(predicate)
            with closing(sqlite3.connect(':memory:')) as db:
                db.executescript("""
                CREATE TABLE links(person_uuid TEXT,observation INT,metodo_resolucao TEXT,motivo TEXT);
                INSERT INTO links VALUES ('ordinary',1,'CPF_DETERMINISTICO',NULL),
                ('model_origin',2,'CPF_DETERMINISTICO','CPF_PRIMEIRA_ANCORA_GOLD_2099'),
                ('model_origin',3,'CPF_DETERMINISTICO',NULL),
                ('probabilistic',4,'LINKAGE_PROBABILISTICO',NULL);
                CREATE TABLE model_lineage(person_uuid TEXT PRIMARY KEY);
                INSERT INTO model_lineage VALUES ('model_origin');
                """)
                where=predicate[0].replace("N'","'")
                current=db.execute('SELECT observation FROM links vf WHERE '+where+' ORDER BY observation').fetchall()
                self.assertEqual(current,[(1,),(2,),(3,)],'current method alone does not provide independent truth')
                # Exclude the complete lineage, including later deterministic rows
                # whose individual reason is NULL. Never simply check current reason.
                proposed=db.execute('SELECT observation FROM links vf WHERE '+where+
                    ' AND NOT EXISTS(SELECT 1 FROM model_lineage m WHERE m.person_uuid=vf.person_uuid) ORDER BY observation').fetchall()
                self.assertEqual(proposed,[(1,)])
if __name__=='__main__':unittest.main()
