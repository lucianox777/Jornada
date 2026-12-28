#if INCREMENTAL_RANK_PROBE
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Parameters.Worker;
using Jornada.Linkage.Runner;
using Evidence = Jornada.Linkage.Runner.V9ControlledDevSecureEvidenceScore.Evidence;
using Origin = Jornada.Linkage.Runner.V9ControlledDevSecureOriginReader.OriginFacts;
using static Jornada.Linkage.Runner.CompositeNominalTfSideV9;

namespace Jornada.Tests.Integration;

// Never receives the oracle. Only typed, synthetic decision fields may leave custody.
internal sealed class Decision1931(V9FittedSnapshot model)
{
    // The shipping assembly cannot enable the experiment by an environment variable.
    internal static readonly bool G4 = typeof(V9FrozenSourceResolveReplay).Assembly
        .GetType("Jornada.Linkage.Runner.ExperimentalG4") != null;

    internal static readonly bool G4C = typeof(V9ControlledDevCohortScorer).Assembly
        .GetType("Jornada.Linkage.Runner.ExperimentalG4C") != null;

    // Independent reconstruction, without consulting the Runner's decision.
    internal static readonly bool Large = typeof(V9FrozenSourceResolveReplay).Assembly
        .GetType("Jornada.Linkage.Runner.ExperimentalLargeBlock") != null;
    private static bool Pass(int n, decimal odds) => !Large ||
        odds >= (decimal)Math.Ceiling((Math.Log(19d) + Math.Log(Math.Max(1, n / 10d))) * 1e8) / 100000000m;
    internal static ProbabilisticLinkageDecision Floor(ProbabilisticLinkageDecision d, int n, decimal? best) =>
        best == null || Pass(n, best.Value) ? d : d with {
            Status = ResolutionStatus.NAO_RESOLVIDO, PessoaUuidResolvido = null, Motivo = "ABAIXO_T_LINKAGE" };

    private static bool Eligible(Pair p, int j) => (j != 4 || p.Mask != 0) &&
        !(G4 && p.Mask == 7 && p.Mother == "ExactFull" && p.Person is "ExactLast" or "Other");

    internal static bool Excluded(IdentityObservation source, V9SnapshotCandidate c) =>
        G4 && c.BirthDate.HasValue && source.DataNascimento == c.BirthDate &&
        CompositeNominalComparisonV9.Classify(source.NomeMae, c.MotherName) == CompositeNominalLevelV9.ExactFull &&
        CompositeNominalComparisonV9.Classify(source.NomeCompleto, c.FullName) is
            CompositeNominalLevelV9.ExactLast or CompositeNominalLevelV9.Other;

    internal static bool Enabled => Stock2097Probe.Accepted40kCustody &&
        Environment.GetEnvironmentVariable("JORNADA_ANATOMY") == "1";
    private readonly FrozenFellegiSunterJointNominalV9 joint = FrozenFellegiSunterJointNominalV9.Freeze(
        model.Payload.JointCells, model.Payload.NominalContractVersion);
    private readonly IReadOnlyDictionary<string,double> numeric = FellegiSunterScoring.ToDoubleParameters(model.Payload.Parameters);
    private readonly Guid modelId = V9OperationalSqlModelConverter.ModelIdFromWinnerSha(model.ContentSha256);
    public List<Observation> Rows { get; } = [];
    internal sealed record Observation(long Id, Guid[] People, long[][] Membership, string[] Bands,
        Pair[] Records, ProbabilisticLinkageDecision[] Decisions, Guid?[] Links)
    {
        public Guard[]? CpfChecks { get; init; }
        public long[]? SecureOrigins { get; init; }
    }
    internal sealed record Guard(Guid Candidate, bool Anchored, bool Conflict, bool Complete,
        long[] Current, long[] ConflictingRecords, Pair[] OutsideB1);
    internal sealed record R1(long Id, Guid? Established, bool Neighbor, bool NoPass, bool Review, Guid[] Groups);
    public List<R1> Context { get; } = [];
    private List<(int A,int B)> Edges { get; } = [];
    public IEnumerable<int[]> SilverEdges => Edges.Select(x => new[]{x.A,x.B});
    public decimal MinimumPair => model.Payload.CandidateGrouping!.MinimumPairPosterior;
    public int MaximumGroup => model.Payload.CandidateGrouping!.MaximumObservationsPerIdentity;
    public decimal Threshold => model.Payload.Threshold;
    public decimal ConflictMargin => model.Payload.ConflictMargin;
    internal sealed record Pair(long Id, Guid Owner, string Person, string Mother, string Birth, int Mask,
        double Prior, double Joint, double[] Dates, double PersonTf, double MotherTf, CandidateScore[] Scores,
        double MotherOnly, double BothTf, long OriginId, string[] TargetBands, bool Compatible);

    private V9SnapshotUnitTf Slot(CompositeNominalTfSideV9 side, NominalFrequencyUnitV9 unit) =>
        model.Payload.UnitTfCalibrations!.Single(x => x.Side == side && x.Unit == unit);

    private string[] Bands(string? name) => new[]{NominalFrequencyUnitV9.FirstName,
        NominalFrequencyUnitV9.LastContentSurname}.Select(unit =>
    {
        var token = V9NominalTfTermCoverage.UnitToken(name,unit);
        if (token == null) return "MISSING";
        var fit = Slot(Person, unit).Calibration;
        if (fit == null || !fit.Frequencies.TryGetValue(token,out var f)) return "UNPUBLISHED";
        return f switch { < .0001m => "LT_1E4", < .001m => "LT_1E3", < .01m => "LT_1E2", _ => "GE_1E2" };
    }).ToArray();

    private CompositeNominalTfPreviewV9? Term(CompositeNominalTfSideV9 side, CompositeNominalLevelV9 level,
        string? left, string? right)
    {
        if (V9NominalTfUnitSelection.ForLevel(level) is not { } unit) return null;
        var slot = Slot(side,unit);
        if (slot.State != V9SnapshotTfFitState.Active) return null;
        var fit = slot.Calibration!;
        var token = V9NominalTfTermCoverage.UnitToken(left, unit);
        if (token == null || token != V9NominalTfTermCoverage.UnitToken(right,unit)
            || model.Payload.UnpublishedTermPolicy != V9TfUnpublishedTermPolicyV9.ImputeContextPopulation)
            throw new InvalidDataException("DECISION1931_TERM");
        return new(side,fit.Reference,token,V9UnpublishedNominalFrequency.Resolve(fit.Frequencies,token,
            model.Payload.ContextPopulation,model.Payload.UnpublishedOccurrenceCount),
            fit.NominalUReference!.ResolveTerm(fit.Frequencies,token),fit.Weight ?? model.Payload.TfWeight,
            fit.MinimumFrequency,fit.MinimumIndependentSupport,fit.Mode);
    }

    private Pair Calculate(IdentityObservation source, Evidence e, int n)
    {
        var c = e.Candidate;
        var a = source.NomeCompleto; var b = c.FullName;
        var m = source.NomeMae; var r = c.MotherName;
        var birth = source.DataNascimento;
        var mask = birth is { } x && c.BirthDate is { } y
            ? (x.Day==y.Day ? 1:0) | (x.Month==y.Month ? 2:0) | (x.Year==y.Year ? 4:0) : -1;
        var cell = joint.Classify(a,b,m,r);
        var tp = Term(Person,cell.Person,a,b);
        var tm = Term(Mother,cell.Mother,m,r);
        double Adjustment(CompositeNominalTfPreviewV9? p, CompositeNominalTfPreviewV9? t) =>
            CompositeNominalTfPreviewEvaluatorV9.CalculateBilateral(cell.Person,cell.Mother,a,b,m,r,p,t,
                model.Payload.SharedSurnameMode);
        var plain = FellegiSunterScoring.CalculateFrozenCompositeNominalV9PreviewWithBreakdown(
            model.Payload.Parameters,a,b,m,r,joint,n,birth,c.BirthDate,null,numeric);
        if (plain.PriorKind != "MODEL_PRIOR") throw new InvalidDataException("DECISION1931_PRIOR");
        var dates = plain.Contributions.Where(x => x.Evidence != "NOMINAL_CONJUNTO_V9").ToArray();
        var prior = (double)plain.PriorLogOdds;
        var both = Adjustment(tp,tm);
        var pOnly = Adjustment(tp,null);
        var mOnly = Adjustment(null,tm);
        CandidateScore Score(double adj, double origin)
        {
            double odds = origin + (cell.LogLikelihoodRatio + adj);
            foreach (var d in dates) odds += (double)d.LogLikelihoodRatio;
            var score = FellegiSunterScoring.ToContractScore(new(1d/(1d+Math.Exp(-Math.Clamp(odds,-40d,40d))),odds));
            return new(c.PersonUuid,score.Posterior,score.LogOdds,mask==7 && cell.Person==CompositeNominalLevelV9.ExactFull);
        }
        var actual = Score(both,prior);
        var canonical = FellegiSunterScoring.CalculateFrozenCompositeNominalV9BilateralPreviewScore(
            model.Payload.Parameters,a,b,m,r,joint,n,birth,c.BirthDate,tp,tm,numeric,model.Payload.SharedSurnameMode);
        if (actual.Score!=canonical.Posterior || actual.LogOdds!=canonical.LogOdds)
            throw new InvalidDataException("DECISION1931_SCORE");
        var left = IdentityComparison.NormalizeText(a)?.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        var right = IdentityComparison.NormalizeText(b)?.Split(' ',StringSplitOptions.RemoveEmptyEntries);
        var mom = IdentityComparison.NormalizeText(m);
        // Silver adjacency was checked for different managers by BuildDev.
        bool compatible = mask == 7 && left is { Length: >= 2 } && right is { Length: >= 2 }
            && left[0]==right[0] && left[^1]==right[^1] && !string.IsNullOrWhiteSpace(mom)
            && mom==IdentityComparison.NormalizeText(r);
        return new(e.ObservationId,c.PersonUuid,cell.Person.ToString(),cell.Mother.ToString(),
            string.Join("+",dates.Select(x => x.State)),mask,prior,cell.LogLikelihoodRatio,
            dates.Select(d => (double)d.LogLikelihoodRatio).ToArray(),pOnly,both-pOnly,
            [actual,Score(mOnly,prior),Score(pOnly,prior),Score(0,prior),actual,n<2 ? actual : Score(both,-Math.Log(n-1))],
            mOnly,both,e.OriginId,Bands(b),compatible);
    }

    // Retain the entire authenticated population. A veto cannot promote an incomplete
    // b1 census to an empty block. Only eligible records compete for each person.
    internal Observation Gold(long id, IdentityObservation source, IReadOnlyList<Guid> people,
        IReadOnlyDictionary<Guid,IReadOnlyList<Origin>> origins, ProbabilisticLinkageDecision expected,
        V9DevFirstCpf2099.Frozen? cpf = null)
    {
        var facts = people.SelectMany(p => origins[p]).ToArray();
        var records = facts.Where(V9ControlledDevSecureEvidenceScore.IsSecureOrigin)
            .SelectMany(o => o.Observations).OrderBy(e => e.ObservationId).ToArray();
        var pairs = records.Select(e => Calculate(source,e,people.Count)).ToArray();
        var decisions = new ProbabilisticLinkageDecision[6];
        var links = new Guid?[6];
        for (int j=0;j<6;j++)
        {
            var ranking = pairs.Where(x => Eligible(x,j)).GroupBy(x => x.Owner)
                .Select(g => g.MaxBy(x => x.Scores[j].LogOdds)!.Scores[j])
                .OrderByDescending(x => x.LogOdds).ThenBy(x => x.PessoaUuid).ToArray();
            var emptied = G4C && pairs.Length > 0 && pairs.All(x => !Eligible(x,0))
                && pairs.Select(x=>x.Owner).Distinct().Count() == people.Count;
            var decision = model.ResolveRankedPreview(modelId,ranking,people.Count==0 || emptied ?
                "SEM_CANDIDATO_NO_RULESET_BLOCKING" : V9ControlledDevSecureEvidenceScore.NoSecureEvidence);
            decision = Floor(decision, records.Length, ranking.FirstOrDefault()?.LogOdds);
            if (pairs.Select(x=>x.Owner).Distinct().Count() < people.Count && decision.Status != ResolutionStatus.CONFLITO)
                decision = decision with { Status=ResolutionStatus.NAO_RESOLVIDO, PessoaUuidResolvido=null,
                    Motivo=V9ControlledDevSecureEvidenceScore.NoSecureEvidence };
            decisions[j] = decision;
            var dest = decision.PessoaUuidResolvido;
            if (cpf != null && dest is Guid target && !AcceptCpf(source,cpf,target,j)) dest=null;
            links[j]=dest;
        }
        if (decisions[0] != expected) throw new InvalidDataException("DECISION1931_REPLAY");
        var row = new Observation(id,people.ToArray(),people.Select(p=>origins[p].Select(o=>o.OriginId).ToArray()).ToArray(),
            Bands(source.NomeCompleto),pairs,decisions,links)
        {
            SecureOrigins = facts.Where(V9ControlledDevSecureEvidenceScore.IsSecureOrigin).Select(o=>o.OriginId).ToArray(),
            CpfChecks = cpf == null ? null : people.Select(p=>DescribeCpf(source,cpf,p)).ToArray()
        };
        Rows.Add(row);
        return row;
    }

    // Snapshot the non-score conditions for every alternative, including rejected candidates.
    private Guard DescribeCpf(IdentityObservation source, V9DevFirstCpf2099.Frozen f, Guid person)
    {
        var core = new IdentityCore(source.NomeCompleto,source.DataNascimento,source.NomeMae);
        var gold = f.Frame.Candidates.Single(c => c.PessoaUuid==person);
        var current = f.Current.Where(x=>x.Person==person).ToArray();
        var observations = current.Where(x=>x.State=="VIGENTE" && x.Observation.HasValue)
            .SelectMany(x=>f.Origins[person].Where(o=>o.OriginId==x.Origin)
                .SelectMany(o=>o.Observations).Where(e=>e.ObservationId==x.Observation)).ToArray();
        var conflicts = observations.Where(e=>CpfIdentityConsistency.Evaluate(
            new(e.Candidate.FullName,e.Candidate.BirthDate,e.Candidate.MotherName),core).IsConflict);
        return new(person,f.Anchored.Contains(person),
            CpfIdentityConsistency.Evaluate(new(gold.NomeCompleto,gold.DataNascimento,gold.NomeMae),core).IsConflict,
            current.Length>0 && current.Length==f.Origins[person].Count && observations.Length==current.Length,
            observations.Select(e=>e.ObservationId).ToArray(),conflicts.Select(e=>e.ObservationId).ToArray(),
            observations.Where(e=>!V9ControlledDevSecureEvidenceScore.IsSecureOrigin(
                f.Origins[person].Single(o=>o.OriginId==e.OriginId)))
                .Select(e=>Calculate(source,e,f.Frame.Evidence.CandidateUuids.Count)).ToArray());
    }

    private bool AcceptCpf(IdentityObservation source, V9DevFirstCpf2099.Frozen f, Guid person,int j)
    {
        if (f.Anchored.Contains(person)) return false;
        var gold = f.Frame.Candidates.Single(c => c.PessoaUuid==person);
        var core = new IdentityCore(source.NomeCompleto,source.DataNascimento,source.NomeMae);
        if (CpfIdentityConsistency.Evaluate(new(gold.NomeCompleto,gold.DataNascimento,gold.NomeMae),core).IsConflict)
            return false;
        var current = f.Current.Where(x => x.Person==person).ToArray();
        if (current.Length==0 || current.Length!=f.Origins[person].Count) return false;
        foreach (var active in current)
        {
            if (active.State!="VIGENTE" || active.Observation is not long oid) return false;
            var e=f.Origins[person].Single(o => o.OriginId==active.Origin).Observations.Single(x=>x.ObservationId==oid);
            var pair=Calculate(source,e,f.Frame.Evidence.CandidateUuids.Count);
            if (pair.Scores[j].Score<model.Payload.Threshold || !Eligible(pair,j) ||
                (Large && !Pass(f.Current.Count(x=>x.State=="VIGENTE" && x.Observation.HasValue),pair.Scores[j].LogOdds)) ||
                CpfIdentityConsistency.Evaluate(new(e.Candidate.FullName,e.Candidate.BirthDate,e.Candidate.MotherName),core).IsConflict)
                return false;
        }
        return true;
    }

    internal static async Task CheckPublicFixture(string path)
    {
        const string control="eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09";
        var parent = await V9ValidatedOperationalModelFile.ReadPinnedAsync(path);
        var child = V9Stock2097Snapshot.Derive(parent,control);
        var observer = new Decision1931(child);
        var a = new DateOnly(1970,3,2);
        var b = new DateOnly(1990,5,8);
        var panel = new[] {
            new V9PhysicalCalibrationObservation(1,"a","DEV","A","ANA SILVA","MARIA LIMA",a),
            new V9PhysicalCalibrationObservation(2,"b","DEV","B","ANA SILVA","MARIA LIMA",a),
            new V9PhysicalCalibrationObservation(3,"c","DEV","C","ANA COSTA",null,b),
            new V9PhysicalCalibrationObservation(4,"d","DEV","D","BIA SILVA","MARTA LIMA",null)
        };
        (int A,int B)[] edges = [(1,2),(1,3),(1,4),(2,3),(2,4)];
        observer.Silver([1,2,3,4],panel,edges,V9FrozenSourceResolveReplay.ReplayDev(child,panel,edges));
        var person = Guid.NewGuid();
        var source = new IdentityObservation(null,"SEM_CPF","ANA SILVA",a,"MARIA LIMA");
        var facts = new Dictionary<Guid,IReadOnlyList<Origin>> {
            [person]=[new Origin(person,11,person,person,"REFERENCIA",1,false,false,false,false,false,false,
                [new Evidence(17,11,new V9SnapshotCandidate(person,source.NomeCompleto,a,source.NomeMae))])
                {HasPublishedStockCreationFoundation=true}] };
        var frame = new V9DevFirstCpf2099.Frozen(new(new(1,"",new[]{person}),
            [new(person,source.NomeCompleto,a,source.NomeMae)]),facts,[new(person,11,"VIGENTE",17)],[]);
        var raw = V9DevFirstCpf2099.Assess(child,source,frame);
        var attempt = Guid.NewGuid();
        var data = JsonSerializer.Deserialize<FrozenInput>(JsonSerializer.Serialize(
            new {attempt,id=1,source,frozen=frame,foundations=new long[]{11}}))!;
        observer.Replay(data,1,attempt,raw.Raw,raw.Person);
        if (observer.Rows.Single().Records.Length!=1 || observer.SilverRows.Count!=4 ||
            observer.SilverRows[0].Records[1].Mask!=0 || observer.SilverRows[0].Records[2].Mask!=-1 ||
            observer.SilverRows[0].Records[0].Scores[0]!=observer.SilverRows[0].Records[0].Scores[4])
            throw new InvalidDataException("DECISION1931_FIXTURE");
        // Same frozen public cut, independent competition before and after the predicate.
        var rival = new V9SnapshotCandidate(person, "BIA SILVA", a, source.NomeMae);
        var fallback = new V9SnapshotCandidate(person,"ANA COSTA",b,null);
        var cut = new Decision1931(child);
        foreach (bool another in new[]{false,true})
        {
            var observations = new List<Evidence>{new(17,11,rival)};
            if (another) observations.Add(new(18,11,fallback));
            facts[person] = [facts[person].Single() with { Observations = observations }];
            var resolved = V9ControlledDevSecureEvidenceScore.ScoreFromOrigins(child,
                observer.modelId,source,[person],facts);
            var row = cut.Gold(another ? 3 : 2,source,[person],facts,resolved.Decision);
            var p = row.Records[0];
            var eligible = row.Records.Skip(G4 ? 1 : 0).Select(x=>x.Scores[0]).OrderByDescending(s=>s.LogOdds);
            var expected = child.ResolveRankedPreview(observer.modelId,eligible.Take(1).ToArray(),
                G4C && !another ? "SEM_CANDIDATO_NO_RULESET_BLOCKING" : V9ControlledDevSecureEvidenceScore.NoSecureEvidence);
            if (p.Person!="ExactLast" || p.Mask!=7 || p.Mother!="ExactFull" || resolved.Decision!=expected ||
                resolved.EvidenceReceipt.ScoreableRecords!=observations.Count ||
                resolved.EvidenceReceipt.PeopleWithoutScoreableEvidence!=0 ||
                (another && p.Scores[0].LogOdds<=row.Records[1].Scores[0].LogOdds))
                throw new InvalidDataException("G4_RANK_FIXTURE");
            var assessment = V9DevFirstCpf2099.Assess(child,source,frame);
            if (assessment.Raw!=expected) throw new InvalidDataException("G4_CPF_FIXTURE");
            if (G4C && !another)
            {
                var groups = new Dictionary<long,Guid>{{17,person}};
                var rawById = new Dictionary<long,ProbabilisticLinkageDecision>{{17,resolved.Decision}};
                var effective = new Dictionary<long,IReadOnlyList<V9ControlledDevOperationalCandidateSource.GoldCandidate>>
                    { [17]=[] };
                string? R1(bool neighbor, bool noPass) => V9ControlledDevGroupGoldR1.Translate(
                    groups,rawById,effective,new Dictionary<long,Guid>(),
                    neighbor ? new HashSet<long>{17} : new HashSet<long>(),
                    noPass ? new HashSet<long>{17} : new HashSet<long>())[17].Motivo;
                if (R1(false,false)!="SEM_CANDIDATO_NO_RULESET_BLOCKING" ||
                    R1(true,false)!="V9_R1_SILVER_CANDIDATO_NAO_RESOLVIDO" ||
                    R1(false,true)!="EVIDENCIA_INSUFICIENTE_PARA_BLOCKING")
                    throw new InvalidDataException("G4C_R1_FIXTURE");
            }
        }
        panel[1] = new V9PhysicalCalibrationObservation(2,"b","DEV","B","BIA SILVA","MARIA LIMA",a);
        var silver = V9FrozenSourceResolveReplay.ReplayDev(child,panel[..2],[(1,2)]);
        cut.Silver([1,2],panel[..2],[(1,2)],silver);
        if (silver.Decisions.Any(x=>x.Decision.MelhorCandidatoUuid.HasValue==G4))
            throw new InvalidDataException("G4_SILVER_FIXTURE");
        if (G4C)
            typeof(V9ControlledDevCohortScorer).Assembly.GetType("Jornada.Linkage.Runner.ExperimentalG4C",true)!
                .GetMethod("CheckSilverFixture",System.Reflection.BindingFlags.Static|System.Reflection.BindingFlags.NonPublic)!
                .Invoke(null,[panel]);
        var second = Guid.NewGuid();
        var partial = V9ControlledDevSecureEvidenceScore.Score(child,observer.modelId,source,
            [person,second],[new Evidence(17,11,rival)]);
        var limited = V9ControlledDevSecureEvidenceScore.Score(child,observer.modelId,source,
            [person],[new Evidence(17,11,rival)],maximumComparisons:0);
        if (partial.Decision.Motivo!=V9ControlledDevSecureEvidenceScore.NoSecureEvidence ||
            limited.Decision.Motivo!=V9ControlledDevSecureEvidenceScore.EvidenceLimit)
            throw new InvalidDataException("G4C_INCOMPLETE_FIXTURE");
        Console.WriteLine(G4C ? "G4C_ON_PASS" : G4 ? "G4_ON_PASS" : "G4_OFF_PASS");
        Console.WriteLine("DECISION1931_PUBLIC_PASS");
    }

    private sealed record FrozenInput(Guid attempt, long id, IdentityObservation source, V9DevFirstCpf2099.Frozen frozen, long[] foundations);

    internal void Cpf(long id, Guid attempt, JsonElement evidence, Guid? destination)
    {
        var path = FormattableString.Invariant($"/private/round-2/pre-{id}.json");
        var data = JsonSerializer.Deserialize<FrozenInput>(File.ReadAllBytes(path))!;
        var expected = evidence.GetProperty("assessment").GetProperty("Raw").Deserialize<ProbabilisticLinkageDecision>()!;
        Replay(data,id,attempt,expected,destination);
        File.Delete(path);
    }

    private void Replay(FrozenInput data,long id,Guid attempt,ProbabilisticLinkageDecision expected,Guid? destination)
    {
        var founders = data.foundations.ToHashSet();
        var frame = data.frozen with { Origins=data.frozen.Origins.ToDictionary(pair=>pair.Key,
            pair=>(IReadOnlyList<Origin>)pair.Value.Select(o=>o with {
                HasPublishedStockCreationFoundation=founders.Contains(o.OriginId) }).ToArray()) };
        if (data.id!=id || data.attempt!=attempt || data.source.Cpf!=null)
            throw new InvalidDataException("DECISION1931_CPF_BINDING");
        var row = Gold(id,data.source,frame.Frame.Evidence.CandidateUuids,frame.Origins,expected,frame);
        if (row.Links[0]!=destination) throw new InvalidDataException("DECISION1931_CPF_GUARDS");
    }

    public List<Observation> SilverRows { get; } = [];
    internal Dictionary<long,Guid>[] Silver(IReadOnlyList<long> ids, V9PhysicalCalibrationObservation[] panel,
        IReadOnlyList<(int A,int B)> edges,V9FrozenSourceReplayResult baseline)
    {
        Edges.AddRange(edges);
        var grouping = model.Payload.CandidateGrouping!;
        var graph = edges.SelectMany(x => new[]{(x.A,x.B),(x.B,x.A)}).ToLookup(x=>x.Item1,x=>x.Item2);
        Guid Key(int index) => V9FrozenSourceResolveReplay.ObservationGuid(index);
        var byKey = panel.ToDictionary(o => Key(o.ObservationId), o=>o.ObservationId);
        var expected = baseline.Decisions.ToDictionary(d=>d.ObservationId,d=>d.Decision);
        foreach (var o in panel)
        {
            var source = new IdentityObservation(null,"SEM_CPF",o.PersonName,o.BirthDate,o.MotherName);
            var targets = graph[o.ObservationId].Order().ToArray();
            var records = targets.Select(i => {
                var target = panel[i-1];
                return Calculate(source,new Evidence(ids[i-1],i,new V9SnapshotCandidate(Key(i),target.PersonName,
                    target.BirthDate,target.MotherName)),targets.Length);
            }).ToArray();
            SilverRows.Add(new(ids[o.ObservationId-1], targets.Select(Key).ToArray(),
                targets.Select(i=>new[]{ids[i-1]}).ToArray(),Bands(o.PersonName),records,
                new ProbabilisticLinkageDecision[6],new Guid?[6]));
        }
        var map = SilverRows.Select((row,i)=>(i,row)).ToDictionary(x=>x.i+1,x=>x.row.Records.ToDictionary(r=>byKey[r.Owner]));
        var output = new Dictionary<long,Guid>[6];
        for (int j=0;j<6;j++)
        {
            var links = edges.Where(e=>Eligible(map[e.A][e.B],j)
                && Pass(map[e.A].Count,map[e.A][e.B].Scores[j].LogOdds)
                && Pass(map[e.B].Count,map[e.B][e.A].Scores[j].LogOdds))
                .Select(e=>new V9BlindFsSqlEdge(e.A,e.B,map[e.A][e.B].Scores[j].LogOdds,map[e.B][e.A].Scores[j].LogOdds)).ToArray();
            var groups = V9BlindIncrementalIdentityGrouping.BuildDev(panel,links,
                grouping.MinimumPairPosterior,grouping.MaximumObservationsPerIdentity).IdentityByObservation;
            output[j] = groups.ToDictionary(k=>ids[k.Key-1],k=>k.Value);
            for (int i=1;i<=panel.Length;i++)
            {
                var row = SilverRows[i-1];
                var ranking = row.Records.Where(r=>Eligible(r,j)).Select(r=>r.Scores[j])
                    .OrderByDescending(x=>x.LogOdds).ThenBy(x=>x.PessoaUuid)
                    .GroupBy(x=>groups[byKey[x.PessoaUuid]]).Select(g=>(Group:g.Key,Best:g.First()))
                    .OrderByDescending(x=>x.Best.LogOdds).ThenBy(x=>x.Group).ToArray();
                var decision = model.ResolveRankedPreview(Key(i),
                    ranking.Select(x=>x.Best with { PessoaUuid=x.Group }).ToArray());
                decision = Floor(decision, row.Records.Length, ranking.Length == 0 ? null : ranking[0].Best.LogOdds);
                if (j==0 && (groups[i]!=baseline.IdentityByObservation[i] || expected[i]!=decision))
                    throw new InvalidDataException("DECISION1931_SILVER_REPLAY");
                Guid? Owner(Guid? group) => group==null ? null : ranking.Single(x=>x.Group==group).Best.PessoaUuid;
                row.Decisions[j] = decision with { MelhorCandidatoUuid = Owner(decision.MelhorCandidatoUuid),
                    SegundoCandidatoUuid=Owner(decision.SegundoCandidatoUuid),PessoaUuidResolvido=Owner(decision.PessoaUuidResolvido) };
                row.Links[j] = row.Decisions[j].PessoaUuidResolvido;
            }
        }
        return output;
    }
}
#endif
