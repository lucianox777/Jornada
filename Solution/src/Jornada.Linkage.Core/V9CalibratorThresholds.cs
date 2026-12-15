using Jornada.Contracts;

namespace Jornada.Linkage.Core;

public sealed record V9CalibratorThresholds(decimal Upper = .95m, decimal Lower = .05m,
    decimal FdrTolerance = .01m, decimal ForTolerance = .05m)
{
    public void Validate()
    {
        if (Lower < 0 || Upper > 1 || Lower >= Upper || FdrTolerance is < 0 or > 1 || ForTolerance is < 0 or > 1)
            throw new ArgumentOutOfRangeException(nameof(V9CalibratorThresholds));
    }

    // Eligibility only. The caller must supply the evidence and blocking guards for this observation.
    public string Region(ProbabilisticLinkageDecision decision, int candidatePeople, bool evidenceComplete,
        bool identifiedBlockingLoss, bool completenessOnlyForCreation = false)
    {
        Validate();
        ArgumentOutOfRangeException.ThrowIfNegative(candidatePeople);
        if (candidatePeople == 0)
        {
            var emptySearch = !identifiedBlockingLoss && decision.Status == ResolutionStatus.NAO_RESOLVIDO
                && decision.MelhorCandidatoUuid is null && decision.SegundoCandidatoUuid is null
                && decision.PessoaUuidResolvido is null && decision.Motivo == "SEM_CANDIDATO_NO_RULESET_BLOCKING";
            return emptySearch ? "SEM_CANDIDATO" : "INDEFINIDA";
        }
        if (decision.MelhorCandidatoUuid is null) return "INDEFINIDA";
        if (decision.Status == ResolutionStatus.CONFLITO || identifiedBlockingLoss
            || (!evidenceComplete && !completenessOnlyForCreation))
            return "INDEFINIDA";
        if (decision.MelhorScore is < 0 or > 1) throw new InvalidDataException("Posterior inválido.");
        if (!(decision.Status == ResolutionStatus.RESOLVIDO && decision.Motivo is null ||
              decision.Status == ResolutionStatus.NAO_RESOLVIDO && decision.Motivo == "ABAIXO_T_LINKAGE"))
            return "INDEFINIDA";
        if (decision.Status == ResolutionStatus.RESOLVIDO &&
            (decision.MelhorScore < Upper || decision.PessoaUuidResolvido != decision.MelhorCandidatoUuid))
            return "INDEFINIDA";
        if (decision.Status == ResolutionStatus.NAO_RESOLVIDO &&
            (decision.MelhorScore >= Upper || decision.PessoaUuidResolvido.HasValue))
            return "INDEFINIDA";
        if (decision.MelhorScore < Lower)
            return evidenceComplete ? "ELEGIVEL_NOVA_IDENTIDADE" : "INDEFINIDA";
        return decision.MelhorScore >= Upper ? "ELEGIVEL_VINCULO" : "INDEFINIDA";
    }
}
