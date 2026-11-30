"""Check the two authorization boundaries on each Serving person read."""
import re
import unittest
from pathlib import Path

API = Path(__file__).resolve().parents[2] / "src" / "Jornada.Api"


class ServingReadPolicyOrderTests(unittest.TestCase):
    def test_generic_and_person_permissions_guard_the_corresponding_reads(self):
        routes = {
            "PersonApi.cs": [
                ("pessoas/{pessoaUuid:guid}", "service.GetAsync"),
                ("pessoas/consulta", "service.GetManyAsync"),
            ],
            "RegistrosApi.cs": [
                ("pessoas/{pessoaUuid:guid}/registros", "service.GetRegistrosAsync"),
                ("pessoas/{pessoaUuid:guid}/beneficios-concedidos", "service.GetBeneficiosConcedidosAsync"),
                ("pessoas/{pessoaUuid:guid}/servicos-prestados", "service.GetServicosPrestadosAsync"),
            ],
            "PossibilidadesApi.cs": [
                ("pessoas/{pessoaUuid:guid}/possibilidades", "service.GetCompativeisAsync"),
            ],
        }
        for filename, operations in routes.items():
            source = (API / filename).read_text(encoding="utf-8")
            for route, projection in operations:
                with self.subTest(route=route):
                    handler = source.split(f'"/api/v1/{route}"', 1)[1].split("}).RequireRateLimiting", 1)[0]
                    generic = re.search(r"if \(!await policy\.IsAllowedAsync\([^\n]+, null, ct\)\) return Results\.Forbid\(\);", handler)
                    self.assertIsNotNone(generic)
                    lookup = handler.index("await canonicalResolver.Resolve")
                    resource_policy = handler.index("return Results.NotFound();", handler.index("if (!await policy.", lookup))
                    self.assertLess(generic.end(), lookup)
                    self.assertLess(resource_policy, handler.index(projection))


if __name__ == "__main__":
    unittest.main()
