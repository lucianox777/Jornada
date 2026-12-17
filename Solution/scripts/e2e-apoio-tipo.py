"""Physical two-resource Apoio probe for the admitted disposable HTTP chain."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "Produtos/ApoioSecretarias"))
from apoio import core
from apoio.http_retry import open_with_retry

API = "https://127.0.0.1:5292/api/v1/ingestao/entregas"
RESULT = "http://127.0.0.1:5293/api/v1/ingestao/resultados/"
CASES = (("SEHAB", "AA01", "BENEFICIO"), ("SMADS", "CRA1", "SERVICO"))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def prepare(directory, gestor, code, nature):
    fixture = ROOT / "tests/fixtures/ingestao" / (code + "_v2")
    manifest = json.loads((fixture / "manifest.json").read_text())
    inputs = directory / "entrada"
    inputs.mkdir(parents=True)
    contracts = {}
    rules = []
    for role, schema in [
        ("pessoas", ROOT / "config/contracts/gestores" / gestor / f"pessoa/v{manifest['pessoaSchemaVersao']}/pessoa.schema.json"),
        ("registros", ROOT / "config/contracts/registros" / code / "v1/registro.schema.json")
    ]:
        shutil.copyfile(schema, directory / schema.name)
        contracts[role] = {"arquivo": schema.name, "sha256": core.sha256(schema), "versao": manifest["pessoaSchemaVersao"] if role == "pessoas" else manifest["tipoVersao"]}
        name = role + ".jsonl"
        rules.append({"padrao": name, "papel": role, "formato": "jsonl", "obrigatorio": True})
        row = json.loads((fixture / name).read_text())
        if role == "registros":
            row["codigoRegistroOrigem"] = "APOIO-1194-" + code
        else:
            row["codigoPessoaOrigem"] = "APOIO-1194-" + code
        (inputs / name).write_text(json.dumps(row, ensure_ascii=False) + "\n")
    profile = {"versao": 1, "gestor": gestor, "sistemaOrigem": manifest["codigoSistemaOrigem"],
               "pessoaSchemaVersao": manifest["pessoaSchemaVersao"], "dataReferencia": manifest["dataReferencia"], "natureza": nature,
               "codigoTipo": code, "tipoVersao": 1, "arquivos": rules, "contratos": contracts,
               "enviar": False, "endpoint": API}
    path = directory / "perfil.json"
    path.write_text(json.dumps(profile))
    return inputs, path, directory / "saida"


def get(url, credential):
    header = {"BENEFICIO": "X-Jornada-Beneficio", "SERVICO": "X-Jornada-Servico"}[credential["type"]]
    req = urllib.request.Request(url, headers={header: credential["publicCode"],
                                              "X-Jornada-Access-Key": credential["accessKey"]})
    try:
        with open_with_retry(core._no_redirect(), req, timeout=30) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def prove(directory, keyfile):
    records = json.loads(keyfile.read_text())["credentials"]
    keys = {r["publicCode"]: r for r in records}
    rows = []
    for gestor, code, nature in CASES:
        inputs, profile, output = prepare(directory / code, gestor, code, nature)
        key = keys[code]["accessKey"]
        import e2e_accepted2099 as accepted2099
        accepted2099.before_package()
        received = core.executar(inputs, profile, output, enviar=True, access_key=key)
        require(received["estado"] == "RECEBIDO" and received["transmissao"]["http"] == 202, "POST")
        delivery = str(uuid.UUID(received["transmissao"]["recibo"]["entregaId"]))
        package, = output.glob("*.zip")
        replay = core.reenviar_zip_existente(package, profile, output, access_key=key)
        require(replay["transmissao"]["recibo"]["entregaId"] == delivery, "REPLAY")
        url = API + "/" + delivery
        deadline = time.monotonic() + 180
        delay = 1
        while True:
            status, body = get(url, keys[code])
            require(status == 200, "STATUS")
            if json.loads(body)["status"] == "PROCESSADA":
                break
            require(time.monotonic() + delay < deadline, "PROCESSOR")
            time.sleep(delay)
            delay = min(10, delay * 2)
        if os.environ.get("JORNADA_APOIO_INCREMENTAL_PROOF") == "true":
            require(os.environ.get("INCREMENTAL_ROUND") == "2" and os.environ.get("GITHUB_REF_PROTECTED") == "true"
                    and os.environ.get("GITHUB_REF") == "refs/heads/master", "INCREMENTAL_ADMISSION")
            runner = ROOT / "src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll"
            with (directory / (code + "-drain.log")).open("xb") as log:
                command=["dotnet",runner,"--v9-dev-incremental-queue","drain"]
                if accepted2099.enabled():
                    command=["dotnet",ROOT/"tests/Jornada.Integration.Tests/bin/Release/net10.0/Jornada.Integration.Tests.dll",delivery,"9" if code=="AA01" else "10"]
                subprocess.run(command, cwd=ROOT, check=True,
                               stdout=log, stderr=subprocess.STDOUT, timeout=900, env=accepted2099.drain_env())
        accepted2099.after_package(delivery,9 if code=="AA01" else 10)
        status, body = get(RESULT + package.name, keys[code])
        require(status == 200, "RESULTADO")
        result = json.loads(body)
        digest = core.sha256(package)
        require(result["entregasEncontradasParaOMesmoNome"] == 1 and result["finalizado"] is True
                and result["entrega"]["entregaId"] == delivery and result["entrega"]["gestor"] == gestor
                and result["entrega"]["payloadSha256"].lower() == digest, "RESULTADO_DIVERGENTE")
        other = keys["AA01" if code == "CRA1" else "CRA1"]
        for existing, absent in ((url, API + "/" + str(uuid.uuid4())),
                                 (RESULT + package.name, RESULT + "inexistente.zip")):
            denied = get(existing, other)
            require(denied == get(absent, other) and denied == (404, b""), "ISOLAMENTO")
        rows.append((code, delivery, digest))
    return rows


if __name__ == "__main__":
    try:
        directory = Path(sys.argv[1])
        require(os.environ["GITHUB_ACTIONS"] == "true" and os.environ["JORNADA_E2E_CHAIN_ISOLATION"] == "true"
                and os.environ["GITHUB_WORKFLOW"] == "Jornada E2E integral V9 DEV", "ADMISSION")
        rows = prove(directory, directory / "keys.json")
        (directory / "lineage.tsv").write_text("".join("\t".join(row) + "\n" for row in rows))
    except Exception as exc:
        raise SystemExit("APOIO_HTTP_FAILED_" + type(exc).__name__) from None
