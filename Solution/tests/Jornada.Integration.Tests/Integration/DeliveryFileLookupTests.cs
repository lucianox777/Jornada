using Jornada.Api;
using Jornada.Contracts;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

[TestFixture]
[Category("Integration")]
[NonParallelizable]
public sealed class DeliveryFileLookupTests
{
    [Test]
    public async Task File_lookup_uses_the_authenticated_manager_for_selection_and_count()
    {
        var value = Environment.GetEnvironmentVariable("JORNADA_TEST_SQL_CONNECTION");
        if (string.IsNullOrWhiteSpace(value)) Assert.Ignore("Banco de integração descartável requerido.");
        var catalog = new SqlConnectionStringBuilder(value).InitialCatalog;
        Assert.That(catalog.Equals("JornadaE2E", StringComparison.OrdinalIgnoreCase) ||
                    catalog.Contains("Test", StringComparison.OrdinalIgnoreCase), Is.True);

        var connections = new OperationalSqlAdapter(value!);
        var id = Guid.Parse("10000000-0000-4000-8000-000000000001");
        string fileName;
        await using (var connection = await connections.OpenAsync())
        {
            var scripts = Path.Combine(AppContext.BaseDirectory, "database");
            await SqlBatchRunner.ExecuteCanonicalSchemaAsync(connection, scripts);
            await SqlBatchRunner.ExecuteFileAsync(connection, Path.Combine(scripts, "Jornada_Seed_Dev.sql"));
            await using var command = connection.CreateCommand();
            command.CommandText = "SELECT nome_arquivo FROM bronze.entrega_arquivo WHERE entrega_id=@id";
            command.Parameters.AddWithValue("@id", id);
            fileName = (string)(await command.ExecuteScalarAsync())!;
        }

        var manager = new AccessContext(Guid.NewGuid(), AccessCredentialType.GESTOR, "SMS", "SMS", null,
            ["jornada.ingestao.status"], []);
        var lookup = new SqlDeliveryFileLookup(connections);
        var found = await lookup.FindDeliveryByFileAsync(manager, fileName, CancellationToken.None);
        Assert.That(found, Is.EqualTo(new ResultadoCandidate(id, 1)));
        var other = manager with { PublicCode = "SEHAB", GestorCodigo = "SEHAB" };
        Assert.That(await lookup.FindDeliveryByFileAsync(other, fileName, CancellationToken.None), Is.Null);
        Assert.That(await lookup.FindDeliveryByFileAsync(other, "fixture-ausente.zip", CancellationToken.None), Is.Null);
    }
}
