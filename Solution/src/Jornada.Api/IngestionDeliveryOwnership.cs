using Jornada.Contracts;

namespace Jornada.Api;

/// <summary>
/// Restricts disclosure of an existing Entrega to its persisted resource.
/// This is an ownership predicate, not authentication, scope authorization,
/// catalog/contract validation or permission to enable BENEFICIO/SERVICO.
/// Callers must keep the existing authorization policies and Gestor SQL filter.
/// </summary>
internal static class IngestionDeliveryOwnership
{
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
