namespace Jornada.Contracts;

public sealed record ResultadoCandidate(Guid EntregaId, long EntregasEncontradas);

public static class ResultadoNomeArquivo
{
    public static string Parse(string raw)
    {
        if (string.IsNullOrWhiteSpace(raw))
            throw new ArgumentException("nomeArquivo deve ser o nome exato do ZIP enviado, sem caminho.");

        var value = raw.Trim();
        if (value.Length > 260
            || !value.EndsWith(".zip", StringComparison.OrdinalIgnoreCase)
            || value.Contains('/')
            || value.Contains('\\')
            || value.Contains(':'))
            throw new ArgumentException("nomeArquivo deve ser o nome exato do ZIP enviado, sem caminho.");

        return value;
    }
}
