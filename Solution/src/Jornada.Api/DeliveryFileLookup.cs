using System.Data;
using Jornada.Contracts;
using Jornada.Operational.Sql;
using Microsoft.Data.SqlClient;

namespace Jornada.Api;

internal interface IDeliveryFileLookup
{
    Task<ResultadoCandidate?> FindDeliveryByFileAsync(AccessContext context, string nomeArquivo, CancellationToken ct);
}

internal sealed class SqlDeliveryFileLookup(IOperationalSqlAdapter connections) : IDeliveryFileLookup
{
    public async Task<ResultadoCandidate?> FindDeliveryByFileAsync(
        AccessContext context, string nomeArquivo, CancellationToken ct)
    {
        var isManager = context.CredentialType == AccessCredentialType.GESTOR;
        if (!isManager && !IngestionDeliveryOwnership.Allows(context, context.GestorCodigo,
                context.CredentialType.ToString(), context.TipoCodigo))
            return null;

        await using var connection = await connections.OpenAsync(ct);
        await using var command = connection.CreateCommand();
        command.CommandText = $"""
            SELECT TOP(1) e.entrega_id, COUNT_BIG(*) OVER() AS entregas_encontradas
            FROM ingestao.entrega e
            JOIN ref.gestor g ON g.gestor_id=e.gestor_id
            JOIN bronze.entrega_arquivo b ON b.entrega_id=e.entrega_id
            WHERE g.codigo=@gestor
              AND b.nome_arquivo=@nomeArquivo
              AND (@gestorScope=1 OR (e.natureza=@natureza AND e.tipo_registro_id IN ({IngestionDeliveryOwnership.GrantedTypeIds})))
            ORDER BY e.recebido_em DESC,e.entrega_id DESC;
            """;
        command.Parameters.Add(new SqlParameter("@gestor", SqlDbType.NVarChar, 30) { Value = context.GestorCodigo });
        command.Parameters.Add(new SqlParameter("@gestorScope", SqlDbType.Bit) { Value = isManager });
        IngestionDeliveryOwnership.BindGrant(command, context, "jornada.ingestao.status");
        command.Parameters.Add(new SqlParameter("@nomeArquivo", SqlDbType.NVarChar, 260) { Value = nomeArquivo });
        await using var reader = await command.ExecuteReaderAsync(ct);
        return await reader.ReadAsync(ct) ? new ResultadoCandidate(reader.GetGuid(0), reader.GetInt64(1)) : null;
    }
}
