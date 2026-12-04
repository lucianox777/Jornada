namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit")]
public sealed class Dt05ReplayExecutableContractsTests
{
    private static string Root()
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        while (dir is not null && !Directory.Exists(Path.Combine(dir.FullName, "database", "migrations")))
            dir = dir.Parent;
        return dir?.FullName ?? throw new DirectoryNotFoundException("Solution root");
    }

    [Test]
    public void Historical_schema_preserves_executable_contract_identities()
    {
        var root = Root();
        var migration = File.ReadAllText(Path.Combine(root, "database", "migrations",
            "20261002_Linkage_Replay_Executable_Contracts_DT05.sql"));
        Assert.Multiple((Action)(() =>
        {
            Assert.That(migration, Does.Contain("schema_version IN(1,2)"));
            Assert.That(migration, Does.Contain("schema v2 exige contratos executáveis exatos"));
            Assert.That(migration, Does.Contain("normalization_version"));
            Assert.That(migration, Does.Contain("resolution_catalog_version"));
            Assert.That(migration, Does.Contain("projection_schema_version"));
            Assert.That(migration, Does.Contain("projection_fingerprint_sha256"));
        }));
    }
}
