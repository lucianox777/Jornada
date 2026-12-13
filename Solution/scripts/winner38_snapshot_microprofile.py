#!/usr/bin/env python3
"""One-shot, validation-only snapshot profile. No identity pipeline entrypoint."""
import argparse
import contextlib
import datetime as dt
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request
import urllib.error
import uuid

REPO=Path(__file__).resolve().parents[2]
SOURCE='Solution/database/dev/RunnerThresholdGrant.sql'
OLD='4bf1d7fb2c105f75fbd226f4879802cdd3c16bab'
BASE='b0c91a8089b4756d1d5afd6af22cc03f4a848134'
CONTROL='eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09'
WINNER='6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee'
IMAGE='mcr.microsoft.com/mssql/server:2022-CU26-ubuntu-22.04@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89'
ORDER=('A1','B1','B2','A2')
SCENARIOS=('valid','duplicate-valid','disabled-corrupt','unmatched-corrupt',
           'matching-corrupt','null-snapshot','missing-policy','threshold-mismatch',
           'wrong-schema','wrong-grouping','wrong-fit','wrong-embedded-threshold','invalid-json')
PHASES=('bootstrap','checkout','custody','materialization','blocks','controls',
        'receiptValidation','cleanup','upload')
CODES={'NONE','AUTHENTICATION_FAILED','PROVENANCE_FAILED','SNAPSHOT_INCOMPATIBLE',
       'SOURCE_MISMATCH','SQL_START_FAILED','BLOCK_TIMEOUT','VALIDATION_DIVERGENCE',
       'DIAGNOSTIC_UNAVAILABLE','GLOBAL_DEADLINE','CLEANUP_FAILED','INSTRUMENT_FAILED',
       'API_METADATA_UNAVAILABLE','AUXILIARY_STEP_UNAVAILABLE','TIMESTAMP_MISSING','TIMESTAMP_INVALID',
       'TIMESTAMP_INCONSISTENT','RUN_BINDING_FAILED','JOB_BINDING_FAILED','CLOCK_IMMUTABILITY_FAILED'}
BOOT_STAGES={'SCOPE','RUN_IDENTITY','JOB_IDENTITY','JOB_START','CLOCK_FREEZE','CLOCK_VERIFY'}
AUX_STATES={'AVAILABLE','AUXILIARY_STEP_UNAVAILABLE','TIMESTAMP_MISSING','TIMESTAMP_INVALID','TIMESTAMP_INCONSISTENT'}


class Rejected(Exception):
    def __init__(self,code):
        self.code=code if code in CODES else 'INSTRUMENT_FAILED'


def need(condition,code):
    if not condition:raise Rejected(code)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def load_custody():
    spec=importlib.util.spec_from_file_location('micro38_custody',REPO/'Solution/scripts/v9-winner38-custody.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def scope(remote):
    if remote:
        need(os.environ.get('GITHUB_ACTIONS')=='true'
             and os.environ.get('GITHUB_REPOSITORY')=='lucianox777/Jornada'
             and os.environ.get('GITHUB_ACTOR')=='lucianox777'
             and os.environ.get('GITHUB_TRIGGERING_ACTOR')=='lucianox777'
             and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch'
             and os.environ.get('GITHUB_RUN_ATTEMPT')=='1'
             and os.environ.get('GITHUB_JOB')=='microprofile', 'AUTHENTICATION_FAILED')
        event=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
        mode=event.get('inputs',{}).get('operation')
        need(mode in ('snapshot-microprofile','snapshot-bootstrap-preflight'),'AUTHENTICATION_FAILED')
        ref=os.environ.get('GITHUB_REF')
        need(ref=='refs/heads/master' or mode=='snapshot-bootstrap-preflight'
             and ref=='refs/heads/eng/38-bootstrap-correction','AUTHENTICATION_FAILED')
    else:need(os.environ.get('GITHUB_ACTIONS') is None,'AUTHENTICATION_FAILED')


def api(path):
    request=urllib.request.Request('https://api.github.com/repos/lucianox777/Jornada/'+path,
        headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json'})
    with urllib.request.urlopen(request,timeout=10) as response:return json.load(response)


def dirs():
    base=Path(os.environ['RUNNER_TEMP']);return base/'micro38-private',base/'micro38-public'


def blank(remote):
    return dict(schema='MICRO38_SNAPSHOT_V2',bootstrap=None,scope='REAL38_CUSTODY' if remote else 'ENGINEERING_CONTROL',
        status='PREPARING',code='NONE',sourceSha=os.environ.get('GITHUB_SHA') if remote else
            subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip(),
        instrumentSha256=sha(Path(__file__).read_bytes()),
        runId=int(os.environ['GITHUB_RUN_ID']) if remote else None,
        runAttempt=1 if remote else None,startedUtc=None,elapsedSeconds=None,
        phaseSeconds={p:None for p in PHASES},metadata=None,provenance=None,blocks=None,
        temporaryLeaders=8,temporaryPolicies=1,order=list(ORDER),trials=[],controls=[],
        equivalent=None,resources=None,cleanup={'privateDiscarded':False,'sqlDiscarded':False},
        uploadMeasurement='GITHUB_JOB_STEP_METADATA_AFTER_COMPLETION',
        scoringExecuted=False,publicationExecuted=False,scientificTest=False)


class Deadline:
    def __init__(self,started,clock=time.time,limit=900):self.started=started;self.clock=clock;self.limit=limit
    def admit(self,seconds):need(self.clock()+seconds+180<=self.started+self.limit,'GLOBAL_DEADLINE')
    def elapsed(self):return max(0,self.clock()-self.started)


def extract(source):
    start=source.index('    IF EXISTS(',source.index('-- DT-10 V9: the lower nonmatch'))
    end=source.index('        -- The DT-15 approval',start)
    raw=source[start:end]+'\nEND;\n'
    adapted=raw.replace('identidade.modelo_linkage m WITH(HOLDLOCK)','#micro_model m WITH(HOLDLOCK)')
    adapted=adapted.replace('identidade.linkage_resultado r WITH(HOLDLOCK)','#micro_result r WITH(HOLDLOCK)')
    tokens=re.sub(r'--[^\n]*','',adapted)
    need(not re.search(r'\b(?:EXEC(?:UTE)?|INSERT|UPDATE|DELETE|MERGE|GRANT|REVOKE|ALTER|CREATE)\b',tokens,re.I),
         'SOURCE_MISMATCH')
    need(not re.search(r'\b(?:identidade|gold|silver|runner_dev|ingestao)\s*\.',tokens,re.I),'SOURCE_MISMATCH')
    return raw,adapted


def predicate(block):
    start=block.index("HASHBYTES('SHA2_256',p.snapshot_bytes)")
    tail="WHERE [key]='GoldParentSnapshotSha256' AND type<>0)"
    end=block.index(tail,start)+len(tail)
    return re.sub(r'\s+','',block[start:end])


def sources():
    old=subprocess.check_output(['git','show',OLD+':'+SOURCE],cwd=REPO,text=True)
    baseline=subprocess.check_output(['git','show',BASE+':'+SOURCE],cwd=REPO,text=True)
    current=(REPO/SOURCE).read_text();need(current==baseline,'SOURCE_MISMATCH')
    out={};proof={}
    for label,commit,text in [('A',OLD,old),('B',BASE,current)]:
        original,body=extract(text);out[label]=body
        proof[label]=dict(sourceSha=commit,sourceFileSha256=sha(text.encode()),
            originalBlockSha256=sha(original.encode()),executedBlockSha256=sha(body.encode()))
    need(predicate(out['A'])==predicate(out['B']),'SOURCE_MISMATCH')
    return out,proof


def metadata(raw):
    try:
        d=json.loads(raw,parse_constant=lambda _:(_ for _ in ()).throw(ValueError()))
        need(d['SchemaVersion']=='V9_FITTED_SNAPSHOT_V3'
             and d['CandidateGrouping']['CandidateGrouping']=='BLIND_FS_COMPLETE_LINK_CANDIDATES'
             and re.fullmatch('[0-9a-fA-F]{64}',d['FitFingerprintSha256']) is not None
             and d['Threshold']==0.95,'SNAPSHOT_INCOMPATIBLE')
        slots=d['UnitTfCalibrations'];need(isinstance(slots,list),'SNAPSHOT_INCOMPATIBLE')
        dictionaries=[]
        for i,s in enumerate(slots):
            c=s.get('Calibration')
            if c is not None:
                need(isinstance(c.get('Frequencies'),dict) and isinstance(c.get('TrainUnitUByValue'),dict),
                     'SNAPSHOT_INCOMPATIBLE')
                dictionaries.append(dict(ordinal=i,publishedTerms=len(c['Frequencies']),
                                         trainUnitValues=len(c['TrainUnitUByValue'])))
        public=dict(snapshotBytes=len(raw),schema=d['SchemaVersion'],grouping=d['CandidateGrouping']['CandidateGrouping'],
                    jointCells=len(d['JointCells']),blockingPasses=len(d['BlockingPasses']),dictionaries=dictionaries)
        return public,d['FitFingerprintSha256']
    except Rejected:raise
    except Exception:raise Rejected('SNAPSHOT_INCOMPATIBLE') from None


def metrics(output):
    """Max parent execution clock avoids adding nested EXEC/statement clocks."""
    times=re.findall(r'SQL Server Execution Times:\s*CPU time = (\d+) ms,\s*elapsed time = (\d+) ms',output)
    reads=re.findall(r"Table '[^\n]*?logical reads (\d+), physical reads (\d+),[^\n]*?lob logical reads (\d+), lob physical reads (\d+)",output)
    need(bool(times) and bool(reads),'DIAGNOSTIC_UNAVAILABLE')
    result=re.findall(r'MICRO38_RESULT\|(\d+)\|(\d+)\|(\d+)\|(-?\d+)',output)
    need(len(result)==1,'DIAGNOSTIC_UNAVAILABLE')
    error,body,prep,policies=map(int,result[0])
    return dict(sqlErrorNumber=error,serverBodyMilliseconds=body,serverMaterializationMilliseconds=prep,
        maxReportedSqlCpuMilliseconds=max(int(t[0]) for t in times),
        maxReportedSqlElapsedMilliseconds=max(int(t[1]) for t in times),
        logicalReads=sum(int(r[0]) for r in reads),physicalReads=sum(int(r[1]) for r in reads),
        lobLogicalReads=sum(int(r[2]) for r in reads),lobPhysicalReads=sum(int(r[3]) for r in reads),
        materializedPolicyRows=None if policies==-1 else policies,
        clockScope='SQL_REPORTED_INCLUSIVE_MAX_AND_CLIENT_WALL_NOT_ADDITIVE')


def sql_input(body,digest,fit,scenario):
    need(scenario in SCENARIOS,'INSTRUMENT_FAILED')
    mutation={
      'valid':'','duplicate-valid':'INSERT #runner_policy SELECT * FROM #runner_policy;',
      'disabled-corrupt':"INSERT #runner_policy SELECT * FROM #runner_policy; UPDATE TOP(1) #runner_policy SET habilitada=0,snapshot_bytes=0x7B;",
      'unmatched-corrupt':"INSERT #runner_policy SELECT * FROM #runner_policy; UPDATE TOP(1) #runner_policy SET politica_versao=N'UNMATCHED',snapshot_bytes=0x7B;",
      'matching-corrupt':'UPDATE #runner_policy SET snapshot_bytes=snapshot_bytes+0x20;',
      'null-snapshot':'UPDATE #runner_policy SET snapshot_bytes=NULL;',
      'missing-policy':'DELETE #runner_policy;',
      'threshold-mismatch':'UPDATE #runner_policy SET limiar_superior=0.96;'}.get(scenario,'')
    if scenario in SCENARIOS[8:]:
        path,value={'wrong-schema':('$.SchemaVersion',"N'INCOMPATIBLE'"),
                    'wrong-grouping':('$.CandidateGrouping.CandidateGrouping',"N'INCOMPATIBLE'"),
                    'wrong-fit':('$.FitFingerprintSha256',"REPLICATE('0',64)"),
                    'wrong-embedded-threshold':('$.Threshold','0.96'),
                    'invalid-json':('', '')}[scenario]
        replacement="CONVERT(varbinary(max),JSON_MODIFY(CONVERT(varchar(max),snapshot_bytes),'"+path+"',"+value+"))" if path else '0x7B'
        mutation=f"UPDATE #runner_policy SET snapshot_bytes={replacement}; UPDATE #runner_policy SET snapshot_sha256=HASHBYTES('SHA2_256',snapshot_bytes); UPDATE #runner_scope SET snapshot_hash=(SELECT snapshot_sha256 FROM #runner_policy); UPDATE #dt10_leaders SET universo_referencia=N'V9_SNAPSHOT_SHA256:'+CONVERT(varchar(64),(SELECT snapshot_sha256 FROM #runner_policy),2);"
    need(re.fullmatch('[0-9a-f]{64}',digest) and re.fullmatch('[0-9a-fA-F]{64}',fit),'PROVENANCE_FAILED')
    probe="""
    IF OBJECT_ID('tempdb..#dt10_policy_snapshot_guard') IS NOT NULL
      SELECT @micro_policies=COUNT(*) FROM #dt10_policy_snapshot_guard;
    """
    instrumented=body+probe
    return f"""SET NOCOUNT ON; SET LANGUAGE us_english;
    DECLARE @prep datetime2(7)=SYSUTCDATETIME();
    DECLARE @linkage_run_id uniqueidentifier='11111111-1111-1111-1111-111111111111';
    DECLARE @model uniqueidentifier='22222222-2222-2222-2222-222222222222';
    DECLARE @snapshot varbinary(max)=(SELECT BulkColumn FROM OPENROWSET(BULK '/var/opt/mssql/micro38.json',SINGLE_BLOB) x);
    CREATE TABLE #dt10_leaders(replay_version bigint NULL,resultado_publicacao nvarchar(40),proposal_reason nvarchar(80),
        politica_publicacao_versao nvarchar(120),leader_observacao_id bigint,modelo_id uniqueidentifier,modelo_versao int,
        motivo_publicacao nvarchar(120),universo_referencia nvarchar(160));
    INSERT #dt10_leaders SELECT NULL,N'NOVA_IDENTIDADE',N'LIMIAR_INFERIOR_V9_GOVERNADO',N'MICRO38_TEST',v.n,@model,9,
        N'NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO',N'V9_SNAPSHOT_SHA256:'+UPPER('{digest}')
        FROM (VALUES(1),(2),(3),(4),(5),(6),(7),(8)) v(n);
    CREATE TABLE #runner_policy(modelo_id uniqueidentifier,modelo_versao int,snapshot_bytes varbinary(max) NULL,
        snapshot_sha256 binary(32),fit_fingerprint binary(32),limiar_inferior decimal(38,28),
        limiar_superior decimal(38,28),politica_versao nvarchar(120),habilitada int);
    INSERT #runner_policy VALUES(@model,9,@snapshot,0x{digest},0x{fit},0.05,0.95,N'MICRO38_TEST',1);
    SELECT @linkage_run_id run_id,@model model_id,CONVERT(binary(32),0x{digest}) snapshot_hash,
        CONVERT(decimal(38,28),0.05) lower_threshold,CONVERT(decimal(38,28),0.95) upper_threshold INTO #runner_scope;
    SELECT @model modelo_id,N'RASCUNHO' status,9 versao,
        N'FELLEGI_SUNTER_DECISION_EVIDENCE_COMPOSITE_NOMINAL_V9' algoritmo_versao INTO #micro_model;
    SELECT leader_observacao_id linkage_resultado_id,@linkage_run_id linkage_run_id,
        leader_observacao_id pessoa_observacao_id,N'NAO_RESOLVIDO' status,@model melhor_candidato_uuid,
        CONVERT(decimal(38,28),0) score_melhor INTO #micro_result FROM #dt10_leaders;
    {mutation}
    DECLARE @prep_ms bigint=DATEDIFF_BIG(MILLISECOND,@prep,SYSUTCDATETIME()),@code int=0,@policies int=-1;
    DECLARE @start datetime2(7)=SYSUTCDATETIME();
    SET STATISTICS TIME ON; SET STATISTICS IO ON;
    BEGIN TRY
      EXEC sys.sp_executesql N'{instrumented.replace("'","''")}',
        N'@linkage_run_id uniqueidentifier,@micro_policies int OUTPUT',@linkage_run_id,@policies OUTPUT;
    END TRY BEGIN CATCH SET @code=ERROR_NUMBER(); END CATCH;
    SET STATISTICS IO OFF; SET STATISTICS TIME OFF;
    DECLARE @body_ms bigint=DATEDIFF_BIG(MILLISECOND,@start,SYSUTCDATETIME());
    PRINT CONCAT('MICRO38_RESULT|',@code,'|',@body_ms,'|',@prep_ms,'|',@policies);
    """


class SqlBox:
    def __init__(self,private,deadline,remote):
        self.private=private;self.deadline=deadline;self.closing=False;self.name='micro38-'+uuid.uuid4().hex
        self.owner=os.environ.get('GITHUB_RUN_ID','local')+'-'+os.environ.get('GITHUB_RUN_ATTEMPT','1')
        self.password='Aa!'+secrets.token_hex(32)
        if remote:print('::add-mask::'+self.password,flush=True)
        self.env={**os.environ,'MSSQL_SA_PASSWORD':self.password,'SQLCMDPASSWORD':self.password}
        (private/'owner.json').write_text(json.dumps(dict(name=self.name,owner=self.owner)))
    def call(self,args,timeout=45,input=None):
        if not self.closing:self.deadline.admit(timeout)
        return subprocess.run(args,input=input,text=True,capture_output=True,timeout=timeout,env=self.env)
    def start(self,snapshot):
        self.deadline.admit(120)
        command=['docker','run','-d','--rm','--name',self.name,'--network','none','--cpus','2','--memory','3072m',
            '--label','jornada.micro38='+self.owner,'-e','ACCEPT_EULA=Y','-e','MSSQL_PID=Developer',
            '-e','MSSQL_SA_PASSWORD','-e','MSSQL_MEMORY_LIMIT_MB=2304',IMAGE]
        try:
            need(self.call(command,timeout=60).returncode==0,'SQL_START_FAILED')
            readiness_until=time.monotonic()+60
            while time.monotonic()<readiness_until:
                self.deadline.admit(10)
                r=self.call(self.command()+['-t','2','-Q','SELECT 1'],timeout=5)
                if r.returncode==0:break
                state=self.call(['docker','inspect','--format','{{.State.Running}}',self.name],timeout=5)
                need(state.returncode==0 and state.stdout.strip()=='true','SQL_START_FAILED')
                time.sleep(1)
            else:raise Rejected('SQL_START_FAILED')
            need(self.call(['docker','cp',str(snapshot),self.name+':/var/opt/mssql/micro38.json']).returncode==0,'SQL_START_FAILED')
            need(self.call(['docker','exec','--user','0',self.name,'chown','10001:0','/var/opt/mssql/micro38.json']).returncode==0,'SQL_START_FAILED')
            need(self.call(['docker','exec','--user','0',self.name,'chmod','400','/var/opt/mssql/micro38.json']).returncode==0,'SQL_START_FAILED')
            actual=self.call(['docker','inspect','--format','{{.HostConfig.NanoCpus}} {{.HostConfig.Memory}}',self.name])
            need(actual.returncode==0 and actual.stdout.strip()=='2000000000 3221225472','SQL_START_FAILED')
        except Rejected:raise
        except Exception:raise Rejected('SQL_START_FAILED') from None
    def command(self):
        return ['docker','exec','-i','-e','SQLCMDPASSWORD',self.name,'/opt/mssql-tools18/bin/sqlcmd',
                '-S','127.0.0.1','-U','sa','-C','-b','-l','3','-y','0','-w','65535']
    def execute(self,body,digest,fit,scenario,measured=True):
        self.deadline.admit(45);began=time.monotonic()
        try:r=self.call(self.command()+['-t','45'],input=sql_input(body,digest,fit,scenario),timeout=45)
        except subprocess.TimeoutExpired:raise Rejected('BLOCK_TIMEOUT') from None
        raw=r.stdout+'\n'+r.stderr
        with (self.private/'sql-output.private').open('a') as f:f.write(raw)
        if r.returncode and re.search(r'query timeout|execution timeout|timeout expired',raw,re.I):raise Rejected('BLOCK_TIMEOUT')
        need(r.returncode==0,'DIAGNOSTIC_UNAVAILABLE')
        if not measured:
            result=re.findall(r'MICRO38_RESULT\|(\d+)\|',raw)
            need(len(result)==1,'DIAGNOSTIC_UNAVAILABLE')
            return {'sqlErrorNumber':int(result[0])}
        collected=time.monotonic();data=metrics(raw)
        data['clientCollectionSeconds']=time.monotonic()-collected
        data['clientWallSeconds']=time.monotonic()-began
        return data
    def close(self):
        self.closing=True
        listed=self.call(['docker','ps','-aq','--filter','name=^/'+self.name+'$'],timeout=10)
        need(listed.returncode==0,'CLEANUP_FAILED')
        if not listed.stdout.strip():return
        r=self.call(['docker','inspect','--format','{{ index .Config.Labels "jornada.micro38" }}',self.name],timeout=10)
        need(r.returncode==0 and r.stdout.strip()==self.owner,'CLEANUP_FAILED')
        need(self.call(['docker','rm','-fv',self.name],timeout=30).returncode==0,'CLEANUP_FAILED')
        listed=self.call(['docker','ps','-aq','--filter','name=^/'+self.name+'$'],timeout=10)
        need(listed.returncode==0 and not listed.stdout.strip(),'CLEANUP_FAILED')


def validate(receipt):
    template=blank(receipt.get('scope') in ('REAL38_CUSTODY','REMOTE_BOOTSTRAP_PREFLIGHT'))
    if receipt.get('schema')=='MICRO38_SNAPSHOT_V1':template.pop('bootstrap')
    need(set(receipt)==set(template),'DIAGNOSTIC_UNAVAILABLE')
    need(receipt['schema'] in ('MICRO38_SNAPSHOT_V1','MICRO38_SNAPSHOT_V2') and receipt['scope'] in ('REAL38_CUSTODY','ENGINEERING_CONTROL','REMOTE_BOOTSTRAP_PREFLIGHT')
         and receipt['status'] in ('PREPARING','RUNNING','PASS','FAIL') and receipt['code'] in CODES,'DIAGNOSTIC_UNAVAILABLE')
    need(set(receipt['phaseSeconds'])==set(PHASES) and receipt['order']==list(ORDER)
         and receipt['temporaryLeaders']==8 and receipt['temporaryPolicies']==1,'DIAGNOSTIC_UNAVAILABLE')
    def number(value,nullable=False):
        return nullable and value is None or type(value) in (int,float) and math.isfinite(value) and value>=0
    def hash_value(value,size):return isinstance(value,str) and re.fullmatch('[0-9a-f]{'+str(size)+'}',value) is not None
    need(hash_value(receipt['sourceSha'],40),'DIAGNOSTIC_UNAVAILABLE')
    need(hash_value(receipt['instrumentSha256'],64),'DIAGNOSTIC_UNAVAILABLE')
    need(number(receipt['elapsedSeconds'],True),'DIAGNOSTIC_UNAVAILABLE')
    need(receipt['startedUtc'] is None or isinstance(receipt['startedUtc'],str)
         and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|\+00:00)',receipt['startedUtc']),
         'DIAGNOSTIC_UNAVAILABLE')
    for value in receipt['phaseSeconds'].values():need(number(value,True),'DIAGNOSTIC_UNAVAILABLE')
    if receipt['scope'] in ('REAL38_CUSTODY','REMOTE_BOOTSTRAP_PREFLIGHT'):
        need(type(receipt['runId']) is int and receipt['runId']>0 and receipt['runAttempt']==1,'DIAGNOSTIC_UNAVAILABLE')
    else:need(receipt['runId'] is None and receipt['runAttempt'] is None,'DIAGNOSTIC_UNAVAILABLE')
    need(receipt['equivalent'] is None or type(receipt['equivalent']) is bool,'DIAGNOSTIC_UNAVAILABLE')
    need(receipt['uploadMeasurement']=='GITHUB_JOB_STEP_METADATA_AFTER_COMPLETION','DIAGNOSTIC_UNAVAILABLE')
    need(receipt['scoringExecuted'] is False and receipt['publicationExecuted'] is False
         and receipt['scientificTest'] is False,'DIAGNOSTIC_UNAVAILABLE')
    if receipt['metadata'] is not None:
        m=receipt['metadata'];need(set(m)=={'snapshotBytes','schema','grouping','jointCells','blockingPasses','dictionaries'},'DIAGNOSTIC_UNAVAILABLE')
        need(m['schema']=='V9_FITTED_SNAPSHOT_V3' and m['grouping']=='BLIND_FS_COMPLETE_LINK_CANDIDATES','DIAGNOSTIC_UNAVAILABLE')
        need(all(type(m[k]) is int and m[k]>=0 for k in ('snapshotBytes','jointCells','blockingPasses')),'DIAGNOSTIC_UNAVAILABLE')
        for d in m['dictionaries']:
            need(set(d)=={'ordinal','publishedTerms','trainUnitValues'} and all(type(v) is int and v>=0 for v in d.values()),'DIAGNOSTIC_UNAVAILABLE')
    if receipt['blocks'] is not None:
        need(set(receipt['blocks'])=={'A','B'},'DIAGNOSTIC_UNAVAILABLE')
        for block in receipt['blocks'].values():
            need(set(block)=={'sourceSha','sourceFileSha256','originalBlockSha256','executedBlockSha256'},'DIAGNOSTIC_UNAVAILABLE')
            need(re.fullmatch('[0-9a-f]{40}',block['sourceSha']) and all(re.fullmatch('[0-9a-f]{64}',v) for k,v in block.items() if k!='sourceSha'),'DIAGNOSTIC_UNAVAILABLE')
    allowed_metrics={'sqlErrorNumber','serverBodyMilliseconds','serverMaterializationMilliseconds','maxReportedSqlCpuMilliseconds',
        'maxReportedSqlElapsedMilliseconds','logicalReads','physicalReads','lobLogicalReads','lobPhysicalReads',
        'materializedPolicyRows','clockScope','clientWallSeconds','clientCollectionSeconds'}
    need([r['label'] for r in receipt['trials']]==list(ORDER[:len(receipt['trials'])]),'DIAGNOSTIC_UNAVAILABLE')
    for row in receipt['trials']:
        need(set(row)=={'label','status','metrics'} and row['label'] in ORDER and row['status'] in ('COMPLETE','CENSORED','UNAVAILABLE'),'DIAGNOSTIC_UNAVAILABLE')
        if row['metrics'] is not None:
            need(set(row['metrics'])==allowed_metrics,'DIAGNOSTIC_UNAVAILABLE')
            need(row['metrics']['clockScope']=='SQL_REPORTED_INCLUSIVE_MAX_AND_CLIENT_WALL_NOT_ADDITIVE','DIAGNOSTIC_UNAVAILABLE')
            need(all(number(v) if k in ('clientWallSeconds','clientCollectionSeconds') else
                     k=='materializedPolicyRows' and v is None or type(v) is int and v>=0
                     for k,v in row['metrics'].items() if k!='clockScope'),
                 'DIAGNOSTIC_UNAVAILABLE')
    for row in receipt['controls']:
        need(set(row)=={'scenario','A','B','expected','equivalent'} and row['scenario'] in SCENARIOS
             and all(type(row[k]) is int for k in ('A','B','expected')) and type(row['equivalent']) is bool,'DIAGNOSTIC_UNAVAILABLE')
    need(set(receipt['cleanup'])=={'privateDiscarded','sqlDiscarded'}
         and all(type(x) is bool for x in receipt['cleanup'].values()),'DIAGNOSTIC_UNAVAILABLE')
    if receipt['provenance'] is not None:
        need(set(receipt['provenance'])=={'custodyArtifactId','custodyRunId','custodyEnvelopeSha256','originalZipSha256','operationalSha256'},'DIAGNOSTIC_UNAVAILABLE')
        need(all(re.fullmatch('[0-9a-f]{64}',v) for k,v in receipt['provenance'].items() if k.endswith('Sha256')),'DIAGNOSTIC_UNAVAILABLE')
        need(all(type(receipt['provenance'][k]) is int and receipt['provenance'][k]>0 for k in ('custodyArtifactId','custodyRunId')),'DIAGNOSTIC_UNAVAILABLE')
    if receipt['resources'] is not None:
        need(set(receipt['resources'])=={'runnerLogicalCpus','runnerMemoryBytes','sqlCpuLimit','sqlMemoryBytes','sqlConfiguredMemoryMiB'},'DIAGNOSTIC_UNAVAILABLE')
        need(all(type(v) is int and v>0 for v in receipt['resources'].values()),'DIAGNOSTIC_UNAVAILABLE')
    bootstrap=receipt.get('bootstrap')
    if bootstrap is not None:
        need(set(bootstrap)=={'state','stage','jobId','identityVerified','clockVerified','clockSha256','limitSeconds','apiAttempts','checkout'},'DIAGNOSTIC_UNAVAILABLE')
        need(bootstrap['state'] in ('CHECKING','READY','READY_AUXILIARY_UNAVAILABLE','FAIL')
             and bootstrap['stage'] in BOOT_STAGES and type(bootstrap['identityVerified']) is bool
             and type(bootstrap['clockVerified']) is bool and bootstrap['limitSeconds'] in (300,900), 'DIAGNOSTIC_UNAVAILABLE')
        need(bootstrap['jobId'] is None or type(bootstrap['jobId']) is int and bootstrap['jobId']>0,'DIAGNOSTIC_UNAVAILABLE')
        need(bootstrap['clockSha256'] is None or hash_value(bootstrap['clockSha256'],64),'DIAGNOSTIC_UNAVAILABLE')
        need(len(bootstrap['apiAttempts'])<=6,'DIAGNOSTIC_UNAVAILABLE')
        for entry in bootstrap['apiAttempts']:
            need(set(entry)=={'stage','attempt','code'} and entry['stage'] in ('RUN_IDENTITY','JOB_IDENTITY')
                 and type(entry['attempt']) is int and 1<=entry['attempt']<=3 and entry['code'] in CODES,'DIAGNOSTIC_UNAVAILABLE')
        aux=bootstrap['checkout'];need(set(aux)=={'state','seconds'} and aux['state'] in AUX_STATES,'DIAGNOSTIC_UNAVAILABLE')
        need(number(aux['seconds']) if aux['state']=='AVAILABLE' else aux['seconds'] is None,'DIAGNOSTIC_UNAVAILABLE')
    if receipt['status']=='PASS' and receipt['scope']=='REMOTE_BOOTSTRAP_PREFLIGHT':
        need(receipt['code']=='NONE' and all(receipt['cleanup'].values()) and bootstrap is not None
             and bootstrap['identityVerified'] and bootstrap['clockVerified'] and bootstrap['limitSeconds']==300
             and bootstrap['state'] in ('READY','READY_AUXILIARY_UNAVAILABLE')
             and receipt['equivalent'] is None and receipt['trials']==[] and receipt['controls']==[]
             and all(receipt[k] is None for k in ('metadata','provenance','blocks','resources')),'DIAGNOSTIC_UNAVAILABLE')
    elif receipt['status']=='PASS':
        if receipt['scope']=='REAL38_CUSTODY' and receipt['schema']=='MICRO38_SNAPSHOT_V2':
            need(bootstrap is not None and bootstrap['identityVerified'] and bootstrap['clockVerified']
                 and bootstrap['limitSeconds']==900,'DIAGNOSTIC_UNAVAILABLE')
        need(receipt['code']=='NONE' and receipt['equivalent'] is True and all(receipt['cleanup'].values())
             and [r['label'] for r in receipt['trials']]==list(ORDER)
             and all(r['status']=='COMPLETE' and r['metrics']['sqlErrorNumber']==0
                     and r['metrics']['materializedPolicyRows']==(1 if r['label'].startswith('B') else None)
                     for r in receipt['trials'])
             and [r['scenario'] for r in receipt['controls']]==list(SCENARIOS)
             and all(r['equivalent'] and r['A']==r['B']==r['expected'] for r in receipt['controls'])
             and all(receipt[k] is not None for k in ('metadata','blocks','resources'))
             and (receipt['scope']!='REAL38_CUSTODY' or receipt['provenance'] is not None),
             'DIAGNOSTIC_UNAVAILABLE')


def save(receipt,public):
    validate(receipt);public.mkdir(mode=0o700,exist_ok=True)
    temp=public/'receipt.tmp';temp.write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');temp.replace(public/'receipt.json')


def remote_mode():
    return json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())['inputs']['operation']


def timestamp(value):
    need(value is not None,'TIMESTAMP_MISSING')
    try:
        result=dt.datetime.fromisoformat(value.replace('Z','+00:00'))
        need(result.tzinfo is not None and result.utcoffset()==dt.timedelta(0),'TIMESTAMP_INVALID')
        return result.timestamp()
    except Rejected:raise
    except Exception:raise Rejected('TIMESTAMP_INVALID') from None


def bounded_metadata(path,stage,notes,check):
    for attempt in range(1,4):
        try:
            result=api(path);check(result)
            notes.append(dict(stage=stage,attempt=attempt,code='NONE'));return result
        except urllib.error.HTTPError as e:
            code='AUTHENTICATION_FAILED' if e.code in (401,403) and (e.headers or {}).get('X-RateLimit-Remaining')!='0' else 'API_METADATA_UNAVAILABLE'
            e.close()
        except (urllib.error.URLError,TimeoutError):code='API_METADATA_UNAVAILABLE'
        except Rejected as e:code=e.code
        except Exception:code='API_METADATA_UNAVAILABLE'
        notes.append(dict(stage=stage,attempt=attempt,code=code))
        if code not in ('API_METADATA_UNAVAILABLE','TIMESTAMP_MISSING') or attempt==3:raise Rejected(code)
        time.sleep(2)


def checkout_metadata(job,started):
    steps=job.get('steps');steps=steps if isinstance(steps,list) else []
    matches=[s for s in steps if isinstance(s,dict) and s.get('name')=='Checkout protected source' and s.get('conclusion')=='success']
    if len(matches)!=1:return dict(state='AUXILIARY_STEP_UNAVAILABLE',seconds=None)
    try:
        begin=timestamp(matches[0].get('started_at'));end=timestamp(matches[0].get('completed_at'))
        need(started<=begin<=end<=time.time(),'TIMESTAMP_INCONSISTENT')
        return dict(state='AVAILABLE',seconds=end-begin)
    except Rejected as e:return dict(state=e.code,seconds=None)


def verified_clock(receipt,private):
    b=receipt['bootstrap'];b['stage']='CLOCK_VERIFY'
    path=private/'clock.json'
    try:
        need(not path.is_symlink(),'CLOCK_IMMUTABILITY_FAILED');raw=path.read_bytes();clock=json.loads(raw)
    except Exception:raise Rejected('CLOCK_IMMUTABILITY_FAILED') from None
    need(sha(raw)==b['clockSha256'] and not path.stat().st_mode & 0o222,'CLOCK_IMMUTABILITY_FAILED')
    need(set(clock)=={'startedEpoch','startedUtc','runId','runAttempt','sourceSha','mode','limitSeconds','jobId'},'CLOCK_IMMUTABILITY_FAILED')
    need(clock['jobId']==b['jobId'] and clock['runId']==int(os.environ['GITHUB_RUN_ID']) and clock['runAttempt']==1
         and clock['sourceSha']==os.environ['GITHUB_SHA'] and clock['mode']==remote_mode(), 'RUN_BINDING_FAILED')
    need(clock['startedUtc']==receipt['startedUtc'] and timestamp(clock['startedUtc'])==clock['startedEpoch']
         and clock['limitSeconds']==b['limitSeconds']==(300 if remote_mode()=='snapshot-bootstrap-preflight' else 900),
         'CLOCK_IMMUTABILITY_FAILED')
    deadline=Deadline(clock['startedEpoch'],limit=clock['limitSeconds']);deadline.admit(0)
    b['clockVerified']=True;return clock


def boot():
    began=time.monotonic();scope(True);os.umask(0o077);private,public=dirs()
    need(not private.exists(),'CLOCK_IMMUTABILITY_FAILED');private.mkdir(mode=0o700)
    receipt=blank(True);preflight=remote_mode()=='snapshot-bootstrap-preflight'
    if preflight:receipt['scope']='REMOTE_BOOTSTRAP_PREFLIGHT'
    b=dict(state='CHECKING',stage='SCOPE',jobId=None,identityVerified=False,clockVerified=False,clockSha256=None,
           limitSeconds=300 if preflight else 900,apiAttempts=[],checkout=dict(state='AUXILIARY_STEP_UNAVAILABLE',seconds=None))
    receipt['bootstrap']=b
    try:
        run_id=int(os.environ['GITHUB_RUN_ID']);attempt=int(os.environ['GITHUB_RUN_ATTEMPT']);expected=os.environ['GITHUB_SHA']
        need(re.fullmatch('[0-9a-f]{40}',expected) and subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==expected,'SOURCE_MISMATCH')
        b['stage']='RUN_IDENTITY'
        def check_run(r):
            need(r.get('id')==run_id and r.get('run_attempt')==attempt and r.get('head_sha')==expected
                 and r.get('event')=='workflow_dispatch' and r.get('head_branch')==os.environ['GITHUB_REF'].removeprefix('refs/heads/')
                 and r.get('repository',{}).get('full_name')=='lucianox777/Jornada'
                 and r.get('path','').split('@')[0]=='.github/workflows/jornada-v9-winner38-custody.yml','RUN_BINDING_FAILED')
        bounded_metadata(f'actions/runs/{run_id}','RUN_IDENTITY',b['apiAttempts'],check_run)
        b['stage']='JOB_IDENTITY'
        def check_jobs(r):
            matches=[j for j in r.get('jobs',[]) if j.get('name')=='microprofile' and j.get('status')=='in_progress']
            need(len(matches)>0,'API_METADATA_UNAVAILABLE');need(len(matches)==1,'JOB_BINDING_FAILED');j=matches[0]
            need(type(j.get('id')) is int and j['id']>0 and j.get('run_id')==run_id and j.get('run_attempt')==attempt and j.get('head_sha')==expected,'JOB_BINDING_FAILED')
            started=timestamp(j.get('started_at'));need(started<=time.time(),'TIMESTAMP_INCONSISTENT')
        jobs=bounded_metadata(f'actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100','JOB_IDENTITY',b['apiAttempts'],check_jobs)['jobs']
        job=next(j for j in jobs if j.get('name')=='microprofile' and j.get('status')=='in_progress')
        b['jobId']=job['id'];b['identityVerified']=True;b['stage']='JOB_START';started=timestamp(job['started_at'])
        Deadline(started,limit=b['limitSeconds']).admit(0);receipt['startedUtc']=job['started_at']
        b['stage']='CLOCK_FREEZE'
        clock=dict(startedEpoch=started,startedUtc=job['started_at'],jobId=job['id'],runId=run_id,runAttempt=attempt,
                   sourceSha=expected,mode=remote_mode(),limitSeconds=b['limitSeconds'])
        with (private/'clock.json').open('x') as f:f.write(json.dumps(clock,sort_keys=True))
        (private/'clock.json').chmod(0o400);b['clockSha256']=sha((private/'clock.json').read_bytes())
        verified_clock(receipt,private)
        b['checkout']=checkout_metadata(job,started)
        receipt['phaseSeconds']['checkout']=b['checkout']['seconds']
        b['state']='READY' if b['checkout']['state']=='AVAILABLE' else 'READY_AUXILIARY_UNAVAILABLE'
    except Rejected as e:
        receipt.update(status='FAIL',code=e.code);b['state']='FAIL';raise
    except Exception:
        receipt.update(status='FAIL',code='DIAGNOSTIC_UNAVAILABLE');b['state']='FAIL';raise Rejected('DIAGNOSTIC_UNAVAILABLE') from None
    finally:
        receipt['phaseSeconds']['bootstrap']=time.monotonic()-began;save(receipt,public)


def preflight():
    scope(True);need(remote_mode()=='snapshot-bootstrap-preflight','AUTHENTICATION_FAILED')
    private,public=dirs();receipt=json.loads((public/'receipt.json').read_text());validate(receipt)
    clock=verified_clock(receipt,private);receipt['elapsedSeconds']=Deadline(clock['startedEpoch'],limit=300).elapsed()
    save(receipt,public);cleanup_fallback()
    receipt=json.loads((public/'receipt.json').read_text());receipt['status']='PASS';save(receipt,public)


def run_profile(fixture=None):
    remote=fixture is None;scope(remote)
    if remote:need(remote_mode()=='snapshot-microprofile','AUTHENTICATION_FAILED')
    os.umask(0o077);private,public=dirs()
    if remote:
        receipt=json.loads((public/'receipt.json').read_text());validate(receipt)
        clock=verified_clock(receipt,private);started=clock['startedEpoch']
        need(subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==os.environ['GITHUB_SHA'],'SOURCE_MISMATCH')
    else:
        private.mkdir(mode=0o700,exist_ok=False);started=time.time();receipt=blank(False)
        receipt['startedUtc']=dt.datetime.now(dt.timezone.utc).isoformat()
    deadline=Deadline(started);box=None;digest=None;model=None;receipt['status']='RUNNING'
    def phase(name,call):
        began=time.monotonic()
        try:return call()
        finally:receipt['phaseSeconds'][name]=time.monotonic()-began
    try:
        bodies,receipt['blocks']=sources()
        if remote:
            deadline.admit(120)
            def fetch():
                cust=private/'custody';cust.mkdir(mode=0o700)
                env={**os.environ,'JORNADA_V9_E2E_PRIVATE_ROOT':str(cust)}
                with (private/'custody.private').open('wb') as log:
                    r=subprocess.run([sys.executable,str(REPO/'Solution/scripts/v9-winner38-custody.py'),'runner'],
                        env=env,stdout=log,stderr=log,timeout=120)
                need(r.returncode==0,'PROVENANCE_FAILED')
                return cust
            cust=phase('custody',fetch);selection=json.loads((cust/'selection/selection.json').read_text())
            need(selection['WinnerSha256']==WINNER and selection['ArtifactPath']==WINNER+'.operational.json','PROVENANCE_FAILED')
            model=cust/'selection'/selection['ArtifactPath'];raw=model.read_bytes();need(sha(raw)==WINNER,'PROVENANCE_FAILED')
            verified=json.loads((cust/'selection/winner-pin-receipt.json').read_text())
            need(verified['winnerSha256']==WINNER and verified['status']=='PASS','PROVENANCE_FAILED')
            receipt['provenance']=dict(custodyArtifactId=verified['custodyArtifactId'],custodyRunId=verified['custodyRunId'],
                custodyEnvelopeSha256=verified['custodyEnvelopeSha256'],originalZipSha256=verified['zipSha256'],operationalSha256=WINNER)
        else:
            expected=REPO/'Solution/.local/threshold-control-b/abstain-control'/f'{CONTROL}.operational.json'
            need(fixture.resolve()==expected.resolve() and fixture.is_file() and not fixture.is_symlink(),'AUTHENTICATION_FAILED')
            raw=fixture.read_bytes();need(sha(raw)==CONTROL,'PROVENANCE_FAILED')
            model=private/'control.json';model.write_bytes(raw)
        digest=sha(raw);receipt['metadata'],fit=metadata(raw);model.chmod(0o400)
        mem=next(l for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemTotal:'))
        receipt['resources']=dict(runnerLogicalCpus=os.cpu_count(),runnerMemoryBytes=int(mem.split()[1])*1024,
            sqlCpuLimit=2,sqlMemoryBytes=3072*1024*1024,sqlConfiguredMemoryMiB=2304)
        box=SqlBox(private,deadline,remote);phase('materialization',lambda:box.start(model))
        save(receipt,public)
        def measured():
            for label in ORDER:
                row=dict(label=label,status='UNAVAILABLE',metrics=None);receipt['trials'].append(row)
                try:row['metrics']=box.execute(bodies[label[0]],digest,fit,'valid')
                except Rejected as e:
                    row['status']='CENSORED' if e.code=='BLOCK_TIMEOUT' else 'UNAVAILABLE';save(receipt,public);raise
                row['status']='COMPLETE';save(receipt,public)
                need(row['metrics']['sqlErrorNumber']==0,'VALIDATION_DIVERGENCE')
        phase('blocks',measured)
        def controls():
            for scenario in SCENARIOS:
                expected=0 if scenario in SCENARIOS[:4] else 51830
                results=[box.execute(bodies[v],digest,fit,scenario,measured=False)['sqlErrorNumber'] for v in ('A','B')]
                row=dict(scenario=scenario,A=results[0],B=results[1],expected=expected,equivalent=results==[expected,expected])
                receipt['controls'].append(row);save(receipt,public)
                need(row['equivalent'],'VALIDATION_DIVERGENCE')
        phase('controls',controls);need(sha(model.read_bytes())==digest,'PROVENANCE_FAILED')
        receipt['equivalent']=True;receipt['status']='PASS'
    except Rejected as e:receipt.update(status='FAIL',code=e.code,equivalent=False if e.code=='VALIDATION_DIVERGENCE' else None)
    except subprocess.TimeoutExpired:receipt.update(status='FAIL',code='GLOBAL_DEADLINE')
    except Exception:receipt.update(status='FAIL',code='INSTRUMENT_FAILED')
    finally:
        began=time.monotonic()
        try:
            if box is not None:box.close()
            receipt['cleanup']['sqlDiscarded']=True
        except Exception:receipt.update(status='FAIL',code='CLEANUP_FAILED')
        finally:
            # Preserve owner manifest for the independent fallback if SQL removal failed.
            if receipt['cleanup']['sqlDiscarded']:
                try:shutil.rmtree(private);receipt['cleanup']['privateDiscarded']=True
                except Exception:receipt.update(status='FAIL',code='CLEANUP_FAILED')
            receipt['phaseSeconds']['cleanup']=time.monotonic()-began
            receipt['elapsedSeconds']=deadline.elapsed()
            try:
                began=time.monotonic();validate(receipt);receipt['phaseSeconds']['receiptValidation']=time.monotonic()-began
                save(receipt,public)
            except Exception:
                safe=blank(remote);safe.update(status='FAIL',code='DIAGNOSTIC_UNAVAILABLE',cleanup=receipt['cleanup'],
                    startedUtc=receipt.get('startedUtc'),elapsedSeconds=deadline.elapsed());save(safe,public);receipt=safe
    need(receipt['status']=='PASS',receipt['code'])


def cleanup_fallback():
    private,public=dirs()
    try:
        receipt=json.loads((public/'receipt.json').read_text());validate(receipt)
    except Exception:
        receipt=blank(True);receipt.update(status='FAIL',code='DIAGNOSTIC_UNAVAILABLE')
    try:
        if private.exists():
            owner=private/'owner.json'
            if owner.exists():
                d=json.loads(owner.read_text());need(re.fullmatch('micro38-[0-9a-f]{32}',d['name']),'CLEANUP_FAILED')
                need(d['owner']==os.environ['GITHUB_RUN_ID']+'-'+os.environ['GITHUB_RUN_ATTEMPT'],'CLEANUP_FAILED')
                listed=subprocess.run(['docker','ps','-aq','--filter','name=^/'+d['name']+'$'],capture_output=True,text=True,timeout=10)
                need(listed.returncode==0,'CLEANUP_FAILED')
                if listed.stdout.strip():
                    r=subprocess.run(['docker','inspect','--format','{{ index .Config.Labels "jornada.micro38" }}',d['name']],capture_output=True,text=True,timeout=10)
                    need(r.returncode==0,'CLEANUP_FAILED')
                    need(r.stdout.strip()==d['owner'],'CLEANUP_FAILED')
                    need(subprocess.run(['docker','rm','-fv',d['name']],capture_output=True,timeout=30).returncode==0,'CLEANUP_FAILED')
                    after=subprocess.run(['docker','ps','-aq','--filter','name=^/'+d['name']+'$'],capture_output=True,text=True,timeout=10)
                    need(after.returncode==0 and not after.stdout.strip(),'CLEANUP_FAILED')
            receipt['cleanup']['sqlDiscarded']=True;shutil.rmtree(private)
        receipt['cleanup']['privateDiscarded']=True
    except Exception:receipt.update(status='FAIL',code='CLEANUP_FAILED')
    save(receipt,public)
    need(all(receipt['cleanup'].values()),'CLEANUP_FAILED')


def verify_public():
    _,public=dirs()
    try:
        receipt=json.loads((public/'receipt.json').read_text());validate(receipt)
    except Exception:
        receipt=blank(True);receipt.update(status='FAIL',code='DIAGNOSTIC_UNAVAILABLE')
        save(receipt,public)
    validate(receipt)
    with open(os.environ['GITHUB_OUTPUT'],'a') as output:output.write('receipt_safe=true\n')
    need(receipt['code']!='DIAGNOSTIC_UNAVAILABLE','DIAGNOSTIC_UNAVAILABLE')


def main():
    p=argparse.ArgumentParser();p.add_argument('operation',choices=['boot','preflight','run','fixture','verify','cleanup'])
    p.add_argument('--fixture',type=Path);a=p.parse_args()
    try:
        if a.operation=='boot':boot()
        elif a.operation=='preflight':preflight()
        elif a.operation=='run':run_profile()
        elif a.operation=='fixture':need(a.fixture is not None,'AUTHENTICATION_FAILED');run_profile(a.fixture)
        elif a.operation=='cleanup':cleanup_fallback()
        else:verify_public()
        print('MICRO38_'+a.operation.upper()+'_COMPLETE',flush=True)
    except Exception as error:
        try:
            _,public=dirs();old=public/'receipt.json'
            receipt=json.loads(old.read_text()) if old.exists() else blank(a.operation!='fixture')
            validate(receipt);receipt.update(status='FAIL',code=error.code if isinstance(error,Rejected) else 'INSTRUMENT_FAILED')
            save(receipt,public)
        except Exception:pass
        raise SystemExit('MICRO38_FAILED_SANITIZED') from None


if __name__=='__main__':main()
