using Jornada.Api;
using Jornada.Contracts;

namespace Jornada.Tests.Unit;

[TestFixture]
[Category("Unit")]
public sealed class IngestionDeliveryOwnershipTests
{
    private static AccessContext TypeContext(AccessCredentialType type) => type switch
    {
        AccessCredentialType.BENEFICIO => new(Guid.NewGuid(), type, "AA01", "SEHAB", "AA01",
            ["jornada.ingestao.write", "jornada.ingestao.status"], ["AA01"]),
        AccessCredentialType.SERVICO => new(Guid.NewGuid(), type, "CRA1", "SMADS", "CRA1",
            ["jornada.ingestao.write", "jornada.ingestao.status"], ["CRA1"]),
        _ => throw new ArgumentOutOfRangeException(nameof(type))
    };

    [TestCase(AccessCredentialType.BENEFICIO, "SEHAB", "BENEFICIO", "AA01")]
    [TestCase(AccessCredentialType.SERVICO, "SMADS", "SERVICO", "CRA1")]
    public void Own_persisted_resource_is_recognized(
        AccessCredentialType type, string gestor, string nature, string code) =>
        Assert.That(IngestionDeliveryOwnership.Allows(TypeContext(type), gestor, nature, code), Is.True);

    [TestCase(AccessCredentialType.BENEFICIO, "SMADS", "BENEFICIO", "AA01")]
    [TestCase(AccessCredentialType.SERVICO, "SEHAB", "SERVICO", "CRA1")]
    [TestCase(AccessCredentialType.BENEFICIO, "SEHAB", "SERVICO", "AA01")]
    [TestCase(AccessCredentialType.SERVICO, "SMADS", "BENEFICIO", "CRA1")]
    [TestCase(AccessCredentialType.BENEFICIO, "SEHAB", "BENEFICIO", "CRA1")]
    [TestCase(AccessCredentialType.SERVICO, "SMADS", "SERVICO", "AA01")]
    [TestCase(AccessCredentialType.BENEFICIO, "SEHAB", null, null)]
    [TestCase(AccessCredentialType.SERVICO, "SMADS", null, null)]
    [TestCase(AccessCredentialType.BENEFICIO, "SEHAB", "BENEFICIO", null)]
    [TestCase(AccessCredentialType.SERVICO, "SMADS", null, "CRA1")]
    [TestCase(AccessCredentialType.BENEFICIO, null, "BENEFICIO", "AA01")]
    [TestCase(AccessCredentialType.SERVICO, "", "SERVICO", "CRA1")]
    public void Changing_one_domain_component_denies_ownership(
        AccessCredentialType type, string? gestor, string? nature, string? code) =>
        Assert.That(IngestionDeliveryOwnership.Allows(TypeContext(type), gestor, nature, code), Is.False);

    [TestCase(null)]
    [TestCase("")]
    [TestCase(" ")]
    [TestCase("CRA1")]
    public void Missing_or_inconsistent_bound_type_is_denied(string? boundType)
    {
        var context = TypeContext(AccessCredentialType.BENEFICIO) with { TipoCodigo = boundType };
        Assert.That(IngestionDeliveryOwnership.Allows(context, "SEHAB", "BENEFICIO", "AA01"), Is.False);
    }

    [Test]
    public void Public_code_must_agree_with_the_authenticated_type()
    {
        var context = TypeContext(AccessCredentialType.BENEFICIO) with { PublicCode = "CRA1" };
        Assert.That(IngestionDeliveryOwnership.Allows(context, "SEHAB", "BENEFICIO", "AA01"), Is.False);
    }

    [TestCase(true)]
    [TestCase(false)]
    public void Bound_resource_must_be_in_the_authorized_set(bool empty)
    {
        var context = TypeContext(AccessCredentialType.BENEFICIO) with
        {
            AuthorizedResourceCodes = empty ? Array.Empty<string>() : new[] { "CRA1" }
        };
        Assert.That(IngestionDeliveryOwnership.Allows(context, "SEHAB", "BENEFICIO", "AA01"), Is.False);
    }

    [Test]
    public void An_extra_authorized_code_does_not_change_the_bound_resource()
    {
        var context = TypeContext(AccessCredentialType.BENEFICIO) with { AuthorizedResourceCodes = new[] { "AA01", "CRA1" } };
        Assert.That(IngestionDeliveryOwnership.Allows(context, "SEHAB", "BENEFICIO", "CRA1"), Is.False);
    }

    [TestCase("BENEFICIO", "AA01")]
    [TestCase("SERVICO", "CRA1")]
    [TestCase(null, null)]
    public void Gestor_keeps_its_existing_delivery_domain(string? nature, string? code)
    {
        var context = new AccessContext(Guid.NewGuid(), AccessCredentialType.GESTOR, "SEHAB", "SEHAB", null,
            ["jornada.ingestao.status"], []);
        Assert.That(IngestionDeliveryOwnership.Allows(context, "SEHAB", nature, code), Is.True);
    }

    [Test]
    public void Gestor_does_not_cross_its_persisted_gestor_domain()
    {
        var context = new AccessContext(Guid.NewGuid(), AccessCredentialType.GESTOR, "SEHAB", "SEHAB", null,
            ["jornada.ingestao.status"], []);
        Assert.That(IngestionDeliveryOwnership.Allows(context, "SMADS", "SERVICO", "CRA1"), Is.False);
    }

    [Test]
    public void Unknown_credential_kind_does_not_fall_back_to_gestor()
    {
        var context = TypeContext(AccessCredentialType.BENEFICIO) with { CredentialType = (AccessCredentialType)999 };
        Assert.That(IngestionDeliveryOwnership.Allows(context, "SEHAB", "BENEFICIO", "AA01"), Is.False);
    }

    [Test]
    public void Missing_context_is_denied() =>
        Assert.That(IngestionDeliveryOwnership.Allows(null, "SEHAB", "BENEFICIO", "AA01"), Is.False);

    [Test]
    public void Comparison_matches_existing_case_insensitive_resource_policy()
    {
        var context = TypeContext(AccessCredentialType.BENEFICIO);
        Assert.That(IngestionDeliveryOwnership.Allows(context, "sehab", "beneficio", "aa01"), Is.True);
    }

    [Test]
    public async Task Ownership_does_not_replace_the_existing_scope_policy()
    {
        var context = TypeContext(AccessCredentialType.BENEFICIO) with { Scopes = Array.Empty<string>() };
        Assert.That(IngestionDeliveryOwnership.Allows(context, "SEHAB", "BENEFICIO", "AA01"), Is.True);
        var policy = new MunicipalAccessPolicyEngine();
        Assert.That(await policy.IsAllowedAsync(context, "jornada.ingestao.status", "AA01", null,
            CancellationToken.None), Is.False);
    }
}
