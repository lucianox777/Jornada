using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit")]
public sealed class V9Stock2097SelectionTests
{
    [Test]
    public async Task Policy_derived_fixture_cannot_enter_the_default_path_or_self_authorize()
    {
        var basis = V9FittedSnapshotTests.CompleteTf4OperationalWinner();
        var parent = V9FittedSnapshot.Create(basis.Payload with
            { UnpublishedTermPolicy = V9TfUnpublishedTermPolicyV9.AbstainCandidate });
        var child = V9Stock2097Snapshot.Derive(parent, parent.ContentSha256);
        var dir = Path.Combine(Path.GetTempPath(), "jornada2097-selection-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        try
        {
            var model = Path.Combine(dir, V9ValidatedOperationalModelFile.FileName(child.ContentSha256));
            await File.WriteAllBytesAsync(model, child.SerializeUtf8());
            var path = Path.Combine(dir, "selection.json");
            await File.WriteAllBytesAsync(path, JsonSerializer.SerializeToUtf8Bytes(
                new V9ConfiguredArtifactLoader.Selection(model, child.ContentSha256)));
            Func<Task> ordinary = async () => { await V9ConfiguredArtifactLoader.LoadAsync(path); };
            Assert.That(Assert.ThrowsAsync<InvalidOperationException>(ordinary)!.Message, Is.EqualTo("STOCK2097_DISABLED"));

            await File.WriteAllBytesAsync(path, JsonSerializer.SerializeToUtf8Bytes(
                new V9ConfiguredArtifactLoader.Selection(model, child.ContentSha256, Stock2097: true)));
            Func<Task> noGrant = async () => { await V9ConfiguredArtifactLoader.LoadControlledAsync(path, null, Guid.NewGuid(), default); };
            Assert.That(Assert.ThrowsAsync<InvalidOperationException>(noGrant)!.Message, Is.EqualTo("STOCK2097_EXPLICIT_GRANT_REQUIRED"));
            Assert.Throws<InvalidDataException>((Action)(() => V9Stock2097Configuration.VerifySnapshots(parent, child)));
        }
        finally { Directory.Delete(dir, true); }
    }
}
