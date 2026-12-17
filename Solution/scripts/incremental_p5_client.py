"""Loopback client in the pilot's offline namespace. No oracle is mounted here."""
import hashlib
import json
import os
from contextlib import ExitStack
from pathlib import Path
import runpy
import subprocess
import sys
import time
import uuid


SOLUTION = Path(__file__).resolve().parents[1]
ROUND = Path("/private/round-2")
HTTP = runpy.run_path(str(SOLUTION / "scripts/v9-e2e-1k-http.py"))
http = HTTP["http"]
# The ordinary client reads its global API on every request.
http.__globals__["API"] = "http://127.0.0.1:5090"


def check(ok):
    if not ok:
        raise ValueError("P5_CLIENT")


def services(*, install=True):
    run = ["dotnet", "src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll"]
    if install:
        subprocess.run(run + ["--v9-dev-incremental-queue", "install"], check=True)
    with ExitStack() as stack:
        processes = []
        process_identity = {}
        for name, log in (("Jornada.Api", "api"), ("Jornada.Processor.Worker", "processor")):
            cwd = SOLUTION / "src" / name
            output = stack.enter_context((ROUND / (log + ".log")).open("xb"))
            process = subprocess.Popen(["dotnet", f"bin/Release/net10.0/{name}.dll"], cwd=cwd,
                                       stdout=output, stderr=subprocess.STDOUT)
            processes.append(process)
            fields=Path('/proc',str(process.pid),'stat').read_text().rsplit(')',1)[1].split()
            process_identity[log]=dict(pid=process.pid,startTicks=fields[19])
            (ROUND/'service-processes.json').write_text(json.dumps(process_identity))
            stack.callback(process.wait, timeout=15)
            stack.callback(process.terminate)
        while all(p.poll() is None for p in processes):
            if http_result():
                (ROUND / "ready").touch(exist_ok=False)
                break
            time.sleep(1)
        while all(p.poll() is None for p in processes):
            time.sleep(1)
        raise RuntimeError("P5_SERVICE_EXIT")


def http_result():
    try:
        return HTTP["OPENER"].open("http://127.0.0.1:5090/health/ready", timeout=3).status == 200
    except OSError:
        return False


def submit(ordinal, manager, name, sha):
    archive = Path("/transport") / name
    check(archive.parent == Path("/transport") and archive.is_file())
    payload = archive.read_bytes()
    check(hashlib.sha256(payload).hexdigest() == sha)
    key = HTTP["credentials"]()[manager]
    status, body = http("/api/v1/ingestao/entregas", manager, key, payload,
                        {"Content-Type": "application/zip", "Content-Disposition": "attachment; filename=" + name,
                         "Idempotency-Key": f"p5-{ordinal}-{manager}-{sha[:18]}"})
    check(status == 202)
    print(uuid.UUID(body["entregaId"]))


def observe(manager, delivery, start_ns):
    key = HTTP["credentials"]()[manager]
    delay = 1
    previous = int(start_ns)
    while True:
        poll = time.monotonic_ns()
        status, body = http("/api/v1/ingestao/entregas/" + str(uuid.UUID(delivery)), manager, key)
        if status != 200:
            raise ValueError("P5_OBSERVE_HTTP_STATUS")
        if not isinstance(body, dict) or not isinstance(body.get("status"), str):
            raise ValueError("P5_OBSERVE_BODY")
        if body["status"] == "REJEITADA":
            raise ValueError("P5_OBSERVE_REJECTED")
        if body["status"] == "QUARENTENA":
            raise ValueError("P5_OBSERVE_QUARANTINE")
        if body["status"] == "PROCESSADA":
            print(json.dumps([time.time_ns() // 1000, (time.monotonic_ns() - previous + 999) // 1000]))
            return
        previous = poll
        time.sleep(delay)
        delay = min(delay * 2, 30)


if __name__ == "__main__":
    check(os.listdir("/sys/class/net") == ["lo"] and os.environ["ASPNETCORE_URLS"] == "http://127.0.0.1:5090")
    if sys.argv[1:] == ["services"]:
        services()
    elif len(sys.argv) == 6 and sys.argv[1] == "submit":
        submit(int(sys.argv[2]), *sys.argv[3:])
    elif len(sys.argv) == 5 and sys.argv[1] == "observe":
        observe(*sys.argv[2:])
    else:
        raise SystemExit(2)
