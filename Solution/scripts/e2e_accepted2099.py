"""DEV accepted-profile adapter: custody/installation and grant issuance, no scorer.

The canonical Runner consumes each grant. This module never publishes or calls
its private consumption primitive. Default/off paths remain untouched.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import subprocess
import sys
import uuid
import dev_profile1931 as dev

PARENT='6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee'
CHILD='9757ce36949211b087999b6a2ab7828cf53c78b72fdbfeb6a818cd7b3581f3de'
CONFIGURATION='9cca4e2ffd5a252e9b11b5577c651aa0c420ef79aba6c0ddfe244bba0907b033'
SOLUTION=Path(__file__).resolve().parents[1]
PROBE=SOLUTION/'tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll'

PHASE='admission'

def phase(name):
    global PHASE
    require(name in ('admission','derive','schema','principals','permissions','pins','grant','index','receipt'))
    PHASE=name

def require(ok):
    if not ok:raise ValueError('ACCEPTED2099_PROFILE_REQUIRED')

def selected():return os.environ.get('JORNADA_E2E_ACCEPTED_2099')=='true'

def enabled():return selected() and os.environ.get('JORNADA_ACCEPTED_2099_CHAIN_ACTIVE')=='true'

def admission(env=None):
    env=os.environ if env is None else env
    from scale_chain1931 import admission as chain_admission
    chain = env.get('SCALE_LANE') and chain_admission(env)
    require(env.get('JORNADA_E2E_ACCEPTED_2099')=='true' and env.get('GITHUB_ACTIONS')=='true'
            and env.get('RUNNER_ENVIRONMENT')=='github-hosted' and env.get('GITHUB_REPOSITORY')=='lucianox777/Jornada'
            and env.get('GITHUB_REF')=='refs/heads/master' and env.get('GITHUB_REF_PROTECTED')=='true'
            and env.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and env.get('JORNADA_RUNTIME_MODE')=='DEV'
            and (chain or env.get('GITHUB_ACTOR')==env.get('GITHUB_TRIGGERING_ACTOR')==env.get('GITHUB_REPOSITORY_OWNER')=='lucianox777')
            and env.get('JORNADA_P3_CAUSAL','false')=='false' and env.get('JORNADA_STOCK2099','false')=='false'
            and env.get('JORNADA_STOCK2097','false')=='false' and env.get('JORNADA_PAIRED_2011','false')=='false'
            and (env.get('JORNADA_P3_TARGET_ORDER','none'),env.get('JORNADA_E2E_ACCEPTED_PROFILE_MODE'))
                in (('none','F1'),('none','V10'),('accepted-40k','SCALE40K'))
            and env.get('DOTNET_ENVIRONMENT')=='Development')
    return True

def operational_winner():
    if enabled():admission();return CHILD
    return PARENT

def verify_runtime():
    admission()
    manifest=json.loads((SOLUTION/'config/release/e2e-accepted2099-v1.json').read_bytes())
    actual=subprocess.check_output(['git','rev-parse','HEAD:Solution/src'],text=True).strip()
    require(manifest['schema']=='E2E_DEV_ACCEPTED_2099_V1' and (manifest['runtimeTree']==actual if not os.environ.get("SCALE_LANE") else
            manifest['runtimeTree']=="d6c384d6382f0642d87475c54ef0380cb689f25a" and actual=="ecb3797b45a36477c5a2c42b2f8dff15409b29cb")
            and manifest['parent']==PARENT and manifest['child']==CHILD and manifest['configuration']==CONFIGURATION
            and manifest['defaultEnabled'] is False and manifest['profileVersion']==dev.CURRENT
            and manifest['legacyProfileVersion']==dev.LEGACY and manifest['g4Default'] is True)

def prepare_profile():
    verify_runtime()
    dev.stage(SOLUTION,dev.version(os.environ))

def profile_build():
    admission()
    return dev.build_receipt(SOLUTION,dev.version(os.environ))

def root():
    admission();p=Path(os.environ['JORNADA_V9_E2E_PRIVATE_ROOT'])
    require(p.is_absolute() and p.is_dir() and not p.is_symlink() and p.parent==Path(os.environ['RUNNER_TEMP']) and p.name.startswith('winner38.') and p.stat().st_mode&0o077==0)
    return p

def state_path():return root()/('accepted-'+str(uuid.UUID(os.environ['JORNADA_V9_DEV_ATTEMPT']))+'.json')

def state():
    p=state_path();require(p.is_file() and not p.is_symlink() and p.stat().st_mode&0o077==0);return json.loads(p.read_bytes())

def sql(query,principal=None,database=None):
    attempt=uuid.UUID(os.environ['JORNADA_V9_DEV_ATTEMPT']);db=database or 'JornadaV9Dev_'+attempt.hex
    container='v9-probe-sql-'+os.environ['GITHUB_RUN_ID']+'-'+os.environ['GITHUB_RUN_ATTEMPT'];require(re.fullmatch(r'v9-probe-sql-\d+-\d+',container) and db in ('master','JornadaV9Dev_'+attempt.hex))
    command=['docker','exec','-i'];env=dict(os.environ)
    if principal:
        command+=['-e','SQLCMDPASSWORD'];env['SQLCMDPASSWORD']=principal['password'];user=principal['user'];shell='exec /opt/mssql-tools18/bin/sqlcmd -I -S localhost -U "$2" -C -b -W -h -1 -d "$1"'
    else:user='sa';shell='SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" exec /opt/mssql-tools18/bin/sqlcmd -I -S localhost -U "$2" -C -b -W -h -1 -d "$1"'
    out=subprocess.run(command+[container,'sh','-c',shell,'sh',db,user],input='SET NOCOUNT ON;\n'+query,text=True,capture_output=True,env=env,timeout=120)
    if out.returncode:
        match=re.search(r'^Msg ([0-9]{1,10}), Level ([0-9]{1,2}), State ([0-9]{1,3})(?:,|$)',out.stderr+'\n'+out.stdout,re.MULTILINE)
        detail=(' msg=%s level=%s state=%s'%match.groups()) if match else ''
        raise ValueError('ACCEPTED2099_SQL_FAILED phase='+PHASE+' exit='+str(out.returncode)+detail)
    return out.stdout.strip()

def connection(original,principal):
    pieces=[p for p in original.split(';') if p and p.partition('=')[0].strip().lower() not in ('user id','uid','password','pwd')]
    require(not any(p.partition('=')[0].strip().lower() in ('integrated security','trusted_connection') for p in pieces))
    return ';'.join(pieces)+f";User Id={principal['user']};Password={principal['password']};"

def runner_env():
    if not enabled():return dict(os.environ)
    s=state();return {**os.environ,'ConnectionStrings__Jornada':s['runnerConnection']}

def drain_env():
    env=runner_env()
    if enabled():
        require(os.environ['INCREMENTAL_ROUND'] in ('1','2'))
        folder=root()/('round-'+os.environ['INCREMENTAL_ROUND'])
        require(folder.is_dir() and not folder.is_symlink())
        env['JORNADA_V9_E2E_PRIVATE_ROOT']=str(folder)
    return env

def run_probe(args,env=None):
    # Never surface an exception containing SQL, connection strings or custody.
    p=subprocess.run(['dotnet',str(PROBE),*args],env=env or os.environ,capture_output=True,timeout=900)
    require(p.returncode==0)

def schema_grant(schema,services,runner):
    require(schema in ('ingestao','identidade','silver','gold','auditoria','serving','bronze','staging','catalogo','monitor'))
    require(all(re.fullmatch(r'e2e2099_(?:services|runner)_[0-9a-f]{12}',p) for p in (services,runner)))
    # Optional compatibility schemas are absent from the canonical installation.
    # Required objects remain covered independently by verify_permissions.
    return f"IF SCHEMA_ID(N'{schema}') IS NOT NULL GRANT SELECT,INSERT,UPDATE,DELETE ON SCHEMA::[{schema}] TO [{services}],[{runner}];"

def install():
    profile_build()
    p=root();attempt=uuid.UUID(os.environ['JORNADA_V9_DEV_ATTEMPT']);os.umask(0o077);require(not state_path().exists())
    phase('derive')
    derived=p/'stock2097'
    if not derived.exists():run_probe(['stock2097-derive',str(derived)])
    receipt=json.loads((derived/'derivation-receipt.json').read_bytes());require(receipt['parentSha256']==PARENT and receipt['winnerSha256']==CHILD and receipt['configurationSha256']==CONFIGURATION and not receipt['refitted'] and not receipt['testOpened'])
    phase('schema')
    sql((SOLUTION/'database/dev/RunnerThresholdGrant.sql').read_text());sql((SOLUTION/'database/migrations/20261214_V9_Estoque_Indefinida_2097.sql').read_text());sql((SOLUTION/'database/dev/CpfFirst2099.sql').read_text())
    run_probe(['stock2097-install',str(derived)])
    phase('principals')
    principals={}
    for role in ('services','runner','operator'):
        user='e2e2099_'+role+'_'+attempt.hex[:12];ephemeral_secret=secrets.token_hex(32)+'!2q';print('::add-mask::'+ephemeral_secret,flush=True)
        sql(f"CREATE LOGIN [{user}] WITH PASSWORD='{ephemeral_secret}';",database='master');sql(f"CREATE USER [{user}] FOR LOGIN [{user}];");principals[role]={'user':user,'password':ephemeral_secret}
    sv,ru,op=(principals[k]['user'] for k in ('services','runner','operator'))
    sql(f'ALTER ROLE runner_threshold_operator ADD MEMBER [{op}]; ALTER ROLE runner_threshold_consumer ADD MEMBER [{ru}]; ALTER ROLE cpf2099_reader ADD MEMBER [{sv}];')
    for schema in ('ingestao','identidade','silver','gold','auditoria','serving','bronze','staging','catalogo','monitor'):
        sql(schema_grant(schema,sv,ru))
    procedures=('auditoria.sp_calcular_fingerprint_modelo_linkage','identidade.sp_assegurar_origem_progressiva','identidade.sp_capturar_reavaliacao_cpf','identidade.sp_capturar_vigencia_cadastral_linkage','identidade.sp_incluir_referencias_anteriores_cpf','identidade.sp_publicar_reavaliacao_cpf','identidade.sp_publicar_resolucao_progressiva_linkage_lote','identidade.sp_recompor_gold_linkage_lote','identidade.sp_recompor_gold_pessoa','identidade.sp_registrar_plano_composicao','identidade.sp_registrar_transicoes_linkage_run','identidade.sp_reservar_cpf_ancora','identidade.sp_reservar_uuid_composicao','identidade.sp_verificar_reancoragem_cpf','ingestao.sp_recalcular_entrega')
    for proc in procedures:sql(f'GRANT EXECUTE ON OBJECT::{proc} TO [{sv}],[{ru}];')
    sql(f'GRANT EXECUTE ON OBJECT::qualidade.sp_registrar_conflitos_linkage_publicados TO [{ru}]; GRANT SELECT ON OBJECT::controle.credencial_api TO [{sv}]; GRANT SELECT,INSERT ON OBJECT::controle.api_evento TO [{sv}]; GRANT VIEW DEFINITION TO [{sv}]; GRANT SELECT ON SCHEMA::ref TO [{sv}],[{ru}]; GRANT SELECT,INSERT,UPDATE ON SCHEMA::qualidade TO [{sv}];')
    # The real Processor writes its own heartbeat through the service principal.
    sql(f"GRANT SELECT,INSERT,UPDATE ON OBJECT::controle.runtime_componente TO [{sv}];")
    phase('permissions')
    verify_permissions(principals,procedures)
    phase('pins')
    folder=p/('selection-accepted-'+attempt.hex);folder.mkdir(mode=0o700)
    original=os.environ['ConnectionStrings__Jornada'];s=dict(attempt=str(attempt),principals=principals,selection=str(folder/'selection.json'),parent=str(p/'selection'/f'{PARENT}.operational.json'),child=str(derived/f'{CHILD}.operational.json'),configuration=str(derived/'stock2097-configuration.json'),runnerConnection=connection(original,principals['runner']),servicesConnection=connection(original,principals['services']))
    for f,pin in ((s['parent'],PARENT),(s['child'],CHILD),(s['configuration'],CONFIGURATION)):require(hashlib.sha256(Path(f).read_bytes()).hexdigest()==pin)
    for k in ('runnerConnection','servicesConnection'):print('::add-mask::'+s[k],flush=True)
    state_path().write_text(json.dumps(s));environment={'Linkage__V9Stock2097__Enabled':'true','Linkage__V9GoldRead2099__Enabled':'true','Linkage__V9Cpf2099__Enabled':'true','Linkage__V9SelectionFile':s['selection'],'JORNADA_ACCEPTED_RUNNER_CONNECTION':s['runnerConnection'],'JORNADA_ACCEPTED_SERVICES_CONNECTION':s['servicesConnection']}
    (p/'accepted-profile.env').write_text(''.join('export '+k+'='+shlex.quote(v)+'\n' for k,v in environment.items()))

def verify_permissions(principals,procedures):
    # Inspect as the consumer itself; never grant permission in response to this check.
    checks={
      'runner': [(p,1) for p in (*procedures,'qualidade.sp_registrar_conflitos_linkage_publicados',
          'runner_dev.check_threshold_grant','runner_dev.validate_stock2097_proposals','runner_dev.publish_stock2097')]
          +[(p,0) for p in ('runner_dev.issue_stock2097_grant','runner_dev.issue_threshold_grant',
          'runner_dev.revoke_threshold_grant','runner_dev.register_stock2097_model','runner_dev.consume_threshold_grant')],
      'operator': [('runner_dev.issue_stock2097_grant',1),('runner_dev.revoke_threshold_grant',1),
          ('runner_dev.publish_stock2097',0),('runner_dev.consume_threshold_grant',0),('runner_dev.register_stock2097_model',0)],
      'services': [('runner_dev.check_cpf2099_grant',1),('runner_dev.issue_stock2097_grant',0),
          ('runner_dev.publish_stock2097',0),('runner_dev.consume_threshold_grant',0)]}
    for role,entries in checks.items():
        expressions=[f"COALESCE(HAS_PERMS_BY_NAME(N'{p}',N'OBJECT',N'EXECUTE'),0)={expected}" for p,expected in entries]
        expressions += ["COALESCE(IS_ROLEMEMBER('db_owner'),0)=0", "COALESCE(IS_SRVROLEMEMBER('sysadmin'),0)=0",
            "COALESCE(HAS_PERMS_BY_NAME(DB_NAME(),'DATABASE','CONTROL'),0)=0",
            "COALESCE(HAS_PERMS_BY_NAME(DB_NAME(),'DATABASE','ALTER'),0)=0",
            "COALESCE(HAS_PERMS_BY_NAME('qualidade','SCHEMA','EXECUTE'),0)=0"]
        if role == "services":
            expressions.extend(
                f"COALESCE(HAS_PERMS_BY_NAME(N'controle.runtime_componente',N'OBJECT',N'{permission}'),0)={expected}"
                for permission, expected in (("SELECT", 1), ("INSERT", 1), ("UPDATE", 1), ("DELETE", 0))
            )
        require(sql('SELECT CASE WHEN '+' AND '.join(expressions)+' THEN 1 ELSE 0 END;',principals[role])=='1')

def before_package():
    if not enabled():return
    phase('grant')
    s=state();attempt=uuid.UUID(s['attempt'])
    if s.get('grant'):
        require(sql(f"SELECT COUNT(*) FROM runner_dev.threshold_grant WHERE grant_id='{uuid.UUID(s['grant'])}' AND consumed_at IS NOT NULL;")=="1")
    query=f"DECLARE @g uniqueidentifier,@expires datetime2=DATEADD(minute,30,SYSUTCDATETIME()); EXEC runner_dev.issue_stock2097_grant '{attempt}',0x{CHILD},0x{CONFIGURATION},@expires,@g OUTPUT; SELECT @g;"
    grant=str(uuid.UUID(sql(query,s['principals']['operator'])))
    selection=dict(ArtifactPath=s['child'],WinnerSha256=CHILD,Stock2097=True,ParentArtifactPath=s['parent'],CalibratorThresholdsPath=s['configuration'],RunnerThresholdGrant=grant)
    path=Path(s['selection']);temporary=path.with_suffix('.next.json');temporary.write_text(json.dumps(selection));temporary.replace(path)
    s['grant']=grant;state_path().write_text(json.dumps(s))
    phase('index')
    run_probe(['stock2099-index'],runner_env())

def after_package(delivery,ordinal,witness_root=None):
    if not enabled():return
    phase('receipt')
    s=state();delivery=uuid.UUID(str(delivery));grant=uuid.UUID(s['grant']);attempt=uuid.UUID(s['attempt'])
    require(type(ordinal)is int and ordinal>0)
    require(sql(f"""SELECT COUNT(*) FROM runner_dev.threshold_grant g
      JOIN identidade.linkage_run r ON r.linkage_run_id=g.run_id
      JOIN ingestao.v9_fila_entrega q ON q.run_id=r.linkage_run_id
      WHERE g.grant_id='{grant}' AND g.attempt='{attempt}' AND g.winner=0x{CHILD}
        AND g.configuration=0x{CONFIGURATION} AND g.consumed_at IS NOT NULL AND g.revoked_at IS NULL
        AND g.issued_by='{s['principals']['operator']['user']}' AND r.status='PUBLICADO'
        AND EXISTS(SELECT 1 FROM identidade.modelo_linkage m WHERE m.modelo_id=r.modelo_id AND m.snapshot_referencia='{CHILD}')
        AND q.entrega_id='{delivery}' AND q.ordinal={ordinal} AND q.publicado_em IS NOT NULL;""")=="1")
    if witness_root is None:witness_root=drain_env()['JORNADA_V9_E2E_PRIVATE_ROOT']
    witness=json.loads((Path(witness_root)/f'stock-d7-{ordinal}.json').read_bytes())
    ids=[r['id'] for r in witness['observations']]
    require(str(uuid.UUID(witness['delivery']))==str(delivery) and type(witness['cut']) is int and witness['cut']==ordinal
            and witness['coverageVerified'] is True and type(witness['evaluated']) is int
            and witness['evaluated']==len(ids) and len(set(ids))==len(ids)
            and all(type(i)is int and i>0 for i in ids))
    run=uuid.UUID(witness['run'])
    require(sql(f"SELECT COUNT(*) FROM identidade.linkage_run WHERE linkage_run_id='{run}' AND correlation_id='{delivery}' AND status='PUBLICADO' AND avaliados={len(ids)};")=="1")
    row=dict(ordinal=ordinal,grantConsumedByRunner=True,parent=PARENT,child=CHILD,configuration=CONFIGURATION,
             d7CoverageVerified=True,d7Observations=len(ids))
    with (root()/('accepted-receipts-'+attempt.hex+'.jsonl')).open('a') as out:out.write(json.dumps(row)+'\n')

def receipt(expected_count=None):
    if not enabled():return None
    s=state();attempt=uuid.UUID(s['attempt']);path=root()/('accepted-receipts-'+attempt.hex+'.jsonl')
    rows=[json.loads(r) for r in path.read_text().splitlines()]
    verify_rows(rows,expected_count)
    return dict(schema='E2E_DEV_ACCEPTED_2099_V1',parent=PARENT,child=CHILD,configuration=CONFIGURATION,
                profile=profile_build(),attempt=str(attempt),grantsVerified=len(rows),cuts=rows,defaultEnabled=False)

def verify_rows(rows,expected_count=None):
    require(type(rows)is list and len(rows)>=8 and (expected_count is None or len(rows)==expected_count))
    require([r.get('ordinal') for r in rows]==list(range(1,len(rows)+1)))
    require(all(type(r['ordinal'])is int and r['grantConsumedByRunner']is True
                and r.get('d7CoverageVerified') is True and type(r.get('d7Observations')) is int and r['d7Observations']>=0
                and (r['parent'],r['child'],r['configuration'])==(PARENT,CHILD,CONFIGURATION) for r in rows))

def read_reports(round_attempts):
    admission()
    counts=(8,8,8) if os.environ['JORNADA_E2E_ACCEPTED_PROFILE_MODE']=='V10' else (8,11)
    require(len(round_attempts)==len(counts) and len(set(round_attempts))==len(counts))
    values=[]
    build=profile_build()
    for n,expected in enumerate(counts,1):
        path=Path(os.environ['RUNNER_TEMP'])/f'accepted-profile-{n}.json'
        value=json.loads(path.read_bytes())
        require(value['schema']=='E2E_DEV_ACCEPTED_2099_V1' and value['sha']==os.environ['GITHUB_SHA']
                and str(value['run'])==os.environ['GITHUB_RUN_ID'] and str(value['runAttempt'])==os.environ['GITHUB_RUN_ATTEMPT']
                and value['attempt']==round_attempts[n-1] and value['grantsVerified']==expected
                and value['defaultEnabled']is False and value['profile']==build
                and (value['parent'],value['child'],value['configuration'])==(PARENT,CHILD,CONFIGURATION))
        verify_rows(value['cuts'],expected);values.append(value)
    return values

def verify_pair_safety(q):
    require(all(type(q[k]) is int and q[k]>=0 for k in ('tp','fp','fn','truePairs','predictedPairs'))
            and q['tp']+q['fp']==q['predictedPairs'] and q['tp']+q['fn']==q['truePairs']
            and (q['predictedPairs']==0 or 100*q['fp']<=q['predictedPairs']))

def order_contrast(result, reference):
    """Keep each comparison on its matching order and cut."""
    order = result["plan"]["order"]
    comparisons = []
    for cut in result["cuts"]:
        ordinal = cut["ordinal"]
        historical = reference[order, ordinal]["pair"]
        actual = cut["quality"]
        require(all(actual[key] == historical[key] for key in ("people", "versions", "truePairs")))
        divisions = cut["splitCategories"]
        keys = ("cpfVersusNoCpfDestinations", "withoutCpf", "involvingD1", "involvingD2")
        require(divisions["splitBases"] == actual["splitBases"] and
                all(type(divisions[key]) is int and 0 <= divisions[key] <= actual["splitBases"]
                    for key in keys))
        fields = ("splitBases", "fusedBases", "fusedGold", "tp", "fp", "fn", "truePairs")
        current = {key: actual[key] for key in fields}
        previous = {key: historical[key] for key in fields}
        for counters in (current, previous):
            counters["recall"] = counters["tp"] / counters["truePairs"] if counters["truePairs"] else None
        current.update({key: divisions[key] for key in keys})
        previous.update(dict.fromkeys(keys + ("indefinidaOrigins",)))
        current["indefinidaOrigins"] = cut["indefinidaOrigins"]
        regressions = [key for key in ("splitBases", "fp") if current[key] > previous[key]]
        if current["tp"] < previous["tp"]:
            regressions.append("recall")
        comparisons.append(dict(ordinal=ordinal, adopted=current, p1=previous, regressions=regressions))
    return comparisons


def verify_order_policy(result, reference):
    from accepted2099_states import require_coverage
    from incremental_order_census import require as gate
    counts = result["cuts"][-1].get("progressiveStates")
    gate(isinstance(counts, dict), "STATE_PUBLIC_SCHEMA")
    require_coverage(counts, "V10")
    contrast = order_contrast(result, reference)
    gate(result["p1CategoryContrast"] == contrast, "P1_CATEGORY_CONTRAST")
    gate(not any(row["regressions"] for row in contrast), "P1_QUALITY_REGRESSION_STOP")


def verify_orders(value):
    admission();require(os.environ['JORNADA_E2E_ACCEPTED_PROFILE_MODE']=='V10')
    require(value['measured'] is True and value['sha']==os.environ['GITHUB_SHA']
            and str(value['run'])==os.environ['GITHUB_RUN_ID'] and str(value['attempt'])==os.environ['GITHUB_RUN_ATTEMPT']
            and value['acceptanceBasis']=='ADOPTED_DEV_2099_ORACLE' and value['p1Role']=='HISTORICAL_DIAGNOSTIC'
            and value['schema']=='V9_DEV_INCREMENTAL_10K_ORDERS_P3_V1')
    rounds=value['rounds'];require(len(rounds)==3 and [r['plan']['order'] for r in rounds]==list('ABC'))
    profiles=read_reports([r['plan']['attempt'] for r in rounds])
    require(value['acceptedDevProfiles']==profiles and value['sourceFdrWithinLimit'] is True)
    from incremental_p3_baseline import load_reference
    reference = load_reference()
    for result,profile in zip(rounds,profiles,strict=True):
        require(result['plan']['winner']==CHILD and result['acceptedDevProfile']['cuts']==profile['cuts']
                and result['acceptedDevProfile']['profile']==profile['profile'])
        cuts=result['cuts'];require(len(cuts)==8 and [c['ordinal'] for c in cuts]==list(range(1,9)))
        require(cuts[-1]['quality']['people']==10000 and cuts[-1]['quality']['versions']==23204)
        for cut in cuts:
            q=cut['quality'];source=cut['individual']['source']
            verify_pair_safety(q)
            require(all(type(source[k]) is int and source[k]>=0 for k in ('trueAccepted','falseAccepted','accepted'))
                    and source['trueAccepted']+source['falseAccepted']==source['accepted']
                    and (source['accepted']==0 or 100*source['falseAccepted']<=source['accepted']))
            proof=cut['individual']['publicationProof']
            require(all(proof[k]==0 for k in ('confirmationDifferences','precedenceDifferences','publicationDifferences')))
            # Historical differences remain evidence, never rewritten as equality.
            require(type(cut['individual']['historicalPairParity']) is bool
                    and type(cut['p3Comparison']['differentComponents']) is list)
        verify_order_policy(result, reference)

def report():
    count=11 if os.environ['INCREMENTAL_ROUND']=='2' and os.environ['JORNADA_E2E_ACCEPTED_PROFILE_MODE']=='F1' else 8
    value=receipt(count)
    value.update(sha=os.environ['GITHUB_SHA'],run=os.environ['GITHUB_RUN_ID'],runAttempt=os.environ['GITHUB_RUN_ATTEMPT'])
    output=Path(os.environ['RUNNER_TEMP'])/('accepted-profile-'+os.environ['INCREMENTAL_ROUND']+'.json')
    require(not output.exists());output.write_text(json.dumps(value))

if __name__=='__main__':
    try:
        if sys.argv[1]=='install':install()
        elif sys.argv[1]=='before':before_package()
        elif sys.argv[1]=='report':report()
        else:raise ValueError('ACCEPTED2099_COMMAND')
    except Exception as error:
        # Only our closed diagnostic codes/numeric SQL header may cross custody.
        message=str(error) if isinstance(error,ValueError) and re.fullmatch(r'ACCEPTED2099_SQL_FAILED phase=[a-z]+ exit=-?[0-9]+(?: msg=[0-9]+ level=[0-9]+ state=[0-9]+)?',str(error)) else 'ACCEPTED2099_SETUP_FAILED phase='+PHASE
        raise SystemExit(message) from None
