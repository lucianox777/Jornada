"""Disposable compile input for #1931. No change to the shipping Runner."""
import hashlib
import os
from pathlib import Path
import sys

READER = Path("src/Jornada.Linkage.Runner/V9ControlledDevSecureOriginReader.cs")
PIN = "281398b764bb744aa3c054cd10873b16454c26c52217407d26079602e096611b"
D8 = "AND r.motivo_publicacao IN(N'NOVA_IDENTIDADE_ESTOQUE_2097_ISOLADO',N'NOVA_IDENTIDADE_ESTOQUE_2097_GRUPO_COESO')"
# Same snapshot (or serializable CPF revalidation) as the authenticated D8
# predicate. A second version of the founder is not a second origin.
CORROBORATION = """
                  AND (r.motivo_publicacao<>N'NOVA_IDENTIDADE_ESTOQUE_2097_ISOLADO'
                       OR EXISTS (SELECT 1 FROM identidade.cpf_ancora anchor1931
                                  WHERE anchor1931.pessoa_uuid=f.pessoa_uuid)
                       OR EXISTS (SELECT 1 FROM identidade.pessoa_origem_progressiva corroboration1931
                                  WHERE corroboration1931.canonical_uuid=f.pessoa_uuid
                                    AND corroboration1931.estado=N'REFERENCIA'
                                    AND corroboration1931.pessoa_origem_id<>f.pessoa_origem_id))"""


def render(original):
    if hashlib.sha256(original).hexdigest() != PIN or original.count(D8.encode()) != 1:
        raise ValueError("SCALE_C_READER_PIN")
    return original.replace(D8.encode(), (D8 + CORROBORATION).encode())


def build_receipt(solution, enabled):
    source = (solution / READER).read_bytes()
    expected = render(source) if enabled else source
    outputs = (READER.parent, Path("src/Jornada.Processor.Worker"), Path("src/Jornada.Api"),
               Path("tests/Jornada.Integration.Tests"))
    # Roslyn trims the twelve-space raw string delimiter indent.
    clause = CORROBORATION.replace("\n            ", "\n")
    expected_sql = (D8 + (clause if enabled else "") + "\n      AND r.politica_publicacao_versao").encode("utf-16le")
    digests = set()
    for project in outputs:
        binary = (solution / project / "bin/Release/net10.0/Jornada.Linkage.Runner.dll").read_bytes()
        if expected_sql not in binary or ("corroboration1931".encode("utf-16le") in binary) != enabled:
            raise ValueError("SCALE_C_BINARY_VARIANT")
        digests.add(hashlib.sha256(binary).hexdigest())
    if len(digests) != 1:
        raise ValueError("SCALE_C_BINARY_DIVERGENCE")
    return dict(arm="C" if enabled else "A", restrictedD8=enabled,
                compiledReaderSha256=hashlib.sha256(expected).hexdigest(), runnerSha256=digests.pop())


if __name__ == "__main__":
    from e2e_accepted2099 import SOLUTION, verify_runtime
    verify_runtime()
    if (len(sys.argv) != 1 or os.environ["JORNADA_MITIGATION_C"] != "true"
            or os.environ["JORNADA_E2E_ACCEPTED_PROFILE_MODE"] != "SCALE40K"):
        raise ValueError("SCALE_C_DISPATCH")
    folder = SOLUTION / READER.parent / "obj/Scale1931"
    folder.mkdir(mode=0o700)
    with (folder / READER.name).open("xb") as output:
        output.write(render((SOLUTION / READER).read_bytes()))
