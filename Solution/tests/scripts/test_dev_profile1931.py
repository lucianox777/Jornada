"""DEV 9.2.0. No scientific run, TEST or fitted snapshot needed."""
from collections import defaultdict
import gzip
import math
import hashlib
import json
from pathlib import Path
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"scripts"))
import dev_profile1931 as dev
from decision_profile1931 import FILE, GOLD, SILVER, COHORT, overlays
from diagnostic_twins1931 import SCENARIOS, evaluate, exclusions, groups, index


class DevProfile(unittest.TestCase):
    def test_version_and_compilation_inputs(self):
        self.assertEqual(dev.version({}), "9.2.0")
        self.assertEqual(dev.sources(ROOT, dev.version({"JORNADA_DEV_PROFILE_VERSION":"9.1.0"})), {})
        for name in ("", "G4C", "current", "9.2.1"):
            with self.assertRaises(ValueError):
                dev.version({"JORNADA_DEV_PROFILE_VERSION":name})
        # Compiled decision sources in 51688784565/1, 863e7cd46. Only the
        # diagnostic CPF side channel and private rank observer differ today.
        pins = {FILE: "71abd01d7727c2a3defc7f7371f02b2f2900f8b6e1e932e9c76e5b527dd3f0b1",
                GOLD: "d68e72f7ae0acc688c4fd16c90dab38a2bd06726ed485a61bea1ef275d3b83fa",
                SILVER: "4df3fe97780dcb8be6d68e3088550a88e225f853d7dd3d739691fa27b0a2ed73"}
        reference = overlays(ROOT, True)
        self.assertEqual({f:hashlib.sha256(s).hexdigest() for f,s in reference.items()}, pins)
        current = dev.sources(ROOT, dev.CURRENT)
        self.assertEqual(current[SILVER], reference[SILVER])
        self.assertEqual(current[FILE], reference[FILE].replace(dev.OBSERVE.encode(), b""))
        self.assertEqual(current[GOLD].replace(b", bool ExcludedByG4 = false", b"")
                         .replace(b",vetoed.Contains(ObservationGuid(e.ObservationId))", b""), reference[GOLD])
        self.assertEqual(current[COHORT].replace(b", bool ExcludedByG4 = false", b"")
                         .replace(b",v.ExcludedByG4", b""), (ROOT/COHORT).read_bytes())

    def test_b2_unique_evidence_of_51688784565(self):
        # Both sole records vetoed in cut 2. They must not become no-candidate.
        for score in (5.15075873, 7.32027731):
            pair = dict(Person="ExactLast", Mother="ExactFull", Mask=7, Owner="p",
                        Scores=[dict(LogOdds=score, Score=1/(1+math.exp(-score)))])
            pair["drop"] = exclusions(pair,None,None)
            args = dict(row=dict(Records=[pair],n=1), c=dict(Threshold=.95,ConflictMargin=.5),
                        group={},route="runner")
            self.assertEqual(evaluate(j=SCENARIOS.index("G4"), **args), (None,None))
            self.assertEqual(evaluate(j=0, **args), ("p","p"))


def verify_b2(path, release=None):
    """Optional full archived cut, run this file with artifact 17833718373.zip."""
    with path.open("rb") as stream:
        assert hashlib.file_digest(stream,"sha256").hexdigest() == "9dad5ba7e4e64bce24474f7bd9318c04624819c94414fa8b76b7e491df4fa4e4"
    with zipfile.ZipFile(path) as archive:
        cut = archive.read("cut-02.json.gz")
    assert hashlib.sha256(cut).hexdigest() == "26253bc2865c923211f57351327b818c8915f2b1ff8082904db026b859006aa7"
    x = json.loads(gzip.decompress(cut))
    assert x["cut"] == 2 and x["g4"] and not x.get("g4c")
    if release is not None:
        # Compare the same archived scores using the actual bound policy inputs.
        pins = json.loads((ROOT/"config/release/e2e-accepted2099-v1.json").read_bytes())
        def read_asset(name, digest):
            raw = (release/name).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == digest
            return json.loads(raw)
        child = read_asset(pins["child"]+".operational.json", pins["child"])
        cfg = read_asset("stock2097-configuration.json", pins["configuration"])
        assert (cfg["winnerSha256"], cfg["parentSha256"]) == (pins["child"], pins["parent"])
        assert cfg["parameters"]["upper"] == child["Threshold"]
        grouping = child["CandidateGrouping"]
        criteria = dict(Threshold=cfg["parameters"]["upper"], ConflictMargin=child["ConflictMargin"],
                        MinimumPair=grouping["MinimumPairPosterior"], MaximumGroup=grouping["MaximumObservationsPerIdentity"])
        assert criteria == x["criteria"]
        x["criteria"] = criteria
    routes = ("runner","cpf","silver")
    j = SCENARIOS.index("G4")
    for route in routes:
        for row in x[route]:
            for p in row["Records"] + [r for g in row["CpfChecks"] for r in g["OutsideB1"]]:
                p["drop"] = exclusions(p,None,None)
    group = groups(x, j)
    ctx = {r["Id"]:r for r in x["context"]}
    by_id = {r["Id"]:group[i] for i,r in enumerate(x["silver"],1)}
    assert all(index(r["Groups"][0]) == by_id[r["Id"]] for r in ctx.values())
    targets = defaultdict(set)
    assert [len(x[r]) for r in routes] == [4149,443,4149]
    for route in routes:
        for row in x[route]:
            win, link = evaluate(row,j,x["criteria"],group,route)
            raw = row["Decisions"][0]
            assert win == raw["MelhorCandidatoUuid"]
            assert route == "cpf" or link == raw["PessoaUuidResolvido"]
            row["link"] = link
            if route == "runner":
                state = ctx[row["Id"]]
                targets[by_id[row["Id"]]].update(t for t in (link, None if state["Review"] else state["Established"]) if t)
        for row in x[route]:
            link = None if route == "runner" and len(targets[by_id[row["Id"]]]) > 1 else row["link"]
            assert link == row["Links"][0]
        print(route, len(x[route]), "PASS")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    verify_b2(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) == 3 else None)
