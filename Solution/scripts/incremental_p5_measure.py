"""Reconcile each real admission and emit an allowlisted progressive receipt."""
from collections import Counter, defaultdict
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import uuid

from e2e_http_resources import ResourceWindow
from incremental_processor_timing import cut_measurements, post_commit_events, read_lot_times, verify_receipt
from incremental_p5_corpus import WINNER, aggregate_digest

HERE = Path(__file__).resolve().parents[1]
PHASES = ("start", "full-publication", "publish-blocking", "publish-blocking-v9-maintenance", "publish-commit", "end")


def require(ok, code):
    if not ok:
        raise ValueError("P5_" + code)


def next_cut_deadline(now, history, job_deadline):
    estimate = max(20 * 60, 1.25 * max(history, default=0))
    finish = now + estimate
    return finish if finish + 15 * 60 < job_deadline else None


def verify_progress(receipt):
    plan = receipt["plan"]
    cuts = receipt["cuts"]
    require(len(plan) == 32 and aggregate_digest(plan) == receipt["planSha256"], "PLAN")
    require(len(cuts) <= len(plan), "CUT_COUNT")
    total = 0
    for ordinal, (expected, measured) in enumerate(zip(plan, cuts), start=1):
        require(expected["ordinal"] == ordinal and all(measured[k] == v for k, v in expected.items() if k not in ("stock", "completePeople")), "CUT_PLAN")
        total += expected["versions"]
        census = measured["census"]
        require(census["people"] == expected["stock"] and census["completePeople"] == expected["completePeople"]
                and 0 <= census["completePeople"] <= census["people"] and census["versionsReceived"] == total
                and census["publicationOracle"] is True, "CUT_STOCK")
        verify_receipt(measured["processorInternal"])
    require(receipt["observedPeople"] == (cuts[-1]["census"]["people"] if cuts else 0), "OBSERVED_STOCK")
    require(receipt["verifiedPeople"] == (cuts[-1]["census"]["completePeople"] if cuts else 0), "VERIFIED_STOCK")
    if receipt["stop"] == "COMPLETE":
        require(receipt["mode"] == "hosted" and len(cuts) == 32 and receipt["verifiedPeople"] == 40_000
                and "inFlightOrdinal" not in receipt, "COMPLETE")


def phase_costs(marks):
    selected = [m for m in marks if m["phase"] in PHASES]
    require([m["phase"] for m in selected] == list(PHASES), "PHASE_SEQUENCE")
    def span(a, b):
        delta = {k: b[k] - a[k] for k in ("ms", "reads", "bytesRead", "pageLookups")}
        require(delta["ms"] > 0 and all(v >= 0 for v in delta.values()), "COUNTER")
        # Boundary samples belong to the Runner process and mounted filesystem.
        # The separate outer drain window samples all host processes, including SQL.
        delta.update(runnerRssBegin=a["rssBytes"], runnerRssEnd=b["rssBytes"],
                     volumeFreeBegin=a["freeBytes"], volumeFreeEnd=b["freeBytes"])
        return delta
    return dict(linkage=span(selected[0], selected[-1]), beforePublication=span(selected[0], selected[1]),
                publication=span(selected[1], selected[-1]), index=span(selected[2], selected[4]),
                v9Maintenance=span(selected[3], selected[4]))


def reconcile(sql, cuts, record, ordinal, delivery, repeat, prior_resident, protected):
    package = cuts[ordinal-1]
    require(sql(repeat["receipt_query"](ordinal, str(delivery), package["sha"].upper(), WINNER)) == "1", "QUEUE_RECEIPT")
    # Use the original publication oracle plus D4 temporal/propagation checks.
    sql("EXEC identidade.sp_conferir_vinculo_vigente;")
    statement = repeat["current_links_sql"]() + (HERE / "scripts/incremental-p3-publication.sql").read_text() + "\nCOMMIT;"
    proof = json.loads(sql(statement))
    require(all(proof[k] == 0 for k in ("publicationDifferences", "confirmationDifferences", "precedenceDifferences")), "PUBLICATION")
    require(sql("""SELECT COUNT(*) FROM gold.pessoa g FULL JOIN serving.v_pessoa s ON s.pessoa_uuid=g.pessoa_uuid
                   WHERE g.pessoa_uuid IS NULL OR s.pessoa_uuid IS NULL OR g.estado_identidade<>s.estado_identidade""") == "0", "SERVING")
    rows = sql(f"""SELECT CONCAT(p.codigo_pessoa_origem,'|',CONVERT(varchar(36),p.pessoa_observacao_id))
        FROM silver.pessoa_confirmacao_cadastral c JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=c.pessoa_observacao_id
        JOIN ref.gestor g ON g.gestor_id=p.gestor_id JOIN ingestao.lote l ON l.lote_id=c.lote_id
        WHERE l.entrega_id='{delivery}' AND g.codigo='{package["manager"]}';""").splitlines()
    codes = [r.split("|")[0] for r in rows]
    require(len(codes) == len(set(codes)) and set(codes) == package["origins"].keys(), "RECEIVED_SOURCES")
    seen = {(c["manager"], code):base for c in cuts[:ordinal] for code,base in c["origins"].items()}
    require(len(set(seen.values())) == package["stock"] and len(seen) == proof["originsWithConfirmation"], "STOCK")
    # Reconcile the set of resident origins and published partitions with the
    # generator oracle. The individual keys and UUIDs stay in this process.
    current = sql("""SELECT CONCAT(gestor_codigo,'|',codigo_pessoa_origem,'|',estado,'|',CONVERT(char(36),canonical_uuid))
                     FROM serving.v_identidade_origem_progressiva""")
    resident = {}
    destinations = defaultdict(set)
    resolved = defaultdict(set)
    for line in current.splitlines():
        manager, code, state, target = line.split("|")
        key = manager, code
        require(key in seen and key not in resident, "RESIDENT_ORIGIN")
        resident[key] = (state, target)
        if state == "REFERENCIA":
            person = str(uuid.UUID(target))
            destinations[person].add(seen[key])
            resolved[seen[key]].add(person)
    require(resident.keys() == seen.keys(), "RESIDENT_SET")
    anchors = sql("""SELECT CONCAT(v.pessoa_observacao_id,'|',CONVERT(char(36),v.pessoa_uuid))
                       FROM identidade.v_vinculo_corrente v WHERE v.status=N'RESOLVIDO'
                       AND v.metodo_resolucao IN (N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',
                           N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO')""")
    now = dict(line.split("|") for line in anchors.splitlines())
    require(all(now.get(k) == v for k,v in protected.items()), "PROTECTED_CHANGE")
    protected.update(now)
    counts = sql(f"""SELECT CONCAT(
       (SELECT COUNT_BIG(*) FROM silver.pessoa_observacao),'|',
       (SELECT COUNT_BIG(*) FROM silver.pessoa_confirmacao_cadastral),'|',
       (SELECT COUNT_BIG(*) FROM identidade.blocking_chave_v9),'|',
       (SELECT COUNT_BIG(*) FROM gold.pessoa),'|',
       (SELECT COUNT_BIG(*) FROM identidade.linkage_resultado d JOIN ingestao.v9_fila_entrega q ON q.run_id=d.linkage_run_id
           JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=d.pessoa_observacao_id
           JOIN ingestao.lote l ON l.lote_id=p.lote_id WHERE q.ordinal={ordinal} AND l.entrega_id<>q.entrega_id),'|',
       (SELECT COUNT_BIG(*) FROM identidade.v_vinculo_corrente v WHERE v.metodo_resolucao='PROPAGACAO_NA_ORIGEM'
         AND EXISTS(SELECT 1 FROM silver.pessoa_observacao p JOIN ingestao.lote l ON l.lote_id=p.lote_id
                    WHERE p.pessoa_observacao_id=v.pessoa_observacao_id AND l.entrega_id='{delivery}')),
       '|',(SELECT COUNT_BIG(*) FROM serving.v_identidade_origem_progressiva WHERE estado='INDEFINIDA'));""")
    n, confirmations, index, gold, prior, propagated, pending = map(int, counts.split("|"))
    require(confirmations == sum(c["versions"] for c in cuts[:ordinal]) and 0 < n <= confirmations, "VERSION_BALANCE")
    require(sql(f"SELECT CONVERT(char(36),run_id) FROM ingestao.v9_fila_entrega WHERE ordinal={ordinal}").lower() == record["run"].lower(), "RUN_BINDING")
    changed = [key for key in resident if prior_resident.get(key) != resident[key]]
    affected = {target for key in changed for state, target in (resident[key], prior_resident.get(key, ("", "")))
                if state == "REFERENCIA"}
    new_origins = len(seen) - len(prior_resident)
    prior_resident.clear()
    prior_resident.update(resident)
    return dict(people=package["stock"], completePeople=package["completePeople"], protectedLinks=len(protected), changedPublishedOrigins=len(changed),
                affectedPublishedDestinations=len(affected),
                fusedDestinations=sum(len(b)>1 for b in destinations.values()),
                splitBases=sum(len(d)>1 for d in resolved.values()), newOrigins=new_origins, origins=len(seen),
                versionsReceived=confirmations, observations=n, confirmations=package["versions"],
                identicalConfirmations=confirmations-n, currentPropagated=proof["propagatedObservations"],
                newObservationsCurrentlyPropagated=propagated, priorReevaluated=prior, pendingOrigins=pending,
                indexRows=index, goldIdentities=gold, publicationOracle=True)


def save(receipt, destination):
    staged = destination.with_suffix(".tmp")
    staged.write_text(json.dumps(receipt, sort_keys=True, allow_nan=False))
    staged.replace(destination)


def measure(local, private, sid, credential, database, attempt, sql_on_server, pilot):
    mode, cuts, receipt, destination, deadline = pilot
    small = mode in ("local-diagnostic", "local-reference")
    contrast = mode in ("contrast-local", "contrast-hosted")
    panel = mode in ("lower38-small", "lower38-train", "lower38-validation")
    if panel:
        require(os.getenv("GITHUB_ACTIONS") == "true" and len(cuts) == 10
                and receipt["seed"] == {"lower38-small":31709,"lower38-train":61709,"lower38-validation":71709}[mode], "LOWER38_PANEL_SCOPE")
    group_study = mode in ("groups-local", "groups-hosted", "groups-reference", "lower38-proof")
    if group_study:
        hosted = mode == "groups-hosted"
        require(len(cuts)==16 and receipt["seed"]==(41709 if hosted else 31709)
                and cuts[-1]["completePeople"]==(20000 if hosted else 160), "GROUP_SCOPE")
    if contrast:
        hosted = mode == "contrast-hosted"
        require(hosted == (os.getenv("GITHUB_ACTIONS") == "true") and receipt["seed"] == (41709 if hosted else 31709)
                and len(cuts) == 8 and cuts[-1]["completePeople"] == (10000 if hosted else 160), "CONTRAST_SCOPE")
    if small:
        require(not os.getenv("GITHUB_ACTIONS") and receipt["seed"] == 31709
                and len(cuts) == 8 and cuts[-1]["completePeople"] in (160, 1000), "LOCAL_DIAGNOSTIC")
    folder = private / "round-2"
    if mode == "lower38-proof":
        from runpy import run_path
        render = run_path(str(HERE / "tests/lower38/publication.py"))["native_publication_batch"]
        for arm in ("reference", "experimental"):
            (folder / f"lower38-{arm}.sql").write_text(render(arm))
    if panel:
        shutil.copyfile(private/"panel-evaluator"/"queries.json", folder/"lower38-inputs.json")
    if contrast:
        from incremental_p5_contrast import sealed_projection
        projection, keys = sealed_projection(private / "packages", cuts)
        (folder / "batch-input.json").write_text(json.dumps(projection))
    client = "scripts/incremental_p5_client.py"
    probe = "tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll"
    sdk = Path(shutil.which("dotnet")).resolve().parent
    query_deadline = deadline - 15 * 60
    def remaining():
        seconds = int(query_deadline - time.monotonic())
        require(seconds > 0, "CUT_DEADLINE")
        return seconds
    def sql(statement):
        return sql_on_server(database, statement, timeout=remaining())
    app = "jornada-p5-app-" + attempt.hex
    config = dict(JORNADA_RUNTIME_MODE="DEV", DOTNET_ENVIRONMENT="Development", ASPNETCORE_ENVIRONMENT="Development",
                  JORNADA_P5_MODE=mode, JORNADA_P5_ORDER="B", JORNADA_P5_SEED=str(receipt["seed"]),
                  Linkage__SelectedModelVersion="9", Linkage__V9SelectionFile="/private/selection/selection.json",
                  Linkage__V9BlockingMaintenance__Enabled="true", Linkage__V9BlockingMaintenance__DiagnosticLegacyFixture="false",
                  Linkage__V9BlockingMaintenance__DevAttempt=str(attempt), JORNADA_V9_DEV_ATTEMPT=str(attempt),
                  Linkage__V9DevDeliveryQueue="true", LinkageReplay__CaptureBronzeSources="false",
                  BronzeStorage__Provider="FileSystem", BronzeStorage__RootPath="/private/round-2/bronze",
                  IngestionStaging__RootPath="/private/round-2/staging", Processor__PollingMilliseconds="100",
                  SemiblindIdentitySearch__Enabled="false", ASPNETCORE_URLS="http://127.0.0.1:5090",
                  Logging__Console__FormatterName="json", Logging__Console__FormatterOptions__UseUtcTimestamp="true",
                  Logging__Console__FormatterOptions__TimestampFormat="O", HOME="/tmp", DOTNET_ROOT="/dotnet",
                  PATH="/dotnet:/usr/local/bin:/usr/bin:/bin",
                  ConnectionStrings__Jornada=f"Server=127.0.0.1,1433;Database={database};User Id=sa;Password={credential};Encrypt=Mandatory;ServerCertificate=/private/round-2/sql-server.pem;Pooling=False")
    if panel:
        config["JORNADA_LOWER38_WORK_UNTIL"] = str(int(time.time() + remaining() - 30))
    if small:
        config["JORNADA_DIAGNOSTIC_BASES"] = str(cuts[-1]["completePeople"])
    def invoke(*argv, timeout=120):
        if mode == "lower38-proof":
            # Keep process exceptions and arguments private. Retain only a registered source site.
            from incremental_lower38_failure import diagnostic_site
            completed = subprocess.run(["docker", "exec", app, *argv], capture_output=True, timeout=timeout)
            if completed.returncode:
                site = diagnostic_site(completed.stderr)
                if site:
                    receipt["proofSite"] = site
                raise ValueError("P5_LOWER38_CHILD_FAILED")
            return completed.stdout.decode().strip()
        return subprocess.check_output(["docker","exec",app,*argv], text=True, stderr=subprocess.DEVNULL, timeout=timeout).strip()
    def counters():
        raw = sql((HERE/"scripts/incremental-p5-reads.sql").read_text())
        return dict(zip(("reads","bytesRead","pageLookups"),map(int,raw.split()),strict=True))
    def observed(action, count):
        before = counters()
        with ResourceWindow(folder) as window:
            value = action()
        after = counters()
        cost = window.receipt(count)
        for k in before:
            require(after[k] >= before[k], "COUNTER")
            cost[k] = after[k]-before[k]
        return value, cost
    with ExitStack() as stack:
        # Only the sealed packages, binary tree, selection and current attempt storage are visible to the application.
        mounts=[(HERE,str(HERE),True),(HERE.parent/"Produtos/ApoioSecretarias/apoio",str(HERE.parent/"Produtos/ApoioSecretarias/apoio"),True),(sdk,"/dotnet",True),(private/"packages","/transport",True),
                (private/"selection","/private/selection",True),(folder,"/private/round-2",False)]
        mount_flags=[flag for src,dst,ro in mounts for flag in ("--mount",f"type=bind,src={src},dst={dst}"+(",readonly" if ro else ""))]
        # Local engineering inputs, including the external oracle, may live beneath
        # the read-only Solution mount. Hide that subtree from the application.
        if (HERE / ".local").is_dir():
            mount_flags.extend(["--tmpfs", f"{HERE / '.local'}:ro,noexec,nosuid,nodev,size=4k"])
        local["output"]("docker","run","-d","--name",app,"--network","container:"+sid,"--cap-drop","ALL",
                        "--security-opt","no-new-privileges","--user",f"{os.getuid()}:{os.getgid()}",
                        *mount_flags,*[a for key in config for a in ("-e",key)],"-w",str(HERE),
                        "--entrypoint","/usr/bin/python3",local["IMAGE"],client,"services",env={**os.environ,**config})
        stack.callback(local["output"],"docker","rm","-fv",app)
        stack.callback(local["output"],"docker","stop","--time","30",app)
        local["wait"](lambda:(folder/"ready").exists(),120)
        require(sql("SELECT CONCAT(admitido,'|',concluido) FROM ingestao.v9_fila_cursor")=="0|0","INITIAL_CURSOR")
        runner=__import__("runpy").run_path(str(HERE/"scripts/v9-incremental-repeat.py"))
        history=[]
        resident={}
        protected={}
        receipt["preparationSeconds"]=round(time.monotonic()-receipt.pop("_start"),3)
        save(receipt,destination)
        for package in cuts[:1 if mode=="rehearsal" else 32]:
            ordinal=package["ordinal"]
            # Reserve shutdown time even if the next cut takes the full operational timeout.
            predicted = next_cut_deadline(time.monotonic(), history, deadline)
            if predicted is None:
                receipt["stop"]="SAFE_DEADLINE"
                break
            receipt["inFlightOrdinal"]=ordinal
            save(receipt,destination)
            began=time.monotonic()
            if mode == "lower38-proof":
                receipt["proofPhase"] = "SUBMIT"
            delivery,submit=observed(lambda:uuid.UUID(invoke("python3",client,"submit",str(ordinal),package["manager"],package["file"],package["sha"],timeout=min(120,remaining()))),package["versions"])
            if mode == "lower38-proof":
                receipt["proofPhase"] = "OBSERVE"
            obs,processor=observed(lambda:json.loads(invoke("python3",client,"observe",package["manager"],str(delivery),str(int(began*1e9)),timeout=remaining())),package["versions"])
            if mode == "lower38-proof":
                receipt["proofPhase"] = "PROCESSOR"
            with (folder/"processor.log").open() as stream:
                events=post_commit_events(stream,str(delivery))
            times,interval=read_lot_times(lambda q:sql(q).splitlines(),str(delivery))
            internal=cut_measurements(times,events,*obs,interval)
            verify_receipt(internal)
            if mode == "lower38-proof":
                receipt["proofPhase"] = "PREDECISION"
            prelinks = {}
            if group_study and mode != "groups-reference":
                from incremental_p5_group_diagnostic import read_before
                group_before=read_before(sql)
            if panel or mode == "local-diagnostic" or contrast or (group_study and mode != "groups-reference"):
                from incremental_p5_diagnostic import predecision_links
                prelinks = predecision_links(sql, cuts[:ordinal])
            if mode == "lower38-proof":
                receipt["proofPhase"] = "DRAIN"
            _,drain=observed(lambda:invoke("dotnet",probe,"p5-b40",str(delivery),str(ordinal),
                                          timeout=remaining()),package["versions"])
            if mode == "lower38-proof":
                receipt["proofPhase"] = "RECONCILE"
            record=json.loads((folder/f"p5-runner-{ordinal}.json").read_bytes())
            require((record["delivery"],record["cut"])==(str(delivery),ordinal),"PHASE_BINDING")
            phases=phase_costs(record["marks"])
            census=reconcile(sql,cuts,record,ordinal,delivery,runner,resident,protected)
            if mode == "lower38-proof":
                receipt["proofPhase"] = "SNAPSHOT"
            if small or contrast or group_study:
                rows = runner["snapshot"](attempt, order_census=True, individual=True, causal=True, p3_proof=True,
                                          read_json=lambda q: sql_on_server(database, q, json_rows=True, timeout=remaining()))
                # Private snapshots stay outside the mounted application directory.
                import gzip
                with gzip.open(private / f"post-{ordinal}.json.gz", "xt") as stream:
                    private_cut=dict(rows=rows, prelinks=prelinks)
                    if group_study and mode != "groups-reference":
                        private_cut["groupBefore"]=group_before
                    json.dump(private_cut, stream, allow_nan=False)
            if panel:
                from incremental_lower_fixed_panel import first_admission_profile
                earlier = {(c["manager"], code) for c in cuts[:ordinal-1] for code in c["origins"]}
                published = {base for members in prelinks.values() for base in members}
                receipt.setdefault("firstAdmissions", []).append(first_admission_profile(
                    private/"packages", package, earlier, published))
            if panel and ordinal == 10:
                # Evaluator-only truth at the frozen, prepublication epoch.
                (private/"panel-evaluator"/"prelinks.json").write_text(json.dumps(prelinks))
            elapsed=time.monotonic()-began
            history.append(elapsed)
            result={k:package[k] for k in ("ordinal","block","wave","manager","role","versions","bytes","sha","profile")}
            result.update(census=census,submit=submit,processor=processor,processorInternal=internal,
                          drain=drain,phases=phases,seconds=round(elapsed,3))
            receipt["cuts"].append(result)
            receipt.pop("inFlightOrdinal")
            receipt["observedPeople"]=census["people"]
            receipt["verifiedPeople"]=census["completePeople"]
            if not (small or contrast or group_study or panel):
                verify_progress(receipt)
            save(receipt,destination)
            print("P5_VERIFIED_CUT "+json.dumps(result,separators=(",",":")),flush=True)
        else:
            if contrast:
                from incremental_p5_contrast import compare
                # A confirmation can point to an older Silver observation; count every transported version exactly once.
                mapping = sql("""SELECT CONCAT(q.ordinal,'|',g.codigo,'|',p.codigo_pessoa_origem,'|',
                    CASE WHEN v.status='RESOLVIDO' AND gold.estado_identidade='REFERENCIA' THEN CONVERT(char(36),v.pessoa_uuid) ELSE '-' END)
                    FROM silver.pessoa_confirmacao_cadastral c JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=c.pessoa_observacao_id
                    JOIN ref.gestor g ON g.gestor_id=p.gestor_id JOIN ingestao.lote l ON l.lote_id=c.lote_id JOIN ingestao.v9_fila_entrega q ON q.entrega_id=l.entrega_id
                    LEFT JOIN identidade.v_vinculo_corrente v ON v.pessoa_observacao_id=p.pessoa_observacao_id
                    LEFT JOIN gold.pessoa gold ON gold.pessoa_uuid=v.pessoa_uuid""")
                publications = {}
                for line in mapping.splitlines():
                    ordinal, manager, code, target = line.split("|")
                    key = (int(ordinal), manager, code)
                    require(key not in publications, "DUPLICATE_CONFIRMATION")
                    publications[key] = None if target == "-" else target
                receipt["comparison"] = compare(folder, cuts, keys, publications)
            receipt["stop"] = {"lower38-proof":"LOWER38_PROOF", "lower38-small":"LOWER38_PANEL", "lower38-train":"LOWER38_PANEL", "lower38-validation":"LOWER38_PANEL", "groups-local":"GROUPS", "groups-reference":"GROUPS", "groups-hosted":"GROUPS", "contrast-hosted": "CONTRAST", "contrast-local": "CONTRAST", "rehearsal": "REHEARSAL", "local-diagnostic": "LOCAL_CAPTURE", "local-reference": "LOCAL_REFERENCE", "hosted": "COMPLETE"}[mode]
        save(receipt,destination)
