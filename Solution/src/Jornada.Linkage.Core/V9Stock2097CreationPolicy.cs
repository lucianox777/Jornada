using System.Collections.ObjectModel;
using Jornada.Contracts;
using Jornada.Linkage.Runner;

namespace Jornada.Linkage.Core;

/// <summary>
/// D1/D2 proposal eligibility only, over the partition and pair posteriors
/// already produced by the frozen kernel. Does not group, score, mutate raw
/// decisions, choose an active model, authorize or publish anything.
/// </summary>
public static class V9Stock2097CreationPolicy
{
    public sealed record Input(long Observation, Guid Group, ProbabilisticLinkageDecision Raw,
        int CandidatePeople, bool CompleteEvidence, bool BlockingLoss, bool CpfOrProtected);
    public sealed record Pair(long Source, long Target, decimal? Posterior);
    public sealed record Proposal(long Observation, long Leader, string Kind, int GroupSize);
    public const string Isolated = "ESTOQUE_2097_ISOLADO";
    public const string Cohesive = "ESTOQUE_2097_GRUPO_COESO";

    public static IReadOnlyList<Proposal> Propose(IReadOnlyList<Input> inputs,
        IReadOnlyList<(long A, long B)> authenticatedEdges, IReadOnlyList<Pair> scores,
        V9SnapshotCandidateGrouping grouping, V9CalibratorThresholds parameters)
    {
        ArgumentNullException.ThrowIfNull(inputs);
        ArgumentNullException.ThrowIfNull(authenticatedEdges);
        ArgumentNullException.ThrowIfNull(scores);
        ArgumentNullException.ThrowIfNull(grouping);
        parameters.Validate();
        if (grouping.CandidateGrouping != "BLIND_FS_COMPLETE_LINK_CANDIDATES"
            || grouping.MinimumPairPosterior is <= .5m or >= 1m
            || grouping.MaximumObservationsPerIdentity < 2
            || inputs.Any(x => x is null || x.Observation <= 0 || x.Group == Guid.Empty
                || x.Raw is null || x.Raw.ModeloId == Guid.Empty || x.CandidatePeople < 0)
            || inputs.Select(x => x.Observation).Distinct().Count() != inputs.Count
            || inputs.Select(x => x.Raw.ModeloId).Distinct().Count() > 1)
            throw new InvalidDataException("STOCK2097_INPUT_CONTRACT");
        var byId = inputs.ToDictionary(x => x.Observation);
        var edges = new HashSet<(long, long)>();
        var neighbors = inputs.ToDictionary(x => x.Observation, _ => new HashSet<long>());
        foreach (var (a, b) in authenticatedEdges)
        {
            if (a <= 0 || a >= b || !byId.ContainsKey(a) || !byId.ContainsKey(b) || !edges.Add((a, b)))
                throw new InvalidDataException("STOCK2097_GRAPH_CONTRACT");
            neighbors[a].Add(b);
            neighbors[b].Add(a);
        }
        var posteriors = new Dictionary<(long, long), decimal?>();
        foreach (var pair in scores)
        {
            if (pair is null || pair.Source == pair.Target
                || !edges.Contains((Math.Min(pair.Source, pair.Target), Math.Max(pair.Source, pair.Target)))
                || pair.Posterior is < 0m or > 1m
                || !posteriors.TryAdd((pair.Source, pair.Target), pair.Posterior))
                throw new InvalidDataException("STOCK2097_PAIR_CONTRACT");
        }
        bool Complete(Input x)
        {
            if (x.CpfOrProtected || x.BlockingLoss || x.Raw.Status != ResolutionStatus.NAO_RESOLVIDO
                || x.Raw.PessoaUuidResolvido.HasValue)
                return false;
            if (x.CandidatePeople == 0)
                return x.Raw.Motivo == "SEM_CANDIDATO_NO_RULESET_BLOCKING"
                    && !x.Raw.MelhorCandidatoUuid.HasValue && !x.Raw.SegundoCandidatoUuid.HasValue
                    && x.Raw.MelhorScore == 0m;
            return x.CompleteEvidence && x.Raw.MelhorCandidatoUuid.HasValue && x.Raw.MelhorCandidatoUuid != Guid.Empty
                && x.Raw.Motivo == "ABAIXO_T_LINKAGE"
                && x.Raw.MelhorScore >= 0m && x.Raw.MelhorScore < parameters.Upper;
        }
        bool HasPosterior(long a, long b, decimal minimum) =>
            posteriors.TryGetValue((a, b), out var p) && p.HasValue && p.Value >= minimum;

        var proposals = new List<Proposal>();
        foreach (var partition in inputs.GroupBy(x => x.Group))
        {
            var members = partition.OrderBy(x => x.Observation).ToArray();
            if (members.Any(x => !Complete(x))) continue;
            if (members.Length == 1)
            {
                var x = members[0];
                // D1 is the explicit rejected-Gold-candidate exception. An
                // empty Gold universe retains the existing ordinary policy.
                if (x.CandidatePeople == 0 || x.Raw.MelhorScore >= parameters.Lower) continue;
                if (neighbors[x.Observation].Any(n =>
                    !posteriors.TryGetValue((x.Observation, n), out var p)
                    || !p.HasValue || p.Value >= parameters.Lower)) continue;
                proposals.Add(new(x.Observation, x.Observation, Isolated, 1));
                continue;
            }
            if (members.Length > grouping.MaximumObservationsPerIdentity) continue;
            var cohesive = true;
            for (var a = 0; a < members.Length && cohesive; a++)
            for (var b = a + 1; b < members.Length; b++)
                if (!HasPosterior(members[a].Observation, members[b].Observation, grouping.MinimumPairPosterior)
                    || !HasPosterior(members[b].Observation, members[a].Observation, grouping.MinimumPairPosterior))
                { cohesive = false; break; }
            if (!cohesive) continue;
            // Persistent observation IDs encode durable admission order; no
            // UUID tie-break or physical SQL row ordering elects the leader.
            var leader = members[0].Observation;
            proposals.AddRange(members.Select(x => new Proposal(x.Observation, leader, Cohesive, members.Length)));
        }
        return new ReadOnlyCollection<Proposal>(proposals.OrderBy(x => x.Observation).ToArray());
    }
}
