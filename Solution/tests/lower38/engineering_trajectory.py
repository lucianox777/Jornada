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


def trajectory(build, root, stage, prior=None, controls=False, positive_rollback=False, custody=None, combined_check=False, on_cut=None, on_phase=None, profile_input=None, profile_layout="none", budget_history=None, on_diagnostic=None, diagnostic_fault=None, publication_sql_failure=False, engineering_stop_after=None, policy_snapshot_fault=False, engineering_load_profile=False, stock2097=False, stock2099=False, chain=None):
    require(stage in (3,4), "ENGINEERING_STAGE")
    hosted = custody is not None
    accepted_scale = hosted and os.environ.get("JORNADA_P3_TARGET_ORDER") == "accepted-40k"
    observe_fdr = False
    attribute_fusions = accepted_scale or (not hosted and stock2099 and stage == 4 and profile_input is not None)
    resume = chain and chain.previous
    maximum_cut = chain.maximum if chain else 32 if accepted_scale else 16
    stock_policy = stock2097 or stock2099
    authorized = stage == 4 or stock2099
    run_stage = 4 if stock2099 else stage
    require(not (stock2097 and stock2099), "STOCK2099_EXCLUSIVE_MODE")
    require(not stock2099 or (not controls and not positive_rollback and diagnostic_fault is None
            and (hosted and (accepted_scale or os.environ.get("JORNADA_STOCK2099")=="true")
                 or not hosted and os.environ.get("JORNADA_ENGINEERING_STOCK2099")=="true" and build is not None)),
            "STOCK2099_SCOPE")
    require(engineering_stop_after is None or not hosted and stage==4 and profile_input is not None
            and combined_check and not controls and not positive_rollback and engineering_stop_after==2,
            "ENGINEERING_PARTIAL_MEASUREMENT_SCOPE")
    require(not policy_snapshot_fault or not hosted and stage==4 and not controls and not positive_rollback,
            "ENGINEERING_POLICY_FAULT_SCOPE")
    require(not engineering_load_profile or not hosted and profile_input is not None and combined_check,
            "ENGINEERING_LOAD_PROFILE_SCOPE")
    scale = hosted and os.environ.get("JORNADA_P3_TARGET_ORDER") in ("lower38-20k", "accepted-40k")
    require(not stock2097 or scale and stage == 4 and os.environ.get("JORNADA_STOCK2097") == "true"
            and not controls and not positive_rollback and profile_input is None, "STOCK2097_ARM_SCOPE")
    require(not publication_sql_failure or positive_rollback and not hosted,
            "ENGINEERING_PUBLICATION_FAULT_SCOPE")
    require(diagnostic_fault is None or not hosted and diagnostic_fault in
            {"sql-timeout","sql-error","cancel","child-exit","after-commit-before-receipt"},
            "ENGINEERING_DIAGNOSTIC_FAULT_SCOPE")
    if hosted:
        stock_candidate = False
        if accepted_scale:
            from e2e_accepted2099 import root as accepted_root, verify_runtime
            verify_runtime()
            require(stock2099 and stage == 4 and prior is None and custody == accepted_root(), "ACCEPTED_SCALE_CUSTODY")
        elif stock2099:
            from stock2099_admission import read_admission
            read_admission()
            stock_candidate = True
        elif os.environ.get("JORNADA_STOCK2097") == "true":
            from stock2097_admission import read_admission
            read_admission()
            stock_candidate = True
        require(not controls and not positive_rollback and build is None and os.environ.get("GITHUB_ACTIONS") == "true"
                and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
                and (stock_candidate or os.environ.get("GITHUB_REF_PROTECTED") == "true")
                and os.environ.get("JORNADA_P3_TARGET_ORDER") in ("lower38-parity", "lower38-20k", "accepted-40k") and custody.resolve() == custody
                and custody == Path(os.environ["JORNADA_V9_E2E_PRIVATE_ROOT"]) and root.parent == custody,
                "THRESHOLD_CUSTODY")
        winner_sha = "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee"
        report = SOLUTION/"docs/evidence/V9_Limiar_Inferior_38/calibrator-thresholds-v1.json"
        report_sha = "091f48097072fd396a9c66f1acce08a5554cfb3e53ab2fb8e9d9706ee7358cb0"
        winner = custody/"selection"/(winner_sha+".operational.json")
        input_dir = custody
        command = "threshold-custody"
    else:
        input_dir = SOLUTION/".local/threshold-control-b/input"
        winner_sha, report_sha = WINNER, REPORT
        winner = input_dir.parent/"abstain-control"/(winner_sha+".operational.json")
        report = SOLUTION/"tests/lower38/engineering-threshold-receipt.json"
        command = "threshold-engineering"
    require(profile_input is not None or profile_layout=="none","ENGINEERING_LAYOUT_SCOPE")
    if profile_input is not None:
        require(not hosted and stage in (3,4) and combined_check and not controls and not positive_rollback,
                "ENGINEERING_PROFILE_SCOPE")
        require(profile_input == profile_input.resolve() and profile_input.stat().st_mode & 0o077 == 0,
                "ENGINEERING_PROFILE_INPUT")
        input_dir = profile_input
    if stage == 4 and not scale and not stock2099:
        require(prior is not None, "ETAPA_3_PASS_REQUIRED")
        probe = SOLUTION/"tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll"
        print(subprocess.check_output(["dotnet",probe,"threshold-custody-receipts" if hosted else "threshold-receipts",
            prior/"round-2",report],text=True).strip(),flush=True)
    os.chdir(SOLUTION)
    os.environ["JORNADA_LOCAL_ORDER"] = "B"
    local = runpy.run_path("scripts/incremental-local-first-cut.py")
    sealed = json.loads((input_dir/"sealed.json").read_bytes())
    cuts = sealed["cuts"]
    if accepted_scale:
        from accepted_scale_metrics import verify_population
        verify_population(cuts, sealed["proof"],maximum_cut//8)
    elif scale:
        runpy.run_path("scripts/incremental-p5-groups.py")["verify_threshold_population"](cuts, sealed["proof"])
    elif profile_input is not None:
        require(sealed.get("scope") == "ENGINEERING_B_SQL_GROWTH" and sealed.get("seed") == 31709
                and sealed.get("people") in (160,1000,4000,8000)
                and [c["ordinal"] for c in cuts] == list(range(1,17))
                and cuts[-1]["completePeople"] == sealed["people"], "ENGINEERING_PROFILE_POPULATION")
    else:
        require([r["ordinal"] for r in cuts] == list(range(1,17)) and sum(r["versions"] for r in cuts)==360
                and cuts[-1]["completePeople"]==160, "SEALED_CUTS")
    packages = root / "packages"
    packages.mkdir(mode=0o700)
    selection = root / "selection"
    selection.mkdir(mode=0o700)
    require(hashlib.sha256(winner.read_bytes()).hexdigest()==winner_sha, "FIXTURE")
    shutil.copyfile(winner, selection / winner.name)
    require(hashlib.sha256(report.read_bytes()).hexdigest()==report_sha, "REPORT")
    shutil.copyfile(report,selection/report.name)
    selected = dict(ArtifactPath="/private/selection/"+winner.name,WinnerSha256=winner_sha)
    (selection/"selection.json").write_text(json.dumps(selected))
    for cut, digest in zip(cuts,sealed["proof"]["orderedPackages"],strict=True):
        name=cut["file"]
        require(Path(name).name==name,"PATH")
        shutil.copyfile(input_dir/"packages"/name,packages/name)
        require(hashlib.sha256((packages/name).read_bytes()).hexdigest()==digest==cut["sha"],"PACKAGE")
    if stock2099 and not hosted:
        staged=json.loads((build/"Solution/engineering-stock2099.json").read_bytes())
        require(staged["scope"]=="PUBLIC_CONTROL_ONLY_NOT_38" and staged["parent"]==WINNER,
                "STOCK2099_CONTROL_BUILD")
        subprocess.run(["dotnet",build/"EngineeringConsumers/Jornada.Integration.Tests/Jornada.Integration.Tests.dll",
                        "stock2099-control-derive",selection],check=True,stdout=subprocess.DEVNULL)
        # The canonical schema is installed from the explicitly staged PUBLIC
        # fixture tree. Shipping files/constraints and #38 admission stay intact.
        local["disposable_sql"].__wrapped__.__globals__["SOLUTION"]=build/"Solution"
    with local["disposable_sql"](root, hosted_pilot=hosted, chain=chain) as state:
        stack,name,sid,password,db,attempt,sql = state
        cut_deadline = None
        if accepted_scale:
            disposable_sql = sql

            def sql(database, statement, *, json_rows=False, timeout=None):
                if cut_deadline is not None:
                    remaining = int(cut_deadline - time.monotonic())
                    require(remaining > 0, "ACCEPTED_SCALE_CUT_LIMIT")
                    timeout = min(timeout, remaining) if timeout is not None else remaining
                return disposable_sql(database, statement, json_rows=json_rows, timeout=timeout)
        if stock2099 and not hosted:
            require(sql(db,"SELECT CASE WHEN OBJECT_DEFINITION(OBJECT_ID('runner_dev.register_stock2097_model')) LIKE '%eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09%' THEN 1 ELSE 0 END;")=="1",
                    "STOCK2099_STAGED_SCHEMA_PIN")
        folder=root/"round-2"
        sdk=Path(shutil.which("dotnet")).resolve().parent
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
                    Logging__Console__FormatterName="json",
                    Logging__Console__FormatterOptions__UseUtcTimestamp="true",
                    Logging__Console__FormatterOptions__TimestampFormat="O",
                    HOME="/tmp",DOTNET_ROOT="/dotnet",PATH="/dotnet:/usr/local/bin:/usr/bin:/bin")
        def connection(user,secret):
            return f"Server=127.0.0.1,1433;Database={db};User Id={user};Password={secret};Encrypt=Mandatory;ServerCertificate=/private/round-2/sql-server.pem;Pooling=False"
        connection_environment_key="ConnectionStrings__Jornada"
        diagnostic_sequence = 0
        last_diagnostic = None
        def invoke(*argv, identity=None, timeout=None):
            nonlocal diagnostic_sequence, last_diagnostic
            args=["docker","exec"]
            env=os.environ.copy()
            if identity:
                env[connection_environment_key]=connection(*identity)
                args+=["-e",connection_environment_key]
            runner_call = (len(argv)==6 and argv[0]=="dotnet" and argv[2]==command
                           and argv[3] in ("3","4","rollback") and str(argv[5]).isdecimal())
            observer_call = (stock2099 and len(argv)==6 and argv[:3]==
                             ("python3","scripts/incremental_p5_client.py","observe"))
            if runner_call:
                if stock_policy:
                    env["Linkage__V9Stock2097__Enabled"] = "true"
                    args += ["-e", "Linkage__V9Stock2097__Enabled"]
                diagnostic_sequence += 1
                require(not (folder/f"runner-diagnostic-{int(argv[5])}-{diagnostic_sequence}.jsonl").exists(),
                        "ENGINEERING_DIAGNOSTIC_SEQUENCE_REUSE")
                env["JORNADA_DIAGNOSTIC_SEQUENCE"] = str(diagnostic_sequence)
                args += ["-e","JORNADA_DIAGNOSTIC_SEQUENCE"]
                fault_cut = 2 if diagnostic_fault=="after-commit-before-receipt" else 1
                if diagnostic_fault is not None and int(argv[5])==fault_cut:
                    env["JORNADA_ENGINEERING_DIAGNOSTIC_FAULT"] = diagnostic_fault
                    args += ["-e","JORNADA_ENGINEERING_DIAGNOSTIC_FAULT"]
            began = time.monotonic()
            expired = False
            limit = timeout or (3600 if observer_call or runner_call and accepted_scale else 1200 if scale else 300)
            if cut_deadline is not None:
                limit = min(limit, cut_deadline - time.monotonic())
                require(limit > 0, "ACCEPTED_SCALE_CUT_LIMIT")
            try:
                r=subprocess.run([*args,app,*argv],capture_output=True,env=env,timeout=limit)
            except subprocess.TimeoutExpired as exc:
                if not runner_call and not observer_call:
                    raise
                expired = True
                r = subprocess.CompletedProcess(argv,-1,exc.stdout or b"",exc.stderr or b"")
            if runner_call:
                from lower38_runner_diagnostics import read_invocation as read_diagnostic
                ordinal=int(argv[5])
                diagnostic=read_diagnostic(folder/f"runner-diagnostic-{ordinal}-{diagnostic_sequence}.jsonl",
                    stage,3 if argv[3] == "3" else 4,ordinal,time.monotonic()-began,stock2099=stock2099,
                    failed=bool(r.returncode),timed_out=expired,sequence=diagnostic_sequence,max_cut=maximum_cut)
                last_diagnostic = diagnostic
                (root/f"diagnostic-{ordinal}-{diagnostic_sequence}.json").write_text(json.dumps(diagnostic))
                if on_diagnostic is not None:
                    try: on_diagnostic(diagnostic)
                    except Exception: print("ENGINEERING_DIAGNOSTIC_EXPORT_UNAVAILABLE",flush=True)
                if r.returncode:
                    print("ENGINEERING_CHILD_DIAGNOSTIC "+json.dumps(diagnostic,sort_keys=True),flush=True)
            if r.returncode:
                if observer_call:
                    from processor_failure_diagnostics import read as read_processor_failure
                    diagnostic = read_processor_failure(r.stderr, folder/"processor.log", stage, i,
                        elapsed_seconds=time.monotonic()-began,max_cut=maximum_cut)
                    from processor_runtime_diagnostics import capture as capture_runtime
                    diagnostic['runtimeState']=capture_runtime(sql,db,app,folder,delivery)
                    diagnostic.update(processTimedOut=expired, childExitCode=r.returncode
                        if type(r.returncode) is int and -255 <= r.returncode <= 255 else None)
                    (root/f"processor-failure-{i}.json").write_text(json.dumps(diagnostic))
                    if on_diagnostic is not None:
                        try: on_diagnostic(diagnostic)
                        except Exception: print("ENGINEERING_DIAGNOSTIC_EXPORT_UNAVAILABLE",flush=True)
                    print("ENGINEERING_PROCESSOR_DIAGNOSTIC "+json.dumps(diagnostic,sort_keys=True),flush=True)
                (folder/"error.private").write_bytes(r.stderr)
                (folder/"error.stdout.private").write_bytes(r.stdout)
                raise RuntimeError("ENGINEERING_CHILD_FAILED")
            return r.stdout.decode().strip()
        app=name+"-application"
        mounts=[(SOLUTION,SOLUTION,True),(SOLUTION.parent/"Produtos/ApoioSecretarias/apoio",SOLUTION.parent/"Produtos/ApoioSecretarias/apoio",True),
                (sdk,"/dotnet",True),(packages,"/transport",True),(selection,"/private/selection",True),(folder,"/private/round-2",False)]
        if stock_policy and hosted:
            # Mount only the two model areas, never the independent gabarito.
            mounts.extend([(custody/"selection", Path("/private/custody/selection"), True),
                           (custody/"stock2097", Path("/private/custody/stock2097"), True)])
            config.update(JORNADA_STOCK2097="true" if stock2097 else "false", GITHUB_ACTIONS="true", RUNNER_ENVIRONMENT="github-hosted",
                          JORNADA_P3_TARGET_ORDER="lower38-20k", JORNADA_V9_E2E_PRIVATE_ROOT="/private/custody")
        if accepted_scale:
            for key in ("JORNADA_E2E_ACCEPTED_2099","JORNADA_E2E_ACCEPTED_PROFILE_MODE","GITHUB_REPOSITORY",
                        "GITHUB_EVENT_NAME","GITHUB_REF","GITHUB_REF_PROTECTED","JORNADA_P3_TARGET_ORDER"):
                config[key] = os.environ[key]
        if stock2099:
            config.update(Linkage__V9Stock2097__Enabled="true",
                          Linkage__V9GoldRead2099__Enabled="true" if stage==4 else "false",
                          Linkage__V9Cpf2099__Enabled="true" if stage==4 else "false")
            if not accepted_scale:
                config["JORNADA_STOCK2099" if hosted else "JORNADA_ENGINEERING_STOCK2099"]="true"
        if chain:
            config["JORNADA_SCALE_CUTS"]=str(chain.maximum)
        if attribute_fusions:
            from scale_fusions import FusionHistory
            fusion = FusionHistory(cuts, maximum_cut//8 if accepted_scale else 4)
            config["JORNADA_FUSION_1931"]="1"
            if accepted_scale and os.environ.get("JORNADA_DECISION_PROFILE") in ("control","decades"):
                config["JORNADA_ANATOMY"]="1"
                from decision_archive1931 import observational, twins, project as project_decisions, archive
                archive_dir = custody.parent/"decisions-1931"
                archive_dir.mkdir(mode=0o700, exist_ok=bool(resume))
                if os.environ["JORNADA_DECISION_PROFILE"] == "decades":
                    fusion.twins = twins(custody/"fixture-v1/twins1931.txt", set(fusion.group))
                    observe_fdr = observational(os.environ)
        if combined_check or hosted:
            config["JORNADA_THRESHOLD_PARITY_AUDIT"]="1"
        if profile_input is not None:
            config["JORNADA_ENGINEERING_PRIVATE_RANKS"]="1"
        if not hosted and os.environ.get("JORNADA_ENGINEERING_SQL_AUDIT") == "1":
            config["JORNADA_ENGINEERING_SQL_AUDIT"]="1"
        if not hosted and os.environ.get("JORNADA_ENGINEERING_GOLD2099") in ("true","false"):
            config["Linkage__V9GoldRead2099__Enabled"] = os.environ["JORNADA_ENGINEERING_GOLD2099"]
        if not hosted:
            config["JORNADA_ENGINEERING_DIAGNOSTICS"] = os.environ.get("JORNADA_ENGINEERING_DIAGNOSTICS","1")
            require(config["JORNADA_ENGINEERING_DIAGNOSTICS"] in ("0","1"),"ENGINEERING_DIAGNOSTIC_SWITCH")
            stagebin = build/"Solution"/binary
            mounts.extend([(stagebin,SOLUTION/binary,True),(stagebin/"Jornada.Linkage.Runner.dll",SOLUTION/probe/"Jornada.Linkage.Runner.dll",True)])
            # Every runtime consumer sees the selected variant of the SQL writer.
            # Runner already mounts its full staged bin directory above.
            frozen = build/"EngineeringConsumers"
            if stock2099 or os.environ.get("JORNADA_ENGINEERING_GOLD2099") in ("true","false"):
                expected = json.loads((frozen/"pins.json").read_bytes())
                # No live-checkout per-file overlays in this mode. A rebuild of
                # the host must not replace an admitted control DLL mid-cut.
                mounts = [m for m in mounts if m[1] != SOLUTION/probe/"Jornada.Linkage.Runner.dll"]
                for destination in (probe,"src/Jornada.Api/bin/Release/net10.0","src/Jornada.Processor.Worker/bin/Release/net10.0"):
                    project=Path(destination).parts[-4]
                    directory=frozen/project
                    require({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.glob("*.dll")}==expected[project],
                            "ENGINEERING_CONSUMER_PIN_CHANGED")
                    mounts.append((directory,SOLUTION/destination,True))
            else:
                for destination in (probe,"src/Jornada.Api/bin/Release/net10.0",
                                    "src/Jornada.Processor.Worker/bin/Release/net10.0"):
                    mounts.append((stagebin/"Jornada.Operational.Sql.dll",
                                   SOLUTION/destination/"Jornada.Operational.Sql.dll",True))
        flags=[v for src,dst,ro in mounts for v in ("--mount",f"type=bind,src={src},dst={dst}"+(",readonly" if ro else ""))]
        app_labels = ["--label", "jornada.threshold-contrast=" + os.environ["GITHUB_RUN_ID"] + "-" + os.environ["GITHUB_RUN_ATTEMPT"]] if scale else []
        local["output"]("docker","run","-d","--name",app,*app_labels,"--network","container:"+sid,"--cap-drop","ALL",
                        "--security-opt","no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}",
                        *flags,"--tmpfs",f"{SOLUTION/'.local'}:ro,noexec,nosuid,nodev,size=4k",
                        *[v for k in config for v in ("-e",k)],"-w",str(SOLUTION),"--entrypoint","sleep",local["IMAGE"],"infinity",
                        env={**os.environ,**config})
        stack.callback(local["output"],"docker","rm","-fv",app)
        if not stock_policy:
            invoke("dotnet",binary+"/Jornada.Linkage.Runner.dll","--v9-dev-incremental-queue","install",identity=("sa",password))
        # The experimental installer below reuses V9DevDeliveryQueue.InstallAsync
        # and materializes only the derived winner in this fresh database.
        principals={}
        for user in ("eng_services","eng_runner","eng_operator"):
            secret=secrets.token_hex(32)+"!2q"
            if hosted:
                print("::add-mask::" + secret, flush=True)
            if resume:
                chain.restore_login(db,sql,user,secret)
            else:
                sql("master",f"CREATE LOGIN [{user}] WITH PASSWORD='{secret}'")
                sql(db,f"CREATE USER [{user}] FOR LOGIN [{user}]")
            principals[user]=(user,secret)
        publisher_sql=((SOLUTION/"database/dev/RunnerThresholdGrant.sql") if hosted else (build/"Solution/EngineeringGrant.sql")).read_text()
        injected_publisher_sha=None
        if policy_snapshot_fault:
            # Installer-only fault in this disposable test. The former trigger
            # fired before #runner_policy existed and could not arm the fault.
            marker="        -- Snapshot bytes and metadata are invariant per policy row"
            require(publisher_sql.count(marker)==1,"POLICY_FAULT_INSTALLER_CONTRACT")
            publisher_sql=publisher_sql.replace(marker,
                "        UPDATE #runner_policy SET snapshot_bytes=snapshot_bytes+0x20;\n"+marker)
            injected_publisher_sha=hashlib.sha256(publisher_sql.encode()).hexdigest()
        if not resume: sql(db,publisher_sql)
        if stock_policy:
            if hosted:
                if not resume: invoke("dotnet",probe+"/Jornada.Integration.Tests.dll","stock2097-install",
                       "/private/custody/stock2097",identity=("sa",password))
                derived_root=custody/"stock2097"
            else:
                invoke("dotnet",probe+"/Jornada.Integration.Tests.dll","stock2099-control-install",
                       "/private/selection",identity=("sa",password))
                derived_root=selection
            derivation = json.loads((derived_root/"derivation-receipt.json").read_bytes())
            require(derivation["parentSha256"] == winner_sha and derivation["fieldsChanged"] == ["UnpublishedTermPolicy"]
                    and derivation["refitted"] is False and derivation["testOpened"] is False
                    and derivation["scientificVerification"] == "NAO_AVALIADO", "STOCK2097_DERIVATION_RECEIPT")
            parent_name = winner.name
            winner_sha = derivation["winnerSha256"]
            winner = derived_root/(winner_sha+".operational.json")
            report = derived_root/"stock2097-configuration.json"
            report_sha = derivation["configurationSha256"]
            if accepted_scale:
                from e2e_accepted2099 import CHILD, CONFIGURATION
                require((winner_sha, report_sha) == (CHILD, CONFIGURATION), "ACCEPTED_SCALE_PINS")
            require(hashlib.sha256(winner.read_bytes()).hexdigest() == winner_sha
                    and hashlib.sha256(report.read_bytes()).hexdigest() == report_sha, "STOCK2097_DERIVED_BYTES")
            if winner != selection/winner.name:shutil.copyfile(winner, selection/winner.name)
            if report != selection/report.name:shutil.copyfile(report, selection/report.name)
            selected = dict(ArtifactPath="/private/selection/"+winner.name, WinnerSha256=winner_sha,
                            Stock2097=True, ParentArtifactPath="/private/selection/"+parent_name)
        if not resume:
            if stock2099:
                sql(db,(SOLUTION/"database/dev/CpfFirst2099.sql").read_text())
                if stage==4:sql(db,"ALTER ROLE cpf2099_reader ADD MEMBER eng_services;")
            sql(db,"ALTER ROLE runner_threshold_operator ADD MEMBER eng_operator; ALTER ROLE runner_threshold_consumer ADD MEMBER eng_runner;")
            for schema in ("ingestao","identidade","silver","gold","auditoria","serving","bronze","staging","catalogo","monitor"):
                for user in ("eng_services","eng_runner"):
                    sql(db,f"IF SCHEMA_ID('{schema}') IS NOT NULL GRANT SELECT,INSERT,UPDATE,DELETE ON SCHEMA::[{schema}] TO [{user}]")
        provisioned = ("auditoria.sp_calcular_fingerprint_modelo_linkage","identidade.sp_assegurar_origem_progressiva",
                     "identidade.sp_capturar_reavaliacao_cpf","identidade.sp_capturar_vigencia_cadastral_linkage",
                     "identidade.sp_incluir_referencias_anteriores_cpf","identidade.sp_publicar_reavaliacao_cpf",
                     "identidade.sp_publicar_resolucao_progressiva_linkage_lote","identidade.sp_recompor_gold_linkage_lote",
                     "identidade.sp_recompor_gold_pessoa","identidade.sp_registrar_plano_composicao",
                     "identidade.sp_registrar_transicoes_linkage_run","identidade.sp_reservar_cpf_ancora",
                     "identidade.sp_reservar_uuid_composicao","identidade.sp_verificar_reancoragem_cpf","ingestao.sp_recalcular_entrega")
        if not resume:
            for proc in provisioned:
                sql(db,f"GRANT EXECUTE ON OBJECT::{proc} TO eng_runner,eng_services")
            sql(db,"GRANT SELECT ON OBJECT::controle.credencial_api TO eng_services; GRANT SELECT,INSERT ON OBJECT::controle.api_evento TO eng_services; GRANT VIEW DEFINITION TO eng_services; GRANT SELECT ON SCHEMA::ref TO eng_services,eng_runner; GRANT SELECT,INSERT,UPDATE ON SCHEMA::qualidade TO eng_services;")
        conflict_queue = "qualidade.sp_registrar_conflitos_linkage_publicados"
        if not resume: sql(db, "GRANT EXECUTE ON OBJECT::qualidade.sp_registrar_conflitos_linkage_publicados TO eng_runner")
        # Audit the effective principal before any delivery. Procedures called
        # inside a module under ownership chaining need no direct consumer grant.
        procedures = (*provisioned, conflict_queue, "runner_dev.check_threshold_grant",
                      "runner_dev.publish_thresholds", "sys.sp_getapplock", "sys.sp_releaseapplock")
        checks = [(p,"OBJECT","EXECUTE",1) for p in procedures]
        checks += [(p,"OBJECT","EXECUTE",0) for p in ("runner_dev.issue_threshold_grant",
                   "runner_dev.revoke_threshold_grant","runner_dev.consume_threshold_grant")]
        checks += [("qualidade","SCHEMA","EXECUTE",0),("qualidade","SCHEMA","ALTER",0),
                   ("identidade.linkage_resultado","OBJECT","ALTER",0),("runner_dev.threshold_grant","OBJECT","UPDATE",0)]
        if stock_policy:
            checks += [(p,"OBJECT","EXECUTE",1) for p in ("runner_dev.publish_stock2097", "runner_dev.validate_stock2097_proposals")]
            checks += [(p,"OBJECT","EXECUTE",0) for p in ("runner_dev.issue_stock2097_grant", "runner_dev.register_stock2097_model")]
            checks += [("runner_dev.stock2097_model","OBJECT","UPDATE",0)]
        values = ",".join(f"('{obj}','{kind}','{perm}',{expected})" for obj,kind,perm,expected in checks)
        audit = sql(db,f"""EXECUTE AS USER='eng_runner';
            SELECT CONCAT(obj,'/',perm) FROM (VALUES {values}) AS c(obj,kind,perm,expected)
            WHERE COALESCE(HAS_PERMS_BY_NAME(obj,kind,perm),-1)<>expected;
            IF IS_ROLEMEMBER('db_owner')<>0 OR HAS_PERMS_BY_NAME(DB_NAME(),'DATABASE','CONTROL')<>0
                SELECT 'ADMIN_ROLE'; REVERT;""")
        require(not audit, "ENGINEERING_PERMISSION_INVENTORY " + audit)
        if profile_input is not None:
            import sql_profile,sql_layout
            (root/"physical-layout-setup.json").write_text(json.dumps(sql_layout.apply(sql,db,attempt,profile_layout)))
            sql_profile.install(sql,db,attempt)
            if engineering_load_profile:
                # Validate the diagnostics against the disposable schema before
                # any delivery; no fabricated model, publication or grant.
                before=sql_profile.load_counters(sql,db)
                sql_profile.costly_statements(sql,db)
                (root/"engineering-preflight.json").write_text(json.dumps(before))
        if accepted_scale:
            # As in the accepted E2E profile, the Processor owns its heartbeat.
            sql(db,"GRANT SELECT,INSERT,UPDATE ON OBJECT::controle.runtime_componente TO eng_services;")
            from accepted_scale_metrics import CutResources
        print(f"stage={stage} permissionChecks={len(checks)} missing=0",flush=True)
        # Start ordinary receiver and Processor only, after administrative installation.
        services=principals["eng_services"]
        script="from incremental_p5_client import services; services(install=False)"
        env={**os.environ,connection_environment_key:connection(*services),"PYTHONPATH":str(SOLUTION/"scripts")}
        subprocess.run(["docker","exec","-d","-e",connection_environment_key,"-e","PYTHONPATH",app,"python3","-c",script],env=env,check=True)
        def ready():
            if (folder/"ready").exists():
                return True
            if (folder/"api.log").exists() and not invoke("sh","-c","ps -eo comm | grep -m1 dotnet || true"):
                raise RuntimeError("ENGINEERING_SERVICES_EXIT")
            return False
        local["wait"](ready,90)
        if positive_rollback:
            require(stage == 4 and not controls, "POSITIVE_ROLLBACK_SCOPE")
            # The last queue write occurs inside the canonical publication transaction.
            # Only an actual persisted lower creation can trip this test-only fault.
            if publication_sql_failure:
                # Fail inside the instrumented batch, after its semantic ledger
                # and before its end marker. This is a disposable installer fault,
                # never an additional permission or a runtime feature.
                sql(db,"""GO
                CREATE TRIGGER identidade.eng_positive_rollback ON identidade.linkage_run AFTER UPDATE AS
                BEGIN
                    IF EXISTS(SELECT 1 FROM inserted h JOIN deleted old ON old.linkage_run_id=h.linkage_run_id
                       JOIN identidade.linkage_resultado r ON r.linkage_run_id=h.linkage_run_id
                       WHERE h.status='PUBLICADO' AND old.status<>'PUBLICADO'
                         AND r.motivo_publicacao='NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO'
                         AND r.resultado_publicacao='NOVA_IDENTIDADE' AND r.motivo='ABAIXO_T_LINKAGE'
                         AND EXISTS(SELECT 1 FROM identidade.linkage_transicao_semantica t
                             WHERE t.linkage_run_id=h.linkage_run_id AND t.pessoa_observacao_id=r.pessoa_observacao_id))
                       THROW 53005,'ENGINEERING_POSITIVE_BEFORE_COMMIT',1;
                END""")
            else:
                sql(db,"""GO
                CREATE TRIGGER ingestao.eng_positive_rollback ON ingestao.v9_fila_entrega AFTER UPDATE AS
                BEGIN
                    IF EXISTS(SELECT 1 FROM inserted q JOIN identidade.linkage_resultado r ON r.linkage_run_id=q.run_id
                       JOIN gold.pessoa g ON g.pessoa_uuid=r.pessoa_uuid_publicado
                       JOIN serving.v_pessoa s ON s.pessoa_uuid=g.pessoa_uuid
                       WHERE r.motivo_publicacao='NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO'
                       AND r.resultado_publicacao='NOVA_IDENTIDADE' AND r.motivo='ABAIXO_T_LINKAGE'
                       AND EXISTS(SELECT 1 FROM identidade.linkage_transicao_semantica t
                           WHERE t.linkage_run_id=q.run_id AND t.pessoa_observacao_id=r.pessoa_observacao_id AND t.linkage_run_id=r.linkage_run_id))
                       THROW 53005,'ENGINEERING_POSITIVE_BEFORE_COMMIT',1;
                END""")
        creations = 0
        if scale or combined_check:
            from incremental_threshold_stock import StockHistory
            history = StockHistory(cuts, stock2097=stock_policy)
        cut_durations = budget_history if scale and budget_history is not None else []
        clocks, names = {}, {}
        repeat = runpy.run_path("scripts/v9-incremental-repeat.py")
        if resume:
            creations, clocks, names, cut_durations = chain.reload(history, fusion, repeat, sql, db)
        def issue_grant():
            op,secret=principals["eng_operator"]
            issue=f"SET NOCOUNT ON; DECLARE @g uniqueidentifier,@e datetime2=DATEADD(minute,{30 if scale else 10},SYSUTCDATETIME()); EXEC runner_dev.issue_threshold_grant '{attempt}',0x{report_sha},@e,@g OUTPUT; SELECT @g;"
            if stock_policy:
                issue = issue.replace("runner_dev.issue_threshold_grant", "runner_dev.issue_stock2097_grant")
                issue = issue.replace(f"'{attempt}',0x{report_sha}", f"'{attempt}',0x{winner_sha},0x{report_sha}")
            out=subprocess.run(["docker","exec","-i","-e","SQLCMDPASSWORD",sid,"/opt/mssql-tools18/bin/sqlcmd","-S","tcp:127.0.0.1,1433","-C","-b","-U",op,"-d",db,"-h","-1","-W"],input=issue,text=True,capture_output=True,env={**os.environ,"SQLCMDPASSWORD":secret},check=True)
            grant=str(uuid.UUID(out.stdout.strip()))
            replacement=selection/"selection.next.json"
            replacement.write_text(json.dumps(dict(selected,CalibratorThresholdsPath=report.name,RunnerThresholdGrant=grant)))
            replacement.replace(selection/"selection.json")
            return grant
        for cut in (cuts[chain.previous:chain.last] if chain else cuts):
            if hosted:
                require(time.monotonic()-float(os.environ["JORNADA_P5_START"]) < (315 if scale and stock2099 else 219 if scale else 65)*60,"THRESHOLD_CLOSURE_WINDOW")
            if chain:
                chain.admit(cut_durations)
            elif scale:
                from lower38_job_budget import admit_cut
                require(admit_cut(float(os.environ["JORNADA_P5_START"]),time.monotonic(),cut_durations,330 if stock2099 else 234),
                        "CONTRAST_SAFE_CLOSURE")
            from incremental_processor_timing import CutTiming
            cut_timer = CutTiming()
            cut_started = cut_timer.start
            i=cut["ordinal"]
            quality = None
            public_row = None
            def phase(name):
                cut_timer.enter(name)
                window = cut_timer.receipt()
                print(f"stage={stage} cut={i} phase={name} elapsedSeconds={window['cutSeconds']:.6f}",flush=True)
                if on_phase is not None:
                    on_phase(i,name,window)
            if accepted_scale:
                cut_resources = CutResources(disposable_sql, db, root)
                stack.callback(cut_resources.close)
                cut_resources.start()
                cut_deadline = cut_started + 3600
            if stock2099:
                phase("authorization")
                grant=issue_grant()
                invoke("dotnet",probe+"/Jornada.Integration.Tests.dll","stock2099-index",identity=principals["eng_runner"])
            engineering_index_sql="""
                SELECT CONVERT(varchar(64),HASHBYTES('SHA2_256',CONCAT(
                  (SELECT * FROM identidade.blocking_chave_v9 ORDER BY blocking_chave_id FOR JSON PATH,INCLUDE_NULL_VALUES),N'|',
                  (SELECT * FROM identidade.blocking_chave_v9_cobertura
                   ORDER BY normalizacao_versao,projection_schema_version,projection_fingerprint_sha256 FOR JSON PATH,INCLUDE_NULL_VALUES))),2);
                """
            engineering_index_before=sql(db,engineering_index_sql) if stock2099 and profile_input is not None else None
            phase("http")
            sql_before = sql_profile.snapshot(sql,db) if profile_input is not None else None
            waits_before = sql_profile.wait_snapshot(sql,db) if profile_input is not None else None
            delivery=uuid.UUID(invoke("python3","scripts/incremental_p5_client.py","submit",str(i),cut["manager"],cut["file"],cut["sha"]))
            http_finished = time.monotonic()
            phase("processor")
            client_observation = json.loads(invoke("python3","scripts/incremental_p5_client.py","observe",cut["manager"],str(delivery),str(time.monotonic_ns())))
            processor_observed = time.monotonic()
            engineering_index_after=sql(db,engineering_index_sql) if engineering_index_before is not None else None
            require(engineering_index_before==engineering_index_after,"CPF2099_PACKAGE_INDEX_CHANGED")
            phase("processor-diagnostics")
            from incremental_processor_timing import post_commit_events, read_lot_times, cut_measurements, verify_receipt
            if stock2099:
                from incremental_processor_timing import collect_committed_measurements
                def read_processor_lines():
                    with (folder/"processor.log").open() as log:
                        return log.readlines()
                processor_internal = collect_committed_measurements(lambda query:sql(db,query).splitlines(),
                    read_processor_lines,str(delivery),*client_observation)
            else:
                with (folder/"processor.log").open() as log:
                    events = post_commit_events(log,str(delivery))
                lot_times, query_interval = read_lot_times(lambda query:sql(db,query).splitlines(),str(delivery))
                processor_internal = cut_measurements(lot_times,events,*client_observation,query_interval)
            verify_receipt(processor_internal)
            if attribute_fusions:
                invoke("dotnet",probe+"/Jornada.Integration.Tests.dll","fusion1931-cpf",str(delivery),str(i),identity=("sa",password))
            sql_processor = sql_profile.snapshot(sql,db) if profile_input is not None else None
            waits_processor = sql_profile.wait_snapshot(sql,db) if profile_input is not None else None
            phase("authorization")
            if stage==4 and not accepted_scale:
                require(hashlib.sha256((prior/"packages"/cut["file"]).read_bytes()).hexdigest()==cut["sha"], "INPUT_PARITY")
            if authorized and not stock2099:grant=issue_grant()
            if controls:
                require(stage == 4 and i == 1, "CONTROL_SCOPE")
                def must_fail(mode, expected):
                    try:
                        invoke("dotnet",probe+"/Jornada.Integration.Tests.dll",command,mode,
                               str(delivery),str(i),identity=principals["eng_runner"])
                    except RuntimeError:
                        require(expected in (folder/"error.private").read_text(errors="replace"),"CONTROL_REASON")
                        return
                    raise ValueError("CONTROL_ACCEPTED")
                must_fail("rollback","ENGINEERING_INJECT_BEFORE_COMMIT")
                require(sql(db,f"""SELECT COUNT(*) FROM runner_dev.threshold_grant WHERE grant_id='{grant}'
                    AND consumed_at IS NULL AND run_id IS NULL AND NOT EXISTS(SELECT 1 FROM identidade.linkage_transicao_semantica)
                    AND NOT EXISTS(SELECT 1 FROM identidade.linkage_resultado WHERE publicado_em IS NOT NULL)
                    AND EXISTS(SELECT 1 FROM ingestao.v9_fila_cursor WHERE concluido=0 AND admitido=1)""")=="1","ROLLBACK")
                sql(db,"EXEC identidade.sp_conferir_vinculo_vigente;")
                def operator_command(statement):
                    return subprocess.run(["docker","exec","-i","-e","SQLCMDPASSWORD",sid,"/opt/mssql-tools18/bin/sqlcmd",
                        "-S","tcp:127.0.0.1,1433","-C","-b","-U",op,"-d",db,"-h","-1","-W"],
                        input=statement,text=True,capture_output=True,env={**os.environ,"SQLCMDPASSWORD":secret},check=True).stdout.strip()
                operator_command(f"EXEC runner_dev.revoke_threshold_grant '{grant}';")
                must_fail("4","RUNNER_V9_THRESHOLD_GRANT_UNAVAILABLE")
                require(sql(db,f"SELECT COUNT(*) FROM runner_dev.threshold_grant WHERE grant_id='{grant}' AND revoked_at IS NOT NULL AND revoked_by='eng_operator' AND consumed_at IS NULL")=="1","REVOCATION")
                grant=str(uuid.UUID(operator_command(issue)))
                (selection/"selection.json").write_text(json.dumps(dict(selected,CalibratorThresholdsPath=report.name,RunnerThresholdGrant=grant)))
            phase("runner")
            try:
                invoke("dotnet",probe+"/Jornada.Integration.Tests.dll",command,str(run_stage),str(delivery),str(i),identity=principals["eng_runner"])
            except RuntimeError:
                # Separate the committed scoring batch from the rolled-back publication.
                error = (folder/"error.private").read_text(errors="replace")
                if diagnostic_fault is not None:
                    observed=json.loads(sql(db,f"""
                        SET LOCK_TIMEOUT 2000;
                        SELECT
                          (SELECT COUNT(*) FROM identidade.linkage_run WHERE correlation_id='{delivery}' AND status='PUBLICADO') publishedRuns,
                          (SELECT COUNT(*) FROM identidade.linkage_transicao_semantica t JOIN identidade.linkage_run h
                             ON h.linkage_run_id=t.linkage_run_id WHERE h.correlation_id='{delivery}') ledgerRows,
                          (SELECT COUNT(*) FROM runner_dev.threshold_grant q JOIN identidade.linkage_run h ON h.linkage_run_id=q.run_id
                             WHERE h.correlation_id='{delivery}' AND q.consumed_at IS NOT NULL) consumedGrants,
                          (SELECT COUNT(*) FROM ingestao.v9_fila_entrega WHERE entrega_id='{delivery}' AND publicado_em IS NOT NULL) queuePublished,
                          (SELECT COUNT(*) FROM identidade.linkage_resultado r JOIN identidade.linkage_run h ON h.linkage_run_id=r.linkage_run_id
                             WHERE h.correlation_id='{delivery}' AND r.resultado_publicacao='NOVA_IDENTIDADE'
                             AND r.motivo_publicacao='NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO') lowerPublications
                        FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;
                        """))
                    expected={"sql-timeout":("SQL_TIMEOUT",-2),"sql-error":("SQL_ERROR",52982),
                              "cancel":("CANCELLED",None),"child-exit":("CHILD_FAILED",None),
                              "after-commit-before-receipt":("GUARD_REJECTED",None)}[diagnostic_fault]
                    require(last_diagnostic is not None and last_diagnostic["status"]=="OBSERVED"
                            and (last_diagnostic["code"],last_diagnostic["sqlNumber"])==expected,
                            "ENGINEERING_DIAGNOSTIC_CONTROL")
                    if diagnostic_fault=="after-commit-before-receipt":
                        require(observed["publishedRuns"]==observed["consumedGrants"]==observed["queuePublished"]==1
                                and observed["ledgerRows"]>0 and observed["lowerPublications"]>0
                                and last_diagnostic["transaction"]=="COMMIT_CONFIRMADO"
                                and not (folder/f"threshold-{i}.json").exists(),"ENGINEERING_COMMIT_WITHOUT_RECEIPT")
                        sql(db,"EXEC identidade.sp_conferir_vinculo_vigente;")
                        require(sql(db,"""SELECT COUNT(*) FROM gold.pessoa g FULL JOIN serving.v_pessoa s
                            ON s.pessoa_uuid=g.pessoa_uuid WHERE g.pessoa_uuid IS NULL OR s.pessoa_uuid IS NULL
                            OR g.estado_identidade<>s.estado_identidade""")=="0","SERVING")
                    else:
                        require(all(v==0 for v in observed.values()) and last_diagnostic["transaction"]=="INDETERMINADO",
                                "ENGINEERING_DIAGNOSTIC_NO_PUBLICATION")
                    (root/"fault-control.json").write_text(json.dumps(dict(scope="ENGINEERING_B_SYNTHETIC_FAILURE_NOT_HISTORICAL_CAUSE",
                        fault=diagnostic_fault,stage=stage,cut=i,verified=True,diagnostic=last_diagnostic,observed=observed)))
                    print("ENGINEERING_DIAGNOSTIC_FAULT_CONTROL_PASS "+diagnostic_fault,flush=True)
                    return
                if policy_snapshot_fault and last_diagnostic is not None and last_diagnostic.get("sqlNumber")==51830:
                    require(last_diagnostic["transaction"]=="ROLLBACK_CONFIRMADO","POLICY_ROLLBACK_DIAGNOSTIC")
                    require(sql(db,f"""SELECT COUNT(*) FROM runner_dev.threshold_grant WHERE grant_id='{grant}'
                       AND consumed_at IS NULL AND run_id IS NULL
                       AND EXISTS(SELECT 1 FROM ingestao.v9_fila_entrega WHERE entrega_id='{delivery}' AND run_id IS NULL)
                       AND EXISTS(SELECT 1 FROM ingestao.v9_fila_cursor WHERE concluido={i-1})
                       AND NOT EXISTS(SELECT 1 FROM identidade.linkage_run h JOIN identidade.linkage_resultado r
                         ON r.linkage_run_id=h.linkage_run_id WHERE h.correlation_id='{delivery}' AND r.publicado_em IS NOT NULL)
                       AND NOT EXISTS(SELECT 1 FROM identidade.linkage_run h JOIN identidade.linkage_transicao_semantica t
                         ON t.linkage_run_id=h.linkage_run_id WHERE h.correlation_id='{delivery}')""")=="1","POLICY_GUARD_ROLLBACK")
                    sql(db,"EXEC identidade.sp_conferir_vinculo_vigente;")
                    (root/"policy-fault.json").write_text(json.dumps(dict(verified=True,cut=i,sqlNumber=51830,
                        transaction="ROLLBACK_CONFIRMADO",grantConsumed=False,ledgerCommitted=False,diagnostic=last_diagnostic,
                        injectedPublisherSha256=injected_publisher_sha,injection="LOCAL_INSTALLER_POLICY_SNAPSHOT_BYTES")))
                    print("POLICY_GUARD_ROLLBACK_PASS",flush=True)
                    return
                if positive_rollback and "ENGINEERING_POSITIVE_BEFORE_COMMIT" in error:
                    require(sql(db,f"""SELECT COUNT(*) FROM runner_dev.threshold_grant WHERE grant_id='{grant}'
                        AND consumed_at IS NULL AND run_id IS NULL
                        AND EXISTS(SELECT 1 FROM ingestao.v9_fila_entrega WHERE entrega_id='{delivery}' AND run_id IS NULL)
                        AND EXISTS(SELECT 1 FROM ingestao.v9_fila_cursor WHERE concluido={i-1})
                        AND NOT EXISTS(SELECT 1 FROM identidade.linkage_run h
                            JOIN identidade.linkage_resultado r ON h.linkage_run_id=r.linkage_run_id
                            WHERE h.correlation_id='{delivery}' AND r.publicado_em IS NOT NULL)
                        AND NOT EXISTS(SELECT 1 FROM identidade.linkage_run h
                            JOIN identidade.linkage_transicao_semantica t ON h.linkage_run_id=t.linkage_run_id
                            WHERE h.correlation_id='{delivery}')""")=="1","POSITIVE_ROLLBACK")
                    sql(db,"EXEC identidade.sp_conferir_vinculo_vigente;")
                    print(f"POSITIVE_ROLLBACK_PASS cut={i}",flush=True)
                    return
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
            phase("publication-validation")
            sql_runner = sql_profile.snapshot(sql,db) if profile_input is not None else None
            waits_runner = sql_profile.wait_snapshot(sql,db) if profile_input is not None else None
            receipt = json.loads((folder/f"threshold-{i}.json").read_bytes())
            run = uuid.UUID(receipt["result"]["RunId"])
            require(sql(db,repeat["receipt_query"](i,str(delivery),cut["sha"].upper(),winner_sha))=="1","QUEUE_INDEX_RECEIPT")
            sql(db,"EXEC identidade.sp_conferir_vinculo_vigente;")
            require(sql(db,"SELECT COUNT(*) FROM gold.pessoa g FULL JOIN serving.v_pessoa s ON s.pessoa_uuid=g.pessoa_uuid WHERE g.pessoa_uuid IS NULL OR s.pessoa_uuid IS NULL OR g.estado_identidade<>s.estado_identidade")=="0","SERVING")
            if authorized:
                require(str(uuid.UUID(receipt["grant"]))==grant, "GRANT_RECEIPT")
                require(sql(db,f"SELECT COUNT(*) FROM runner_dev.threshold_grant WHERE grant_id='{grant}' AND attempt='{attempt}' AND run_id='{run}' AND configuration=0x{report_sha} AND winner=0x{winner_sha} AND issued_by='eng_operator' AND consumed_at IS NOT NULL AND revoked_at IS NULL")=="1","GRANT_CONSUMPTION")
                creation_reasons = "'NOVA_IDENTIDADE_ESTOQUE_2097_ISOLADO','NOVA_IDENTIDADE_ESTOQUE_2097_GRUPO_COESO'" if stock_policy else "'NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO'"
                lower = int(sql(db,f"SELECT COUNT(*) FROM identidade.linkage_resultado WHERE linkage_run_id='{run}' AND motivo_publicacao IN({creation_reasons})"))
                matched = int(sql(db,f"""SELECT COUNT(*) FROM identidade.linkage_resultado r
                    JOIN gold.pessoa g ON g.pessoa_uuid=r.pessoa_uuid_publicado JOIN serving.v_pessoa s ON s.pessoa_uuid=g.pessoa_uuid
                    WHERE r.linkage_run_id='{run}' AND r.motivo_publicacao IN({creation_reasons})
                    AND {"r.motivo IN('ABAIXO_T_LINKAGE','V9_R1_INDEFINIDO_SEM_INDICIO','V9_R1_INDEFINIDO_CANDIDATO_FRACO')" if stock_policy else "r.motivo='ABAIXO_T_LINKAGE'"} AND r.resultado_publicacao='NOVA_IDENTIDADE'
                    AND EXISTS(SELECT 1 FROM identidade.linkage_transicao_semantica t WHERE t.pessoa_observacao_id=r.pessoa_observacao_id AND t.linkage_run_id=r.linkage_run_id)"""))
                require(matched==lower,"LOWER_PUBLICATION")
                creations += lower
            if hosted or combined_check:
                # Cross-check individual witnesses with publication in the same run.
                if authorized:
                    eligible = {r["ObservationId"] for r in receipt["observations"]
                                if r["Region"]=="ELEGIVEL_NOVA_IDENTIDADE" and r["Raw"]==r["Translated"]
                                and r["CompleteEvidence"] and not r["CpfReview"] and not r["IdentifiedBlockingLoss"]}
                    if stock_policy:
                        eligible = {p["id"] for p in receipt["stockProposals"]}
                    published = sql(db,f"""SELECT pessoa_observacao_id FROM identidade.linkage_resultado
                        WHERE linkage_run_id='{run}' AND motivo_publicacao IN({creation_reasons})""")
                    require({int(x) for x in published.split()} <= eligible,"LOWER_ELIGIBILITY")
                # Persist only anonymous digests and counters outside SQL custody.
                from incremental_rank_diagnostic import labels
                from incremental_p5_corpus import aggregate_digest
                phase("snapshot")
                rows = repeat["snapshot"](attempt, read_json=lambda query: sql(db,query,json_rows=True))
                phase("canonicalization")
                names.update(labels(rows))
                repeat["temporal_state"](rows,clocks,i)
                def normalized(dataset):
                    values = [{k: names[v.lower()] if k.endswith("Uuid") and v is not None else v
                               for k,v in row.items()} for row in rows[dataset]]
                    return aggregate_digest(sorted(aggregate_digest(v) for v in values))
                state = {k:normalized(k) for k in ("versions","origins","gold","facts","index")}
                if profile_input is not None:
                    from decimal import Decimal
                    detailed = json.loads((folder/f"threshold-{i}.json").read_bytes(), parse_float=Decimal)
                    canonical = []
                    from collections import defaultdict
                    ranks_by_source=defaultdict(list)
                    for rank in detailed.get("rankWitnesses",[]): ranks_by_source[rank["Source"]].append(rank)
                    members_by_group=defaultdict(list)
                    for observation_id,group_uuid in detailed.get("groupWitnesses",{}).items():
                        members_by_group[group_uuid].append(int(observation_id))
                    fields = ("CandidatePeople","SecureRecords","ComparedRecords","ScoreableRecords","PeopleWithoutScoreableEvidence")
                    for observation in detailed["observations"]:
                        item = {key:observation[key] for key in ("ObservationId","Region","CompleteEvidence","IdentifiedBlockingLoss","CpfReview")}
                        item["Census"] = {key:observation["Census"][key] for key in fields}
                        own = ranks_by_source[observation["ObservationId"]]
                        item["RankWitnesses"] = sorted([dict(rank,Person=names[rank["Person"].lower()]) for rank in own],key=lambda rank:rank["Person"])
                        ranked = sorted(sorted([rank for rank in own if rank["LogOdds"] is not None],
                            key=lambda rank:rank["Person"].lower()),key=lambda rank:rank["LogOdds"],reverse=True)
                        pair=[rank["Person"].lower() for rank in ranked[:2]]
                        pair += [None]*(2-len(pair))
                        raw_pair=[observation["Raw"][field].lower() if observation["Raw"][field] is not None else None
                                  for field in ("MelhorCandidatoUuid","SegundoCandidatoUuid")]
                        item["RawRankAligned"] = pair==raw_pair
                        group_id=detailed.get("groupWitnesses",{}).get(str(observation["ObservationId"]))
                        item["GroupMembers"] = sorted(members_by_group[group_id])
                        for kind in ("Raw","Translated"):
                            item[kind] = dict(observation[kind])
                            for field in ("PessoaUuidResolvido","MelhorCandidatoUuid","SegundoCandidatoUuid"):
                                value = item[kind][field]
                                if value is not None:
                                    require(value.lower() in names,"ENGINEERING_DECISION_UUID_UNMAPPED")
                                    item[kind][field] = names[value.lower()]
                        canonical.append(item)
                    encoded = json.dumps(canonical,sort_keys=True,separators=(",",":"),
                        default=lambda value: format(value,"f") if isinstance(value,Decimal) else value)
                    (root/f"decisions-{i}.private.json").write_text(encoded)
                if scale or combined_check:
                    from incremental_threshold_stock import stock_quality, phase_intervals
                    phase("quality")
                    quality = stock_quality(cuts[:i], rows)
                    quality["sourceVersions"] = history.observe(i, rows)
                    if stock_policy:
                        from stock2097_receipts import summarize
                        published_rows = sql(db,f"""SELECT (SELECT r.pessoa_observacao_id AS id,
                            REPLACE(r.motivo_publicacao,'NOVA_IDENTIDADE_','') AS kind
                            FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
                            FROM identidade.linkage_resultado r WHERE r.linkage_run_id='{run}'
                            AND r.motivo_publicacao IN({creation_reasons}) AND r.resultado_publicacao='NOVA_IDENTIDADE'""", json_rows=True)
                        actual = [json.loads(line) for line in published_rows.splitlines() if line.strip()]
                        require(len({r["id"] for r in actual}) == len(actual) == lower, "STOCK2097_SQL_RECEIPT_BALANCE")
                        quality["stock2097"] = summarize(receipt, {r["id"]:r["kind"] for r in actual},
                            derivation["CandidateGrouping"]["MaximumObservationsPerIdentity"])
                    if stock2099 or os.environ.get("JORNADA_STOCK2097") == "true":
                        from collections import Counter
                        from stock2097_split_bases import CPF_PRESENCE_SQL, split_bases
                        presence = CPF_PRESENCE_SQL
                        if attribute_fusions:
                            presence = presence.replace("p.versao_interna versao,", "p.versao_interna versao,p.pessoa_observacao_id probeId,")
                        cpf_rows = [json.loads(line) for line in sql(db,presence,json_rows=True).splitlines() if line.strip()]
                        quality["stock2097SplitBases"] = split_bases(cuts[:i],rows,cpf_rows)
                        require(quality["stock2097SplitBases"]["splitBases"]==quality["versionPairs"]["splitBases"],
                                "STOCK2097_SPLIT_INDEPENDENT_BALANCE")
                        quality["rawReasons"] = dict(Counter(r["Raw"]["Motivo"] or "RESOLVIDO" for r in receipt["observations"]))
                        quality["r1Reasons"] = dict(Counter(r["Translated"]["Motivo"] or "RESOLVIDO" for r in receipt["observations"]))
                        quality["originStates"] = dict(Counter(r["estado"] for r in rows["origins"]))
                        pairs = quality["versionPairs"]
                        quality["pairSafety"] = dict(numerator=pairs["fp"], denominator=pairs["predictedPairs"],
                            threshold="0.01", unit="SOURCE_VERSION_PAIRS", confidenceCertification=False,
                            status="NAO_CALCULAVEL" if pairs["predictedPairs"] == 0 else
                                "PASS" if 100*pairs["fp"] <= pairs["predictedPairs"] else "FAIL")
                        if observe_fdr:
                            quality["pairSafety"]["enforcement"] = "OBSERVATIONAL_1931"
                    if stock2099:
                        from decimal import Decimal
                        from stock2099_receipts import summarize as cpf_summary
                        invoke("dotnet",probe+"/Jornada.Integration.Tests.dll","stock2099-export",str(delivery),str(i),identity=("sa",password))
                        private_cpf=json.loads((folder/f"cpf2099-{i}.json").read_bytes(),parse_float=Decimal)
                        require(private_cpf["cut"]==i and private_cpf["delivery"]==str(delivery)
                                and private_cpf["attempt"]==str(attempt),"CPF2099_CUT_BINDING")
                        quality["cpf2099"]=cpf_summary(private_cpf,cuts[:i],winner_sha,report_sha,stage==4,
                            json.loads(report.read_bytes())["parameters"]["upper"], audit_best=accepted_scale)

                        if attribute_fusions:
                            side=json.loads((folder/f"fusion-cpf-{i}.json").read_bytes())
                            require(side["attempt"]==str(attempt) and side["delivery"]==str(delivery)
                                    and side["cut"]==i,"FUSION1931_CUT")
                            quality["fusion1931"]=fusion.observe(i,rows,cpf_rows,receipt,private_cpf,side["rows"],quality)
                            if config.get("JORNADA_ANATOMY") == "1":
                                from decision_aggregate1931 import aggregate
                                header = json.loads((custody.parent/"accepted-40k.json").read_bytes())
                                quality["decision1931"]=aggregate(fusion,cpf_rows,receipt,private_cpf,side,
                                    g4=header["experiment1931"]["arm"] in ("G4","G4C"))
                                data = project_decisions(header,fusion,cpf_rows,receipt,private_cpf,side,rows)
                                quality["decisionArchive"] = archive(archive_dir,data,quality["decision1931"])
                                if data.get("g4c"):
                                    from g4c1931 import creations as g4c_creations
                                    quality["g4c1931"] = g4c_creations(data)
                                del data
                    if stock2099 and profile_input is not None:
                        quality['engineeringIndexPackageInvariant']=dict(before=engineering_index_before,after=engineering_index_after,
                            unchanged=engineering_index_before==engineering_index_after,scope='INDEX_AND_COVERAGE_FROM_BEFORE_HTTP_THROUGH_PROCESSOR_COMMIT_BEFORE_RUNNER')
                    if stock2099 and profile_input is not None and i in (1,9):
                        from processor_runtime_diagnostics import capture as capture_runtime
                        quality['engineeringWorkerDiagnostics']=capture_runtime(sql,db,app,folder,delivery)
                    if stock2099:
                        seconds=processor_observed-http_finished
                        quality['processorObserverLimitSeconds']=3600
                        quality['processorPerformanceOver1200Seconds']=seconds>1200
                        if seconds>1200:
                            print('STOCK2099_PROCESSOR_OVER_1200S '+json.dumps(dict(arm=stage,cut=i,seconds=seconds)),flush=True)
                    quality["processorInternal"] = processor_internal
                    if profile_input is not None:
                        quality["candidateReadAuditObservations"] = receipt.get("candidateReadAuditObservations",0)
                        quality["sqlProfile"] = dict(
                            httpProcessor=sql_profile.observed_difference(sql,db,sql_before,sql_processor),
                            runner=sql_profile.observed_difference(sql,db,sql_processor,sql_runner),
                            httpProcessorWaits=sql_profile.wait_difference(waits_before,waits_processor),
                            runnerWaits=sql_profile.wait_difference(waits_processor,waits_runner))
                    fields = ("CandidatePeople","SecureRecords","ComparedRecords","ScoreableRecords","PeopleWithoutScoreableEvidence")
                    quality["census"] = {key:sum(row["Census"][key] for row in receipt["observations"]) for key in fields}
                    quality["observerMilliseconds"] = receipt["observerMilliseconds"]
                    quality["historicalTimingWindowSeconds"] = time.monotonic()-cut_started
                phase("integrity")
                state_path = root/f"stock-{i}.json"
                state_path.write_text(json.dumps(state))
                if stage == 4 and creations == 0 and not stock_policy:
                    require(state==json.loads((prior/state_path.name).read_text()), "STOCK_BEFORE_POLICY_DIFFERENCE")
                # Every propagated current link must agree with the published origin.
                require(sql(db,"""SELECT COUNT_BIG(*) FROM identidade.v_vinculo_corrente v
                    JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=v.pessoa_observacao_id
                    JOIN ref.gestor g ON g.gestor_id=p.gestor_id
                    LEFT JOIN serving.v_identidade_origem_progressiva o ON o.pessoa_origem_id=p.pessoa_origem_id
                    WHERE v.metodo_resolucao='PROPAGACAO_NA_ORIGEM'
                      AND (o.canonical_uuid IS NULL OR o.canonical_uuid<>v.pessoa_uuid)""")=="0","PROPAGATION")
                public_row = {"cut":i,"evaluated":receipt["result"]["Avaliados"],
                    "stockDigests":state,"lowerPublications":lower if authorized else 0,"grantConsumed":authorized}
            if controls:
                must_fail("4","RUNNER_V9_THRESHOLD_GRANT_UNAVAILABLE")
                replay=uuid.UUID(invoke("python3","scripts/incremental_p5_client.py","submit",str(i),cut["manager"],cut["file"],cut["sha"]))
                require(replay==delivery and sql(db,repeat["receipt_query"](i,str(delivery),cut["sha"].upper(),winner_sha))=="1","IDEMPOTENCY")
                require(sql(db,"SELECT COUNT(*) FROM runner_dev.threshold_grant WHERE consumed_at IS NOT NULL")=="1","REUSE")
                print("CONTROL_PASS rollback revocation reuse idempotency",flush=True)
                return
            if engineering_load_profile and quality is not None:
                quality["engineeringLoad"] = sql_profile.load_counters(sql,db)
            phase("creation-metrics")
            if scale or combined_check:
                (root/"creation-metrics.json").write_text(json.dumps(
                    history.creation_metrics_by_cut(i)))
            phase("receipts")
            if public_row is not None:
                with (root/"aggregate.jsonl").open("a") as stream:
                    stream.write(json.dumps(public_row)+"\n")
            if accepted_scale:
                quality["resources"] = cut_resources.close(collect=True)
                quality["timingLimitSeconds"] = 3600
            if quality is not None:
                quality["timing"] = cut_timer.receipt()
                quality["timing"].update(httpSeconds=http_finished-cut_started,
                    processorObservedSeconds=processor_observed-http_finished,
                    phaseIntervalsMs=phase_intervals(receipt["phases"],receipt["elapsedMs"]))
                (root/f"quality-{i}.json").write_text(json.dumps(quality))
            if on_cut is not None:
                on_cut(i)
            if os.environ.get("JORNADA_STOCK2097") == "true" or stock2099 and hosted:
                require(quality["pairSafety"]["status"] != "FAIL" or observe_fdr, "STOCK2097_PAIR_FDR_SAFETY_STOP")
            full_window = cut_timer.receipt()
            if accepted_scale:
                require(quality["cpf2099"]["approvedBestTies"] == 0, "CPF2099_BEST_TIE_APPROVED")
                require(full_window["cutSeconds"] <= 3600, "ACCEPTED_SCALE_CUT_LIMIT")
            cut_deadline = None
            cut_durations.append(full_window["cutSeconds"])
            print(f"stage={stage} cut={i} published totalSeconds={full_window['cutSeconds']:.6f}",flush=True)

            if engineering_stop_after==i:
                (root/"publication-statements.json").write_text(json.dumps(sql_profile.publication_statements(sql,db,build/"Solution/EngineeringGrant.sql")))
                (root/"sql-plan-operators.json").write_text(json.dumps(sql_profile.plan_operators(sql,db)))
                (root/"sql-compilation.json").write_text(json.dumps(sql_profile.compilation_counters(sql,db)))
                (root/"engineering-measurement.json").write_text(json.dumps(dict(
                    scope="PARTIAL_ENGINEERING_MEASUREMENT_NOT_STAGE_ACCEPTANCE",cuts=i,
                    createsObserved=creations,acceptanceEvaluated=False)))
                if not engineering_load_profile:
                    (root/"policy-guard-equivalence.json").write_text(json.dumps(sql_profile.policy_guard_equivalence(sql,db,build/"Solution/EngineeringGrant.sql")))
                if engineering_load_profile:
                    public,private=sql_profile.costly_statements(sql,db)
                    (root/"statement-costs.json").write_text(json.dumps(public))
                    (root/"query-catalog.private.json").write_text(json.dumps(private))
                return

        if chain and chain.last < maximum_cut:
            local["output"]("docker","stop","-t","5",app)
            chain.checkpoint(sid, db, sql, history, fusion, creations, clocks, names, cut_durations)
        if profile_input is not None:
            if engineering_load_profile:
                public,private=sql_profile.costly_statements(sql,db)
                (root/"statement-costs.json").write_text(json.dumps(public))
                (root/"query-catalog.private.json").write_text(json.dumps(private))
            (root/"sql-plan-operators.json").write_text(json.dumps(sql_profile.plan_operators(sql,db)))
            (root/"sql-compilation.json").write_text(json.dumps(sql_profile.compilation_counters(sql,db)))
            # Rebuild nonempty indexes and prove every physical data field and
            # stored receipt remains identical, independently of UUID/time normalization.
            (root/"physical-layout-audit.json").write_text(json.dumps(sql_layout.apply(sql,db,attempt,profile_layout)))
        require(not positive_rollback,"POSITIVE_ROLLBACK_NOT_OBSERVED")
        if stage==4:
            if not stock_policy:
                require(creations>0,"NO_POSITIVE_CREATION")
            print(f"stage=4 creations={creations} consumed={chain.last if chain else len(cuts)}",flush=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("build", type=Path)
    parser.add_argument("root", type=Path)
    parser.add_argument("--stage3",type=Path)
    parser.add_argument("--controls",action="store_true")
    parser.add_argument("--positive-rollback",action="store_true")
    parser.add_argument("--combined-check",action="store_true")
    parser.add_argument("--profile-input",type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    args.root.mkdir(mode=0o700)
    trajectory(args.build.resolve(), args.root.resolve(), 4 if args.stage3 else 3,args.stage3,args.controls,args.positive_rollback,combined_check=args.combined_check,profile_input=args.profile_input.resolve() if args.profile_input else None)
