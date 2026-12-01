using System.Text.Json;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit"), NonParallelizable]
public sealed class V9DevHttpCohortAdmissionTests
{
    [Test]
    public async Task OnlyExactWorkflowAndCorpusAreAdmittedBeforeSql()
    {
        using var stream = typeof(V9DevE2EFullCommand).Assembly.GetManifestResourceStream("E2eHttp10kAdmission.json")!;
        var values = (await JsonSerializer.DeserializeAsync<Dictionary<string, string>>(stream))!;
        using var fixture = new TemporaryCohortRoot();
        values["JORNADA_V9_E2E_PRIVATE_ROOT"] = fixture.Path;
        values["GITHUB_SHA"] = values["GITHUB_WORKFLOW_SHA"] = values["JORNADA_E2E_EXACT_SHA"] = new string('a', 40);
        var saved = values.Keys.ToDictionary(k => k, Environment.GetEnvironmentVariable);
        try
        {
            foreach (var (key, value) in values) Environment.SetEnvironmentVariable(key, value);
            var input = new Dictionary<string, object>
            {
                ["inputFingerprint"] = "5ef4212d3618373775ddb54263a0685b3f46a579ed3ed7e85ba46c07857fdcb8",
                ["originalVersionsDigest"] = "8b2b5ec25634c068fe2a7c9ee8f86869c72f160e53ea2592d7838119df74bf14",
                ["baseIdentities"] = 10000, ["versions"] = 23204
            };
            var path = Path.Combine(fixture.Path, "cohort-input.json");
            await File.WriteAllTextAsync(path, JsonSerializer.Serialize(input));
            await V9DevE2EFullCommand.VerifyHttpCohortAdmissionAsync();
            foreach (var (key, value) in values.Where(x => x.Key != "JORNADA_V9_E2E_PRIVATE_ROOT"))
            {
                Environment.SetEnvironmentVariable(key, "invalid");
                Assert.ThrowsAsync<InvalidOperationException>((Func<Task>)V9DevE2EFullCommand.VerifyHttpCohortAdmissionAsync, key);
                Environment.SetEnvironmentVariable(key, value);
            }
            foreach (var key in input.Keys.ToArray())
            {
                var changed = new Dictionary<string, object>(input) { [key] = input[key] is int ? 1 : "different" };
                await File.WriteAllTextAsync(path, JsonSerializer.Serialize(changed));
                Assert.ThrowsAsync<InvalidDataException>((Func<Task>)V9DevE2EFullCommand.VerifyHttpCohortAdmissionAsync, key);
            }
        }
        finally
        {
            foreach (var (key, value) in saved) Environment.SetEnvironmentVariable(key, value);
        }
    }

    private sealed class TemporaryCohortRoot : IDisposable
    {
        public string Path { get; } = Directory.CreateTempSubdirectory().FullName;
        public void Dispose() => Directory.Delete(Path, recursive: true);
    }
}
