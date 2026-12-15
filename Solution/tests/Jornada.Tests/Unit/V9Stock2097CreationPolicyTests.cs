using Jornada.Contracts;
using Jornada.Linkage.Core;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit")]
public sealed class V9Stock2097CreationPolicyTests
{
    private static readonly Guid Model = Guid.Parse("11111111-1111-4111-8111-111111111111");
    private static readonly Guid Candidate = Guid.Parse("22222222-2222-4222-8222-222222222222");
    private static readonly Guid Group = Guid.Parse("33333333-3333-4333-8333-333333333333");
    private static readonly V9SnapshotCandidateGrouping Grouping = new("BLIND_FS_COMPLETE_LINK_CANDIDATES", .99m, 16);
    private static V9Stock2097CreationPolicy.Input Row(long id, decimal p = .01m) =>
        new(id, Group, new(ResolutionStatus.NAO_RESOLVIDO, null, Candidate, p,
            null, null, null, Model, "ABAIXO_T_LINKAGE"), 1, true, false, false);
    private static IReadOnlyList<V9Stock2097CreationPolicy.Proposal> Propose(
        V9Stock2097CreationPolicy.Input[] rows, (long, long)[]? edges = null,
        V9Stock2097CreationPolicy.Pair[]? scores = null, V9SnapshotCandidateGrouping? grouping = null) =>
        V9Stock2097CreationPolicy.Propose(rows, edges ?? [], scores ?? [], grouping ?? Grouping, new());

    [Test]
    public void D1_requires_strictly_below_floor_and_complete_Gold_and_Silver_evidence()
    {
        var x = Row(1);
        Assert.That(Propose([x]).Single().Kind, Is.EqualTo(V9Stock2097CreationPolicy.Isolated));
        Assert.That(Propose([Row(1, .05m)]), Is.Empty);
        Assert.That(Propose([Row(1, .05000001m)]), Is.Empty);
        foreach (var denied in new[] { x with { CompleteEvidence = false }, x with { BlockingLoss = true },
                     x with { CpfOrProtected = true }, x with { Raw = x.Raw with { Status = ResolutionStatus.CONFLITO } } })
            Assert.That(Propose([denied]), Is.Empty);
        var other = Row(2) with { Group = Guid.Parse("44444444-4444-4444-8444-444444444444") };
        foreach (var p in new decimal?[] { .05m, .99m, null })
            Assert.That(Propose([x, other], [(1, 2)], [new(1, 2, p), new(2, 1, p)]), Is.Empty);
        Assert.That(Propose([x, other], [(1, 2)], [new(1, 2, .04999999m), new(2, 1, .04999999m)]), Has.Count.EqualTo(2));
        Assert.That(Propose([x, other], [(1, 2)], []), Is.Empty);
    }

    [Test]
    public void D2_uses_only_the_existing_complete_partition_and_one_durable_leader()
    {
        var a = Row(10, .8m); var b = Row(20, .7m);
        var pairs = new V9Stock2097CreationPolicy.Pair[] { new(10, 20, .99m), new(20, 10, .99m) };
        var proposals = Propose([b, a], [(10, 20)], pairs);
        Assert.That(proposals, Has.Count.EqualTo(2));
        Assert.That(proposals.All(x => x.Leader == 10 && x.Kind == V9Stock2097CreationPolicy.Cohesive && x.GroupSize == 2), Is.True);
        Assert.That(a.Raw.Motivo, Is.EqualTo("ABAIXO_T_LINKAGE"));
        Assert.That(b.Raw.Motivo, Is.EqualTo("ABAIXO_T_LINKAGE"));
        Assert.That(Propose([a, b], [(10, 20)], [new(10, 20, .99m), new(20, 10, .98999999m)]), Is.Empty);
        Assert.That(Propose([a, b], [], []), Is.Empty);
        foreach (var denied in new[] { b with { CompleteEvidence = false }, b with { CpfOrProtected = true },
                     b with { Raw = b.Raw with { Status = ResolutionStatus.RESOLVIDO, PessoaUuidResolvido = Candidate } },
                     b with { Raw = b.Raw with { Status = ResolutionStatus.CONFLITO } } })
            Assert.That(Propose([a, denied], [(10, 20)], pairs), Is.Empty);
        Assert.That(Propose([a, b, Row(30)], [(10, 20)], pairs, Grouping with { MaximumObservationsPerIdentity = 2 }), Is.Empty);
    }

    [Test]
    public void D2_allows_complete_empty_Gold_search_but_D1_does_not_invent_no_candidate()
    {
        var a = Row(1) with { CandidatePeople = 0, CompleteEvidence = false };
        a = a with { Raw = a.Raw with { MelhorCandidatoUuid = null, MelhorScore = 0m, Motivo = "SEM_CANDIDATO_NO_RULESET_BLOCKING" } };
        Assert.That(Propose([a]), Is.Empty);
        var b = a with { Observation = 2 };
        Assert.That(Propose([a, b], [(1, 2)], [new(1, 2, .999m), new(2, 1, .999m)]), Has.Count.EqualTo(2));
        Assert.That(Propose([a with { Raw = a.Raw with { Motivo = "EVIDENCIA_INSUFICIENTE_PARA_BLOCKING" } }, b],
            [(1, 2)], [new(1, 2, .999m), new(2, 1, .999m)]), Is.Empty);
    }
}
