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
        await VerifyContractAsync(connectionString, null);
    }

    [Test]
    public async Task Incremental_publication_preserves_current_links_names_replay_and_locking()
    {
        var id = Guid.NewGuid();
        var options = new SqlConnectionStringBuilder(Environment.GetEnvironmentVariable("JORNADA_TEST_SQL_CONNECTION")
            ?? throw new InvalidOperationException("Integration SQL fixture missing.")) { InitialCatalog = "master", Pooling = false };
        await using var master = new SqlConnection(options.ConnectionString);
        await master.OpenAsync();
        var name = "JornadaV9Dev_" + id.ToString("N");
        await ExecuteAsync(master, $"CREATE DATABASE [{name}]");
        try
        {
            options.InitialCatalog = name;
            await VerifyContractAsync(options.ConnectionString, id);
        }
        finally
        {
            await ExecuteAsync(master, $"ALTER DATABASE [{name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [{name}]");
        }
    }

    private static async Task VerifyContractAsync(string connectionString, Guid? attempt)
    {
        await using var first = new SqlConnection(connectionString);
        await first.OpenAsync();
        var db = Path.Combine(AppContext.BaseDirectory, "database");
        await SqlBatchRunner.ExecuteCanonicalSchemaAsync(first, db);
        await SqlBatchRunner.ExecuteFileAsync(first, Path.Combine(db, "Jornada_Seed_Dev.sql"));

        var currentLink = await ScalarAsync(first, "SELECT OBJECT_DEFINITION(OBJECT_ID(N'identidade.v_calculo_vinculo_corrente'))");
        // OBJECT_DEFINITION preserves the comments preceding the canonical view declaration.
        var viewHeader = new Regex(@"^[ \t]*CREATE(?:\s+OR\s+ALTER)?\s+VIEW\s+identidade\.v_calculo_vinculo_corrente\s+AS\b",
            RegexOptions.IgnoreCase | RegexOptions.Multiline);
        Assert.That(viewHeader.Matches(currentLink), Has.Count.EqualTo(1));
        await ExecuteAsync(first, viewHeader.Replace(currentLink, "CREATE PROCEDURE #CurrentLinkBeforePerformance AS", 1));
        if (attempt is Guid id)
        {
            var installer = await File.ReadAllTextAsync(Path.Combine(db, "Jornada_Dev_Incremental_Publicacao.sql"));
            // This fixture uses the same SQLCMD files and GO boundaries as the administrator.
            var includes = new Regex(@"^:r database/(migrations/[A-Za-z0-9_]+\.sql)\s*$", RegexOptions.Multiline);
            var expanded = includes.Replace(installer, match => File.ReadAllText(Path.Combine(db, match.Groups[1].Value)));
            expanded = Regex.Replace(expanded, @"^:on error exit\s*$", "", RegexOptions.Multiline | RegexOptions.IgnoreCase);
            var batches = Regex.Split(expanded, @"^\s*GO\s*$", RegexOptions.Multiline | RegexOptions.IgnoreCase)
                .Where(part => !string.IsNullOrWhiteSpace(part)).ToArray();
            var denied = Assert.ThrowsAsync<SqlException>((Func<Task>)(() => ExecuteAsync(first, batches[0])));
            Assert.That(denied!.Number, Is.EqualTo(52993));
            await ExecuteAsync(first, $"EXEC sys.sp_addextendedproperty N'Jornada.EnvironmentProfile',N'Development'; " +
                $"EXEC sys.sp_addextendedproperty N'Jornada.V9.DevAttempt',N'{id:D}';");
            const string nameTrigger = "SELECT OBJECT_DEFINITION(OBJECT_ID(N'gold.tr_pessoa_nome_publicacao'))";
            var canonicalTrigger = await ScalarAsync(first, nameTrigger);
            foreach (var batchToApply in batches)
                await ExecuteAsync(first, batchToApply);
            Assert.That((await ScalarAsync(first, nameTrigger)).Trim(), Is.EqualTo(canonicalTrigger.Trim()),
                "O instalador DEV deve conservar a busca canônica por UUID da #2000.");
        }

        // Compile the exact pre-migration batch under a second name in this test database.
        const string definition = "CREATE OR ALTER PROCEDURE identidade.sp_recompor_gold_pessoa";
        var historical = await File.ReadAllTextAsync(Path.Combine(db, "migrations", "20260921_Pessoa_V5_Contrato_371.sql"));
        var batch = Regex.Split(historical, @"^\s*GO\s*$", RegexOptions.Multiline | RegexOptions.IgnoreCase)
            .Single(part => part.Contains(definition, StringComparison.Ordinal));
        await ExecuteAsync(first, batch.Replace(definition, "CREATE OR ALTER PROCEDURE #GoldUuidHistoricalOracle", StringComparison.Ordinal));
        await SqlBatchRunner.ExecuteFileAsync(first, Path.Combine(db, "tests", "20261203_Gold_UUID_Equivalencia.sql"));
        await SqlBatchRunner.ExecuteFileAsync(first, Path.Combine(db, "tests", "20261204_Gold_Precedencia_Documental.sql"));

        await ExecuteAsync(first, "EXEC identidade.sp_conferir_vinculo_vigente;");
        // Exercise a batch and a singleton on published history. An unrelated missing
        // row must stay missing until its own observation is submitted for repair.
        await ExecuteAsync(first, """
            BEGIN TRANSACTION;
            DECLARE @batch identidade.ObservacoesVinculo, @other identidade.ObservacoesVinculo;
            INSERT @batch SELECT TOP (2) pessoa_observacao_id FROM identidade.vinculo_vigente ORDER BY pessoa_observacao_id;
            INSERT @other SELECT TOP (1) v.pessoa_observacao_id FROM identidade.vinculo_vigente v
                WHERE NOT EXISTS (SELECT 1 FROM @batch b WHERE b.pessoa_observacao_id=v.pessoa_observacao_id)
                ORDER BY v.pessoa_observacao_id;
            IF (SELECT COUNT(*) FROM @batch)<>2 OR (SELECT COUNT(*) FROM @other)<>1
                THROW 52996,'Fixture de recalculo incompleta.',1;
            DELETE FROM identidade.vinculo_vigente WHERE pessoa_observacao_id IN
                (SELECT pessoa_observacao_id FROM @batch UNION ALL SELECT pessoa_observacao_id FROM @other);
            -- Seis IDs ausentes simulam exclusões e mantêm as duas linhas reais no limite de oito.
            INSERT @batch VALUES (-1),(-2),(-3),(-4),(-5),(-6);
            EXEC identidade.sp_atualizar_vinculo_vigente @batch;
            IF (SELECT COUNT(*) FROM identidade.vinculo_vigente v JOIN @batch b ON b.pessoa_observacao_id=v.pessoa_observacao_id)<>2
                OR EXISTS (SELECT 1 FROM identidade.vinculo_vigente v JOIN @other o ON o.pessoa_observacao_id=v.pessoa_observacao_id)
                THROW 52996,'Escopo do recalculo divergiu.',1;
            DELETE FROM identidade.vinculo_vigente WHERE pessoa_observacao_id IN (SELECT pessoa_observacao_id FROM @batch);
            INSERT @batch VALUES(-7);
            EXEC identidade.sp_atualizar_vinculo_vigente @batch;
            IF (SELECT COUNT(*) FROM identidade.vinculo_vigente v JOIN @batch b ON b.pessoa_observacao_id=v.pessoa_observacao_id)<>2
                THROW 52996,'Nono id do lote perdeu cobertura.',1;
            EXEC identidade.sp_atualizar_vinculo_vigente @other;
            EXEC identidade.sp_conferir_vinculo_vigente;
            ROLLBACK TRANSACTION;
            """);
        await ExecuteAsync(first, "BEGIN TRANSACTION; DELETE FROM identidade.vinculo_vigente WHERE pessoa_observacao_id=(SELECT MIN(pessoa_observacao_id) FROM identidade.vinculo_vigente);");
        var missingLink = Assert.ThrowsAsync<SqlException>((Func<Task>)(() => ExecuteAsync(first, "EXEC identidade.sp_conferir_vinculo_vigente;")));
        Assert.That(missingLink!.Number, Is.EqualTo(52995));
        await ExecuteAsync(first, "IF @@TRANCOUNT>0 ROLLBACK; EXEC identidade.sp_conferir_vinculo_vigente;");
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

        const string editLink = """
            UPDATE identidade.vinculo_fonte SET motivo=N'CONTROLE_TRANSACIONAL'
            WHERE vinculo_id=(SELECT MIN(vinculo_id) FROM identidade.v_vinculo_corrente
                              WHERE metodo_resolucao=N'CPF_DETERMINISTICO');
            IF @@ROWCOUNT<>1 THROW 52996,'Controle concorrente sem vinculo de referencia.',1;
            EXEC identidade.sp_conferir_vinculo_vigente;
            """;
        await ExecuteAsync(first, "BEGIN TRANSACTION; " + editLink);
        var busy = Assert.ThrowsAsync<SqlException>((Func<Task>)(() => ExecuteAsync(second, editLink)));
        Assert.That(busy!.Number, Is.EqualTo(1222));
        await ExecuteAsync(first, "ROLLBACK; EXEC identidade.sp_conferir_vinculo_vigente;");
        await ExecuteAsync(second, "BEGIN TRANSACTION; " + editLink + " ROLLBACK;");
        await ExecuteAsync(second, "EXEC identidade.sp_conferir_vinculo_vigente;");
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
