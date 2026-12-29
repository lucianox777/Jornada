"""A sealed, same-run hand-off between hosted DEV runners. No application credentials."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import time
import uuid

from incremental_p5_measure import next_cut_deadline, require
from incremental_p5_corpus import aggregate_digest

STEPS = (16,24,32,40,*range(44,81,4))
LANES = ('reference','parity','hundred-a','hundred-b')


def admission(env):
    lane = env['SCALE_LANE']
    hundred = lane in ('hundred-a','hundred-b')
    actor = 'lucianox777'
    require(lane in LANES and all(env.get(k)==v for k,v in {
        'GITHUB_WORKFLOW_REF':'lucianox777/Jornada/.github/workflows/v9-pipeline-1931.yml@refs/heads/master',
        'GITHUB_RUN_ATTEMPT':'1','GITHUB_EVENT_NAME':'workflow_dispatch','GITHUB_REF_PROTECTED':'true',
        'GITHUB_ACTOR':actor,'GITHUB_TRIGGERING_ACTOR':actor,
        'SCALE_R1':str(lane == 'hundred-b').lower(),
        'JORNADA_DECISION_PROFILE':'decades',
        'JORNADA_SCALE_CUTS':'80' if hundred else '32',
        'JORNADA_G4_1931':'true','JORNADA_G4C_1931':'false','JORNADA_MITIGATION_C':'false',
        'JORNADA_DEV_PROFILE_VERSION':'9.2.0','JORNADA_E2E_ACCEPTED_PROFILE_MODE':'SCALE40K',
        'JORNADA_P3_TARGET_ORDER':'accepted-40k'}.items()),'CHAIN_SCOPE')
    return True


def encode(x):
    if isinstance(x,dict):
        return ['d',[[encode(k),encode(v)] for k,v in x.items()]]
    for cls,tag in ((tuple,'t'),(list,'l'),(set,'s'),(frozenset,'f')):
        if isinstance(x,cls):
            return [tag,[encode(i) for i in x]]
    return x


def decode(x):
    if not isinstance(x,list):
        return x
    tag, items = x
    if tag=='d':
        return {decode(k):decode(v) for k,v in items}
    return {'t':tuple,'l':list,'s':set,'f':frozenset}[tag](decode(i) for i in items)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def unpack(path, expected, root):
    require(digest(path)==expected,'CHAIN_DIGEST')
    with tarfile.open(path) as tar:
        seen=set()
        for item in tar:
            require(item.name not in seen and (item.isfile() or item.isdir())
                    and not Path(item.name).is_absolute() and '..' not in Path(item.name).parts,
                    'CHAIN_MEMBER')
            seen.add(item.name)
            tar.extract(item,root,filter='data')


class Chain:
    def __init__(self,root,receipt):
        admission(os.environ)
        self.root, self.receipt = root, receipt
        self.lane = os.environ['SCALE_LANE']
        self.last = int(os.environ['SCALE_LAST'])
        self.maximum = int(os.environ['JORNADA_SCALE_CUTS'])
        if self.lane == 'reference':
            require(self.last == self.maximum == 32, 'CHAIN_REFERENCE')
            self.previous = 0
        else:
            self.previous = (0,*STEPS)[STEPS.index(self.last)]
        require(self.last<=self.maximum,'CHAIN_RANGE')
        self.path = root/'handoff'
        self.attempt = uuid.uuid4()
        if self.previous:
            path = root.parent/'previous/state.tar'
            unpack(path,os.environ['SCALE_PREVIOUS_DIGEST'],self.path)
            path.unlink()
            old = json.loads((self.path/'receipt.json').read_bytes())
            self.attempt = uuid.UUID(old['sqlAttempt'])
            require(all(old[k]==receipt[k] for k in ('run','attempt','sha','runtime','parent','child','configuration'))
                    and old['lane']==self.lane and old['blocks'][-1]['last']==self.previous
                    and [c['cut'] for c in old['cuts']]==list(range(1,self.previous+1))
                    and old['complete'] is False and old['phase']=='sealed' and not old.get('failure'),
                    'CHAIN_BINDING')
            receipt.update(old)
            for item in ('packages','sealed.json','fixture-v1'):
                (self.path/item).rename(root/item)
            archive = root.parent/'decisions-1931'
            (self.path/'decisions').rename(archive)
            for c in receipt['cuts']:
                info = c['quality']['decisionArchive']
                require(digest(archive/f"cut-{c['cut']:02d}.json.gz")==info['sha256'],'CHAIN_DECISIONS')
        else:
            receipt.update(sqlAttempt=str(self.attempt),lane=self.lane,blocks=[],
                           schema='DEV_SCALE_CHAIN_1931_V1',jobLimitMinutes=295,
                           stateDisposition='ephemeral-handoff',expectedBases=self.maximum//8*10000,
                           blockRule='R1-1-10' if os.environ['SCALE_R1']=='true' else 'v9.2.0')
        receipt['blocks'].append(dict(first=self.previous+1,last=self.last,
            job=os.environ['GITHUB_JOB'],start=os.environ['JORNADA_P5_JOB_STARTED_AT'],
            inputDigest=os.environ.get('SCALE_PREVIOUS_DIGEST') or None))

    def admit(self,durations):
        start=float(os.environ['JORNADA_P5_START'])
        require(next_cut_deadline(time.monotonic(),durations,start+290*60) is not None,'CHAIN_SAFE_CLOSURE')

    def restore_sql(self,sid,db,sql):
        backup=self.path/'database.bak'
        subprocess.run(['docker','cp',str(backup),sid+':/tmp/state.bak'],check=True)
        subprocess.run(['docker','exec','-u','0',sid,'chmod','644','/tmp/state.bak'],check=True)
        sql('master',"RESTORE VERIFYONLY FROM DISK=N'/tmp/state.bak' WITH CHECKSUM;")
        sql('master',f"RESTORE DATABASE [{db}] FROM DISK=N'/tmp/state.bak' WITH CHECKSUM;")
        backup.unlink()
        subprocess.run(['docker','exec','-u','0',sid,'unlink','/tmp/state.bak'],check=True)
        require(sql(db,f"SELECT COUNT(*) FROM ingestao.v9_fila_cursor WHERE admitido={self.previous} AND concluido={self.previous}")=='1',
                'CHAIN_CURSOR')
        sql(db,'EXEC identidade.sp_conferir_vinculo_vigente;')
        for item in ('bronze','staging'):
            if (self.path/item).exists():
                (self.path/item).rename(self.root/'stage-4/round-2'/item)

    @staticmethod
    def restore_login(db,sql,user,secret):
        value=sql(db,f"SELECT CONVERT(varchar(170),sid,1) FROM sys.database_principals WHERE name=N'{user}'")
        require(re.fullmatch(r'0x[a-fA-F0-9]{32}',value),'CHAIN_PRINCIPAL')
        sql('master',f"CREATE LOGIN [{user}] WITH PASSWORD='{secret}', SID={value}")

    def reload(self,history,fusion,repeat,sql,db):
        from incremental_rank_diagnostic import labels
        for item in ('aggregate.jsonl','creation-metrics.json'):
            (self.path/item).rename(self.root/'stage-4'/item)
        h,f,creations,clocks,names,times=decode(json.loads((self.path/'state.json').read_bytes()))
        for target,stored in ((history,h),(fusion,f)):
            require(all(stored[k]==getattr(target,k) for k in ('oracle','groups') if hasattr(target,k)),
                    'CHAIN_ORACLE')
            vars(target).update(stored)
        require(fusion.cut==self.previous==len(times),'CHAIN_HISTORY')
        rows=repeat['snapshot'](self.attempt,read_json=lambda q:sql(db,q,json_rows=True))
        require(labels(rows).items()<=names.items(),'CHAIN_LABELS')
        repeat['temporal_state'](rows,clocks,self.previous)
        for field,expected in self.receipt['cuts'][-1]['publication']['stockDigests'].items():
            hashes=[aggregate_digest({k:names[v.lower()] if k.endswith('Uuid') and v is not None else v
                                      for k,v in row.items()}) for row in rows[field]]
            require(aggregate_digest(sorted(hashes))==expected,'CHAIN_STOCK')
        self.receipt['blocks'][-1]['restoredStock']='PASS'
        return creations,clocks,names,times

    def checkpoint(self,sid,db,sql,history,fusion,creations,clocks,names,times):
        self.path.mkdir(exist_ok=True)
        sql('master',f"BACKUP DATABASE [{db}] TO DISK=N'/tmp/state.bak' WITH COPY_ONLY,COMPRESSION,CHECKSUM;")
        sql('master',"RESTORE VERIFYONLY FROM DISK=N'/tmp/state.bak' WITH CHECKSUM;")
        backup=self.path/'database.bak'
        subprocess.run(['docker','cp',sid+':/tmp/state.bak',str(backup)],check=True)
        self.receipt['blocks'][-1]['sqlBackupBytes']=backup.stat().st_size
        with (self.path/'state.json').open('w') as out:
            json.dump(encode([vars(history),vars(fusion),creations,clocks,names,times]),out,
                      allow_nan=False,separators=(',',':'))

    def seal(self):
        self.receipt['phase']='sealed'
        (self.path/'receipt.json').write_text(json.dumps(self.receipt,allow_nan=False))
        output=self.root.parent/'state.tar'
        with tarfile.open(output,'x') as tar:
            for item in ('database.bak','state.json','receipt.json'):
                tar.add(self.path/item,item)
            for item in ('sealed.json','packages','stage-4/aggregate.jsonl','stage-4/creation-metrics.json',
                         'stage-4/round-2/bronze','stage-4/round-2/staging'):
                if (self.root/item).exists():
                    tar.add(self.root/item,Path(item).name)
            tar.add(self.root.parent/'decisions-1931','decisions')
            tar.add(self.root/'fixture-v1','fixture-v1',recursive=False)
            twins=self.root/'fixture-v1/twins1931.txt'
            if twins.exists():
                tar.add(twins,'fixture-v1/twins1931.txt')
        self.receipt['blocks'][-1].update(stateBytes=output.stat().st_size,stateSha256=digest(output))
        print('HANDOFF',self.receipt['blocks'][-1],flush=True)
