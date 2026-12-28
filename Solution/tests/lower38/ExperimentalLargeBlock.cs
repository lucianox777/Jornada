// Linked only by the disposable scale build and the offline parity fixture.
using Jornada.Contracts;

namespace Jornada.Linkage.Runner;

public static class ExperimentalLargeBlock
{
    public static bool Accepts(int records, decimal logOdds)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(records);
        var floor = Math.Ceiling(100000000d * (Math.Log(19d) + Math.Log(Math.Max(1d, records / 10d))));
        return logOdds * 100000000m >= (long)floor;
    }

    // All scores including second place stay in the ranking, even below the floor.
    // As in Replay.Resolve, a failed floor precedes the margin check.
    public static ProbabilisticLinkageDecision Apply(ProbabilisticLinkageDecision original,
        int records, decimal? best)
    {
        if (best is null || Accepts(records, best.Value)) return original;
        return original with { Status = ResolutionStatus.NAO_RESOLVIDO, PessoaUuidResolvido = null,
            Motivo = "ABAIXO_T_LINKAGE" };
    }
}
