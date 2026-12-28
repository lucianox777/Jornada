"""Typed synthetic DEV replay data only. This writer runs downstream of the oracle audit."""
import gzip
import hashlib
import json
from pathlib import Path

from decision_aggregate1931 import CHOICES, check, summarize, veto
from scale_fusions import key, unique

TWIN_DIGEST = "b19aba11c69ab9728e3934cb85f556d5ef9481aacbba7613c0ece110bfc26a70"


def admitted(env, number, profile):
    # Workflow-local sequence number, not an input. Only its first attempt qualifies.
    return all(env.get(k) == v for k,v in {
        "GITHUB_REPOSITORY":"lucianox777/Jornada", "GITHUB_RUN_NUMBER":number, "GITHUB_RUN_ATTEMPT":"1",
        "GITHUB_WORKFLOW_REF":"lucianox777/Jornada/.github/workflows/jornada-e2e-integral-v9-dev.yml@refs/heads/master",
        "GITHUB_REF_PROTECTED":"true", "GITHUB_EVENT_NAME":"workflow_dispatch",
        "JORNADA_E2E_ACCEPTED_2099":"true", "JORNADA_E2E_ACCEPTED_PROFILE_MODE":"SCALE40K",
        "JORNADA_RUNTIME_MODE":"DEV", "JORNADA_P3_TARGET_ORDER":"accepted-40k",
        "JORNADA_DECISION_PROFILE":profile, "JORNADA_MITIGATION_C":"false"}.items())


def g4c_enabled(env):
    flag = env.get("JORNADA_G4C_1931", "false")
    if flag == "false":
        return False
    check(flag == "true" and env.get("JORNADA_G4_1931") == "false" and
          (admitted(env, "91", "decades") or admitted(env, "92", "control")))
    return True


def g4_enabled(env):
    if env.get("SCALE_LANE"):
        from scale_chain1931 import admission
        return admission(env)
    if g4c_enabled(env):
        return True
    flag = env.get("JORNADA_G4_1931", "false")
    if flag == "false":
        return False
    check(flag == "true" and (admitted(env, "87", "decades") or admitted(env, "88", "control")))
    return True


def observational(env):
    if env.get("SCALE_LANE"):
        from scale_chain1931 import admission
        return admission(env) and env["SCALE_LANE"] in ("hundred-a","hundred-b")
    if env.get("JORNADA_G4C_1931", "false") != "false":
        return False
    flag = env.get("JORNADA_G4_1931", "false")
    return (flag == "true" and admitted(env, "87", "decades") or
            flag == "false" and admitted(env, "86", "decades"))


def twins(path, population):
    data = path.read_bytes()
    large = len(population)==100000
    check(hashlib.sha256(data).hexdigest() == (
        "061b335d91c79f85495485901c2ada4d370fbe38942f54e4c8c28a20a4e6ccec" if large else TWIN_DIGEST))
    pairs = {(f"P{int(b[1:])-1:07d}", b) for b in data.decode("ascii").splitlines()}
    bases = {b for pair in pairs for b in pair}
    check(len(pairs) == (1214 if large else 509) and len(bases) == len(pairs)*2 and bases <= population)
    return pairs


def select(row, fields):
    return {k:row[k] for k in fields.split()}


def decision(row):
    return select(row,"Status PessoaUuidResolvido MelhorCandidatoUuid MelhorScore SegundoCandidatoUuid SegundoScore Margem Motivo")


def pair(row):
    item = select(row,"Id Owner Person Mother Birth Mask Prior Joint Dates PersonTf MotherTf MotherOnly BothTf OriginId TargetBands Compatible")
    item["Scores"] = [select(r,"PessoaUuid Score LogOdds DemographicExactCollisionRisk") for r in row["Scores"]]
    return item


def observation(row, g4=False):
    result = select(row,"Id People Membership Bands Links SecureOrigins")
    result["n"] = len(row["People"])
    result["Records"] = [pair(r) for r in row["Records"]]
    # Keep the full competition, including ties. The raw records retain
    # original order and unranked members remain in People.
    best = {}
    for r in result["Records"]:
        if g4 and veto(r):
            continue
        score = r["Scores"][0]["LogOdds"]
        best[r["Owner"]] = max(best.get(r["Owner"],score),score)
    result["TieGroups"] = [[person for person in sorted(best) if best[person] == value]
                           for value in sorted(set(best.values()),reverse=True)]
    result["Decisions"] = [decision(d) for d in row["Decisions"]]
    result["CpfChecks"] = [select(c,"Candidate Anchored Conflict Complete Current ConflictingRecords")
                           | dict(OutsideB1=[pair(p) for p in c["OutsideB1"]])
                           for c in row["CpfChecks"] or []]
    return result


def census(row):
    return select(row,"CandidatePeople SecureRecords ComparedRecords ScoreableRecords PeopleWithoutScoreableEvidence")


def project(header, fusion, presence, receipt, cpf, side, stock):
    a = receipt["anatomy"]
    ids = {key(r):r["probeId"] for r in presence}
    outcomes = {ids[key(r)]:select(r,"publishedUuid resultado_publicacao motivo_publicacao")
                for r in stock["decisions"] if r["ordinal"] == fusion.cut}
    versions = {ids[key(r)]:r for r in stock["versions"]}
    source = {ids[k]:fusion.oracle[k[:2]] for k in ids}
    origins = {r["id"]:fusion.oracle[r["manager"],r["source"]] for r in cpf["origins"]}
    arm = header.get("experiment1931", {}).get("arm")
    g4 = arm in ("G4", "G4C")
    rows = {k:[observation(r, g4) for r in values] for k,values in (
        ("runner",a["Rows"]),("silver",a["SilverRows"]),("cpf",side["anatomy"]))}
    used = {r["Id"] for table in rows.values() for r in table}
    used.update(p["Id"] for table in rows.values() for r in table for p in r["Records"])
    used.update(i for r in rows["silver"] for group in r["Membership"] for i in group)
    used.update(i for r in rows["cpf"] for guard in r["CpfChecks"] for i in guard["Current"])
    members = {i for route in ("runner","cpf") for r in rows[route] for group in r["Membership"] for i in group}
    context = [select(c,"Id Established Neighbor NoPass Review Groups") for c in a["Context"]]
    check(set(unique(context, "Id")) == set(unique(rows["runner"], "Id")))
    # Track even versions not re-evaluated in this cut. Cross-run joins use
    # (synthetic base, admission ordinal), never a database id or pseudonym.
    extra = {}
    if g4:
        used.update(versions)
        extra = dict(g4=True, twins=sorted(fusion.twins or ()))
    if "blockRule" in header:
        extra["blockRule"] = header["blockRule"]
        for table in rows.values():
            for row in table:
                row["distinctRecords"] = len(unique(row["Records"],"Id"))
    if arm == "G4C":
        extra["g4c"] = True
    return dict(**extra, header=select(header,"run attempt sha seed order parent child configuration runtime decisionProfile seal"),
                schema="DEV_DECISIONS_1931_V1", cut=fusion.cut, variants=["observed",*CHOICES],
                criteria=select(a,"MinimumPair MaximumGroup Threshold ConflictMargin"), edges=a["SilverEdges"], context=context,
                versions={i:dict(base=source[i], publication=outcomes.get(i),
                                 **select(versions[i],"ordinal versao estado currentUuid metodo")) for i in sorted(used)},
                origins={i:origins[i] for i in sorted(members)}, **rows,
                runnerResults={r["ObservationId"]:dict(Translated=decision(r["Translated"]),Census=census(r["Census"]),
                    **select(r,"CompleteEvidence IdentifiedBlockingLoss CpfReview Region")) for r in receipt["observations"]},
                cpfResults={r["observation"]:dict(Census=census(r["evidence"]["assessment"]["Census"]),
                    anchor=r["anchor"], outcome=r["evidence"]["assessment"]["Outcome"],proposed=r["proposed"]) for r in cpf["decisions"]})


def replay(data):
    source = {int(i):v["base"] for i,v in data["versions"].items()}
    destinations = {int(i):v for i,v in data["origins"].items()}
    result = {}
    for route in ("runner","cpf","silver"):
        meta = data.get(route+"Results")
        counts = {int(i):v["Census"] for i,v in meta.items()} if meta is not None else None
        rows = data[route]
        check(all(r["n"] == len(r["People"]) for r in rows))
        result[route] = summarize(rows,source,source if route=="silver" else destinations,counts,None,g4=data.get("g4",False))
    return result


def archive(directory, data, summary):
    payload = json.dumps(data, separators=(",",":"), allow_nan=False).encode()
    compressed = gzip.compress(payload, compresslevel=1, mtime=0)
    restored = json.loads(gzip.decompress(compressed))
    check(all(summary[k] == v for k,v in replay(restored).items()))
    path = Path(directory)/f"cut-{data['cut']:02d}.json.gz"
    staged = path.with_suffix(".partial")
    with staged.open("xb") as out:
        out.write(compressed)
    check(not path.exists())
    staged.rename(path)
    return dict(file=path.name, bytes=len(compressed), sha256=hashlib.sha256(compressed).hexdigest(),
                replay="PASS", schema=data["schema"])
