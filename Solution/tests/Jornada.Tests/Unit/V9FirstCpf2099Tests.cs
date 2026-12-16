using System.Security.Cryptography;
using System.Text;
using Jornada.Contracts;
using Jornada.Linkage.Runner;
using Microsoft.Extensions.Configuration;

namespace Jornada.Tests.Unit;

[TestFixture, Category("Unit")]
public sealed class V9FirstCpf2099Tests
{
    private static readonly Guid Person = Guid.Parse("11111111-1111-4111-8111-111111111111");
    private static readonly IdentityObservation Source = new(null, "SEM_CPF", "ANA PAULA SILVA",
        new DateOnly(1990, 1, 1), "MARIA SILVA");
    private static V9FittedSnapshot Winner()
    {
        var basis = V9FittedSnapshotTests.CompleteTf4OperationalWinner();
        var observed = Enum.GetValues<CompositeNominalLevelV9>().SelectMany(p =>
            Enum.GetValues<CompositeNominalLevelV9>().Select(m => {
                var exact = p == CompositeNominalLevelV9.ExactFull && m == CompositeNominalLevelV9.ExactFull;
                return new V9JointObservedCell(p, m, exact ? 1_000_000 : 1, exact ? 1 : 1_000_000);
            })).ToArray();
        var fit = V9JointSupportEstimation.Estimate(observed, new(.99m, 0, 0), 1m, basis.Payload.TrainCorpusSha256);
        return V9FittedSnapshot.Create(basis.Payload with { Threshold = .95m,
            UnitTfCalibrations = basis.Payload.UnitTfCalibrations!.Select(u => u with {
                State = V9SnapshotTfFitState.BaselineTf0, Calibration = null }).ToArray(),
            JointCells = fit.Probabilities, JointSupport = fit.Provenance });
    }
    private static V9DevFirstCpf2099.Frozen Frozen(bool secondWeak = false)
    {
        V9ControlledDevSecureEvidenceScore.Evidence Row(long observation, long origin, string? name = null) =>
            new(observation, origin, new(Person, name ?? Source.NomeCompleto, Source.DataNascimento, Source.NomeMae));
        V9ControlledDevSecureOriginReader.OriginFacts Origin(long id, long obs, string? name = null) =>
            new(Person, id, Person, Person, "REFERENCIA", 1, false, false, false, false, false, true, [Row(obs,id,name)]);
        V9ControlledDevSecureOriginReader.OriginFacts[] origins = [Origin(10,100),Origin(20,200, secondWeak ? "JOSE COSTA" : null)];
        var digest = Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(Person.ToString("D")+"\n")));
        return new(new(new(1,digest,new[]{Person}), [new(Person,Source.NomeCompleto,Source.DataNascimento,Source.NomeMae)]),
            new Dictionary<Guid,IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>> { [Person] = origins },
            [new(Person,10,"VIGENTE",100),new(Person,20,"VIGENTE",200)], []);
    }

    [Test]
    public void First_anchor_requires_real_b1_and_every_frozen_current_origin()
    {
        var winner=Winner();var data=Frozen();var before=winner.SerializeUtf8();
        var result=V9DevFirstCpf2099.Assess(winner,Source,data);
        Assert.Multiple((Action)(() => {
            Assert.That(result.Person,Is.EqualTo(Person));
            Assert.That(result.Raw.Status,Is.EqualTo(ResolutionStatus.RESOLVIDO));
            Assert.That(result.CurrentComparisons,Is.EqualTo(2));
            Assert.That(result.Census.ComparedRecords,Is.EqualTo(2));
            Assert.That(winner.SerializeUtf8(),Is.EqualTo(before));
        }));
        var weak=V9DevFirstCpf2099.Assess(winner,Source,Frozen(true));
        Assert.That(weak.Raw.Status,Is.EqualTo(ResolutionStatus.RESOLVIDO),"b1 alone approves its best record");
        Assert.That(weak.Person,Is.Null,"the other current origin independently vetoes first constitution");
        Assert.That(weak.CurrentComparisons,Is.EqualTo(2),"no denominator reduction");
    }

    [Test]
    public void Anchors_missing_current_versions_and_conflicting_origins_never_pass()
    {
        var data=Frozen();var winner=Winner();
        foreach(var denied in new[]{data with { Anchored = new[]{Person} },
            data with { Current = new[]{new V9DevFirstCpf2099.Current(Person,10,"SEM_CONFIRMACAO",null),data.Current[1]} }})
            Assert.That(V9DevFirstCpf2099.Assess(winner,Source,denied).Person,Is.Null);
        var unsafeOrigins=data.Origins[Person].Select(x => x with { HasConflictingProtectedLink=true }).ToArray();
        Assert.That(V9DevFirstCpf2099.Assess(winner,Source,data with {
            Origins=new Dictionary<Guid,IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>>{[Person]=unsafeOrigins}}).Person,Is.Null);
    }

    [Test]
    public void Missing_duplicate_or_substituted_current_roster_is_failure_not_a_rejection()
    {
        var data=Frozen();
        foreach(var rows in new[] { data.Current.Take(1).ToArray(),
            new[] { data.Current[0], data.Current[0] },
            new[] { data.Current[0], data.Current[1] with { Origin=999 } } })
            Assert.Throws<InvalidDataException>((Action)(() =>
                V9DevFirstCpf2099.Assess(Winner(),Source,data with { Current=rows })));
    }

    [Test]
    public void Empty_candidate_search_does_not_attach_to_a_person_or_invent_a_candidate()
    {
        var empty=new V9DevFirstCpf2099.Frozen(new(new(0,Convert.ToHexStringLower(SHA256.HashData([])),[]),[]),
            new Dictionary<Guid,IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>>(),[],[]);
        var result=V9DevFirstCpf2099.Assess(Winner(),Source,empty);
        Assert.That(result.Person,Is.Null);
        Assert.That(result.Raw.MelhorCandidatoUuid,Is.Null);
        Assert.That(result.Census.CandidatePeople,Is.Zero);
    }

    [Test]
    public void Unscoreable_current_evidence_keeps_its_full_population_and_cannot_authorize_an_anchor()
    {
        var winner=V9FittedSnapshot.Create(V9FittedSnapshotTests.CompleteTf4OperationalWinner().Payload with {
            UnpublishedTermPolicy=V9TfUnpublishedTermPolicyV9.AbstainCandidate });
        var result=V9DevFirstCpf2099.Assess(winner,Source,Frozen());
        Assert.That(result.Person,Is.Null);
        Assert.That(result.Census.ComparedRecords,Is.EqualTo(2));
        Assert.That(result.Census.CandidatePeople,Is.EqualTo(1));
    }

    [Test]
    public void Frozen_read_set_includes_internal_D8_authority_and_functional_current_dates()
    {
        var basis=Frozen();var first=basis.Origins[Person][0];
        var changed=basis with { Origins=new Dictionary<Guid,IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>> {
            [Person]=new[]{first with { HasPublishedStockCreationFoundation=true },basis.Origins[Person][1]} } };
        Assert.That(V9DevFirstCpf2099.Fingerprint(changed),Is.Not.EqualTo(V9DevFirstCpf2099.Fingerprint(basis)));
        changed=basis with { Current=new[]{basis.Current[0] with {
            ReferenceDate=DateTimeOffset.Parse("2026-01-01T00:00:00+00:00",System.Globalization.CultureInfo.InvariantCulture),
            Confirmation=123 },basis.Current[1]} };
        Assert.That(V9DevFirstCpf2099.Fingerprint(changed),Is.Not.EqualTo(V9DevFirstCpf2099.Fingerprint(basis)));
    }

    [Test]
    public void Own_transaction_origin_requires_one_authoritative_read_set_and_drift_still_aborts()
    {
        var committed = Frozen();
        var added = committed.Origins[Person][0] with {
            OriginId = 30, HasCpf = true,
            Observations = new[] { new V9ControlledDevSecureEvidenceScore.Evidence(300, 30,
                new(Person, Source.NomeCompleto, Source.DataNascimento, Source.NomeMae)) }
        };
        var authoritative = committed with {
            Origins = new Dictionary<Guid,IReadOnlyList<V9ControlledDevSecureOriginReader.OriginFacts>> {
                [Person] = committed.Origins[Person].Append(added).ToArray() },
            Current = committed.Current.Append(new(Person,30,"VIGENTE",300)).ToArray()
        };
        // Counterproof: a separately committed read cannot authenticate this
        // transaction's own prior deterministic CPF write. Never ignore it.
        var error = Assert.Throws<InvalidDataException>((Action)(() =>
            V9DevFirstCpf2099.VerifyReadSet(committed, authoritative)));
        Assert.That(error!.Message, Is.EqualTo("CPF2099_FROZEN_STATE_DRIFT_STOP"));
        Assert.That(error.Data["ValidationRule"], Is.EqualTo(error.Message));
        Assert.DoesNotThrow((Action)(() => V9DevFirstCpf2099.ValidateCurrentCensus(authoritative)));
        Assert.DoesNotThrow((Action)(() => V9DevFirstCpf2099.VerifyReadSet(authoritative, authoritative)));
        // Existing anchored-person and current-version facts remain in the
        // evidence; no denominator or protected reference is discarded.
        Assert.That(authoritative.Origins[Person], Has.Count.EqualTo(3));
        Assert.That(authoritative.Origins[Person][^1].HasCpf, Is.True);
        foreach (var changed in new[] {
            authoritative with { Anchored = new[]{ Person } },
            authoritative with { Current = authoritative.Current.Select(x =>
                x.Origin == 30 ? x with { Observation = 301 } : x).ToArray() }
        })
            Assert.Throws<InvalidDataException>((Action)(() =>
                V9DevFirstCpf2099.VerifyReadSet(authoritative, changed)));
    }

    [Test]
    public void Off_does_not_open_SQL_or_load_a_model_even_with_an_invalid_environment()
    {
        var configuration=new ConfigurationBuilder().AddInMemoryCollection().Build();
        Assert.That(V9DevFirstCpf2099.Create(configuration,null!,"Production"),Is.Null);
        configuration[ V9DevFirstCpf2099.EnabledSetting ]="true";
        Assert.Throws<InvalidOperationException>((Action)(()=>V9DevFirstCpf2099.Create(configuration,null!,"Production")));
    }
}
