using System.Text.Json;
using Jornada.Contracts;
using Microsoft.Extensions.Configuration;
using Jornada.Linkage.Runner;
using Jornada.Linkage.Core;
using Jornada.Operational.Sql;

namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit"), NonParallelizable]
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

    [Test]
    public void Queue_precheck_preserves_original_pin_and_requires_bound_experimental_grant()
    {
        var keys = new[] { "JORNADA_RUNTIME_MODE", "DOTNET_ENVIRONMENT", "JORNADA_V9_DEV_ATTEMPT" };
        var previous = keys.ToDictionary(k => k, Environment.GetEnvironmentVariable);
        var attempt = Guid.NewGuid();
        try
        {
            Environment.SetEnvironmentVariable(keys[0], "DEV");
            Environment.SetEnvironmentVariable(keys[1], "Development");
            Environment.SetEnvironmentVariable(keys[2], attempt.ToString("D"));
            var config = new ConfigurationBuilder().AddInMemoryCollection(new Dictionary<string,string?>
            {
                ["Linkage:V9DevDeliveryQueue"] = "true",
                [V9BlockingMaintenanceGate.AttemptSetting] = attempt.ToString("D"),
                [V9BlockingMaintenanceGate.EnabledSetting] = "true",
                [V9ControlledDevCohortScorer.DiagnosticFixtureSetting] = "false",
                [V9Stock2097Configuration.EnabledSetting] = "true"
            }).Build();
            var winner = new string('a', 64);
            var grant = new RunnerThresholdGrant(Guid.NewGuid(), attempt, new string('b',64), "",
                new V9CalibratorThresholds(.95m,.05m,.01m,.05m)) { Stock2097 = true, WinnerSha256 = winner };
            Assert.Multiple((Action)(() =>
            {
                Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, V9DevRunnerSetup.Campaign38Winner), Is.True);
                Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, winner), Is.False);
                Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, winner, null), Is.False);
                Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, winner, grant), Is.True);
                Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, winner, grant with { Stock2097 = false }), Is.False);
                Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, winner, grant with { Id = Guid.Empty }), Is.False);
                Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, winner, grant with { Attempt = Guid.NewGuid() }), Is.False);
                Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, winner, grant with { WinnerSha256 = new string('c',64) }), Is.False);
            }));
            config[V9Stock2097Configuration.EnabledSetting] = "false";
            Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, winner, grant), Is.False);
            config[V9Stock2097Configuration.EnabledSetting] = "true";
            config[V9BlockingMaintenanceGate.EnabledSetting] = "false";
            Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, winner, grant), Is.False);
        }
        finally { foreach (var (key,value) in previous) Environment.SetEnvironmentVariable(key,value); }
    }

}
