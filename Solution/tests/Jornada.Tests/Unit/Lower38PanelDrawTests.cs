using Jornada.Linkage.SyntheticCorpus;

namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit")]
public sealed class Lower38PanelDrawTests
{
    [Test]
    public void Sealed_draws_replay_by_base_and_exclude_truth_from_query_fields()
    {
        static Lower38PanelDraw.Base Donor(int key) => new(new SyntheticPerson
        {
            BasePersonId = $"DONOR-{key}", Name = "JOANA COSTA", MotherName = "MARIA COSTA",
            Sex = "F", BirthDate = new DateOnly(1985, 1, 10), Partition = "TRAIN", EvaluationWeight = 1
        }, [new(new Guid(key,0,0,new byte[8]), "SMS", 1)]);
        var roster = Enumerable.Range(1, 32).Select(Donor).ToArray();
        var seeds = Lower38PanelDraw.SealStreams(roster);
        var batch = Lower38PanelDraw.Draw(roster, seeds, "TRAIN");
        var replay = Lower38PanelDraw.Draw(roster.Reverse().ToArray(), seeds.Reverse().ToArray(), "TRAIN");
        Assert.That(replay, Is.EqualTo(batch));
        for (var i = 0; i < roster.Length; i++)
        {
            var isolated = Lower38PanelDraw.Draw([roster[i]], [seeds[i]], "TRAIN").Single();
            Assert.That(isolated, Is.EqualTo(batch.Single(q => q.Token == isolated.Token)));
        }
        Assert.That(typeof(Lower38PanelDraw.Query).GetProperties().Select(p => p.Name),
            Is.EquivalentTo(new[] {"Token","Manager","Cut","Name","Mother","Birth","HasCpf"}));
        Assert.Throws<InvalidDataException>((Action)(() => Lower38PanelDraw.Draw(roster, seeds, "TEST")));
        Assert.Throws<InvalidDataException>((Action)(() => Lower38PanelDraw.Draw(roster, seeds, "VALIDATION")));
    }
}
