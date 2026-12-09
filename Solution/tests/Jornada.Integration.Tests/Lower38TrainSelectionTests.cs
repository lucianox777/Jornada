using Jornada.Contracts;
using Jornada.Linkage.Parameters.Worker;
using Jornada.Linkage.Runner;

using Jornada.Tests.Integration;

namespace Jornada.Tests.ScientificControls;

[TestFixture, Category("Integration")]
public sealed class Lower38TrainSelectionTests
{
    [Test]
    public void Private_frame_reconciles_census_and_uses_only_the_declared_grid()
    {
        const string winner = V9DevRunnerSetup.Campaign38Winner;
        var other = new string('a', 64);
        var candidate = Guid.Parse("aaaaaaaa-0000-0000-0000-000000000001");
        var first = new Lower38TrainFrame.Row(winner, winner, false, "NAO_RESOLVIDO", "ABAIXO_T_LINKAGE",
            candidate, .02m, null, null, null, null, winner, 1, true);
        var second = first with { Origin = other, Base = other, RepresentedBefore = true, Score = .8m };
        var frame = new Lower38TrainFrame.Frame([first, second],
            [new(winner, winner, false), new(other, other, true)], [new(2, 2, 1)], [winner, other]);
        static byte[] Encode(Lower38TrainFrame.Frame value) =>
            System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(value, System.Text.Json.JsonSerializerOptions.Web);
        var curve = Lower38TrainFrame.Evaluate(Encode(frame), 1, false);
        Assert.That(curve.Points, Has.Length.EqualTo(94));
        Assert.That(curve.Points[1].Tn, Is.Zero);
        Assert.That(curve.Points[2].Tn, Is.EqualTo(1));
        Assert.That(curve.Points[79].Fn, Is.Zero);
        Assert.That(curve.Points[80].Fn, Is.EqualTo(1));
        Assert.That(curve.Points.All(p => p.UpperFor is null));
        Assert.Throws<InvalidDataException>((Action)(() => Lower38TrainFrame.Evaluate(
            Encode(frame with { Census = [new(2, 2, 0)] }), 1, true)));
    }

    [TestCase(true)]
    [TestCase(false)]
    public void Largest_supported_threshold_is_selected_independently_of_knee(bool independent)
    {
        const string pin = V9DevRunnerSetup.Campaign38Winner;
        var retrieval = new V9LowerNonMatchPreview.VerifiedRetrieval(pin, pin, 1, true, true, true);
        var candidate = Guid.Parse("ffffffff-ffff-ffff-ffff-ffffffffffff");
        var samples = Enumerable.Range(1, 2000).Select(i =>
        {
            var key = i.ToString("x64", System.Globalization.CultureInfo.InvariantCulture);
            var represented = i > 1700;
            var decision = new ProbabilisticLinkageDecision(ResolutionStatus.NAO_RESOLVIDO,
                null, candidate, represented ? .8m : .02m, null, null, null, candidate, "ABAIXO_T_LINKAGE");
            return new V9LowerNonMatchTrainCalibrator.TrainingSource(key,key,"TRAIN_SELECTION",
                represented,true,decision,retrieval);
        }).ToArray();
        var design = new V9LowerNonMatchTrainCalibrator.Policy(pin,pin,.95m,[.01m,.1m,.7m,.9m],2,1,true,false);
        var admissions = samples.Select(s => new Lower38TrainSelection.Admission(s.SourceFingerprintSha256,
            s.IndependentBaseIdentityFingerprintSha256, s.GoldAlreadyContainsTrueIdentity)).ToArray();
        var result = Lower38TrainSelection.Evaluate(design,samples,
            samples.Select(x => x.IndependentBaseIdentityFingerprintSha256).ToArray(), admissions,independent,1);
        Assert.That(result.Selected, Is.EqualTo(independent ? (decimal?).7m : null));
        Assert.That(result.Points[0].For, Is.Null);
        Assert.That(result.Points[0].UpperFor, Is.Null);
        Assert.That(result.Points[^1].Fn, Is.EqualTo(300));
        Assert.That(result.Points[^1].Fnr, Is.EqualTo(1));

        var expanded = admissions.Append(new("unscored-new", admissions[0].Base, false))
            .Append(new("unscored-represented", admissions[^1].Base, true)).ToArray();
        var fullCensus = Lower38TrainSelection.Evaluate(design, samples,
            admissions.Select(a => a.Base).ToArray(), expanded, independent, 1);
        Assert.That(fullCensus.Points[^1].NewOrigins, Is.EqualTo(1701));
        Assert.That(fullCensus.Points[^1].RepresentedOrigins, Is.EqualTo(301));
        Assert.That(fullCensus.Points[^1].Coverage, Is.EqualTo(1700d / 1701));
        Assert.That(fullCensus.Points[^1].Fnr, Is.EqualTo(300d / 301));
        Assert.That(fullCensus.Points[^1].For, Is.EqualTo(result.Points[^1].For));
        Assert.That(fullCensus.Selected, Is.EqualTo(result.Selected));
        var sparse = samples.Take(10).Append(samples[^1]).ToArray();
        var imprecise = Lower38TrainSelection.Evaluate(design, sparse,
            sparse.Select(x => x.IndependentBaseIdentityFingerprintSha256).ToArray(), admissions.Take(10).Append(admissions[^1]).ToArray(), true, 1);
        Assert.That(imprecise.Points[1].For, Is.Zero);
        Assert.That(imprecise.Points[1].UpperFor, Is.GreaterThan(.01));
        Assert.That(imprecise.Selected, Is.Null);
    }
}
