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


    [TestCase("DEV", "Development", true)]
    [TestCase("DEV", "Production", false)]
    [TestCase("PROD", "Development", false)]
    [TestCase("HML", "Homologation", false)]
    public void Accepted_profile_reuses_measured_digests_and_cannot_admit_HML_or_PROD(
        string mode, string environment, bool allowed)
    {
        var directory = new DirectoryInfo(TestContext.CurrentContext.TestDirectory);
        while (directory is not null && !File.Exists(Path.Combine(directory.FullName,
                   "config/development/v9-stock2097-accepted.json"))) directory = directory.Parent;
        Assert.That(directory, Is.Not.Null, "Versioned DEV profile must be present.");
        var solution = directory!.FullName;
        var file = Path.Combine(solution, "config/development/v9-stock2097-accepted.json");
        using var profile = JsonDocument.Parse(File.ReadAllBytes(file));
        using var receipt = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(solution,
            "docs/Evidencia_Recibo_D8_Estoque_2097_20261215.txt")));
        var p = profile.RootElement;
        var d = receipt.RootElement.GetProperty("derivation");
        Assert.Multiple((Action)(() =>
        {
            Assert.That(p.GetProperty("environment").GetString(), Is.EqualTo("Development"));
            Assert.That(p.GetProperty("runtimeMode").GetString(), Is.EqualTo("DEV"));
            Assert.That(p.GetProperty("disposableAttemptRequired").GetBoolean(), Is.True);
            Assert.That(p.GetProperty("operatorGrantRequired").GetBoolean(), Is.True);
            Assert.That(p.GetProperty("parentSha256").GetString(), Is.EqualTo(d.GetProperty("parentSha256").GetString()));
            Assert.That(p.GetProperty("winnerSha256").GetString(), Is.EqualTo(d.GetProperty("winnerSha256").GetString()));
            Assert.That(p.GetProperty("configurationSha256").GetString(), Is.EqualTo(d.GetProperty("configurationSha256").GetString()));
        }));
        var config = new ConfigurationBuilder().AddJsonStream(new MemoryStream(
            System.Text.Encoding.UTF8.GetBytes(p.GetProperty("configuration").GetRawText()))).Build();
        var attempt = Guid.NewGuid();
        config["Linkage:V9DevDeliveryQueue"] = "true";
        config[V9BlockingMaintenanceGate.AttemptSetting] = attempt.ToString("D");
        var grant = new RunnerThresholdGrant(Guid.NewGuid(), attempt,
            p.GetProperty("configurationSha256").GetString()!, "",
            new V9CalibratorThresholds(.95m, .05m, .01m, .05m))
            { Stock2097 = true, WinnerSha256 = p.GetProperty("winnerSha256").GetString()! };
        var keys = new[] { "JORNADA_RUNTIME_MODE", "DOTNET_ENVIRONMENT", "JORNADA_V9_DEV_ATTEMPT" };
        var previous = keys.ToDictionary(k => k, Environment.GetEnvironmentVariable);
        try
        {
            Environment.SetEnvironmentVariable(keys[0], mode);
            Environment.SetEnvironmentVariable(keys[1], environment);
            Environment.SetEnvironmentVariable(keys[2], attempt.ToString("D"));
            Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, grant.WinnerSha256, grant), Is.EqualTo(allowed));
            Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, grant.WinnerSha256, null), Is.False);
            Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, grant.WinnerSha256,
                grant with { Attempt = Guid.NewGuid() }), Is.False);
            config[V9Stock2097Configuration.EnabledSetting] = "false";
            Assert.That(V9DevQueueCommand.QueueEnabled(config, attempt, grant.WinnerSha256, grant), Is.False);
        }
        finally { foreach (var (key, value) in previous) Environment.SetEnvironmentVariable(key, value); }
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
