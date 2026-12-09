"""Map private subprocess traces to checked-in proof sites. No trace text leaves this function."""
from pathlib import Path
import re

SOLUTION = Path(__file__).resolve().parents[1]
SOURCES = ("tests/lower38/native_evidence.py", "scripts/incremental_p3_retrieval.py",
           "scripts/incremental_p5_client.py", "tests/Jornada.Integration.Tests/Lower38NativeProof.cs",
           "tests/Jornada.Integration.Tests/IncrementalP5Probe.cs",
           "src/Jornada.Linkage.Runner/ProbabilisticLinkageBatchRunner.cs")


def diagnostic_site(stderr):
    # Python writes innermost frames last, .NET writes them first.
    for source in SOURCES:
        name = Path(source).name
        frame = rb'/' + re.escape(name.encode())
        pattern = frame + (rb'", line ([1-9][0-9]{0,4}), in ' if name.endswith(".py")
                           else rb':line ([1-9][0-9]{0,4})(?:\r?\n|$)')
        matches = re.findall(pattern, stderr)
        if matches:
            line = int(matches[-1] if name.endswith(".py") else matches[0])
            if line <= len((SOLUTION / source).read_bytes().splitlines()):
                return {"file": name, "line": line}
    return None
