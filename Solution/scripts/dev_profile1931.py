"""Disposable DEV build of the versioned #2099 profile. No diagnostic CPF side channel."""
import hashlib
from pathlib import Path

from decision_profile1931 import FILE, GOLD, SILVER, COHORT, OBSERVE, overlays, replace

CURRENT = "9.2.0"
LEGACY = "9.1.0"
PREDICATE_SHA = "270fd1bd6d5bc500e44200022e2bb7cb133d795402d47353720870ea3a4a7e51"


def version(env):
    v = env.get("JORNADA_DEV_PROFILE_VERSION", CURRENT)
    if v not in (CURRENT, LEGACY):
        raise ValueError("DEV_PROFILE_VERSION")
    return v


def sources(solution, v):
    if v == LEGACY:
        return {}
    if v != CURRENT:
        raise ValueError("DEV_PROFILE_VERSION")
    predicate = solution/"tests/lower38/ExperimentalG4.cs"
    if hashlib.sha256(predicate.read_bytes()).hexdigest() != PREDICATE_SHA:
        raise ValueError("DEV_G4_PREDICATE")
    files = overlays(solution, True)
    files[FILE] = replace(files[FILE], OBSERVE, "")
    # Preserve every raw record and full precision. Only the rank witness needs
    # the membership bit so it can independently reconstruct the two SQL leaders.
    files[GOLD] = replace(files[GOLD], "decimal? Posterior, decimal? LogOdds);",
                          "decimal? Posterior, decimal? LogOdds, bool ExcludedByG4 = false);")
    files[GOLD] = replace(files[GOLD], "score?.Score,score?.LogOdds);",
                          "score?.Score,score?.LogOdds,vetoed.Contains(ObservationGuid(e.ObservationId)));")
    cohort = (solution/COHORT).read_bytes()
    cohort = replace(cohort, "decimal? Posterior, decimal? LogOdds);",
                     "decimal? Posterior, decimal? LogOdds, bool ExcludedByG4 = false);")
    files[COHORT] = replace(cohort, "v.Person,v.Posterior,v.LogOdds)", "v.Person,v.Posterior,v.LogOdds,v.ExcludedByG4)")
    return files


def stage(solution, v):
    for file, data in sources(solution, v).items():
        dest = solution/file.parent/"obj/DevG4"/file.name
        dest.parent.mkdir(mode=0o700, exist_ok=True)
        with dest.open("xb") as output:
            output.write(data)


def build_receipt(solution, v):
    enabled = v == CURRENT
    if v not in (CURRENT, LEGACY):
        raise ValueError("DEV_PROFILE_VERSION")
    result = dict(version=v, g4=enabled, g4c=False)
    projects = (FILE.parent, Path("src/Jornada.Processor.Worker"), Path("src/Jornada.Api"),
                Path("tests/Jornada.Integration.Tests"))
    for assembly in ("Runner", "Core"):
        hashes = set()
        for project in projects:
            binary = (solution/project/"bin/Release/net10.0"/f"Jornada.Linkage.{assembly}.dll").read_bytes()
            if (b"ExperimentalG4" in binary) != enabled or b"ExperimentalG4C" in binary:
                raise ValueError("DEV_PROFILE_BUILD")
            if assembly == "Runner" and (("ExcludedByG4".encode() in binary) != enabled or
                                         "/private/round-2/pre-".encode("utf-16le") in binary):
                raise ValueError("DEV_PROFILE_OBSERVER")
            hashes.add(hashlib.sha256(binary).hexdigest())
        if len(hashes) != 1:
            raise ValueError("DEV_PROFILE_COPY")
        result[assembly.lower()+"Sha256"] = hashes.pop()
    return result
