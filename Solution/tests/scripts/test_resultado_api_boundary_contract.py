"""Regression boundary for Resultado.Api; not a runtime E2E proof."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
class ResultadoApiBoundaryContract(unittest.TestCase):
    def test_protected_route_and_delegated_authority(self):
        s = (ROOT / "src/Jornada.Resultado.Api/Program.cs").read_text()
        for marker in ['app.MapGet("/api/v1/ingestao/resultados/{nomeArquivo}"',
                       'RequireAuthorization("jornada.ingestao.status")',
                       "credential.Type != AccessCredentialType.GESTOR",
                       "api/v1/ingestao/entregas/por-arquivo/{Uri.EscapeDataString(parsed)}",
                       "if (response.StatusCode != HttpStatusCode.OK)",
                       "http.Items[CandidateItem] = candidate;"]:
            self.assertIn(marker, s)
    def test_resultado_never_authorizes_without_upstream_200(self):
        s = (ROOT / "src/Jornada.Resultado.Api/Program.cs").read_text()
        verifier = s[s.index("internal sealed class ResultadoAccessVerifier"):s.index("internal sealed record ResultadoOptions")]
        self.assertIn("HttpCompletionOption.ResponseHeadersRead, ct", verifier)
        self.assertIn("JornadaAccessVerification.Rejected(status is >= 400 and <= 599", verifier)
        self.assertNotIn("ResultadoRepository", verifier)
        self.assertLess(verifier.index("if (response.StatusCode != HttpStatusCode.OK)"),
                        verifier.index("ReadFromJsonAsync<ResultadoCandidate>"))
        self.assertLess(verifier.index("if (response.StatusCode != HttpStatusCode.OK)"),
                        verifier.index("JornadaAccessVerification.Accepted("))
        self.assertIn('request.Headers.TryAddWithoutValidation("X-Jornada-Gestor", credential.PublicCode.Trim())', verifier)
        self.assertIn('request.Headers.TryAddWithoutValidation("X-Jornada-Access-Key", credential.AccessKey)', verifier)

    def test_resultado_reads_only_authorized_delivery_id(self):
        s = (ROOT / "src/Jornada.Resultado.Api/Program.cs").read_text()
        route = s[s.index('app.MapGet("/api/v1/ingestao/resultados/'):s.index("if (operationalSql is not null)")]
        self.assertIn("repository.GetDetailAsync(candidate, parsed, ct)", route)
        self.assertNotIn("repository.FindLatestAsync(", route)
        self.assertIn('.RequireAuthorization("jornada.ingestao.status")', route)
        details = s[s.index("public async Task<object> GetDetailAsync("):s.index("private static async Task<EntregaDetalhe> LoadDeliveryAsync")]
        self.assertIn("candidate.EntregaId", details)
        self.assertIn("entregasEncontradasParaOMesmoNome = candidate.EntregasEncontradas", details)

    def test_filename_and_sql_scope(self):
        s = (ROOT / "src/Jornada.Contracts/ResultadoEntrega.cs").read_text()
        s += (ROOT / "src/Jornada.Api/DeliveryFileLookup.cs").read_text()
        for marker in ['EndsWith(".zip"', "value.Length > 260",
                       "g.codigo=@gestor", "b.nome_arquivo=@nomeArquivo"]:
            self.assertIn(marker, s)
    def test_resultado_has_separate_bidirectional_openapi_gate(self):
        gate = (ROOT / "scripts/resultado-openapi-contract-gate.py").read_text()
        self.assertIn('src/Jornada.Resultado.Api/Program.cs', gate)
        self.assertIn('openapi/resultado-v1.openapi.json', gate)

    def test_authorization_must_precede_detail_and_never_fallback_to_sql_identity(self):
        s = (ROOT / "src/Jornada.Resultado.Api/Program.cs").read_text()
        verifier = s[s.index("internal sealed class ResultadoAccessVerifier"):s.index("internal sealed record ResultadoOptions")]
        self.assertLess(verifier.index("credential.Type != AccessCredentialType.GESTOR"),
                        verifier.index("new HttpRequestMessage("))
        self.assertLess(verifier.index("if (response.StatusCode != HttpStatusCode.OK)"),
                        verifier.index("http.Items[CandidateItem] = candidate;"))
        self.assertLess(verifier.index("http.Items[CandidateItem] = candidate;"),
                        verifier.index("JornadaAccessVerification.Accepted("))
        self.assertIn('request.Headers.TryAddWithoutValidation("X-Jornada-Access-Key", credential.AccessKey)', verifier)
        self.assertIn('request.Headers.TryAddWithoutValidation("X-Jornada-Gestor", credential.PublicCode.Trim())', verifier)
        self.assertNotIn("Results.Ok(", verifier)
        route = s[s.index('app.MapGet("/api/v1/ingestao/resultados/'):s.index('if (operationalSql is not null)')]
        self.assertIn('http.HttpContext.Items[ResultadoAccessVerifier.CandidateItem]!', route)
        self.assertIn('.RequireAuthorization("jornada.ingestao.status")', route)

    def test_sql_delivery_lookup_is_tenant_scoped_and_parameterized(self):
        s = (ROOT / "src/Jornada.Api/DeliveryFileLookup.cs").read_text()
        method = s[s.index("public async Task<ResultadoCandidate?> FindDeliveryByFileAsync"):]
        for marker in ("JOIN ref.gestor g ON g.gestor_id=e.gestor_id",
                       "g.codigo=@gestor", "b.nome_arquivo=@nomeArquivo",
                       "ORDER BY e.recebido_em DESC,e.entrega_id DESC",
                       'SqlParameter("@gestor", SqlDbType.NVarChar, 30) { Value = context.GestorCodigo }',
                       'SqlParameter("@nomeArquivo", SqlDbType.NVarChar, 260) { Value = nomeArquivo }'):
            self.assertIn(marker, method)

    def test_delegated_lookup_checks_permission_and_delivery(self):
        source = (ROOT / "src/Jornada.Api/IngestionApi.cs").read_text()
        handler = source[source.index('app.MapGet("/api/v1/ingestao/entregas/por-arquivo/'):]
        order = [handler.index(marker) for marker in (
            "RequireJornadaAccessContext()", "AccessCredentialType.GESTOR", "policy.IsAllowedAsync(",
            "lookup.FindDeliveryByFileAsync(context", "service.GetStatusAsync(context, candidate.EntregaId",
            "Results.Ok(candidate)")]
        self.assertEqual(order, sorted(order))
        self.assertIn('.RequireAuthorization("jornada.ingestao.status")', handler)


if __name__ == "__main__":
    unittest.main()
