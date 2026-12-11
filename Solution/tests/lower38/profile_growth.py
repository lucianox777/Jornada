"""Engineering-only disposable control-winner SQL profile. No custody or scientific campaign.

Requires the existing staged control Runner and compiled opt-in probe.
"""
import argparse,json,os,runpy,sys,tempfile,time
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument("--staged-root",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
args=parser.parse_args()
solution=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(solution/'scripts'))
sys.path.insert(0,str(solution/'tests/lower38'))
from engineering_trajectory import trajectory
from incremental_p5_corpus import _packages,aggregate_digest
from incremental_p5_input_witness import witness
os.umask(0o077)
os.chdir(solution)
records=[]
for population in (160,1000):
 with tempfile.TemporaryDirectory(prefix='threshold-profile-',dir='/tmp') as name:
  root=Path(name);inputs=root/'input';inputs.mkdir(mode=0o700)
  source=runpy.run_path('scripts/e2e-http-cohort-driver.py')['generate_waves'](inputs,31709,people=population)
  fixture=inputs/'fixture'
  runpy.run_path('scripts/v9_prepare_cadastral_corpus.py')['materialize'](source,fixture)
  cuts=_packages(fixture,inputs/'packages',31709,population,population//2)
  proofs=[witness(fixture,population//2,offset=offset) for offset in (0,population//2)]
  sealed=dict(scope='ENGINEERING_B_SQL_GROWTH',seed=31709,people=population,cuts=cuts,
              proof=dict(proofs=proofs,orderedPackages=[c['sha'] for c in cuts]))
  (inputs/'sealed.json').write_text(json.dumps(sealed))
  out=root/'reference';out.mkdir(mode=0o700)
  began=time.monotonic()
  trajectory(args.staged_root.resolve(),out,3,combined_check=True,profile_input=inputs)
  quality=[json.loads((out/f'quality-{cut}.json').read_bytes()) for cut in range(1,17)]
  records.append(dict(scope='ENGINEERING_B_CONTROL_WINNER_NO_SCIENTIFIC_ACCEPTANCE',population=population,
                      seed=31709,logicalInputSha256=aggregate_digest(proofs),elapsedSeconds=time.monotonic()-began,
                      quality=quality,plans=json.loads((out/'sql-plan-operators.json').read_bytes())))
  args.output.write_text(json.dumps(records,indent=2))
  print('PROFILE_COMPLETE',population,flush=True)
