"""Offline black-box contracts for #409. Run from Solution after Release build."""
import json
import subprocess
import unittest
from pathlib import Path

DLL = Path("tools/Homonimos409/bin/Release/net10.0/Homonimos409.dll")
BASELINE = Path("docs/Curvas_Homonimos_409_20261223.txt")


def invoke(mode, payload):
    return subprocess.run(["dotnet", str(DLL), mode], input=payload,
                          text=True, capture_output=True, check=False)


def entry(**updates):
    defaults = dict(Office=1, Day="2026-04-01", Name="  ÁLFA  Beta ",
                    Mother="Matriz Simulada", Birth="1990-01-01",
                    Cpf=None, Reason="NAO_INFORMADO_ORIGEM")
    return defaults | updates


def payload(groups, linked=True, universe=None):
    lines = [dict(Linked=linked, Universe=universe or {})]
    lines.extend(dict(Ordinal=i, Rows=group) for i, group in enumerate(groups, 1))
    return "\n".join(map(json.dumps, lines))


class Contracts(unittest.TestCase):
    def measure(self, *args, **kw):
        result = invoke("measure", payload(*args, **kw))
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(len(result.stdout.splitlines()), 1)
        for canary in ("BETA", "MATRIZ", "1990", "ORDINAL", "CPF123", "52998224725"):
            self.assertNotIn(canary, result.stdout.upper())
        return json.loads(result.stdout)

    def test_person_not_version_and_real_projection(self):
        d = self.measure([[entry(Name="alfa beta" if i % 2 else " ÁLFA  Beta ", Expected=True),
                           entry(Office=2)] for i in range(10)], universe={1: 20})
        for key in ("name", "nameBirth", "nameBirthMother", "P_FIRST_BIRTH_YEAR",
                    "P_LAST_M_PHON", "P_PHON_M_LAST"):
            self.assertEqual(d[key + ".pairs"], [45])
            self.assertEqual(d[key + ".members"][3], 10)
        self.assertEqual(d["S01.coverage"], [20, 10])
        self.assertNotIn("S02.coverage", d)
        self.assertEqual(d["S01.quality5"], [10, 10])
        self.assertEqual(d["versions"][1], 10)
        self.assertEqual(d["S01.S02"], [10])

    def test_unlinked_unknown_not_documentary(self):
        d = self.measure([[entry(Mother=None, Reason=None)] for _ in range(8)], linked=False)
        self.assertNotIn("versions", d)
        self.assertNotIn("offices", d)
        self.assertEqual(d["cpfLast"][6], 8)
        self.assertIsNone(d["nameBirthMother.eligible"][0])
        self.assertEqual(d["S01.quality2"], [8, 8])

    def test_referrals_and_states(self):
        initial = entry(Referral=True, Reason="EM_REGULARIZACAO")
        valid = entry(Day="2026-04-21", Cpf="52998224725", Reason=None)
        groups = [[initial, valid], [initial], [initial | {"FollowUpDue": True}],
                  [initial, valid | {"Cpf": None}],
                  [initial, valid | {"Cpf": None, "Reason": "SEM_DOCUMENTACAO_BASE_DECLARADA"}]]
        d = self.measure(groups * 5)
        self.assertEqual(d["outcomes"], [5] * 5)
        self.assertEqual(d["days"][0], 5)
        self.assertEqual(d["S01.cpf"][4], 25)
        self.assertEqual(d["cpfLast"][2], 5)
        states = ["NAO_INFORMADO_ORIGEM", "SEM_DOCUMENTACAO_BASE_DECLARADA",
                  "COM_DOCUMENTACAO_SEM_CPF_CONHECIDO", "EM_REGULARIZACAO", "SEM_CPF", None]
        d = self.measure([[entry(Reason=r)] for r in states] * 5)
        self.assertEqual(d["cpfLast"][1:7], [5] * 6)

    def test_sparse_repeated_and_complement(self):
        d = self.measure([[entry(Cpf="cpf123", Reason=None)] * 8] + [[entry()]] * 5)
        self.assertIsNone(d["S01.cpf"][7])
        self.assertIsNone(d["S01.cpf"][1])
        self.assertIsNone(d["S01.quality5"][1])
        self.assertEqual(d["S01.sent"], [13])
        d = self.measure([[entry()] * 10])
        self.assertNotIn("S01.sent", d)
        self.assertTrue(all(v is None for cell in d.values() for v in cell))

    def test_refuse_bad_input_without_echo(self):
        for value in (payload([[entry(Office=100)]]), payload([[entry()] * 2], False),
                      payload([[entry(Expected=True)]], universe={1: 0}),
                      payload([[entry(extra="secret-canary")]]), "secret-canary"):
            result = invoke("measure", value)
            self.assertEqual((result.returncode, result.stdout, result.stderr.strip()),
                             (1, "", "KIT409_REJECTED"))

    def test_release_boundary(self):
        lines = BASELINE.read_text().splitlines()
        self.assertEqual([json.loads(line)["units"][0] for line in lines],
                         [10000, 40000, 100000, 1000000])
        self.assertEqual([sum(d[f"S0{i}.sent"][0] for i in range(4)) for d in map(json.loads, lines)],
                         [23464, 93402, 233565, 2335007])
        for line in lines:
            self.assertEqual(invoke("verify", line).returncode, 0)
            row = json.loads(line)
            for cell in row.values():
                self.assertTrue(all(v is None or type(v) is int and v >= 5 for v in cell))
        for mutation in ({"Name": ["ALFA"]}, {"cpfLast": [entry()]},
                         {"S00.quality1": [10, 9]}, {"S00.person": [999]},
                         {"units": ["12345678901"]}, {"units": [5, 6]},
                         *({"units": [x]} for x in (-1, 0, 1, 2, 3, 4, True))):
            altered = json.dumps(row | mutation, separators=(",", ":"))
            self.assertNotEqual(invoke("verify", altered).returncode, 0)
        self.assertNotEqual(invoke("verify", lines[0] + lines[1]).returncode, 0)


if __name__ == "__main__":
    unittest.main()
