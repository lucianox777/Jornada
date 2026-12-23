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


def verify_build(solution):
    binary = (solution/FILE.parent/"bin/Release/net10.0/Jornada.Linkage.Runner.dll").read_bytes()
    if "/private/round-2/pre-".encode("utf-16le") not in binary:
        raise ValueError("DECISION1931_BUILD")
    return hashlib.sha256(render((solution/FILE).read_bytes())).hexdigest()


if __name__ == "__main__":
    from e2e_accepted2099 import verify_runtime
    verify_runtime()
    dest = FILE.parent / "obj/Anatomy1931" / FILE.name
    dest.parent.mkdir(mode=0o700)
    with dest.open("xb") as output:
        output.write(render(FILE.read_bytes()))
