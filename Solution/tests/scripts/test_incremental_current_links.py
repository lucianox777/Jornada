"""Exercise the relation against the installed view definition without runner or corpus."""
from pathlib import Path
import sqlite3
import unittest

ROOT=Path(__file__).resolve().parents[2]


class CurrentLinksTests(unittest.TestCase):
    def test_full_multiset_matches_canonical_view_for_replacement_conflict_and_protected_sources(self):
        db=sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        # Keep the two SQL implementations independent. The adaptations are SQL dialect only.
        def portable(text):
            return text.replace("identidade.","").replace("silver.","").replace("N'","'").replace("#","temp_").replace(
                "SET TRANSACTION ISOLATION LEVEL SNAPSHOT;","").replace("CLUSTERED INDEX","INDEX").replace(" COLLATE DATABASE_DEFAULT","")
        db.executescript("""
            CREATE TABLE pessoa_observacao(pessoa_observacao_id int,pessoa_origem_id int);
            CREATE TABLE pessoa_origem_progressiva(pessoa_origem_id int,versao int,estado text,canonical_uuid text);
            CREATE TABLE pessoa_origem_progressiva_evento(pessoa_origem_id int,versao int,estado text,canonical_uuid text,completo int,linkage_run_id int);
            CREATE TABLE linkage_run(linkage_run_id int, publicado_em int,iniciado_em int,status text);
            CREATE TABLE linkage_resultado(pessoa_observacao_id int,pessoa_uuid_publicado text,resultado_publicacao text,
                status text,pessoa_uuid_resolvido text,score_melhor real,status_publicacao text,motivo_publicacao text,
                modelo_id int,linkage_run_id int,publicado_em int);
            CREATE TABLE vinculo_fonte(vinculo_id int,pessoa_observacao_id int,pessoa_uuid text,metodo_resolucao text,
                score real,status text,motivo text,modelo_id int,linkage_run_id int,resolvido_em int,ativo int);
            INSERT INTO linkage_run VALUES (1,1,1,'PUBLICADO'),(2,2,1,'PUBLICADO'),(3,2,2,'PUBLICADO'),
                (4,2,2,'PUBLICADO'),(5,5,5,'EXECUTANDO'),(6,1,3,'PUBLICADO');
        """)
        protected=['CPF_DETERMINISTICO','UUID_JORNADA_RETROALIMENTACAO','CORRECAO_GOVERNADA','CONFLITO_GOVERNADO']
        for obs in range(1,10):
            method=protected[obs-1] if obs<=4 else 'PENDENTE_PROBABILISTICO'
            db.execute('INSERT INTO vinculo_fonte VALUES (1,?,?,?,NULL,?,NULL,NULL,NULL,NULL,?)',
                       (obs,None if obs==4 else 'base',method,'CONFLITO' if obs==4 else 'RESOLVIDO',int(obs!=8)))
            if obs==9: continue
            for run in range(1,7):
                target=None if (obs,run)==(7,4) else 'new' if run==4 else 'old'
                db.execute('INSERT INTO linkage_resultado VALUES (?,?,?,?,?,1,?,NULL,1,?,?)',
                           (obs,target,'INDEFINIDA' if target is None else 'ASSOCIACAO_EXISTENTE','RESOLVIDO',target,
                            'CONFLITO' if target is None else 'RESOLVIDO',run,run))
        db.commit()
        source=(ROOT/'database/migrations/20260919_Linkage_Publicacao_Progressiva.sql').read_text()
        text=source.split('CREATE OR ALTER VIEW identidade.v_vinculo_corrente AS',1)[1].split('\nGO',1)[0]
        db.executescript('CREATE VIEW canonical AS '+portable(text))
        db.executescript(portable((ROOT/'scripts/incremental-current-links.sql').read_text()))
        projection='pessoa_observacao_id,pessoa_uuid,metodo_resolucao,status'
        def rows(table):
            return sorted(db.execute(f'SELECT {projection} FROM {table}').fetchall())
        self.assertEqual(rows('temp_current'),rows('canonical'))
        by_obs={row[0]:row[1] for row in rows('temp_current')}
        self.assertEqual([by_obs[i] for i in range(1,10)],['base','base','base',None,'new','new',None,'new','base'])

        # Exercise the new projection independently of the historical view.
        # Protected conflict, completed reference, obsolete event, unpublished run,
        # incomplete event, and an established different individual link.
        db.execute('DROP TABLE temp_current')
        db.execute('DROP TABLE temp_active')
        db.execute('DROP TABLE temp_latest')
        for obs in (4,5,7,10,11,12,13):
            db.execute('INSERT INTO pessoa_observacao VALUES (?,?)',(obs,obs))
            db.execute("INSERT INTO pessoa_origem_progressiva VALUES (?,2,'REFERENCIA','ref')",(obs,))
            db.execute("INSERT INTO pessoa_origem_progressiva_evento VALUES (?,?,'REFERENCIA','ref',?,?)",
                       (obs,1 if obs==10 else 2,int(obs!=12),5 if obs==11 else None))
            if obs>=10:
                db.execute("INSERT INTO vinculo_fonte VALUES(1,?,NULL,'PENDENTE_PROBABILISTICO',NULL,'NAO_RESOLVIDO',NULL,NULL,NULL,NULL,1)",(obs,))
        db.commit()
        db.executescript(portable((ROOT/'scripts/incremental-current-links.sql').read_text()))
        projected={obs:(uuid,method,status) for obs,uuid,method,status in rows('temp_current')}
        self.assertEqual(projected[4],(None,'CONFLITO_GOVERNADO','CONFLITO'))
        self.assertEqual(projected[5],('new','LINKAGE_PROBABILISTICO','RESOLVIDO'))
        for obs in (7,13):
            self.assertEqual(projected[obs],('ref','PROPAGACAO_NA_ORIGEM','RESOLVIDO'))
        for obs in (10,11,12):
            self.assertEqual(projected[obs],(None,'PENDENTE_PROBABILISTICO','NAO_RESOLVIDO'))
