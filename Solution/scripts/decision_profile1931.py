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


def overlays(solution, enabled):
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
    return {FILE: cpf, GOLD: gold, SILVER: silver}


def stage(solution, enabled):
    for file, data in overlays(solution, enabled).items():
        dest = solution/file.parent/"obj/Anatomy1931"/file.name
        dest.parent.mkdir(mode=0o700, exist_ok=True)
        with dest.open("xb") as output:
            output.write(data)


def verify_build(solution, enabled=False):
    projects = (FILE.parent, Path("src/Jornada.Processor.Worker"), Path("src/Jornada.Api"),
                Path("tests/Jornada.Integration.Tests"))
    for assembly in ("Runner", "Core"):
        hashes = set()
        for project in projects:
            binary = (solution/project/"bin/Release/net10.0"/f"Jornada.Linkage.{assembly}.dll").read_bytes()
            if (b"ExperimentalG4" in binary) != enabled or (
                    assembly == "Runner" and "/private/round-2/pre-".encode("utf-16le") not in binary):
                raise ValueError("DECISION1931_BUILD")
            hashes.add(hashlib.sha256(binary).digest())
        if len(hashes) != 1:
            raise ValueError("DECISION1931_COPY")
    return hashlib.sha256(overlays(solution, enabled)[FILE]).hexdigest()


if __name__ == "__main__":
    import os
    from decision_archive1931 import g4_enabled
    from e2e_accepted2099 import verify_runtime
    verify_runtime()
    stage(Path.cwd(), g4_enabled(os.environ))
