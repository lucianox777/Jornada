using System.Text.Json.Nodes;
using Jornada.Ingestion;
using Jornada.Processor.Worker;
using System.Text.Json;

namespace Jornada.Tests.Unit;

[TestFixture]
[Category("Unit")]
public sealed class PersonOriginCodeContractTests
{
    private static string SchemaPath(string gestor)
    {
        var root = new DirectoryInfo(TestContext.CurrentContext.TestDirectory);
        while (root is not null && !Directory.Exists(Path.Combine(root.FullName, "Solution"))) root = root.Parent;
        return Path.Combine(root!.FullName, "Solution", "config", "contracts", "gestores", gestor,
            "pessoa", "v7", "pessoa.schema.json");
    }

    private static IEnumerable<TestCaseData> MissingCodes()
    {
        foreach (var gestor in new[] { "SEHAB", "SMADS", "SMDET", "SMS" })
        foreach (var value in new[] { "ABSENT", "NULL", "", " ", "\t\r\n", "\u00a0" })
            yield return new TestCaseData(gestor, value).SetName($"Mandatory_origin_{gestor}_{(value == "ABSENT" || value == "NULL" ? value : "blank" + Convert.ToHexString(System.Text.Encoding.UTF8.GetBytes(value)))}");
    }

    private static JsonObject Person() => new()
    {
        ["idPessoaEntrega"] = "ENTREGA-TEMPORARIA-1",
        ["dataReferenciaCadastral"] = "2026-12-13T00:00:00-03:00",
        ["cpf"] = null,
        ["cpfAusenteMotivo"] = "NAO_INFORMADO_ORIGEM"
    };

    [TestCaseSource(nameof(MissingCodes))]
    public void Current_contract_rejects_absent_null_and_blank_origin(string gestor, string value)
    {
        var person = Person();
        if (value != "ABSENT") person["codigoPessoaOrigem"] = value == "NULL" ? null : value;
        Assert.Throws<InvalidDataException>((Action)(() => JsonSchemaSubsetValidator.Load(SchemaPath(gestor))
            .ParseAndValidate(person.ToJsonString(), "pessoas.jsonl", 1)));
    }

    [TestCase("SEHAB")]
    [TestCase("SMADS")]
    [TestCase("SMDET")]
    [TestCase("SMS")]
    public void Current_contract_accepts_the_explicit_persistent_source_code(string gestor)
    {
        var person = Person();
        person["codigoPessoaOrigem"] = "FONTE-PESSOA-001";
        Assert.DoesNotThrow((Action)(() => JsonSchemaSubsetValidator.Load(SchemaPath(gestor))
            .ParseAndValidate(person.ToJsonString(), "pessoas.jsonl", 1)));
    }

    [TestCase("{}")]
    [TestCase("{\"codigoPessoaOrigem\":null}")]
    [TestCase("{\"codigoPessoaOrigem\":\"\"}")]
    [TestCase("{\"codigoPessoaOrigem\":\"  \",\"idPessoaEntrega\":\"TEMP-1\"}")]
    [TestCase("{\"codigoPessoaOrigem\":0}")]
    [TestCase("{\"codigoPessoaOrigem\":false}")]
    [TestCase("{\"identificadores\":[{\"tipo\":\"CODIGO_BASE_ORIGEM\",\"valor\":\"FONTE-1\"}]}")]
    public void Processor_requires_the_explicit_field_without_an_identifier_fallback(string json)
    {
        using var person = JsonDocument.Parse(json);
        var error = Assert.Throws<InvalidDataException>((Action)(() => PersonContractRules.RequireOriginCode(person.RootElement)));
        Assert.That(error!.Data["ValidationRule"], Is.EqualTo("CODIGO_PESSOA_ORIGEM_OBRIGATORIO"));
    }

    [Test]
    public void Processor_preserves_the_exact_nonblank_source_key()
    {
        using var person = JsonDocument.Parse("{\"codigoPessoaOrigem\":\"00.FONTE-001\",\"idPessoaEntrega\":\"TEMP-1\"}");
        Assert.That(PersonContractRules.RequireOriginCode(person.RootElement), Is.EqualTo("00.FONTE-001"));
    }

    [Test]
    public void Prospective_functional_fixture_validates_with_explicit_persistent_origins()
    {
        var root = new DirectoryInfo(TestContext.CurrentContext.TestDirectory);
        while (root is not null && !Directory.Exists(Path.Combine(root.FullName, "Solution"))) root = root.Parent;
        var fixture = Path.Combine(root!.FullName, "Solution", "tests", "fixtures", "ingestao",
            "P3_fato_sem_atribuicao_v2", "pessoas.jsonl");
        var validator = JsonSchemaSubsetValidator.Load(SchemaPath("SEHAB"));
        var keys = new HashSet<string>(StringComparer.Ordinal);
        var lines = File.ReadAllLines(fixture);
        Assert.That(lines, Has.Length.EqualTo(2));
        foreach (var line in lines)
        {
            using var person = JsonDocument.Parse(line);
            Assert.DoesNotThrow((Action)(() => validator.ParseAndValidate(line, "pessoas.jsonl", 1)));
            Assert.That(keys.Add(PersonContractRules.RequireOriginCode(person.RootElement)), Is.True);
            if (person.RootElement.GetProperty("idPessoaEntrega").GetString() == "P3-FUNCIONAL-PENDENTE")
            {
                var identifiers = PersonIdentifierParsing.Parse(person.RootElement, null,
                    PersonContractRules.RequireOriginCode(person.RootElement), null);
                Assert.That(identifiers, Has.Count.EqualTo(1));
                Assert.That(identifiers[0].Tipo, Is.EqualTo("CODIGO_BASE_ORIGEM"));
                Assert.That(identifiers[0].ValorOriginal, Is.EqualTo("FONTE-ENG-P3-PENDENTE"));
                Assert.That(identifiers[0].ValorNormalizado, Is.EqualTo("FONTE-ENG-P3-PENDENTE"));
            }
        }
        Assert.That(keys, Does.Contain("FONTE-ENG-P3-PENDENTE"));
    }
}
