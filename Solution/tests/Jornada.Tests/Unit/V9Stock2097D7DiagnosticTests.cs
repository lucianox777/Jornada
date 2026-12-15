using Jornada.Contracts;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit")]
public sealed class V9Stock2097D7DiagnosticTests
{
    [TestCase(2, "D1_CREATION_WITHOUT_CURRENT_B1_AUTHORITY")]
    [TestCase(3, "D2_CREATION_WITHOUT_CURRENT_B1_AUTHORITY")]
    public void D7_creation_provenance_does_not_grant_b1_authority(int kind, string reason)
    {
        var origin = Origin(Source) with { PublishedExperimentalCreationKind = kind };
        var winner = V9FittedSnapshotTests.CompleteTf4OperationalWinner();
        var scored = Score(winner, Source, origin);
        var receipt = V9Stock2097EvidenceDiagnostic.Capture([Person],
            new Dictionary<Guid, IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>> { [Person] = [origin] },
            scored.EvidenceReceipt);
        Assert.That(receipt.WithoutSecureRecords, Is.EqualTo(1));
        Assert.That(receipt.CandidateReasons[reason], Is.EqualTo(1));
        Assert.That(scored.Decision.Motivo, Is.EqualTo(V9ControlledDevSecureEvidenceScore.NoSecureEvidence));
        Assert.That(scored.EvidenceReceipt.ComparedRecords, Is.Zero);
    }

    [TestCase(2, false)]
    [TestCase(3, true)]
    public void D8_verified_foundation_scores_the_origin_including_D2_nonleader(int kind, bool nonLeader)
    {
        var origin=Origin(Source) with { PublishedExperimentalCreationKind=kind,
            InitialUuid=nonLeader ? Guid.Parse("22222222-2222-4222-8222-222222222222") : Person,
            HasPublishedStockCreationFoundation=true };
        Assert.That(V9ControlledDevSecureEvidenceScore.IsSecureOrigin(origin),Is.True);
        var winner=V9FittedSnapshotTests.CompleteTf4OperationalWinner();
        var scored=Score(winner,Source,origin);
        Assert.That(scored.EvidenceReceipt.ComparedRecords,Is.EqualTo(1));
        Assert.That(scored.EvidenceReceipt.ScoreableRecords,Is.EqualTo(1));
        Assert.That(scored.Decision,Is.EqualTo(winner.ResolvePreview(
            V9OperationalSqlModelConverter.ModelIdFromWinnerSha(winner.ContentSha256),Source,
            [origin.Observations.Single().Candidate])));
        foreach(var revoked in new[]{origin with{HasConflictingProtectedLink=true},
            origin with{State="INDEFINIDA"},origin with{CanonicalUuid=Guid.NewGuid()},
            origin with{HasPublishedStockCreationFoundation=false}})
            Assert.That(V9ControlledDevSecureEvidenceScore.IsSecureOrigin(revoked),Is.False);
    }

    [Test]
    public void D8_does_not_relax_all_or_nothing_when_another_candidate_has_no_safe_origin()
    {
        var winner=V9FittedSnapshotTests.CompleteTf4OperationalWinner();
        var safe=Origin(Source) with{HasPublishedStockCreationFoundation=true};
        var other=Guid.Parse("33333333-3333-4333-8333-333333333333");
        var result=V9ControlledDevSecureEvidenceScore.ScoreFromOrigins(winner,
            V9OperationalSqlModelConverter.ModelIdFromWinnerSha(winner.ContentSha256),Source,
            [Person,other],new Dictionary<Guid,IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>>
            {[Person]=[safe],[other]=[]});
        Assert.That(result.EvidenceReceipt.CandidatePeople,Is.EqualTo(2));
        Assert.That(result.EvidenceReceipt.ComparedRecords,Is.EqualTo(1));
        Assert.That(result.EvidenceReceipt.PeopleWithoutScoreableEvidence,Is.EqualTo(1));
        Assert.That(result.Decision.Status,Is.EqualTo(ResolutionStatus.NAO_RESOLVIDO));
        Assert.That(result.Decision.Motivo,Is.EqualTo(V9ControlledDevSecureEvidenceScore.NoSecureEvidence));
    }

    private static readonly Guid Person = Guid.Parse("11111111-1111-4111-8111-111111111111");
    private static readonly IdentityObservation Source = new(null, "SEM_CPF", "MARIA SILVA",
        new DateOnly(1980, 5, 6), "ANA COSTA");

    private static V9ControlledDevSecureOriginReader.OriginFacts Origin(IdentityObservation source) =>
        new(Person, 1, Person, Person, "REFERENCIA", 1,
            false, false, false, false, false, false,
            [new(1, 1, new(Person, source.NomeCompleto, source.DataNascimento, source.NomeMae))]);

    private static V9ControlledDevSecureEvidenceScore.Result Score(V9FittedSnapshot winner,
        IdentityObservation source, params V9ControlledDevSecureOriginReader.OriginFacts[] origins) =>
        V9ControlledDevSecureEvidenceScore.ScoreFromOrigins(winner,
            V9OperationalSqlModelConverter.ModelIdFromWinnerSha(winner.ContentSha256), source,
            [Person], new Dictionary<Guid, IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>>
            { [Person] = origins });

    [Test]
    public void D7_candidate_and_existing_records_without_b1_authority_are_not_TF_abstention()
    {
        var winner = V9FittedSnapshotTests.CompleteTf4OperationalWinner();
        var origin = Origin(Source);
        Assert.That(origin.Observations, Has.Count.EqualTo(1));
        Assert.That(origin.InitialUuid, Is.EqualTo(origin.CanonicalUuid));
        var withoutProof = Score(winner, Source, origin);
        Assert.That(withoutProof.Decision.Motivo, Is.EqualTo(V9ControlledDevSecureEvidenceScore.NoSecureEvidence));
        Assert.That(withoutProof.EvidenceReceipt.CandidatePeople, Is.EqualTo(1));
        Assert.That(withoutProof.EvidenceReceipt.SecureRecords, Is.Zero);
        Assert.That(withoutProof.EvidenceReceipt.ComparedRecords, Is.Zero);
        Assert.That(withoutProof.EvidenceReceipt.ScoreableRecords, Is.Zero);
        Assert.That(withoutProof.EvidenceReceipt.PeopleWithoutScoreableEvidence, Is.EqualTo(1));

        var independentProof = Score(winner, Source, origin with { HasPublishedFounderProof = true });
        var expected = winner.ResolvePreview(
            V9OperationalSqlModelConverter.ModelIdFromWinnerSha(winner.ContentSha256), Source,
            [origin.Observations.Single().Candidate]);
        Assert.That(independentProof.Decision, Is.EqualTo(expected));
        Assert.That(independentProof.EvidenceReceipt.ComparedRecords, Is.EqualTo(1));
        Assert.That(independentProof.EvidenceReceipt.ScoreableRecords, Is.EqualTo(1));
    }

    [Test]
    public void D7_empty_origin_list_preserves_the_authenticated_candidate_denominator()
    {
        var result = Score(V9FittedSnapshotTests.CompleteTf4OperationalWinner(), Source);
        Assert.That(result.Decision.Status, Is.EqualTo(ResolutionStatus.NAO_RESOLVIDO));
        Assert.That(result.Decision.Motivo, Is.EqualTo(V9ControlledDevSecureEvidenceScore.NoSecureEvidence));
        Assert.That(result.EvidenceReceipt.CandidatePeople, Is.EqualTo(1));
        Assert.That(result.EvidenceReceipt.ComparedRecords, Is.Zero);
        Assert.That(result.EvidenceReceipt.PeopleWithoutScoreableEvidence, Is.EqualTo(1));
    }

    [Test]
    public void D7_unpublished_TF_is_a_compared_record_and_is_separate_from_zero_records()
    {
        var basis = V9FittedSnapshotTests.CompleteTf4OperationalWinner();
        var winner = V9FittedSnapshot.Create(basis.Payload with
            { UnpublishedTermPolicy = V9TfUnpublishedTermPolicyV9.AbstainCandidate });
        var source = Source with { NomeCompleto = "INEDITO2097 SILVA" };
        var result = Score(winner, source, Origin(source) with { HasPublishedFounderProof = true });
        Assert.That(result.Decision.Status, Is.EqualTo(ResolutionStatus.NAO_RESOLVIDO));
        Assert.That(result.EvidenceReceipt.CandidatePeople, Is.EqualTo(1));
        Assert.That(result.EvidenceReceipt.SecureRecords, Is.EqualTo(1));
        Assert.That(result.EvidenceReceipt.ComparedRecords, Is.EqualTo(1));
        Assert.That(result.EvidenceReceipt.ScoreableRecords, Is.Zero);
        Assert.That(result.EvidenceReceipt.PeopleWithoutScoreableEvidence, Is.EqualTo(1));
    }

    [Test]
    public void D7_causes_reconcile_and_inconsistent_counters_are_rejected()
    {
        var origin = Origin(Source) with { HasPublishedLowerCreation = true };
        var facts = new Dictionary<Guid, IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>>
            { [Person] = [origin] };
        var score = Score(V9FittedSnapshotTests.CompleteTf4OperationalWinner(), Source, origin);
        var diagnosis = V9Stock2097EvidenceDiagnostic.Capture([Person], facts, score.EvidenceReceipt);
        Assert.That(diagnosis.WithoutSecureRecords, Is.EqualTo(1));
        Assert.That(diagnosis.AllSecureRecordsAbstained, Is.Zero);
        Assert.That(diagnosis.CandidateReasons["LOWER_CREATION_WITHOUT_CURRENT_B1_AUTHORITY"], Is.EqualTo(1));
        Assert.That(diagnosis.ExcludedOriginReasons.Values.Sum(), Is.EqualTo(1));
        Assert.Throws<InvalidDataException>((Action)(() => V9Stock2097EvidenceDiagnostic.Capture([Person], facts,
            score.EvidenceReceipt with { ComparedRecords = 1 })));
    }
}
