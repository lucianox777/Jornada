import copy
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_paired_2011 import additional_tables, factual_clocks, seal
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
