using Jornada.Linkage.Core;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Unit;

public sealed partial class V9ControlledDevFullSqlR1Tests
{
    // Both first-name prefixes admit this predeclared B2 query against the B1 anchor.
    [Test, Explicit("Pré-voo dos dados dirigidos do ensaio B")]
    public async Task PinnedEngineeringControlRejectsMissingPublishedFrequency()
    {
        const string pin = "3f0ef5f3ce22063dd0f2e467a2aff6ba93970a50addc1240ca50ef47f90714d3";
        var folder = Environment.GetEnvironmentVariable("JORNADA_THRESHOLD_CONTROL_OUTPUT")!;
        var control = await V9ValidatedOperationalModelFile.ReadPinnedAsync(
            Path.Combine(folder, V9ValidatedOperationalModelFile.FileName(pin)));
        Assert.That(control.ContentSha256, Is.EqualTo(pin));
        var model = V9OperationalSqlModelConverter.ModelIdFromWinnerSha(pin);
        var anchor = new V9SnapshotCandidate(Guid.NewGuid(), "BEATRIZ ALMEIDA FERREIRA",
            new DateOnly(1982, 5, 21), "HELENA PEREIRA SANTOS");
        var source = new Jornada.Contracts.IdentityObservation(null, "SEM_CPF", "BEATRIZ MENDES LIMA",
            new DateOnly(1982, 5, 21), "HELENA PEREIRA SANTOS");
        Assert.That((Action)(() => control.ResolvePreview(model, source, [anchor])),
            Throws.TypeOf<InvalidDataException>()
                .With.Message.EqualTo("TF positiva sem frequência IBGE publicada para unidade ativa."));
    }

    // Opt-in export for the local B rehearsal. The control has its own identity
    // and carries no claim about the historical validation of campaign 38.
    [Test, Explicit("Materialização local do vencedor de controle para engenharia B")]
    public async Task ExportThresholdEngineeringWinner()
    {
        var folder = Environment.GetEnvironmentVariable("JORNADA_THRESHOLD_CONTROL_OUTPUT");
        Assert.That(folder, Is.Not.Null.And.Not.Empty);
        var thresholds = new V9CalibratorThresholds();
        var basis = DistinctivePhysicalFixtureWinner();
        var control = V9FittedSnapshot.Create(basis.Payload with { Threshold = thresholds.Upper });
        Assert.That(control.ContentSha256, Is.EqualTo("3f0ef5f3ce22063dd0f2e467a2aff6ba93970a50addc1240ca50ef47f90714d3"));
        Assert.That(control.ContentSha256, Is.Not.EqualTo(V9DevRunnerSetup.Campaign38Winner));
        var artifact = await V9ValidatedOperationalModelFile.ExportAsync(control, folder!);
        var loaded = await V9ValidatedOperationalModelFile.ReadPinnedAsync(Path.Combine(folder!, artifact.FileName));
        Assert.That(loaded.ContentSha256, Is.EqualTo(control.ContentSha256));
        Assert.That(loaded.Payload.Threshold, Is.EqualTo(thresholds.Upper));
        TestContext.Out.WriteLine($"ENGINEERING_CONTROL_SHA256={loaded.ContentSha256}");
    }
}
