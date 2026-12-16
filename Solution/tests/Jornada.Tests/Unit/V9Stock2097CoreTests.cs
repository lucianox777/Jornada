using Jornada.Contracts;
using Jornada.Linkage.Core;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit")]
public sealed class V9Stock2097CoreTests
{
    [Test]
    public void D3_derives_only_the_explicit_nominal_policy_without_refitting_or_mutating_parent()
    {
        var basis = V9FittedSnapshotTests.CompleteTf4OperationalWinner();
        var parent = V9FittedSnapshot.Create(basis.Payload with
            { UnpublishedTermPolicy = V9TfUnpublishedTermPolicyV9.AbstainCandidate });
        var bytes = parent.SerializeUtf8();
        var child = V9Stock2097Snapshot.Derive(parent, parent.ContentSha256);
        Assert.That(parent.SerializeUtf8(), Is.EqualTo(bytes));
        Assert.That(child.ContentSha256, Is.Not.EqualTo(parent.ContentSha256));
        Assert.That(child.Payload.UnpublishedTermPolicy, Is.EqualTo(V9TfUnpublishedTermPolicyV9.ImputeContextPopulation));
        var operational = V9OperationalSqlModelConverter.VerifyConversion(child);
        Assert.That(operational.ByteExactRoundTrip, Is.True);
        Assert.That(operational.FitFingerprintSha256, Is.EqualTo(parent.Payload.FitFingerprintSha256));
        Assert.That(operational.Active || operational.Published, Is.False);
        Assert.That(V9FittedSnapshot.Create(child.Payload with
            { UnpublishedTermPolicy = parent.Payload.UnpublishedTermPolicy }).SerializeUtf8(), Is.EqualTo(bytes));
        Assert.Throws<InvalidDataException>((Action)(() => V9Stock2097Snapshot.Derive(parent, new string('0', 64))));
        Assert.Throws<InvalidDataException>((Action)(() => V9Stock2097Snapshot.Derive(child, child.ContentSha256)));
        Assert.Throws<InvalidDataException>((Action)(() => V9Stock2097Snapshot.Verify(parent,
            V9FittedSnapshot.Create(child.Payload with { Threshold = child.Payload.Threshold / 2m }))));

        var source = new IdentityObservation(null, "SEM_CPF", "INEDITO2097 SILVA",
            new DateOnly(1980, 5, 6), "ANA COSTA");
        var person = Guid.Parse("11111111-1111-4111-8111-111111111111");
        V9SnapshotCandidate[] candidates = [new(person, source.NomeCompleto, source.DataNascimento, source.NomeMae)];
        Assert.That(parent.RankPreview(source, candidates), Is.Empty);
        Assert.That(child.RankPreview(source, candidates), Has.Count.EqualTo(1));
        Assert.That(V9UnpublishedNominalFrequency.Resolve(new Dictionary<string, decimal>(), "INEDITO2097"),
            Is.EqualTo(20m / 11911337m));
    }

    [Test]
    public void D4_is_opt_in_and_never_relaxes_creation_or_b1_resolution_guards()
    {
        var p = new V9CalibratorThresholds();
        var best = Guid.Parse("11111111-1111-4111-8111-111111111111");
        var model = Guid.Parse("22222222-2222-4222-8222-222222222222");
        var resolved = new ProbabilisticLinkageDecision(ResolutionStatus.RESOLVIDO, best, best,
            .95m, null, null, null, model, null);
        Assert.That(p.Region(resolved, 1, false, false), Is.EqualTo("INDEFINIDA"));
        Assert.That(p.Region(resolved, 1, false, false, true), Is.EqualTo("ELEGIVEL_VINCULO"));
        Assert.That(p.Region(resolved, 1, false, true, true), Is.EqualTo("INDEFINIDA"));
        Assert.That(p.Region(resolved with { Status = ResolutionStatus.CONFLITO }, 1, false, false, true), Is.EqualTo("INDEFINIDA"));
        foreach (var score in new[] { 0m, .04999999m, .05m, .05000001m, .94999999m })
        {
            var decision = new ProbabilisticLinkageDecision(ResolutionStatus.NAO_RESOLVIDO, null, best,
                score, null, null, null, model, "ABAIXO_T_LINKAGE");
            Assert.That(p.Region(decision, 1, false, false, true), Is.EqualTo("INDEFINIDA"));
            Assert.That(p.Region(decision, 1, true, false, true),
                Is.EqualTo(score < p.Lower ? "ELEGIVEL_NOVA_IDENTIDADE" : "INDEFINIDA"));
        }
        Assert.That(p.Region(resolved with { MelhorScore = .94m }, 1, false, false, true), Is.EqualTo("INDEFINIDA"));
        Assert.That(p.Region(resolved with { Motivo = "V9_R1_INDEFINIDO_SEM_EVIDENCIA_SEGURA" }, 1, false, false, true), Is.EqualTo("INDEFINIDA"));
    }
}
