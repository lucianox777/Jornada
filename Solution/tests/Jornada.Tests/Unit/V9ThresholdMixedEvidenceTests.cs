using Jornada.Contracts;
using Jornada.Linkage.Core;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Unit;

public sealed partial class V9ControlledDevFullSqlR1Tests
{
    [Test, Explicit("Controle B local de evidência parcialmente pontuável")]
    public async Task MixedNominalEvidenceCannotAuthorizeLowerThreshold()
    {
        const string pin = "eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09";
        var directory = Environment.GetEnvironmentVariable("JORNADA_THRESHOLD_CONTROL_OUTPUT")!;
        var winner = await V9ValidatedOperationalModelFile.ReadPinnedAsync(Path.Combine(directory,
            "abstain-control", V9ValidatedOperationalModelFile.FileName(pin)));
        Assert.That(winner.ContentSha256, Is.EqualTo(pin));
        var source = new IdentityObservation(null, "SEM_CPF", "INEDITOTESTE SILVA", null, null);
        var person = Guid.Parse("11111111-1111-1111-1111-111111111111");
        var other = Guid.Parse("22222222-2222-2222-2222-222222222222");
        var scored = new V9SnapshotCandidate(person, "MARTA RIBEIRO", new DateOnly(1970, 3, 5), null);
        var model = V9OperationalSqlModelConverter.ModelIdFromWinnerSha(pin);
        var thresholds = new V9CalibratorThresholds();
        var baseline = V9ControlledDevSecureEvidenceScore.Score(winner, model, source, [person], [new(1, 1, scored)]);
        Assert.That(thresholds.Region(baseline.Decision, baseline.EvidenceReceipt.CandidatePeople, baseline.EvidenceReceipt.CompleteForThreshold, false), Is.EqualTo("ELEGIVEL_NOVA_IDENTIDADE"));
        foreach (var abstainingPerson in new[] { person, other })
        {
            Guid[] people = abstainingPerson == person ? [person] : [person, other];
            var abstaining = new V9SnapshotCandidate(abstainingPerson, source.NomeCompleto, null, null);
            var result = V9ControlledDevSecureEvidenceScore.Score(winner, model, source,
                people, [new(1, 1, scored), new(2, 2, abstaining)]);
            var receipt = result.EvidenceReceipt;
            Assert.That(receipt.CandidatePeople, Is.EqualTo(people.Length));
            Assert.That(receipt.SecureRecords, Is.EqualTo(2));
            Assert.That(receipt.ComparedRecords, Is.EqualTo(2));
            Assert.That(receipt.ScoreableRecords, Is.EqualTo(1));
            Assert.That(receipt.PeopleWithoutScoreableEvidence, Is.EqualTo(people.Length - 1));
            Assert.That(result.Decision.MelhorCandidatoUuid, Is.EqualTo(person));
            Assert.That(result.Decision.PessoaUuidResolvido, Is.Null);
            Assert.That(receipt.CompleteForThreshold, Is.False);
            Assert.That(thresholds.Region(result.Decision, receipt.CandidatePeople, receipt.CompleteForThreshold, false), Is.EqualTo("INDEFINIDA"));
        }
    }

    [Test, Explicit("Discriminar abstenção integral de ausência real no diagnóstico da etapa 3")]
    public async Task AllNominalComparisonsAbstainedMustRemainIndefinite()
    {
        const string pin = "eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09";
        var directory = Environment.GetEnvironmentVariable("JORNADA_THRESHOLD_CONTROL_OUTPUT")!;
        var winner = await V9ValidatedOperationalModelFile.ReadPinnedAsync(Path.Combine(directory,
            "abstain-control", V9ValidatedOperationalModelFile.FileName(pin)));
        var person = Guid.Parse("11111111-1111-1111-1111-111111111111");
        var source = new IdentityObservation(null, "SEM_CPF", "INEDITOTESTE SILVA", null, null);
        var observed = V9ControlledDevSecureEvidenceScore.Score(winner,
            V9OperationalSqlModelConverter.ModelIdFromWinnerSha(pin), source, [person],
            [new(1, 1, new(person, source.NomeCompleto, null, null))]);
        Assert.That(observed.EvidenceReceipt.CandidatePeople, Is.EqualTo(1));
        Assert.That(observed.EvidenceReceipt.ComparedRecords, Is.EqualTo(1));
        Assert.That(observed.EvidenceReceipt.ScoreableRecords, Is.Zero);
        Assert.That(observed.Decision.Motivo, Is.EqualTo(V9ControlledDevSecureEvidenceScore.NoSecureEvidence));
        Assert.That(new V9CalibratorThresholds().Region(observed.Decision, observed.EvidenceReceipt.CandidatePeople,
            observed.EvidenceReceipt.CompleteForThreshold, false), Is.EqualTo("INDEFINIDA"));
    }
}
