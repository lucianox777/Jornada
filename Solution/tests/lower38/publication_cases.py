"""Finite synthetic publication load; inputs never enter scientific custody."""
import copy
import datetime
import hashlib
import hmac
import json
from pathlib import Path
import runpy
import secrets
import uuid
from zipfile import ZipFile

from incremental_p5_corpus import aggregate_digest, write_zip
from engineering_cases import SINGLE,TWIN,QUERIES,FIELDS

CASES={'P8':(1,8,0),'P64':(1,64,0),'P256':(1,256,0),'P760':(1,760,0),
       'S512':(512,64,0),'U32':(33,64,32)}
LOAD_CASES={'L4K64':(4000,64,0),'L4K760':(4000,760,0)}


def materialize(solution,root,case,template=8):
    if case not in CASES and case not in LOAD_CASES or template not in (6,7,8):raise ValueError('PUBLICATION_CASE_SCOPE')
    stock,queries,unscoreable=(CASES if case in CASES else LOAD_CASES)[case]
    population=1000 if case in CASES else 8000
    original=solution/'.local/threshold-control-b/input'
    seed=json.loads((original/'sealed.json').read_bytes())
    with ZipFile(original/'packages'/seed['cuts'][0]['file']) as z:
        baseline=json.loads(z.read('pessoas.jsonl').splitlines()[0])
    manifests={}
    for c in seed['cuts'][:2]:
        with ZipFile(original/'packages'/c['file']) as z:manifests[c['manager']]=z.read('manifest.json')
    cpf=runpy.run_path(str(solution/'scripts/v9-http-volume-fixture.py'))['make_cpf']
    key=secrets.token_bytes(32)
    (root/'packages').mkdir(mode=0o700)
    cuts=[];admitted=0
    sizes=[stock,queries]+[1]*13+[population-stock-queries-13]
    for ordinal,size in enumerate(sizes,1):
        manager=list(manifests)[1] if ordinal==2 else list(manifests)[0]
        rows=[];origins={}
        for j in range(size):
            number=admitted+j
            base=f'{case}-{number:06d}'
            code=hmac.new(key,base.encode(),hashlib.sha256).hexdigest()
            row=copy.deepcopy(baseline)
            row.update(idPessoaEntrega=str(uuid.uuid5(uuid.NAMESPACE_OID,base)),codigoPessoaOrigem=code)
            is_query=ordinal==2
            values=list(QUERIES[template] if is_query else SINGLE if ordinal==1 and j==0 else TWIN)
            if is_query:values[2]=(datetime.date(1950,1,1)+datetime.timedelta(days=j)).isoformat()
            if ordinal==1 and 0<j<=unscoreable:values[0]='BEAXZZ ALMEIDA FERREIRA';values[1]='HELENA NUNES'
            if is_query and case=='U32':values[0]='BEAXZZ ROCHA'
            row.update(zip(FIELDS,values,strict=True))
            row['cpf']=None if is_query else cpf(number+1,31709)
            if not is_query:row['cpfAusenteMotivo']=None
            row['dataReferenciaCadastral']='2026-11-22T00:00:00+00:00'
            rows.append(json.dumps(row,ensure_ascii=False,separators=(',',':')).encode()+b'\n')
            origins[code]=base
        admitted+=size
        # Each late receipt is distinct while confirming the unchanged source stamp.
        header=json.loads(manifests[manager]);header['dataReferencia']=(datetime.datetime(2026,11,22,tzinfo=datetime.timezone.utc)+datetime.timedelta(hours=ordinal)).isoformat()
        manifest=json.dumps(header,separators=(',',':')).encode()
        profile=dict(cpfPresent=0 if ordinal==2 else size,motherPresent=size,birthPresent=size)
        cuts.append(dict(ordinal=ordinal,block=1,wave=1 if ordinal<=8 else 2,manager=manager,role='prova',
                         origins=origins,profile=profile,stock=admitted,completePeople=admitted,
                         **write_zip(root/'packages',manager,manifest,rows)))
    assert admitted==population
    proof=dict(schema='ENGINEERING_LOAD_CASE_V1' if case in LOAD_CASES else 'ENGINEERING_PUBLICATION_CASE_V2' if case=='U32' else 'ENGINEERING_PUBLICATION_CASE_V1',case=case,seed=31709,template=template,
               parameters=dict(stock=stock,queries=queries,unscoreable=unscoreable),orderedPackages=[c['sha'] for c in cuts])
    sealed=dict(scope='ENGINEERING_B_SQL_GROWTH',seed=31709,people=population,cuts=cuts,proof=proof)
    (root/'sealed.json').write_text(json.dumps(sealed))
    return dict(case=case,parameters=proof['parameters'],template=template,seal=aggregate_digest(proof))
