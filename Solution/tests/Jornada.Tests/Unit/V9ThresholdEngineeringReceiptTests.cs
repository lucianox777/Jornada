using System.Security.Cryptography;
using System.Text.Json;
using Jornada.Linkage.Core;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Unit;

public sealed partial class V9ControlledDevFullSqlR1Tests
{
    [Test, Explicit("Vínculo entre recibo próprio, artefato de controle e fronteira do Runner")]
    public async Task EngineeringReceiptBindsOnlyControlFixture()
    {
        const string winner = "eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09";
        const string report = "93bb45f3a68f47f05665ee03ba9158da59c7ae97ccd9db8baf0815bf0d241e3e";
        var solution = new DirectoryInfo(TestContext.CurrentContext.TestDirectory);
        while (solution is not null && !File.Exists(Path.Combine(solution.FullName, "Jornada.sln")))
            solution = solution.Parent;
        var path = Path.Combine(solution!.FullName, "tests/lower38/engineering-threshold-receipt.json");
        var bytes = await File.ReadAllBytesAsync(path);
        Assert.That(Convert.ToHexStringLower(SHA256.HashData(bytes)), Is.EqualTo(report));
        using var document = JsonDocument.Parse(bytes);
        var root = document.RootElement;
        Assert.That(root.GetProperty("winnerSha256").GetString(), Is.EqualTo(winner));
        Assert.That(root.GetProperty("scientificValidation").GetBoolean(), Is.False);
        var directory = Environment.GetEnvironmentVariable("JORNADA_THRESHOLD_CONTROL_OUTPUT")!;
        var artifact = Path.Combine(directory, "abstain-control", V9ValidatedOperationalModelFile.FileName(winner));
        var snapshot = await V9ValidatedOperationalModelFile.ReadPinnedAsync(artifact);
        Assert.That(snapshot.ContentSha256, Is.EqualTo(winner));
        var parameters = root.GetProperty("parameters").Deserialize<V9CalibratorThresholds>(JsonSerializerOptions.Web);
        Assert.That(parameters, Is.EqualTo(new V9CalibratorThresholds()));
        Assert.That(parameters!.Upper, Is.EqualTo(snapshot.Payload.Threshold));
        var selection = Path.GetTempFileName();
        try
        {
            await File.WriteAllBytesAsync(selection, JsonSerializer.SerializeToUtf8Bytes(
                new V9ConfiguredArtifactLoader.Selection(artifact, winner, path, Guid.NewGuid())));
            var readGrant = false;
            Func<Task> load = async () => { await V9ConfiguredArtifactLoader.LoadControlledAsync(selection,
                (_, _) => { readGrant = true; return Task.FromResult(SHA256.HashData(bytes)); },
                Guid.NewGuid(), default); };
            var rejection = Assert.ThrowsAsync<InvalidOperationException>(load);
            Assert.That(rejection!.Message, Is.EqualTo("RUNNER_V9_THRESHOLD_MASTER_GRANT_REQUIRED"));
            Assert.That(readGrant, Is.False);
        }
        finally { File.Delete(selection); }
    }
}
