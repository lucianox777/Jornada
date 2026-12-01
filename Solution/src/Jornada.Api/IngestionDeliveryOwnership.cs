using Jornada.Contracts;

using Microsoft.Data.SqlClient;
using System.Data;

namespace Jornada.Api;

/// <summary>
/// Restricts disclosure of an existing Entrega to its persisted resource.
/// This is an ownership predicate, not authentication, scope authorization,
/// catalog/contract validation or permission to enable BENEFICIO/SERVICO.
/// Callers must keep the existing authorization policies and Gestor SQL filter.
/// </summary>
internal static class IngestionDeliveryOwnership
{
    // Both the presented authorization and the current catalog grant must authorize the resource.
    internal const string GrantedTypeIds = """
        SELECT tr.tipo_registro_id FROM controle.credencial_api c
        JOIN ref.tipo_registro tr ON tr.tipo_registro_id=c.tipo_registro_id AND tr.gestor_id=c.gestor_id
        JOIN ref.gestor g ON g.gestor_id=c.gestor_id
        WHERE c.credencial_id=@credentialId AND c.tipo_credencial=@natureza AND c.codigo_publico=@tipo
          AND c.ativo=1 AND tr.ativo=1 AND g.ativo=1 AND tr.natureza=@natureza AND tr.codigo=@tipo
          AND g.codigo=@gestor AND EXISTS (
            SELECT 1 FROM STRING_SPLIT(c.scopes,' ') WHERE value=@requiredScope)
        """;

    internal static void BindGrant(SqlCommand command, AccessContext context, string scope)
    {
        command.Parameters.Add(new SqlParameter("@credentialId", SqlDbType.UniqueIdentifier) { Value = context.CredentialId });
        command.Parameters.Add(new SqlParameter("@natureza", SqlDbType.NVarChar, 30) { Value = context.CredentialType.ToString() });
        command.Parameters.Add(new SqlParameter("@tipo", SqlDbType.Char, 4) { Value = (object?)context.TipoCodigo ?? DBNull.Value });
        command.Parameters.Add(new SqlParameter("@requiredScope", SqlDbType.NVarChar, 80) { Value = scope });
    }

    internal static bool Allows(
        AccessContext? context,
        string? deliveryGestor,
        string? deliveryNature,
        string? deliveryTypeCode)
    {
        if (context is null || string.IsNullOrWhiteSpace(context.GestorCodigo)
            || string.IsNullOrWhiteSpace(deliveryGestor)
            || !string.Equals(context.GestorCodigo, deliveryGestor, StringComparison.OrdinalIgnoreCase))
            return false;

        // Keep the existing Gestor domain, including purely cadastral deliveries.
        // Existing route/scope policies remain mandatory outside this predicate.
        if (context.CredentialType == AccessCredentialType.GESTOR)
            return true;

        var requiredNature = context.CredentialType switch
        {
            AccessCredentialType.BENEFICIO => nameof(IntegrationNature.BENEFICIO),
            AccessCredentialType.SERVICO => nameof(IntegrationNature.SERVICO),
            _ => null
        };

        return requiredNature is not null
            && !string.IsNullOrWhiteSpace(context.TipoCodigo)
            && !string.IsNullOrWhiteSpace(context.PublicCode)
            && !string.IsNullOrWhiteSpace(deliveryTypeCode)
            && string.Equals(requiredNature, deliveryNature, StringComparison.OrdinalIgnoreCase)
            && string.Equals(context.PublicCode, context.TipoCodigo, StringComparison.OrdinalIgnoreCase)
            && string.Equals(context.TipoCodigo, deliveryTypeCode, StringComparison.OrdinalIgnoreCase)
            && context.AuthorizedResourceCodes is not null
            && context.AuthorizedResourceCodes.Contains(deliveryTypeCode, StringComparer.OrdinalIgnoreCase);
    }
}
