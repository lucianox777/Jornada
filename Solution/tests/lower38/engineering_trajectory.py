"""Offline engineering trajectory. Only aggregate progress is printed."""
import hashlib
import json
import os
import runpy
import secrets
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

from stage_control import REPORT, WINNER

SOLUTION = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SOLUTION / "scripts"))


def require(value, code):
    if not value:
        raise RuntimeError(code)


def trajectory(build, root, stage):
    require(stage == 3, "ETAPA_3_PASS_REQUIRED")
    os.chdir(SOLUTION)
    os.environ["JORNADA_LOCAL_ORDER"] = "B"
    local = runpy.run_path("scripts/incremental-local-first-cut.py")
    original = SOLUTION / ".local/threshold-control-b"
    sealed = json.loads((original / "input/sealed.json").read_bytes())
    cuts = sealed["cuts"]
    require([r["ordinal"] for r in cuts] == list(range(1,17)) and sum(r["versions"] for r in cuts)==360
            and cuts[-1]["completePeople"]==160, "SEALED_CUTS")
    packages = root / "packages"
    packages.mkdir(mode=0o700)
    selection = root / "selection"
    selection.mkdir(mode=0o700)
    winner = next((original / "abstain-control").glob("*.operational.json"))
    require(hashlib.sha256(winner.read_bytes()).hexdigest()==WINNER, "FIXTURE")
    shutil.copyfile(winner, selection / winner.name)
    report = SOLUTION / "tests/lower38/engineering-threshold-receipt.json"
    require(hashlib.sha256(report.read_bytes()).hexdigest()==REPORT, "REPORT")
    shutil.copyfile(report,selection/report.name)
    selected = dict(ArtifactPath="/private/selection/"+winner.name,WinnerSha256=WINNER)
    (selection/"selection.json").write_text(json.dumps(selected))
    for cut, digest in zip(cuts,sealed["proof"]["orderedPackages"],strict=True):
        name=cut["file"]
        require(Path(name).name==name,"PATH")
        shutil.copyfile(original/"input/packages"/name,packages/name)
        require(hashlib.sha256((packages/name).read_bytes()).hexdigest()==digest==cut["sha"],"PACKAGE")
    with local["disposable_sql"](root) as state:
        stack,name,sid,password,db,attempt,sql = state
        folder=root/"round-2"
        sdk=Path(shutil.which("dotnet")).resolve().parent
        stagebin=build/"Solution/src/Jornada.Linkage.Runner/bin/Release/net10.0"
        binary="src/Jornada.Linkage.Runner/bin/Release/net10.0"
        probe="tests/Jornada.Integration.Tests/bin/Release/net10.0"
        config=dict(JORNADA_RUNTIME_MODE="DEV",DOTNET_ENVIRONMENT="Development",ASPNETCORE_ENVIRONMENT="Development",
                    Linkage__SelectedModelVersion="9",Linkage__V9SelectionFile="/private/selection/selection.json",
                    Linkage__V9BlockingMaintenance__Enabled="true",Linkage__V9BlockingMaintenance__DiagnosticLegacyFixture="false",
                    Linkage__V9BlockingMaintenance__DevAttempt=str(attempt),JORNADA_V9_DEV_ATTEMPT=str(attempt),
                    Linkage__V9DevDeliveryQueue="true",LinkageReplay__CaptureBronzeSources="false",
                    BronzeStorage__Provider="FileSystem",BronzeStorage__RootPath="/private/round-2/bronze",
                    IngestionStaging__RootPath="/private/round-2/staging",Processor__PollingMilliseconds="100",
                    SemiblindIdentitySearch__Enabled="false",ASPNETCORE_URLS="http://127.0.0.1:5090",
                    HOME="/tmp",DOTNET_ROOT="/dotnet",PATH="/dotnet:/usr/local/bin:/usr/bin:/bin")
        def connection(user,secret):
            return f"Server=127.0.0.1,1433;Database={db};User Id={user};Password={secret};Encrypt=Mandatory;ServerCertificate=/private/round-2/sql-server.pem;Pooling=False"
        key="ConnectionStrings__Jornada"
        def invoke(*argv, identity=None, timeout=300):
            args=["docker","exec"]
            env=os.environ.copy()
            if identity:
                env[key]=connection(*identity)
                args+=["-e",key]
            r=subprocess.run([*args,app,*argv],capture_output=True,env=env,timeout=timeout)
            if r.returncode:
                (folder/"error.private").write_bytes(r.stderr)
                raise RuntimeError("ENGINEERING_CHILD_FAILED")
            return r.stdout.decode().strip()
        app=name+"-application"
        mounts=[(SOLUTION,SOLUTION,True),(SOLUTION.parent/"Produtos/ApoioSecretarias/apoio",SOLUTION.parent/"Produtos/ApoioSecretarias/apoio",True),
                (stagebin,SOLUTION/binary,True),(stagebin/"Jornada.Linkage.Runner.dll",SOLUTION/probe/"Jornada.Linkage.Runner.dll",True),
                (sdk,"/dotnet",True),(packages,"/transport",True),(selection,"/private/selection",True),(folder,"/private/round-2",False)]
        flags=[v for src,dst,ro in mounts for v in ("--mount",f"type=bind,src={src},dst={dst}"+(",readonly" if ro else ""))]
        local["output"]("docker","run","-d","--name",app,"--network","container:"+sid,"--cap-drop","ALL",
                        "--security-opt","no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}",
                        *flags,"--tmpfs",f"{SOLUTION/'.local'}:ro,noexec,nosuid,nodev,size=4k",
                        *[v for k in config for v in ("-e",k)],"-w",str(SOLUTION),"--entrypoint","sleep",local["IMAGE"],"infinity",
                        env={**os.environ,**config})
        stack.callback(local["output"],"docker","rm","-fv",app)
        invoke("dotnet",binary+"/Jornada.Linkage.Runner.dll","--v9-dev-incremental-queue","install",identity=("sa",password))
        principals={}
        for user in ("eng_services","eng_runner","eng_operator"):
            secret=secrets.token_hex(32)+"!2q"
            sql("master",f"CREATE LOGIN [{user}] WITH PASSWORD='{secret}'")
            sql(db,f"CREATE USER [{user}] FOR LOGIN [{user}]")
            principals[user]=(user,secret)
        sql(db,(build/"Solution/EngineeringGrant.sql").read_text())
        sql(db,"ALTER ROLE runner_threshold_operator ADD MEMBER eng_operator; ALTER ROLE runner_threshold_consumer ADD MEMBER eng_runner;")
        for schema in ("ingestao","identidade","silver","gold","auditoria","serving","bronze","staging","catalogo","monitor"):
            for user in ("eng_services","eng_runner"):
                sql(db,f"IF SCHEMA_ID('{schema}') IS NOT NULL GRANT SELECT,INSERT,UPDATE,DELETE ON SCHEMA::[{schema}] TO [{user}]")
        for proc in ("auditoria.sp_calcular_fingerprint_modelo_linkage","identidade.sp_assegurar_origem_progressiva",
                     "identidade.sp_capturar_reavaliacao_cpf","identidade.sp_capturar_vigencia_cadastral_linkage",
                     "identidade.sp_incluir_referencias_anteriores_cpf","identidade.sp_publicar_reavaliacao_cpf",
                     "identidade.sp_publicar_resolucao_progressiva_linkage_lote","identidade.sp_recompor_gold_linkage_lote",
                     "identidade.sp_recompor_gold_pessoa","identidade.sp_registrar_plano_composicao",
                     "identidade.sp_registrar_transicoes_linkage_run","identidade.sp_reservar_cpf_ancora",
                     "identidade.sp_reservar_uuid_composicao","identidade.sp_verificar_reancoragem_cpf","ingestao.sp_recalcular_entrega"):
            sql(db,f"GRANT EXECUTE ON OBJECT::{proc} TO eng_runner,eng_services")
        sql(db,"GRANT SELECT ON OBJECT::controle.credencial_api TO eng_services; GRANT SELECT,INSERT ON OBJECT::controle.api_evento TO eng_services; GRANT VIEW DEFINITION TO eng_services; GRANT SELECT ON SCHEMA::ref TO eng_services,eng_runner; GRANT SELECT,INSERT,UPDATE ON SCHEMA::qualidade TO eng_services;")
        # Start ordinary receiver and Processor only, after administrative installation.
        services=principals["eng_services"]
        script="from incremental_p5_client import services; services(install=False)"
        env={**os.environ,key:connection(*services),"PYTHONPATH":str(SOLUTION/"scripts")}
        subprocess.run(["docker","exec","-d","-e",key,"-e","PYTHONPATH",app,"python3","-c",script],env=env,check=True)
        def ready():
            if (folder/"ready").exists():
                return True
            if (folder/"api.log").exists() and not invoke("sh","-c","ps -eo comm | grep -m1 dotnet || true"):
                raise RuntimeError("ENGINEERING_SERVICES_EXIT")
            return False
        local["wait"](ready,90)
        for cut in cuts:
            i=cut["ordinal"]
            delivery=uuid.UUID(invoke("python3","scripts/incremental_p5_client.py","submit",str(i),cut["manager"],cut["file"],cut["sha"]))
            invoke("python3","scripts/incremental_p5_client.py","observe",cut["manager"],str(delivery),str(time.monotonic_ns()))
            if stage==4:
                op,secret=principals["eng_operator"]
                issue=f"SET NOCOUNT ON; DECLARE @g uniqueidentifier,@e datetime2=DATEADD(minute,10,SYSUTCDATETIME()); EXEC runner_dev.issue_threshold_grant '{attempt}',0x{REPORT},@e,@g OUTPUT; SELECT @g;"
                out=subprocess.run(["docker","exec","-i","-e","SQLCMDPASSWORD",sid,"/opt/mssql-tools18/bin/sqlcmd","-C","-b","-U",op,"-d",db,"-h","-1","-W"],input=issue,text=True,capture_output=True,env={**os.environ,"SQLCMDPASSWORD":secret},check=True)
                grant=str(uuid.UUID(out.stdout.strip()))
                (selection/"selection.json").write_text(json.dumps(dict(selected,CalibratorThresholdsPath=report.name,RunnerThresholdGrant=grant)))
            try:
                invoke("dotnet",probe+"/Jornada.Integration.Tests.dll","threshold-engineering",str(stage),str(delivery),str(i),identity=principals["eng_runner"])
            except RuntimeError:
                # Separate the committed scoring batch from the rolled-back publication.
                error = (folder/"error.private").read_text(errors="replace")
                if stage == 3 and i == 1 and "sp_registrar_conflitos_linkage_publicados" in error and "Error Number:229" in error:
                    query = f"""
                    DECLARE @run uniqueidentifier=(SELECT linkage_run_id FROM identidade.linkage_run WHERE correlation_id='{delivery}');
                    IF @run IS NULL OR NOT EXISTS(SELECT 1 FROM identidade.linkage_run WHERE linkage_run_id=@run
                         AND status='FALHOU' AND publicado_em IS NULL AND avaliados>0 AND avaliados=registros_elegiveis)
                       OR EXISTS(SELECT 1 FROM identidade.linkage_resultado WHERE linkage_run_id=@run AND
                            (resultado_publicacao IS NOT NULL OR publicado_em IS NOT NULL OR pessoa_uuid_publicado IS NOT NULL))
                       OR EXISTS(SELECT 1 FROM identidade.linkage_transicao_semantica WHERE linkage_run_id=@run)
                       OR NOT EXISTS(SELECT 1 FROM ingestao.v9_fila_entrega WHERE entrega_id='{delivery}' AND run_id IS NULL AND publicado_em IS NULL)
                       OR NOT EXISTS(SELECT 1 FROM ingestao.v9_fila_cursor WHERE admitido=1 AND concluido=0)
                       OR EXISTS(SELECT 1 FROM runner_dev.threshold_grant)
                       THROW 53001,'Unexpected state after publication failure',1;
                    DECLARE @count bigint=(SELECT COUNT_BIG(*) FROM identidade.linkage_resultado WHERE linkage_run_id=@run);
                    IF @count<>(SELECT avaliados FROM identidade.linkage_run WHERE linkage_run_id=@run)
                        THROW 53002,'Incomplete scoring batch',1;
                    EXEC identidade.sp_conferir_vinculo_vigente;
                    SELECT @count;
                    """
                    count = int(sql(db,query))
                    print(f"stage=3 cut=1 rawPersisted={count} published=0 ledger=0 cursor=0 grants=0 currentLinksVerified=true publicationRollbackVerified=true sqlError=229",flush=True)
                raise
            print(f"stage={stage} cut={i} published",flush=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("build", type=Path)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    args.root.mkdir(mode=0o700)
    trajectory(args.build.resolve(), args.root.resolve(), 3)
