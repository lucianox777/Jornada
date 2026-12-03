using System.Text.RegularExpressions;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

[TestFixture]
[NonParallelizable]
[Category("Integration")]
public sealed class GoldUuidRecompositionTests
{
    [Test]
    public async Task Current_membership_gold_replay_rollback_and_concurrent_recomposition_match_historical_contract()
    {
        var connectionString = Environment.GetEnvironmentVariable("JORNADA_TEST_SQL_CONNECTION")
            ?? throw new InvalidOperationException("Integration SQL fixture missing.");
        await using var first = new SqlConnection(connectionString);
        await first.OpenAsync();
        var db = Path.Combine(AppContext.BaseDirectory, "database");
        await SqlBatchRunner.ExecuteCanonicalSchemaAsync(first, db);
        await SqlBatchRunner.ExecuteFileAsync(first, Path.Combine(db, "Jornada_Seed_Dev.sql"));

        // Compile the exact pre-migration batch under a second name in this test database.
        const string definition = "CREATE OR ALTER PROCEDURE identidade.sp_recompor_gold_pessoa";
        var historical = await File.ReadAllTextAsync(Path.Combine(db, "migrations", "20260921_Pessoa_V5_Contrato_371.sql"));
        var batch = Regex.Split(historical, @"^\s*GO\s*$", RegexOptions.Multiline | RegexOptions.IgnoreCase)
            .Single(part => part.Contains(definition, StringComparison.Ordinal));
        await ExecuteAsync(first, batch.Replace(definition, "CREATE OR ALTER PROCEDURE #GoldUuidHistoricalOracle", StringComparison.Ordinal));
        await SqlBatchRunner.ExecuteFileAsync(first, Path.Combine(db, "tests", "20261203_Gold_UUID_Equivalencia.sql"));

        var target = Guid.Parse(await ScalarAsync(first, "SELECT TOP(1) CONVERT(char(36),pessoa_uuid) FROM gold.pessoa ORDER BY pessoa_uuid"));
        var recompose = $"EXEC identidade.sp_recompor_gold_pessoa '{target:D}';";
        const string checksum = "SELECT (SELECT * FROM gold.pessoa ORDER BY pessoa_uuid FOR JSON PATH, INCLUDE_NULL_VALUES)";
        var initial = await ScalarAsync(first, checksum);
        // Hold the newly written row until the concurrent reader/writer attempts the same UUID.
        await ExecuteAsync(first, "BEGIN TRANSACTION; " + recompose);
        await using var second = new SqlConnection(connectionString);
        await second.OpenAsync();
        await ExecuteAsync(second, "SET LOCK_TIMEOUT 1000;");
        var timeout = Assert.ThrowsAsync<SqlException>((Func<Task>)(() => ExecuteAsync(second, recompose)));
        Assert.That(timeout!.Number, Is.EqualTo(1222));
        await ExecuteAsync(first, "ROLLBACK");
        Assert.That(await ScalarAsync(second, checksum), Is.EqualTo(initial));
        await ExecuteAsync(second, "BEGIN TRANSACTION; " + recompose + " ROLLBACK;");
    }

    private static async Task ExecuteAsync(SqlConnection db, string sql)
    {
        await using var command = db.CreateCommand();
        command.CommandText = sql;
        command.CommandTimeout = 90;
        await command.ExecuteNonQueryAsync();
    }

    private static async Task<string> ScalarAsync(SqlConnection db, string sql)
    {
        await using var command = db.CreateCommand();
        command.CommandText = sql;
        return (string)(await command.ExecuteScalarAsync())!;
    }
}
