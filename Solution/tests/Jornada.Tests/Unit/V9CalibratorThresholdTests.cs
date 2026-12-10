using Jornada.Linkage.Core;
using Jornada.Contracts;
using Jornada.Linkage.Parameters.Worker;

namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit")]
public sealed class V9CalibratorThresholdTests
{
    private static ProbabilisticLinkageDecision Evaluated(decimal posterior) =>
        new(ResolutionStatus.NAO_RESOLVIDO, null, Guid.NewGuid(), posterior, null, null, null,
            Guid.NewGuid(), "ABAIXO_T_LINKAGE");

    [Test]
    public void RunnerBindsApprovedReportToWinnerAndEmbeddedThreshold()
    {
        var dir = new DirectoryInfo(TestContext.CurrentContext.TestDirectory);
        while (dir is not null && !File.Exists(Path.Combine(dir.FullName, "Jornada.sln"))) dir = dir.Parent;
        var bytes = File.ReadAllBytes(Path.Combine(dir!.FullName, "docs/evidence/V9_Limiar_Inferior_38/calibrator-thresholds-v1.json"));
        var digest = System.Security.Cryptography.SHA256.HashData(bytes);
        const string model = V9CalibratorThresholdReport.Winner;
        var thresholds = Jornada.Linkage.Runner.V9ConfiguredArtifactLoader.VerifyThresholdReport(bytes, model, .95m, digest);
        Assert.That(thresholds, Is.EqualTo(new V9CalibratorThresholds()));
        Assert.That((Action)(() => Jornada.Linkage.Runner.V9ConfiguredArtifactLoader.VerifyThresholdReport(bytes, model, .94m, digest)),
            Throws.TypeOf<InvalidDataException>());
        Assert.That((Action)(() => Jornada.Linkage.Runner.V9ConfiguredArtifactLoader.VerifyThresholdReport(bytes, new string('0',64), .95m, digest)),
            Throws.TypeOf<InvalidDataException>());
        bytes[0] ^= 1;
        Assert.That((Action)(() => Jornada.Linkage.Runner.V9ConfiguredArtifactLoader.VerifyThresholdReport(bytes, model, .95m, digest)),
            Throws.TypeOf<InvalidDataException>());
    }

    [Test]
    public void RegionsUseConfiguredBoundaries()
    {
        var defaults = new V9CalibratorThresholds();
        Assert.That(defaults, Is.EqualTo(new V9CalibratorThresholds(.95m, .05m, .01m, .05m)));
        foreach (var config in new[] { defaults, new V9CalibratorThresholds(.86m, .12m, .02m, .04m) })
        {
            foreach (var (score, region) in new[] {
                (0m, "ELEGIVEL_NOVA_IDENTIDADE"), (config.Lower - .000001m, "ELEGIVEL_NOVA_IDENTIDADE"),
                (config.Lower, "INDEFINIDA"), (config.Lower + .000001m, "INDEFINIDA"),
                (config.Upper - .000001m, "INDEFINIDA"), (config.Upper, "ELEGIVEL_VINCULO"),
                (config.Upper + .000001m, "ELEGIVEL_VINCULO") })
            {
                var decision = Evaluated(score);
                if (score >= config.Upper)
                    decision = decision with { Status = ResolutionStatus.RESOLVIDO,
                        PessoaUuidResolvido = decision.MelhorCandidatoUuid, Motivo = null };
                Assert.That(config.Region(decision, 1, true, false), Is.EqualTo(region));
            }
        }
    }

    [Test]
    public void MissingCandidateAndGuardedEvidenceCannotBecomeNew()
    {
        var config = new V9CalibratorThresholds();
        var zero = Evaluated(0m);
        var empty = zero with { MelhorCandidatoUuid = null, Motivo = "SEM_CANDIDATO_NO_RULESET_BLOCKING" };
        Assert.That(config.Region(empty, 0, false, false), Is.EqualTo("SEM_CANDIDATO"));
        Assert.That(config.Region(empty, 0, false, true), Is.EqualTo("INDEFINIDA"));
        Assert.That(config.Region(empty with { Status = ResolutionStatus.CONFLITO }, 0, false, false), Is.EqualTo("INDEFINIDA"));
        Assert.That(config.Region(zero, 0, true, false), Is.EqualTo("INDEFINIDA"));
        Assert.That(config.Region(Evaluated(1m), 1, true, false), Is.EqualTo("INDEFINIDA"));
        Assert.That(config.Region(zero with { Status = ResolutionStatus.RESOLVIDO,
            Motivo = null, PessoaUuidResolvido = zero.MelhorCandidatoUuid }, 1, true, false), Is.EqualTo("INDEFINIDA"));
        Assert.That(config.Region(zero, 1, true, true), Is.EqualTo("INDEFINIDA"));
        Assert.That(config.Region(zero, 1, false, false), Is.EqualTo("INDEFINIDA"));
        Assert.That(config.Region(zero with { Status = ResolutionStatus.CONFLITO }, 1, true, false), Is.EqualTo("INDEFINIDA"));
    }

    [Test]
    public void InvalidConfigurationsAndVerificationStates()
    {
        foreach (var config in new[] { new V9CalibratorThresholds(.5m,.5m), new(.4m,.5m), new(1.1m),
            new(.8m,-.1m), new(.8m,.1m,-.1m), new(.8m,.1m,.01m,1.1m) })
            Assert.That((Action)config.Validate, Throws.TypeOf<ArgumentOutOfRangeException>());
        Assert.That(V9CalibratorThresholdReport.Verify(4960,10,.002012m,.024215m,.05m).Status, Is.EqualTo("APROVADO"));
        Assert.That(V9CalibratorThresholdReport.Verify(4960,10,.002012m,.024215m,.01m).Status, Is.EqualTo("REPROVADO"));
        Assert.That(V9CalibratorThresholdReport.Verify(0,0,null,null,.01m).Status, Is.EqualTo("INCONCLUSIVO"));
        Assert.That(V9CalibratorThresholdReport.Verify(1,-1,null,null,.01m).Status, Is.EqualTo("ERRO"));
    }
}
