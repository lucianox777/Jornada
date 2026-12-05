"""Materialize the exact user-supplied audit ZIP; never execute its contents."""
from __future__ import annotations
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile
import zlib

REPO = "lucianox777/Jornada"
REVISION = "39d1631a3da64ac019bfb058a993e977ab2447b9"
EXPECTED = "251bbf008fdba4f4bb1978425ecb27997801afc8d6223b65fed25e759729f673"
PAYLOAD_HASH = "c66ec39f39640778805a4f918e6ba7b34d06e7ca8b58e2f22e36eae2885102e3"
OUTPUT = Path("Solution/docs/auditorias/F1_20261205")
FILENAME = "auditoria_causal_jornada_20261205.zip"


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def api(endpoint: str) -> bytes:
    return subprocess.check_output(["gh", "api", f"repos/{REPO}/{endpoint}"], timeout=90)


def materialize(payload_file: Path, local_archive: Path | None = None) -> None:
    payload_raw = zlib.decompress(payload_file.read_bytes())
    require(hashlib.sha256(payload_raw).hexdigest() == PAYLOAD_HASH, "Transfer payload mismatch")
    payload = json.loads(payload_raw)
    require(payload["expected_sha256"] == EXPECTED and len(payload["files"]) == 15, "Manifest mismatch")
    local = zipfile.ZipFile(local_archive) if local_archive else None
    out = io.BytesIO()
    report = None
    seen = set()
    try:
        with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as dest:
            for entry in payload["files"]:
                name = entry["name"]
                require(name.startswith("auditoria_causal_jornada/") and ".." not in Path(name).parts and name not in seen,
                        "Invalid member")
                seen.add(name)
                if "text" in entry:
                    content = entry["text"].encode("utf-8")
                elif local:
                    content = local.read(name)
                elif "artifact" in entry:
                    require(entry["artifact"] in (15814452692, 15923039332, 15950331169), "Unknown artifact")
                    content = api(f"actions/artifacts/{entry['artifact']}/zip")
                else:
                    source = entry["gitpath"]
                    require(source.startswith("Solution/scripts/") and ".." not in Path(source).parts, "Invalid source")
                    metadata = json.loads(api(f"contents/{source}?ref={REVISION}"))
                    require(metadata["encoding"] == "base64", "Unexpected file encoding")
                    content = base64.b64decode(metadata["content"])
                require(hashlib.sha256(content).hexdigest() == entry["sha256"], f"Member digest mismatch: {name}")
                info = zipfile.ZipInfo(name, tuple(entry["time"]))
                info.create_system = 3
                info.create_version = 20
                info.extract_version = 20
                info.external_attr = 2175008768
                info.compress_type = zipfile.ZIP_DEFLATED
                dest.writestr(info, content, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
                if name.endswith("/RELATORIO.md"):
                    report = content
    finally:
        if local:
            local.close()
    raw = out.getvalue()
    require(len(raw) == 104726 and hashlib.sha256(raw).hexdigest() == EXPECTED, "Final ZIP mismatch; nothing published")
    require(report is not None, "Report missing")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    target = OUTPUT / FILENAME
    if target.exists():
        require(target.read_bytes() == raw, "Refusing to replace a different archive")
    target.write_bytes(raw)
    (OUTPUT / "SHA256SUMS").write_text(f"{EXPECTED}  {FILENAME}\n", encoding="utf-8")
    (OUTPUT / "RELATORIO.md").write_bytes(report)
    (OUTPUT / "README.md").write_text(
        "# Entrega do pacote externo da auditoria F1\n\n"
        "Entrega solicitada pelo Product Owner em 05/12/2026 para desbloquear a reprodução externa da PR #2027, "
        "rastreada na issue #1851. O ZIP é idêntico ao anexo entregue na conversa: "
        "104.726 bytes, 15 membros e SHA-256 conferido antes da gravação.\n\n"
        f"- Pacote: `{FILENAME}`\n- SHA-256: `{EXPECTED}`\n"
        f"- Revisão histórica auditada: `{REVISION}`\n\n"
        "A etapa de publicação somente reuniu os bytes originais: textos anexados, cinco arquivos oficiais na revisão "
        "fixada e três artefatos agregados públicos já existentes. O hash final comprova identidade do ZIP completo. "
        "Não executou a auditoria, SQL, .NET, calibração ou medição científica.\n\n"
        "## Reprodução pelo Codex\n\n"
        "Extrair o ZIP em diretório isolado. Na pasta `auditoria_causal_jornada`, executar `python run_audit.py` "
        "com Python 3.10 ou superior. Resultado histórico esperado: `TOTAL=41 PASS=40 FAIL=1`, saída 1. "
        "O FAIL preserva a contraprova F1; não modificar a cópia histórica para fazê-la passar. "
        "Em seguida, aplicar a contraprova ao verificador corrigido da PR #2027.\n\n"
        "Esta entrega não integra nem aprova a PR #2027, não altera critérios ou limites e não resolve as 56 "
        "diferenças causais. O branch é de entrega de evidências; a master permanece inalterada.\n",
        encoding="utf-8")
    print(f"PUBLISHED_BYTES_VERIFIED size={len(raw)} sha256={EXPECTED}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--payload", type=Path, default=Path(".audit-transfer/payload.zlib"))
    parser.add_argument("--local-archive", type=Path)
    args = parser.parse_args()
    materialize(args.payload, args.local_archive)
