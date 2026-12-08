using Jornada.Contracts;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit")]
public sealed class V9ControlledDevGroupGoldR1Tests
{
    private static readonly Guid Model = Guid.Parse("10101010-1010-4010-8010-101010101010");
    private static readonly Guid X = Guid.Parse("11111111-1111-4111-8111-111111111111");
    private static readonly Guid Y = Guid.Parse("22222222-2222-4222-8222-222222222222");
    private static readonly Guid Group = Guid.Parse("33333333-3333-4333-8333-333333333333");
    private static readonly Guid Group2 = Guid.Parse("44444444-4444-4444-8444-444444444444");

    private static ProbabilisticLinkageDecision Resolved(Guid dest) =>
        new(ResolutionStatus.RESOLVIDO, dest, dest, .99m, null, null, null, Model);
    private static ProbabilisticLinkageDecision Missing() =>
        new(ResolutionStatus.NAO_RESOLVIDO, null, null, 0m, null, null, null,
            Model, "SEM_CANDIDATO_NO_RULESET_BLOCKING");
    private static V9ControlledDevOperationalCandidateSource.GoldCandidate Candidate(Guid id) =>
        new(id, "MARIA SILVA", new DateOnly(1980, 5, 6), "ANA COSTA");

    private static IReadOnlyDictionary<long, ProbabilisticLinkageDecision> Run(
        IReadOnlyDictionary<long, Guid> groups,
        IReadOnlyDictionary<long, ProbabilisticLinkageDecision> decisions,
        IReadOnlyDictionary<long, Guid[]> gold,
        IReadOnlyDictionary<long, Guid>? established = null,
        IReadOnlySet<long>? silverNeighbors = null,
        IReadOnlySet<long>? noEligiblePass = null) =>
        V9ControlledDevGroupGoldR1.Translate(groups, decisions,
            gold.ToDictionary(x => x.Key, x =>
                (IReadOnlyList<V9ControlledDevOperationalCandidateSource.GoldCandidate>)
                    x.Value.Select(Candidate).ToArray()),
            established ?? new Dictionary<long, Guid>(),
            silverNeighbors ?? new HashSet<long>(),
            noEligiblePass ?? new HashSet<long>());

    [Test]
    public void Fixed_gold_and_identical_rank_do_not_remove_the_r1_peer_effect_on_lower_eligibility()
    {
        var rejected = new ProbabilisticLinkageDecision(ResolutionStatus.NAO_RESOLVIDO,
            null, X, .04m, null, null, null, Model, "ABAIXO_T_LINKAGE");
        var singleton = Run(new Dictionary<long, Guid> { [1] = Group }, new Dictionary<long, ProbabilisticLinkageDecision> { [1] = rejected }, new Dictionary<long, Guid[]> { [1] = [X] });
        var together = Run(new Dictionary<long, Guid> { [1] = Group, [2] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = rejected, [2] = Resolved(X) }, new Dictionary<long, Guid[]> { [1] = [X], [2] = [X] });
        Assert.That(singleton[1], Is.EqualTo(rejected));
        Assert.That(together[1], Is.EqualTo(rejected with { Motivo = "V9_R1_INDEFINIDO_COM_INDICIO" }));
        var disjoint = Run(new Dictionary<long, Guid> { [1] = Group, [2] = Group2 },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = rejected, [2] = Resolved(X) },
            new Dictionary<long, Guid[]> { [1] = [X], [2] = [X] });
        Assert.That(disjoint[1], Is.EqualTo(singleton[1]));
    }

    [Test]
    public void Directed_cpf_review_retains_individual_score_margin_and_outside_references()
    {
        var groups = new Dictionary<long, Guid> { [1] = Group, [2] = Group2 };
        var raw = new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Resolved(Y), [2] = Resolved(Y) };
        var candidates = new Dictionary<long, IReadOnlyList<V9ControlledDevOperationalCandidateSource.GoldCandidate>>
            { [1] = [Candidate(X), Candidate(Y)], [2] = [Candidate(Y)] };
        var prior = new Dictionary<long, Guid> { [1] = X, [2] = X };
        IReadOnlyDictionary<long, ProbabilisticLinkageDecision> Review() =>
            V9ControlledDevGroupGoldR1.TranslateWithCpfReviews(groups, raw, candidates, prior,
                new HashSet<long>(), new HashSet<long>(), new HashSet<long> { 1 });

        var output = Review();
        Assert.That(output[1], Is.EqualTo(raw[1]));
        Assert.That(output[2].Status, Is.EqualTo(ResolutionStatus.CONFLITO));
        raw[1] = raw[1] with { Status = ResolutionStatus.CONFLITO, PessoaUuidResolvido = null,
            SegundoCandidatoUuid = X, Margem = .2m, Motivo = "MARGEM_INSUFICIENTE" };
        Assert.That(Review()[1], Is.EqualTo(raw[1]));
        groups[1] = Group2;
        Assert.Throws<InvalidDataException>((Action)(() => Review()));
        groups[1] = Group;
        prior.Remove(1);
        Assert.Throws<InvalidDataException>((Action)(() => Review()));
    }

    [Test]
    public void Singleton_with_independent_frozen_FS_approval_keeps_real_Gold_destination()
    {
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Resolved(X) },
            new Dictionary<long, Guid[]> { [1] = [X] });
        Assert.That(output[1], Is.EqualTo(Resolved(X)));
    }

    [Test]
    public void Group_must_not_pass_accepted_Gold_reference_to_a_nonmatching_neighbor()
    {
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision>
                { [1] = Resolved(X), [2] = Missing() },
            new Dictionary<long, Guid[]> { [1] = [X], [2] = [] });
        Assert.Multiple((Action)(() =>
        {
            Assert.That(output[1].Status, Is.EqualTo(ResolutionStatus.RESOLVIDO));
            Assert.That(output[1].PessoaUuidResolvido, Is.EqualTo(X));
            Assert.That(output[2].Status, Is.EqualTo(ResolutionStatus.NAO_RESOLVIDO));
            Assert.That(output[2].PessoaUuidResolvido, Is.Null);
            Assert.That(output[2], Is.EqualTo(Missing() with {
                Motivo = "V9_R1_INDEFINIDO_COM_INDICIO"
            }));
        }));
    }

    [Test]
    public void Same_group_with_two_distinct_Gold_targets_blocks_all_new_associations()
    {
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision>
                { [1] = Resolved(X), [2] = Resolved(Y) },
            new Dictionary<long, Guid[]> { [1] = [X], [2] = [Y] });
        Assert.That(output.Values.All(x => x.Status == ResolutionStatus.CONFLITO
            && x.PessoaUuidResolvido is null
            && x.Motivo == "V9_R1_GRUPO_GOLD_CONFLITANTE"), Is.True);
        Assert.That(output[1].MelhorCandidatoUuid, Is.EqualTo(X));
        Assert.That(output[2].MelhorCandidatoUuid, Is.EqualTo(Y));
    }

    [Test]
    public void Preexisting_authenticated_Gold_link_is_consistency_vote_not_a_group_inheritance()
    {
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision>
                { [1] = Missing(), [2] = Resolved(Y) },
            new Dictionary<long, Guid[]> { [1] = [], [2] = [Y] },
            new Dictionary<long, Guid> { [1] = X });
        Assert.That(output[2].Status, Is.EqualTo(ResolutionStatus.CONFLITO));
        Assert.That(output[2].PessoaUuidResolvido, Is.Null);
    }

    [Test]
    public void Two_distinct_groups_independently_passing_the_same_Gold_do_not_get_a_new_veto()
    {
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group2 },
            new Dictionary<long, ProbabilisticLinkageDecision>
                { [1] = Resolved(X), [2] = Resolved(X) },
            new Dictionary<long, Guid[]> { [1] = [X], [2] = [X] });
        Assert.That(output.Values.All(x => x.Status == ResolutionStatus.RESOLVIDO
            && x.PessoaUuidResolvido == X), Is.True);
    }

    [Test]
    public void Single_observation_with_no_Gold_and_complete_search_keeps_no_candidate_reason()
    {
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Missing() },
            new Dictionary<long, Guid[]> { [1] = [] });
        Assert.That(output[1], Is.EqualTo(Missing()));
    }

    [Test]
    public void Two_pending_without_Gold_remain_undefined_not_new_references()
    {
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision>
                { [1] = Missing(), [2] = Missing() },
            new Dictionary<long, Guid[]> { [1] = [], [2] = [] });
        Assert.That(output.Values.All(x => x.Status == ResolutionStatus.NAO_RESOLVIDO
            && x.PessoaUuidResolvido is null
            && x.Motivo == "V9_R1_INDEFINIDO_SEM_INDICIO"), Is.True);
        Assert.That(output[1], Is.EqualTo(Missing() with {
            Motivo = "V9_R1_INDEFINIDO_SEM_INDICIO"
        }));
        Assert.That(output[2], Is.EqualTo(output[1]));
    }

    [Test]
    public void Unique_established_Gold_is_only_an_indication_and_own_FS_fields_are_preserved()
    {
        var weak = new ProbabilisticLinkageDecision(
            ResolutionStatus.NAO_RESOLVIDO, null, Y, .43m, X, .31m, .12m,
            Model, "FS_ABSTENTION");
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Missing(), [2] = weak },
            new Dictionary<long, Guid[]> { [1] = [], [2] = [Y, X] },
            new Dictionary<long, Guid> { [1] = X });
        Assert.That(output[2], Is.EqualTo(weak with {
            Motivo = "V9_R1_INDEFINIDO_COM_INDICIO"
        }));
        Assert.That(output[1].Motivo, Is.Not.EqualTo("V9_R1_INDEFINIDO_COM_INDICIO"));
    }

    [Test]
    public void Unique_target_never_inserts_X_into_another_members_candidate_fields()
    {
        var weak = new ProbabilisticLinkageDecision(
            ResolutionStatus.NAO_RESOLVIDO, null, Y, .43m, null, null, null,
            Model, "FS_ABSTENTION");
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Resolved(X), [2] = weak },
            new Dictionary<long, Guid[]> { [1] = [X], [2] = [Y] });
        Assert.That(output[1], Is.EqualTo(Resolved(X)));
        Assert.That(output[2], Is.EqualTo(weak with {
            Motivo = "V9_R1_INDEFINIDO_COM_INDICIO"
        }));
    }

    [TestCase("V9_R1_INDEFINIDO_SEM_EVIDENCIA_SEGURA")]
    [TestCase("V9_R1_INDEFINIDO_LIMITE_EVIDENCIAS")]
    public void B1_insufficiency_precedes_group_indication_but_not_group_conflict(string reason)
    {
        var insufficient = new ProbabilisticLinkageDecision(
            ResolutionStatus.NAO_RESOLVIDO, null, Y, .43m, null, null, null,
            Model, reason);
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision>
                { [1] = Resolved(X), [2] = insufficient },
            new Dictionary<long, Guid[]> { [1] = [X], [2] = [Y] });
        Assert.That(output[1], Is.EqualTo(Resolved(X)));
        Assert.That(output[2], Is.EqualTo(insufficient));

        var conflict = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group, [3] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision>
                { [1] = Resolved(X), [2] = insufficient, [3] = Resolved(Y) },
            new Dictionary<long, Guid[]> { [1] = [X], [2] = [Y], [3] = [Y] });
        Assert.That(conflict[2], Is.EqualTo(insufficient with {
            Status = ResolutionStatus.CONFLITO, Motivo = "V9_R1_GRUPO_GOLD_CONFLITANTE"
        }));
    }

    [Test]
    public void Two_targets_veto_even_an_individually_unresolved_third_member()
    {
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group, [3] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision>
                { [1] = Resolved(X), [2] = Resolved(Y), [3] = Missing() },
            new Dictionary<long, Guid[]> { [1] = [X], [2] = [Y], [3] = [] });
        Assert.That(output[3], Is.EqualTo(Missing() with {
            Status = ResolutionStatus.CONFLITO, Motivo = "V9_R1_GRUPO_GOLD_CONFLITANTE"
        }));
    }

    [Test]
    public void Unique_target_does_not_override_insufficient_blocking_or_individual_conflict()
    {
        var fsConflict = new ProbabilisticLinkageDecision(
            ResolutionStatus.CONFLITO, null, X, .8m, Y, .79m, .01m,
            Model, "FS_CONFLICT");
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group, [3] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision>
                { [1] = Resolved(X), [2] = Missing(), [3] = fsConflict },
            new Dictionary<long, Guid[]> { [1] = [X], [2] = [], [3] = [X, Y] },
            noEligiblePass: new HashSet<long> { 2 });
        Assert.That(output[2], Is.EqualTo(Missing() with {
            Motivo = "EVIDENCIA_INSUFICIENTE_PARA_BLOCKING"
        }));
        Assert.That(output[3], Is.EqualTo(fsConflict));
    }

    [Test]
    public void Group_with_weak_candidates_but_no_approved_target_uses_weak_group_reason_without_changing_FS()
    {
        var weak = new ProbabilisticLinkageDecision(
            ResolutionStatus.NAO_RESOLVIDO, null, Y, .43m, null, null, null,
            Model, "FS_ABSTENTION");
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Missing(), [2] = weak },
            new Dictionary<long, Guid[]> { [1] = [], [2] = [Y] });
        Assert.That(output[1], Is.EqualTo(Missing() with {
            Motivo = "V9_R1_INDEFINIDO_CANDIDATO_FRACO"
        }));
        Assert.That(output[2], Is.EqualTo(weak));
    }

    [Test]
    public void Silver_only_group_with_insufficient_blocking_does_not_claim_sem_indicio_for_that_member()
    {
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Missing(), [2] = Missing() },
            new Dictionary<long, Guid[]> { [1] = [], [2] = [] },
            noEligiblePass: new HashSet<long> { 2 });
        Assert.That(output[1].Motivo, Is.EqualTo("V9_R1_INDEFINIDO_SEM_INDICIO"));
        Assert.That(output[2].Motivo, Is.EqualTo("EVIDENCIA_INSUFICIENTE_PARA_BLOCKING"));
    }

    [Test]
    public void Singleton_with_physical_weak_Silver_edge_is_not_a_no_candidate_new_identity()
    {
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group2 },
            new Dictionary<long, ProbabilisticLinkageDecision>
                { [1] = Missing(), [2] = Missing() },
            new Dictionary<long, Guid[]> { [1] = [], [2] = [] },
            silverNeighbors: new HashSet<long> { 1, 2 });
        Assert.That(output.Values.All(x => x.Status == ResolutionStatus.NAO_RESOLVIDO
            && x.Motivo == "V9_R1_SILVER_CANDIDATO_NAO_RESOLVIDO"), Is.True);
    }

    [Test]
    public void No_eligible_blocking_pass_cannot_be_treated_as_complete_empty_search()
    {
        var output = Run(
            new Dictionary<long, Guid> { [1] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Missing() },
            new Dictionary<long, Guid[]> { [1] = [] },
            noEligiblePass: new HashSet<long> { 1 });
        Assert.That(output[1].Status, Is.EqualTo(ResolutionStatus.NAO_RESOLVIDO));
        Assert.That(output[1].PessoaUuidResolvido, Is.Null);
        Assert.That(output[1].Motivo, Is.EqualTo("EVIDENCIA_INSUFICIENTE_PARA_BLOCKING"));
    }

    [Test]
    public void No_eligible_blocking_pass_rejects_falsely_resolved_Gold()
    {
        Assert.Throws<InvalidDataException>((Action)(() => Run(
            new Dictionary<long, Guid> { [1] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Resolved(X) },
            new Dictionary<long, Guid[]> { [1] = [X] },
            noEligiblePass: new HashSet<long> { 1 })));
    }

    [Test]
    public void Unverified_Gold_or_false_no_candidate_fails_before_SQL_publication()
    {
        Assert.Throws<InvalidDataException>((Action)(() => Run(
            new Dictionary<long, Guid> { [1] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Resolved(Y) },
            new Dictionary<long, Guid[]> { [1] = [X] })));
        Assert.Throws<InvalidDataException>((Action)(() => Run(
            new Dictionary<long, Guid> { [1] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Missing() },
            new Dictionary<long, Guid[]> { [1] = [X] })));
    }

    [Test]
    public void A_missing_member_or_unauthenticated_existing_reference_rejects_entire_translation()
    {
        Assert.Throws<InvalidDataException>((Action)(() => Run(
            new Dictionary<long, Guid> { [1] = Group, [2] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Missing() },
            new Dictionary<long, Guid[]> { [1] = [], [2] = [] })));
        Assert.Throws<InvalidDataException>((Action)(() => Run(
            new Dictionary<long, Guid> { [1] = Group },
            new Dictionary<long, ProbabilisticLinkageDecision> { [1] = Missing() },
            new Dictionary<long, Guid[]> { [1] = [] },
            new Dictionary<long, Guid> { [2] = X })));
    }
}
