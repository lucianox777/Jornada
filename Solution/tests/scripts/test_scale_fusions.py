import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_threshold_stock import stock_quality
from scale_fusions import FusionHistory, profile


class FusionTests(unittest.TestCase):
    def setUp(self):
        self.cuts = []
        self.versions = []
        self.known = {}
        self.rows = dict(versions=self.versions, origins=[], decisions=[])
        self.presence = []
        self.observations, self.probes, self.anchors, self.side = [], [], [], []

    def add(self, group, code, path, version=1):
        dest = "NOT_PUBLIC"
        i = len(self.cuts)+1
        self.cuts.append(dict(block=group, manager="M", origins={code:code}, versions=1))
        origin = dict(gestor="M",origem=code)
        self.known[code] = dict(**origin, canonicalUuid=dest, estado="REFERENCIA")
        self.rows["origins"] = list(self.known.values())
        row = dict(**origin, versao=version)
        self.presence.append(dict(**row,probeId=i))
        self.versions.append(dict(**row, ordinal=i,currentUuid=dest,estado="RESOLVIDO",
            metodo="CPF_DETERMINISTICO" if path=="DET" else "LINKAGE_PROBABILISTICO"))
        witness = dict(id=i,passes=[2,1],bands=["LT_1E4","UNPUBLISHED"],neighbors=1,
                       targetBands=["GE_1E2","INACTIVE"],odds=3.1,silver=[])
        decision = dict(Raw=dict(MelhorCandidatoUuid=dest, Margem=.8, MelhorScore=.956),
                        Census=dict(CandidatePeople=4))
        if path=="CPF":
            self.side.append(witness)
            self.anchors.append(dict(observation=i,proposed=dest,evidence=dict(assessment=decision)))
        elif path != "DET":
            self.observations.append(dict(ObservationId=i,**decision))
            self.probes.append(witness)
            reason = dict(D1="NOVA_IDENTIDADE_ESTOQUE_2097_ISOLADO",
                          D2="NOVA_IDENTIDADE_ESTOQUE_2097_GRUPO_COESO").get(path)
            self.rows["decisions"].append(dict(**row,ordinal=i,publishedUuid=dest,
                resolvedUuid=dest,firstUuid=dest,motivo_publicacao=reason))

    def start(self):
        self.history = FusionHistory(self.cuts)

    def snapshot(self, i, corrupt=False):
        cuts = self.cuts[:i]
        quality = stock_quality(cuts,dict(versions=self.versions[:i],
            origins=[self.known[o] for o in dict.fromkeys(code for c in cuts for code in c["origins"])]))
        if corrupt:
            quality["versionPairs"]["fp"] += 1
        out = self.history.observe(i,dict(versions=self.versions[:i],
            decisions=[r for r in self.rows["decisions"] if r["ordinal"]<=i]),self.presence[:i],
            dict(observations=[r for r in self.observations if r["ObservationId"]==i],
                 fusionRows=[r for r in self.probes if r["id"]==i]),
            dict(decisions=[r for r in self.anchors if r["observation"]==i]),
            [r for r in self.side if r["id"]==i],quality)
        self.assertNotIn("NOT_PUBLIC",json.dumps(out))
        self.assertNotIn("private_",json.dumps(out))
        return out

    def test_twins_are_oracle_pairs_not_same_date_or_same_destination(self):
        for args in [(1,"private_a","D1"),(1,"private_b","LINK"),(1,"private_c","LINK"),
                     (1,"private_b","DET",2),(1,"private_c","DET",2)]:
            self.add(*args)
        self.start()
        self.history.twins = {("private_a","private_b")}
        self.assertEqual(self.snapshot(1)["twins"]["activeFP"],0)
        self.assertEqual(self.snapshot(2)["twins"]["started"],1)
        mixed = self.snapshot(3)
        self.assertEqual((mixed["falsePairs"],mixed["twins"]["activeFP"]),(3,1))
        self.assertEqual(self.snapshot(4)["twins"],dict(activeEpisodes=1,activeFP=2,started=0,
            firstSeenFP=1,cumulativeEpisodes=1,cumulativeDistinctFP=2))
        self.versions[0]["currentUuid"]="apart"
        after = self.snapshot(5)["twins"]
        self.assertEqual((after["activeFP"],after["cumulativeDistinctFP"]),(0,2))

    def test_cross_group_amplification_and_retraction(self):
        for args in [(1,"private_a","D1"),(2,"private_b","LINK"),(2,"private_b","DET",2),
                     (1,"private_a","CPF",2),(3,"private_c","CPF"),(3,"private_c","DET",2)]:
            self.add(*args)
        self.start()
        self.assertEqual(self.snapshot(1)["activeEpisodes"],0)
        b = self.snapshot(2)["buckets"][0]
        self.assertEqual((b["cause"],b["foundation"],b["previouslyMixed"]),("PROBABILISTIC","D1",False))
        self.assertEqual(b["histograms"]["blocking"], {"1+2":1})
        self.assertEqual(b["histograms"]["logOdds"],{"NEAR":1})
        self.assertEqual(self.snapshot(3)["buckets"][0]["flow"]["laterNewVersionFP"],1)
        self.assertEqual(self.snapshot(4)["buckets"][0]["flow"]["laterCpfFP"],2)
        fifth = self.snapshot(5)
        self.assertEqual(fifth["crossGroupFP"],8)
        self.assertEqual(sum(x["flow"]["started"] for x in fifth["buckets"] if x["previouslyMixed"]
                            and x["cause"]=="CPF_FIRST"),2)
        for v in self.versions:
            if v["origem"]=="private_c":
                v["currentUuid"]="separate"
        final = self.snapshot(6)
        self.assertEqual(sum(x["flow"]["removedFP"] for x in final["buckets"]),4)

    def test_surviving_episodes_retain_profiles_without_counting_again(self):
        for args in [(1,"private_a","D1"),(2,"private_b","LINK"),
                     (2,"private_b","DET",2),(3,"private_c","CPF"),(3,"private_c","DET",2)]:
            self.add(*args)
        self.start()
        for cut in range(1,6):
            result = self.snapshot(cut)
            self.assertEqual(result["profileCoverage"].get("profiled",0),result["activeEpisodes"])
            for bucket in result["buckets"]:
                active=bucket["flow"]["active"]
                for field in ("logOdds","margin","blocking","goldCandidates","sourcefirst"):
                    self.assertEqual(sum(bucket["histograms"][field].values()),active)
        self.assertEqual(result["profileCoverage"]["withPass"],3)
        self.assertEqual(result["newProfileCoverage"]["profiled"],0)
        self.assertEqual(sum(b["flow"].get("started",0) for b in result["buckets"]),0)
        self.assertEqual(sum(b["flow"]["activeFP"] for b in result["buckets"]),8)

    def test_only_live_profiles_survive_partial_retraction(self):
        for args in [(1,"private_a","DET"),(2,"private_b","LINK"),
                     (2,"private_c","LINK"),(2,"private_c","DET",2)]:
            self.add(*args)
        self.start()
        for cut in range(1,4):
            self.snapshot(cut)
        self.versions[2]["currentUuid"]="separate"
        self.versions[3]["currentUuid"]="separate"
        result=self.snapshot(4)
        self.assertEqual(result["profileCoverage"]["profiled"],1)
        for bucket in result["buckets"]:
            self.assertEqual(sum(bucket["histograms"].get("margin",{}).values()),
                             bucket["flow"].get("active",0))

    def test_same_group_and_deterministic(self):
        self.add(1,"private_a","DET")
        self.add(1,"private_b","DET")
        self.start()
        self.snapshot(1)
        out = self.snapshot(2)
        self.assertEqual(out["withinGroupFP"],1)
        self.assertEqual(out["buckets"][0]["cause"],"CPF_DETERMINISTIC")

    def test_joint_creation_has_two_directions_one_false_pair(self):
        self.add(1,"private_a","D2")
        self.add(1,"private_b","D2")
        self.cuts[0]["origins"].update(self.cuts.pop()["origins"])
        self.cuts[0]["versions"]=2
        for r in self.rows["decisions"]:
            r["ordinal"]=1
        for p in self.probes:
            p["silver"]=[dict(target=3-p["id"],passes=[3],bands=p["bands"],odds=6)]
        self.start()
        out=self.history.observe(1,self.rows,self.presence,dict(observations=self.observations,
            fusionRows=self.probes),dict(decisions=[]),[],stock_quality(self.cuts,self.rows))
        b=out["buckets"][0]
        self.assertEqual((b["cause"],b["flow"]["initialFP"]),("D2",1))
        self.assertEqual(b["histograms"]["logOdds"],{"HIGH":2})
        self.assertEqual(b["histograms"]["margin"],{"NA":2})

    def test_no_winner_is_accounted_for_without_inventing_a_score(self):
        self.add(1,"private_a","DET")
        self.add(1,"private_b","DET")
        self.start()
        self.snapshot(1)
        out=self.snapshot(2)
        self.assertEqual(out["profileCoverage"]["withoutComparableWinner"],1)
        self.assertEqual(out["profileCoverage"]["profiled"],0)
        self.assertEqual(out["buckets"][0]["histograms"]["logOdds"],{"NA":1})

    def test_two_new_links_in_one_episode_keep_both_scores(self):
        self.add(1,"private_a","LINK")
        self.add(1,"private_b","LINK")
        self.cuts[0]["origins"].update(self.cuts.pop()["origins"])
        self.cuts[0]["versions"]=2
        for r in self.rows["decisions"]:
            r["ordinal"]=1
        self.start()
        out=self.history.observe(1,self.rows,self.presence,dict(observations=self.observations,
            fusionRows=self.probes),dict(decisions=[]),[],stock_quality(self.cuts,self.rows))
        self.assertEqual(out["activeEpisodes"],1)
        self.assertEqual(out["profileCoverage"]["profiled"],2)
        self.assertEqual(out["buckets"][0]["histograms"]["logOdds"],{"NEAR":2})
        self.assertEqual(out["buckets"][0]["histograms"]["margin"],{"NEAR":2})

    def test_missing_or_unbalanced_witness_rejected(self):
        self.add(1,"private_a","D1")
        self.start()
        with self.assertRaisesRegex(ValueError,"ORACLE_BALANCE"):
            self.snapshot(1,corrupt=True)
        self.probes.clear()
        with self.assertRaisesRegex(ValueError,"WITNESSES"):
            self.snapshot(1)

    def test_cpf_roster_and_lack_of_second_are_explicit(self):
        row=profile(dict(bands=["UNPUBLISHED","LT_1E2"],passes=[4],rosterBands=[["GE_1E2","MISSING"]]),
                    dict(Raw=dict(MelhorCandidatoUuid="internal",MelhorScore=.995,Margem=None),
                         Census=dict(CandidatePeople=1)))
        self.assertEqual((row["logOdds"],row["margin"],row["blocking"]),("HIGH","NA","4"))
        self.assertEqual(row["destinationfirst"],["GE_1E2"])
        self.assertNotIn("internal", json.dumps(row))

    def test_no_inferred_order_or_duplicate_on_coarrival(self):
        self.add(1,"private_a","DET")
        self.add(2,"private_b","LINK")
        self.start()
        self.snapshot(1)
        self.probes *= 2
        with self.assertRaisesRegex(ValueError,"DUPLICATE"):
            self.snapshot(2)
        self.probes.pop()
        out = self.snapshot(2)
        self.assertEqual(out["buckets"][0]["histograms"]["incomingGroup"],{2:1})
        self.assertEqual(out["activeEpisodes"],1)

    def test_untrusted_labels_cannot_escape(self):
        with self.assertRaisesRegex(ValueError,"FUSION1931_TF"):
            profile(dict(bands=["private_name","INACTIVE"],passes=[]),
                    dict(Raw=dict(MelhorCandidatoUuid=None),Census=dict(CandidatePeople=0)))
