using Jornada.Linkage.Runner;

namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit"), NonParallelizable]
public sealed class V9DevE2EFullAdmissionTests
{
    private static readonly string[] Variables =
    [
        "GITHUB_ACTIONS", "GITHUB_REPOSITORY", "GITHUB_EVENT_NAME",
        "JORNADA_V9_PHASE4_MATRIX", "JORNADA_V9_FULL_DIAGNOSTIC",
        "JORNADA_V9_PHASE4_SCALE", "JORNADA_E2E_HTTP_VOLUME_COUNT"
    ];

    private Dictionary<string, string?> original = null!;

    [SetUp]
    public void SetUp()
    {
        original = Variables.ToDictionary(x => x, Environment.GetEnvironmentVariable);
        AdmitDiagnostic();
    }

    [TearDown]
    public void TearDown()
    {
        foreach (var (name, value) in original)
            Environment.SetEnvironmentVariable(name, value);
    }

    [Test]
    public void Diagnostic51835ProfileReachesRunnerAdmissionWithoutRunningFull()
    {
        Assert.That(V9DevE2EFullCommand.DiagnosticPopulation, Is.EqualTo(10000));
        Assert.That(V9DevE2EFullCommand.ScaleAdmitted, Is.True);
    }

    [Test]
    public void Optimized4kReachesRunnerAdmissionWithoutStartingFull()
    {
        Environment.SetEnvironmentVariable("JORNADA_V9_PHASE4_SCALE", "optimized4k");
        Environment.SetEnvironmentVariable("JORNADA_E2E_HTTP_VOLUME_COUNT", "4000");
        Assert.That(V9DevE2EFullCommand.DiagnosticPopulation, Is.EqualTo(4000));
        Assert.That(V9DevE2EFullCommand.ScaleAdmitted, Is.True);
    }

    [TestCase("JORNADA_V9_PHASE4_SCALE", "diagnostic10k")]
    [TestCase("JORNADA_V9_PHASE4_SCALE", "comparable")]
    [TestCase("JORNADA_V9_PHASE4_SCALE", "challenge")]
    [TestCase("JORNADA_E2E_HTTP_VOLUME_COUNT", "4000")]
    [TestCase("GITHUB_ACTIONS", "false")]
    [TestCase("GITHUB_REPOSITORY", "other/repository")]
    [TestCase("GITHUB_EVENT_NAME", "push")]
    [TestCase("JORNADA_V9_PHASE4_MATRIX", "false")]
    [TestCase("JORNADA_V9_FULL_DIAGNOSTIC", "false")]
    public void UnauthorizedScopeDoesNotReachRunnerAdmission(string name, string value)
    {
        Environment.SetEnvironmentVariable(name, value);
        Assert.That(V9DevE2EFullCommand.ScaleAdmitted, Is.False);
    }

    [Test]
    public void Diagnostic51835ReadsSqlTransactionStateWithItsExactSmallintType()
    {
        var dir = new DirectoryInfo(TestContext.CurrentContext.TestDirectory);
        while (dir is not null && !Directory.Exists(Path.Combine(dir.FullName, "Solution")))
            dir = dir.Parent;
        if (dir is null) throw new DirectoryNotFoundException("Solution");
        var source = File.ReadAllText(Path.Combine(dir.FullName, "Solution", "src",
            "Jornada.Linkage.Runner", "V9DevE2EFullCommand.cs"));

        Assert.Multiple((Action)(() =>
        {
            Assert.That(source, Does.Contain(
                "diagnosticConnectionXactState = reader.GetInt16(13)"));
            Assert.That(source, Does.Not.Contain(
                "diagnosticConnectionXactState = reader.GetInt32(13)"));
            Assert.That(source, Does.Contain(
                "diagnosticConnectionTranCount = reader.GetInt32(14)"));
        }));
    }

    private static void AdmitDiagnostic()
    {
        Environment.SetEnvironmentVariable("GITHUB_ACTIONS", "true");
        Environment.SetEnvironmentVariable("GITHUB_REPOSITORY", "lucianox777/Jornada");
        Environment.SetEnvironmentVariable("GITHUB_EVENT_NAME", "pull_request");
        Environment.SetEnvironmentVariable("JORNADA_V9_PHASE4_MATRIX", "true");
        Environment.SetEnvironmentVariable("JORNADA_V9_FULL_DIAGNOSTIC", "true");
        Environment.SetEnvironmentVariable("JORNADA_V9_PHASE4_SCALE", "diagnostic51835-10k");
        Environment.SetEnvironmentVariable("JORNADA_E2E_HTTP_VOLUME_COUNT", "10000");
    }
}
