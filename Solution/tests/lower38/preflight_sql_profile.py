"""Disposable parser preflight before whole-cut profiling. Engineering B only."""
import os,runpy,sys,tempfile,time,json
from pathlib import Path
os.umask(0o077)
solution=Path(__file__).resolve().parents[2];os.chdir(solution)
sys.path[:0]=[str(solution/'scripts'),str(solution/'tests/lower38')]
import sql_profile
local=runpy.run_path('scripts/incremental-local-first-cut.py')
with tempfile.TemporaryDirectory(prefix='sql-plan-preflight-',dir='/tmp') as path:
 with local['disposable_sql'](Path(path)) as state:
  stack,name,sid,password,db,attempt,sql=state
  sql(db,f"IF CONVERT(nvarchar(36),(SELECT value FROM sys.extended_properties WHERE class=0 AND name='Jornada.V9.DevAttempt'))<>'{attempt}' THROW 53008,'PREFLIGHT_SCOPE',1; ALTER DATABASE [{db}] SET QUERY_STORE=ON(QUERY_CAPTURE_MODE=ALL);")
  sql(db,'SELECT COUNT_BIG(*) FROM ref.gestor;')
  sql(db,'SELECT COUNT_BIG(*) FROM sys.tables;')
  sql_profile.snapshot(sql,db)
  start=time.monotonic(); plans=sql_profile.plan_operators(sql,db)
  assert plans and all(p['estimatedPlanOccurrences']>0 for p in plans)
  assert any(p.get('tableName')=='[gestor]' for p in plans)
  print(json.dumps(dict(scope='ENGINEERING_B_PLAN_HARVEST_PREFLIGHT',seconds=time.monotonic()-start,operators=len(plans),objectOperators=sum(bool(p.get('tableName')) for p in plans))))
