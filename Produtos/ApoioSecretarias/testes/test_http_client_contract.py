"""Exercise the real HTTP client with an intercepted HTTPS transport (no network)."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from apoio import core


class FakeResponse:
    status = 202

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, _limit):
        return b'{"entregaId":"00000000-0000-0000-0000-000000000001","status":"RECEBIDO"}'


class FakeOpener:
    def __init__(self):
        self.request = None

    def open(self, request, timeout):
        self.request = request
        assert timeout == 40
        return FakeResponse()


class HttpClientContractTest(unittest.TestCase):
    def test_post_zip_exact_bytes_and_headers(self):
        with tempfile.TemporaryDirectory() as directory:
            payload = b"synthetic zip bytes only"
            digest = hashlib.sha256(payload).hexdigest()
            name = f"ENTREGA_SEHAB_SEHAB_v2_{digest}.zip"
            zip_path = Path(directory) / name
            zip_path.write_bytes(payload)
            opener = FakeOpener()
            profile = {"gestor": "SEHAB", "sistemaOrigem": "SEHAB", "natureza": "BENEFICIO", "codigoTipo": "AA01",
                       "endpoint": "https://dev.example.invalid/api/v1/ingestao/entregas"}
            with patch.object(core, "_no_redirect", return_value=opener):
                result = core._enviar(zip_path, profile, "SYNTHETIC_KEY")
            req = opener.request
            self.assertEqual(req.get_method(), "POST")
            self.assertEqual(req.full_url, profile["endpoint"])
            self.assertEqual(req.data, payload)
            headers = {k.lower(): v for k, v in req.header_items()}
            self.assertEqual(headers["content-type"], "application/zip")
            self.assertEqual(headers["content-disposition"], f'attachment; filename="{name}"')
            self.assertNotIn("x-jornada-gestor", headers)
            self.assertEqual(headers["x-jornada-beneficio"], "AA01")
            self.assertEqual(headers["x-jornada-access-key"], "SYNTHETIC_KEY")
            self.assertEqual(headers["idempotency-key"], f"sha256:{digest}")
            self.assertEqual(result["http"], 202)
            self.assertEqual(result["recibo"]["status"], "RECEBIDO")

    def test_reject_non_https_before_transport(self):
        with tempfile.TemporaryDirectory() as directory:
            zip_path = Path(directory) / "any.zip"
            zip_path.write_bytes(b"x")
            with patch.object(core, "_no_redirect") as opener:
                with self.assertRaises(core.Falha) as ctx:
                    core._enviar(zip_path, {"endpoint": "http://localhost:8000"}, "SYNTHETIC_KEY")
                self.assertEqual(ctx.exception.codigo, "ENDPOINT_INVALIDO")
                opener.assert_not_called()


    def test_reject_changed_zip_before_transport(self):
        with tempfile.TemporaryDirectory() as directory:
            digest = hashlib.sha256(b"original").hexdigest()
            zip_path = Path(directory) / f"ENTREGA_SEHAB_SEHAB_v2_{digest}.zip"
            zip_path.write_bytes(b"changed after naming")
            profile = {"gestor": "SEHAB", "sistemaOrigem": "SEHAB", "natureza": "BENEFICIO", "codigoTipo": "AA01",
                       "endpoint": "https://dev.example.invalid/api/v1/ingestao/entregas"}
            with patch.object(core, "_no_redirect") as opener:
                with self.assertRaises(core.Falha) as ctx:
                    core._enviar(zip_path, profile, "SYNTHETIC_KEY")
                self.assertEqual(ctx.exception.codigo, "ZIP_DIVERGENTE")
                opener.assert_not_called()

    def test_reject_missing_credentials_before_transport(self):
        with tempfile.TemporaryDirectory() as directory:
            zip_path = Path(directory) / "any.zip"
            zip_path.write_bytes(b"x")
            profile = {"endpoint": "https://dev.example.invalid/api/v1/ingestao/entregas"}
            with patch.object(core, "_no_redirect") as opener:
                with self.assertRaises(core.Falha) as ctx:
                    core._enviar(zip_path, profile, "")
                self.assertEqual(ctx.exception.codigo, "CREDENCIAL_AUSENTE")
                opener.assert_not_called()

    def test_http_rejection_keeps_fail_closed_error(self):
        from urllib.error import HTTPError

        class RejectingOpener:
            def open(self, request, timeout):
                raise HTTPError(request.full_url, 403, "Forbidden", {}, None)

        with tempfile.TemporaryDirectory() as directory:
            payload = b"synthetic"
            digest = hashlib.sha256(payload).hexdigest()
            zip_path = Path(directory) / f"ENTREGA_SEHAB_SEHAB_v2_{digest}.zip"
            zip_path.write_bytes(payload)
            profile = {"gestor": "SEHAB", "sistemaOrigem": "SEHAB", "natureza": "BENEFICIO", "codigoTipo": "AA01",
                       "endpoint": "https://dev.example.invalid/api/v1/ingestao/entregas"}
            with patch.object(core, "_no_redirect", return_value=RejectingOpener()):
                with self.assertRaises(core.Falha) as ctx:
                    core._enviar(zip_path, profile, "SYNTHETIC_KEY")
                self.assertEqual(ctx.exception.codigo, "ENVIO_HTTP")
                self.assertIn("403", ctx.exception.detalhe)

    def test_redirect_handler_never_replays_zip_to_another_host(self):
        from urllib.request import Request
        opener = core._no_redirect()
        handlers = [handler for handler in opener.handlers
                    if isinstance(handler, core.request.HTTPRedirectHandler)]
        self.assertEqual(len(handlers), 1)
        redirect = handlers[0].redirect_request(
            Request("https://dev.example.invalid/api/v1/ingestao/entregas",
                    data=b"synthetic", method="POST"),
            None, 307, "Temporary Redirect", {},
            "https://other.example.invalid/collect")
        self.assertIsNone(redirect)

if __name__ == "__main__":
    unittest.main()
