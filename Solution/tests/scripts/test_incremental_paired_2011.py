import copy
import gzip
import json
import os
import uuid
from unittest.mock import patch
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_paired_2011 import REFERENCE, OPTIMIZED, additional_tables, factual_clocks, seal, verify_builds
from incremental_rank_diagnostic import compare_cut, key


class PairedProofTests(unittest.TestCase):
    def test_fixture_is_sealed_once_before_admission(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("fixture/corpus/gabarito.json", "selection/selection.json", "fixture/facts.zip"):
                path = root / name
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(b"fixture")
            original = seal(root, create=True)
            self.assertEqual(original, seal(root))
            with self.assertRaises(FileExistsError):
                seal(root, create=True)
            (root / "fixture/facts.zip").write_bytes(b"changed subject")
            with self.assertRaisesRegex(ValueError, "INPUT_DRIFT"):
                seal(root)

    def test_processor_pair_binds_the_operational_assembly_to_both_runtime_trees(self):
        variants = [
            dict(commit="de571d975db03c079e0514f207a1e9d3a5dace9d", tree="8a04a4ce6c0ba5943344101a5ab0810c401c792e", operationalSql="aa"*32),
            dict(commit="cd"*20, tree="4f0be7fc4c836867921b1966f17ca766514d805e", operationalSql="bb"*32)]
        with patch.dict(os.environ, JORNADA_PAIRED_PROCESSOR="true"):
            verify_builds(variants, "cd"*20)
            for field in ("commit", "tree", "operationalSql"):
                bad = copy.deepcopy(variants)
                bad[1][field] = bad[0][field]
                with self.assertRaisesRegex(ValueError, "PAIRED_BUILD"):
                    verify_builds(bad, "cd"*20)

    def witness(self, person, oid, record_id):
        header = dict(State="REFERENCIA", Version=2, HasCpf=True, HasGovernedCorrection=False,
                      HasUuidFeedback=False, HasConflictingProtectedLink=False,
                      HasPriorProbabilisticAssociation=False, HasPublishedFounderProof=True,
                      OriginId=oid, PersonUuid=person, InitialUuid=person, CanonicalUuid=person,
                      Observations=[dict(ObservationId=record_id, OriginId=oid, Candidate=dict(
                          PersonUuid=person, FullName="A", MotherName="B", BirthDate="1980-11-10"))])
        args = [dict(pairedOrigins=[dict(id=oid, gestor="G", origem="O")],
                     pairedValidity=[dict(cut=1, gestor="G", origem="O", data_referencia_maxima="2026-12-01")]),
                dict(sources=[dict(candidates=[person])]), [[record_id, key("G","O",2)]],
                dict(labels={person:"founder"}), {person:[header]}]
        return args

    def compare(self, args):
        t = defaultdict(dict)
        additional_tables(t, *args)
        return t

    def test_private_provenance_requires_each_flag_record_and_business_date(self):
        a = self.compare(self.witness("a", 11, 4))
        b = self.witness("b", 42, 88)
        self.assertTrue(compare_cut(a, self.compare(b), 1)["equivalent"])
        for flag in ("HasCpf", "HasGovernedCorrection", "HasUuidFeedback", "HasConflictingProtectedLink",
                     "HasPriorProbabilisticAssociation", "HasPublishedFounderProof"):
            changed = copy.deepcopy(b)
            origin = changed[-1]["b"][0]
            origin[flag] = not origin[flag]
            result = compare_cut(a, self.compare(changed), 1)
            self.assertFalse(result["equivalent"])
            self.assertEqual({flag:1}, result["tables"]["provenance"]["fields"])
        changed = copy.deepcopy(b)
        changed[-1]["b"][0]["Observations"][0]["Candidate"]["BirthDate"] = None
        self.assertFalse(compare_cut(a, self.compare(changed), 1)["equivalent"])
        changed = copy.deepcopy(b)
        changed[0]["pairedValidity"][0]["data_referencia_maxima"] = "2026-12-02"
        self.assertFalse(compare_cut(a, self.compare(changed), 1)["equivalent"])
        changed = copy.deepcopy(b)
        changed[-1].clear()
        with self.assertRaisesRegex(ValueError, "PAIRED_CANDIDATES"):
            self.compare(changed)

    def test_only_proven_materialization_clock_is_canonicalized(self):
        row=dict(gestor="G", fato="R", versao_interna=1, natureza="SERVICO", admittedOrdinal=1,
                 sp_vigencia_versao_inicio="t1", si_vigencia_versao_inicio="t1", sp_vigencia_versao_fim=None,
                 si_vigencia_versao_fim=None, clockInAdmission=1, source_as_of="2026-11-01")
        clocks = {}
        copy1 = row.copy()
        factual_clocks([copy1], 1, clocks)
        self.assertEqual(copy1["si_vigencia_versao_inicio"], {"admissionOrdinal":1})
        self.assertEqual(copy1["source_as_of"], row["source_as_of"])
        for change in (dict(clockInAdmission=0), dict(si_vigencia_versao_fim="t2"),
                       dict(si_vigencia_versao_inicio="t2",sp_vigencia_versao_inicio="t2")):
            with self.assertRaises(ValueError):
                factual_clocks([dict(row, **change)], 2, clocks)

    def test_paired_entry_point_writes_only_aggregate_and_rejects_changed_flag(self):
        from test_incremental_rank_diagnostic import compare_receipt, fixture
        for flip in (False, True):
            with self.subTest(flip=flip), TemporaryDirectory() as tmp:
                root = Path(tmp)
                for name in ("fixture/corpus/gabarito.json", "selection/selection.json"):
                    path = root / name
                    path.parent.mkdir(parents=True)
                    path.write_text("{}")
                plan = dict(commit="sha", sealedInputs=seal(root, create=True), winner="model",
                            corpusParity={"receiptSha256":"parity"})
                for number, variant in enumerate((REFERENCE, OPTIMIZED), 1):
                    (root/f"paired-build-{number}.json").write_text(json.dumps(dict(commit=variant, assembly=str(number))))
                    folder = root/f"round-{number}"
                    folder.mkdir()
                    cuts = []
                    for cut in range(1,9):
                        rows, witness = fixture()
                        rows["decisions"][0]["ordinal"] = cut
                        rows["pairedOrigins"] = [dict(id=1,gestor="G",origem="1")]
                        rows["pairedValidity"] = [dict(cut=cut,gestor="G",origem="1",estado="CONFIRMADA_A7")]
                        rows["facts"] = [dict(gestor="G",fato=str(i),versao_interna=1) for i in range(16)]
                        run, delivery = str(uuid.uuid4()), str(uuid.uuid4())
                        witness.update(run=run,delivery=delivery,cut=cut)
                        ids = [[i,key("G",str(i),1)] for i in (1,2)]
                        (folder/f"rank-{cut}.json").write_text(json.dumps(witness))
                        with gzip.open(folder/f"private-cut-{cut}.json.gz","wt") as f:
                            json.dump(dict(run=run,delivery=delivery,ids=ids,rows=rows),f)
                        origins = self.witness("a",1,1)[-1]
                        origins["b"] = []
                        if flip and number == 2 and cut == 4:
                            origins["a"][0]["HasCpf"] = False
                        (folder/f"provenance-{cut}.json").write_text(json.dumps(origins))
                        cuts.append(dict(ordinal=cut,wave=1,manager="G",zipSha256="zip",sourcesSha256="sources",
                                         state="state",publicationProof={}))
                    (folder/"cuts.json").write_text(json.dumps(dict(attempt=number,plan=plan,cuts=cuts)))
                with patch.dict(os.environ, RUNNER_TEMP=tmp, GITHUB_RUN_ID="run", GITHUB_RUN_ATTEMPT="1",
                                JORNADA_P3_TARGET_ORDER="none",
                                JORNADA_RANK_DIAGNOSTIC="false", JORNADA_PAIRED_2011="true", JORNADA_PAIRED_PROCESSOR="false"):
                    if flip:
                        with self.assertRaisesRegex(ValueError,"PAIRED_SEMANTIC_DIVERGENCE"):
                            compare_receipt(root)
                    else:
                        compare_receipt(root)
                result = json.loads((root/"p3-paired-2011.json").read_text())
                self.assertEqual(result["equivalent"],not flip)
                self.assertEqual([c["cut"] for c in result["cuts"] if not c["equivalent"]], [4] if flip else [])
                self.assertEqual(result["cuts"][3]["tables"]["provenance"]["fields"], {"HasCpf":1} if flip else {})
                self.assertNotIn("Observations",json.dumps(result))
