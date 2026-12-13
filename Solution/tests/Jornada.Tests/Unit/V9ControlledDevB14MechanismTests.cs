using Jornada.Contracts;
using Jornada.Linkage.Core;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Unit;

public sealed partial class V9ControlledDevFullSqlR1Tests
{
    [Test, Category("Unit")]
    public void B14_evolving_previously_published_origin_reproduces_the_conflict_without_changing_its_authority()
    {
        var basis=DistinctivePhysicalFixtureWinner();
        var winner=V9FittedSnapshot.Create(basis.Payload with {
            UnpublishedTermPolicy=V9TfUnpublishedTermPolicyV9.AbstainCandidate });
        var model=V9OperationalSqlModelConverter.ModelIdFromWinnerSha(winner.ContentSha256);
        var person=Guid.Parse("11111111-1111-4111-8111-111111111111");
        var source=new IdentityObservation(null,"SEM_CPF","MARIA INEDITOB14",new DateOnly(1980,5,6),"ANA COSTA");
        var strong=new V9SnapshotCandidate(person,source.NomeCompleto,source.DataNascimento,source.NomeMae);
        var origin=new V9ControlledDevSecureOriginReader.OriginFacts(person,1,person,person,"REFERENCIA",1,
            false,false,false,false,false,true,[new(1,1,strong)]);
        V9ControlledDevSecureEvidenceScore.Result Score(V9ControlledDevSecureOriginReader.OriginFacts facts) =>
            V9ControlledDevSecureEvidenceScore.ScoreFromOrigins(winner,model,source,[person],
                new Dictionary<Guid,IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>> { [person]=[facts] });
        var baseline=Score(origin);
        var parameters=new V9CalibratorThresholds();
        Assert.That(baseline.Decision.Status,Is.EqualTo(ResolutionStatus.RESOLVIDO));
        Assert.That(baseline.EvidenceReceipt.CompleteForThreshold,Is.True);
        Assert.DoesNotThrow((Action)(()=>V9ControlledDevCohortScorer.VerifyThresholdResolution(baseline.Decision,
            parameters.Region(baseline.Decision,1,true,false),false)));
        var evolved=origin with { Version=2, Observations=[new(1,1,strong),new(2,1,strong with {FullName="OUTRO INEDITOB14"})] };
        var after=Score(evolved);
        Assert.That(V9ControlledDevSecureEvidenceScore.IsSecureOrigin(evolved),Is.True);
        Assert.That(after.Decision.Status,Is.EqualTo(ResolutionStatus.RESOLVIDO));
        Assert.That(after.Decision.PessoaUuidResolvido,Is.EqualTo(person));
        Assert.That(after.EvidenceReceipt.CompleteForThreshold,Is.False);
        Assert.Throws<InvalidDataException>((Action)(()=>V9ControlledDevCohortScorer.VerifyThresholdResolution(after.Decision,
            parameters.Region(after.Decision,1,false,false),false)));
        foreach(var revoked in new[] { evolved with {HasConflictingProtectedLink=true},
                    evolved with {State="INDEFINIDA"},evolved with {CanonicalUuid=Guid.Parse("22222222-2222-4222-8222-222222222222")} })
        {
            var guarded=Score(revoked);
            Assert.That(guarded.Decision.Status,Is.EqualTo(ResolutionStatus.NAO_RESOLVIDO));
            Assert.That(guarded.EvidenceReceipt.SecureRecords,Is.Zero);
            Assert.That(parameters.Region(guarded.Decision,1,false,false),Is.EqualTo("INDEFINIDA"));
        }
    }

    [Test, Category("Unit")]
    public void B14_extracted_resolution_guard_preserves_the_original_condition_for_all_public_states()
    {
        var model=Guid.Parse("11111111-1111-4111-8111-111111111111");
        foreach(var status in Enum.GetValues<ResolutionStatus>())
        foreach(var region in new[] {"ELEGIVEL_VINCULO","ELEGIVEL_NOVA_IDENTIDADE","SEM_CANDIDATO","INDEFINIDA"})
        foreach(var review in new[] {false,true})
        {
            var decision=new ProbabilisticLinkageDecision(status,null,model,.99m,null,null,null,model,null);
            Action verify=()=>V9ControlledDevCohortScorer.VerifyThresholdResolution(decision,region,review);
            if(status==ResolutionStatus.RESOLVIDO && region!="ELEGIVEL_VINCULO" && !review)
                Assert.Throws<InvalidDataException>(verify);
            else Assert.DoesNotThrow(verify);
        }
    }

    [Test, Category("Unit")]
    public void B14_high_score_with_a_partially_abstained_candidate_reproduces_threshold_resolution_guard()
    {
        var basis = DistinctivePhysicalFixtureWinner();
        var winner = V9FittedSnapshot.Create(basis.Payload with {
            UnpublishedTermPolicy = V9TfUnpublishedTermPolicyV9.AbstainCandidate });
        var model = V9OperationalSqlModelConverter.ModelIdFromWinnerSha(winner.ContentSha256);
        var person = Guid.Parse("11111111-1111-4111-8111-111111111111");
        var source = new IdentityObservation(null, "SEM_CPF", "MARIA INEDITOB14",
            new DateOnly(1980, 5, 6), "ANA COSTA");
        var strong = new V9SnapshotCandidate(person, source.NomeCompleto, source.DataNascimento, source.NomeMae);
        var missing = strong with { FullName = "OUTRO INEDITOB14" };
        var result = V9ControlledDevSecureEvidenceScore.Score(winner, model, source, [person],
            [new(1, 1, strong), new(2, 1, missing)]);
        var receipt = result.EvidenceReceipt;
        TestContext.Out.WriteLine($"B14_MECHANISM status={result.Decision.Status};score={result.Decision.MelhorScore};secure={receipt.SecureRecords};compared={receipt.ComparedRecords};scoreable={receipt.ScoreableRecords};without={receipt.PeopleWithoutScoreableEvidence}");
        Assert.That(receipt.CandidatePeople, Is.EqualTo(1));
        Assert.That(receipt.ComparedRecords, Is.EqualTo(2));
        Assert.That(receipt.ScoreableRecords, Is.EqualTo(1));
        Assert.That(receipt.PeopleWithoutScoreableEvidence, Is.Zero);
        Assert.That(result.Decision.Status, Is.EqualTo(ResolutionStatus.RESOLVIDO));
        Assert.That(result.Decision.MelhorScore, Is.GreaterThanOrEqualTo(new V9CalibratorThresholds().Upper));
        Assert.That(receipt.CompleteForThreshold, Is.False);
        var region = new V9CalibratorThresholds().Region(result.Decision, receipt.CandidatePeople,
            receipt.CompleteForThreshold, false);
        Assert.That(region, Is.EqualTo("INDEFINIDA"));
        var error = Assert.Throws<InvalidDataException>((Action)(() =>
            V9ControlledDevCohortScorer.VerifyThresholdResolution(result.Decision, region, false)));
        Assert.That(error!.Message, Is.EqualTo("RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION"));
    }
}
