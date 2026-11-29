using Jornada.Api;
using Jornada.Contracts;

namespace Jornada.Tests.Unit;

[TestFixture]
[Category("Unit")]
public sealed class M1IngestionPreBronzeAuthorizationTests
{
    private static AccessContext Context(AccessCredentialType kind) =>
        kind == AccessCredentialType.BENEFICIO
            ? new(Guid.NewGuid(), kind, "AA01", "SEHAB", "AA01",
                ["jornada.ingestao.write"], ["AA01"])
            : new(Guid.NewGuid(), kind, "CRA1", "SMADS", "CRA1",
                ["jornada.ingestao.write"], ["CRA1"]);

    [TestCase(AccessCredentialType.BENEFICIO, IntegrationNature.SERVICO, "AA01")]
    [TestCase(AccessCredentialType.BENEFICIO, IntegrationNature.BENEFICIO, "CRA1")]
    [TestCase(AccessCredentialType.SERVICO, IntegrationNature.BENEFICIO, "CRA1")]
    [TestCase(AccessCredentialType.SERVICO, IntegrationNature.SERVICO, "AA01")]
    public void Wrong_nature_or_type_is_denied_before_sql_and_bronze(
        AccessCredentialType kind, IntegrationNature nature, string code)
        => AssertDenied(Context(kind), nature, code);

    [TestCase(AccessCredentialType.BENEFICIO)]
    [TestCase(AccessCredentialType.SERVICO)]
    public void Missing_authorized_code_is_denied_before_sql(AccessCredentialType kind)
    {
        var ctx = Context(kind) with { AuthorizedResourceCodes = Array.Empty<string>() };
        AssertDenied(ctx, kind == AccessCredentialType.BENEFICIO
            ? IntegrationNature.BENEFICIO : IntegrationNature.SERVICO, ctx.TipoCodigo);
    }

    [TestCase(AccessCredentialType.BENEFICIO)]
    [TestCase(AccessCredentialType.SERVICO)]
    public void Cadastral_only_manifest_is_denied_for_type_credential(AccessCredentialType kind)
        => AssertDenied(Context(kind), null, null);

    private static void AssertDenied(AccessContext context, IntegrationNature? nature, string? typeCode)
    {
        // Null dependencies prove rejection happens before SQL or Bronze use.
        var service = new SqlIngestionService(null!, null!);
        var manifest = new IngestionPackageManifest(
            2, 1, context.GestorCodigo, nature, typeCode,
            typeCode is null ? null : 1, DateTimeOffset.UtcNow);
        using var stream = new MemoryStream(new byte[] { 1, 2, 3 });
        NUnit.Framework.AsyncTestDelegate action = async () =>
        {
            await service.ReceivePackageAsync(context, "m1-early-reject", manifest,
                "synthetic.zip", stream, stream.Length, new string('a', 64), CancellationToken.None);
        };
        Assert.ThrowsAsync<IngestionAccessDeniedException>(action);
    }
}
