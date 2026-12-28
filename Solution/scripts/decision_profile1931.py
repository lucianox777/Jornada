"""Private pre-decision CPF snapshot. No SQL change, no oracle, no operational build."""
import hashlib
from pathlib import Path

FILE = Path("src/Jornada.Linkage.Runner/V9DevFirstCpf2099.cs")
PIN = "edd196db51bc56f94e483c404231f78d303a7fb281cc868f13f3a024621ad221"
AT = "        return proposal.Person;"
OBSERVE = """
        // Side channel inside the single disposable job. No raw CPF or truth label.
        if (Environment.GetEnvironmentVariable("JORNADA_ANATOMY") == "1" && observationId is long id)
        {
            var path = FormattableString.Invariant($"/private/round-2/pre-{id}.json");
            await using var stream = new FileStream(path,FileMode.Create,FileAccess.Write,FileShare.None);
            await JsonSerializer.SerializeAsync(stream,new {attempt, id, source, frozen,
                foundations=frozen.Origins.Values.SelectMany(v=>v).Where(o=>o.HasPublishedStockCreationFoundation)
                    .Select(o=>o.OriginId).ToArray()},cancellationToken:ct);
        }
"""


def render(source):
    if hashlib.sha256(source).hexdigest() != PIN or source.count(AT.encode()) != 1:
        raise ValueError("ANATOMY_CPF_PIN")
    return source.replace(AT.encode(), (OBSERVE + AT).encode())


GOLD = FILE.with_name("V9ControlledDevSecureEvidenceScore.cs")
SILVER = Path("src/Jornada.Linkage.Core/V9FrozenSourceResolveReplay.cs")


def replace(data, anchor, value):
    if data.count(anchor.encode()) != 1:
        raise ValueError("G4_ANCHOR")
    return data.replace(anchor.encode(), value.encode())


COHORT = FILE.with_name("V9ControlledDevCohortScorer.cs")


def g4c_overlay(solution, gold):
    cohort = (solution/COHORT).read_bytes()
    if hashlib.sha256(cohort).hexdigest() != "89b09565bdbc0a984fa26d179b40b05f583aed024ac9d416dc8585936f4fc6a2":
        raise ValueError("G4C_PIN")
    gold = replace(gold, 'people.Count == 0 ? "SEM_CANDIDATO_NO_RULESET_BLOCKING" : NoSecureEvidence',
                   """people.Count == 0 || ExperimentalG4C.Emptied(Census(compared, scoreable, without), ranking.Length)
                ? ExperimentalG4C.Empty : NoSecureEvidence""")
    # Only the decision universe is projected. Never modify verified, D7 or the
    # scoreable-record receipt. Missing evidence cannot satisfy Emptied.
    cohort = replace(cohort, 'var silverWithCandidates = new HashSet<long>();', """
        var effective = verified.CandidatesByObservation.ToDictionary();
        foreach (var (id, decision) in raw)
            if (decision.Motivo == ExperimentalG4C.Empty && receipts[id].CandidatePeople > 0)
            {
                if (!receipts[id].CompleteForThreshold || decision.MelhorCandidatoUuid.HasValue
                    || decision.SegundoCandidatoUuid.HasValue || decision.PessoaUuidResolvido.HasValue
                    || verified.NoEligibleBlockingPassObservationIds?.Contains(id) != false)
                    throw new InvalidDataException("G4C_INCOMPLETE_FRAME");
                effective[id] = [];
            }
        var emptySilver = ExperimentalG4C.EmptySilver(cohort,
            directions ?? throw new InvalidDataException("G4C_SILVER_CENSUS"));
        var silverWithCandidates = new HashSet<long>();""")
    for key in ("a", "b"):
        old = f"silverWithCandidates.Add(frozenRows[{key} - 1].PessoaObservacaoId);"
        cohort = replace(cohort, old, f"if (!emptySilver.Contains({key})) " + old)
    for old, new in (
        ("groups, raw, verified.CandidatesByObservation,", "groups, raw, effective,"),
        ("receipts[row.PessoaObservacaoId].CandidatePeople, receipts[row.PessoaObservacaoId].CompleteForThreshold",
         "effective[row.PessoaObservacaoId].Count, receipts[row.PessoaObservacaoId].CompleteForThreshold"),
        ("receipt.CandidatePeople, receipt.CompleteForThreshold, receipt.EvidenceMembershipSha256,",
         "effective[p.Observation].Count, receipt.CompleteForThreshold, receipt.EvidenceMembershipSha256,"),
        ("parameters.Region(item.Decision, receipt.CandidatePeople,", "parameters.Region(item.Decision, effective[id].Count,"),
    ):
        cohort = replace(cohort, old, new)
    return gold, cohort


def overlays(solution, enabled, g4c=False):
    if g4c and not enabled:
        raise ValueError("G4C_REQUIRES_G4")
    cpf = render((solution/FILE).read_bytes())
    if not enabled:
        return {FILE: cpf}
    gold = (solution/GOLD).read_bytes()
    silver = (solution/SILVER).read_bytes()
    if (hashlib.sha256(gold).hexdigest() != "5583c3f9a92d33983783997ca7b1b131fa971940818d0a59530e37064956aecf" or
            hashlib.sha256(silver).hexdigest() != "7f9aeb55562b92526d77ae571842ef5dc3cf974ce9571870c7d18b6bd1043886"):
        raise ValueError("G4_PIN")
    # Keep every raw score and the authenticated b1 and blocking denominators.
    veto = """ExperimentalG4.Excludes(source.NomeCompleto, source.DataNascimento, source.NomeMae,
                c.FullName, c.BirthDate, c.MotherName)"""
    gold = replace(gold, "var ranking = rankedRecords", """
        var vetoed = records.Where(c => """ + veto + """).Select(c => c.PersonUuid).ToHashSet();
        var ranking = rankedRecords.Where(r => !vetoed.Contains(r.PessoaUuid))""")
    gold = replace(gold, "people.Count - ranking.Length",
                   "people.Count - rankedRecords.Select(r => personByRecord[r.PessoaUuid]).Distinct().Count()")
    cpf = replace(cpf, "if (currentScores.Where", """
        var selectedKeys = current.Select(r => ObservationKey(r.Observation!.Value)).ToHashSet();
        if (records.Any(c => selectedKeys.Contains(c.PersonUuid) && """ + veto + """)
            || currentScores.Where""")
    silver = replace(silver, "var edges = completePhysicalSqlEdges.Select", """
        bool Veto(int a, int b) => partition == "DEV" && ExperimentalG4.Excludes(
            byId[a].PersonName, byId[a].BirthDate, byId[a].MotherName,
            byId[b].PersonName, byId[b].BirthDate, byId[b].MotherName);
        var edges = completePhysicalSqlEdges.Select""")
    silver = replace(silver, "return new V9BlindFsSqlEdge", """if (Veto(edge.A, edge.B)) return null;
            return new V9BlindFsSqlEdge""")
    silver = replace(silver, "var collapsed = ranked[source.ObservationId]", """var collapsed = ranked[source.ObservationId]
                .Where(r => !Veto(source.ObservationId, byGuid[r.PessoaUuid].ObservationId))""")
    files = {FILE: cpf, GOLD: gold, SILVER: silver}
    if g4c:
        files[GOLD], files[COHORT] = g4c_overlay(solution, gold)
    return files



def large_block(files):
    """Diagnostic graph only. Every replacement is checked against the pinned G4 build."""
    files = files.copy()
    files[GOLD] = replace(files[GOLD], "// No incomplete competitive universe", """
        decision = ExperimentalLargeBlock.Apply(decision, records.Length, ranking.FirstOrDefault()?.LogOdds);
        // No incomplete competitive universe""")
    files[FILE] = replace(files[FILE], "row.Posterior.Value < winner.Payload.Threshold",
                          """row.Posterior.Value < winner.Payload.Threshold
                || !ExperimentalLargeBlock.Accepts(records.Count, row.LogOdds!.Value)""")
    silver = replace(files[SILVER], "if (Veto(edge.A, edge.B)) return null;", """
            if (Veto(edge.A, edge.B)) return null;
            if (partition == "DEV" && (!ExperimentalLargeBlock.Accepts(neighbors[edge.A].Count, forward.LogOdds)
                || !ExperimentalLargeBlock.Accepts(neighbors[edge.B].Count, backward.LogOdds))) return null;""")
    files[SILVER] = replace(silver, """return new V9FrozenSourceDecision(source.ObservationId,
                snapshot.ResolveRankedPreview(ObservationGuid(source.ObservationId), collapsed));""",
        """var decision = snapshot.ResolveRankedPreview(ObservationGuid(source.ObservationId), collapsed);
            return new V9FrozenSourceDecision(source.ObservationId, partition != "DEV" ? decision :
                ExperimentalLargeBlock.Apply(decision, neighbors[source.ObservationId].Count, collapsed.FirstOrDefault()?.LogOdds));""")
    return files


def stage(solution, enabled, g4c=False, large=False):
    files = overlays(solution, enabled, g4c)
    if large:
        if not enabled or g4c:
            raise ValueError("LARGE_BLOCK_REQUIRES_G4")
        files = large_block(files)
    for file, data in files.items():
        dest = solution/file.parent/"obj/Anatomy1931"/file.name
        dest.parent.mkdir(mode=0o700, exist_ok=True)
        with dest.open("xb") as output:
            output.write(data)


def verify_build(solution, enabled=False, g4c=False, large=False):
    projects = (FILE.parent, Path("src/Jornada.Processor.Worker"), Path("src/Jornada.Api"),
                Path("tests/Jornada.Integration.Tests"))
    for assembly in ("Runner", "Core"):
        hashes = set()
        for project in projects:
            binary = (solution/project/"bin/Release/net10.0"/f"Jornada.Linkage.{assembly}.dll").read_bytes()
            if (b"ExperimentalG4" in binary) != enabled or (
                    assembly == "Runner" and "/private/round-2/pre-".encode("utf-16le") not in binary):
                raise ValueError("DECISION1931_BUILD")
            if assembly == "Runner" and (b"ExperimentalG4C" in binary) != g4c:
                raise ValueError("G4C_BUILD")
            if (b"ExperimentalLargeBlock" in binary) != large:
                raise ValueError("LARGE_BLOCK_BUILD")
            hashes.add(hashlib.sha256(binary).digest())
        if len(hashes) != 1:
            raise ValueError("DECISION1931_COPY")
    files = overlays(solution, enabled, g4c)
    return hashlib.sha256((large_block(files) if large else files)[FILE]).hexdigest()


if __name__ == "__main__":
    import os
    from decision_archive1931 import g4_enabled, g4c_enabled
    from e2e_accepted2099 import verify_runtime
    verify_runtime()
    stage(Path.cwd(), g4_enabled(os.environ), g4c_enabled(os.environ), os.environ.get("SCALE_R1") == "true")
