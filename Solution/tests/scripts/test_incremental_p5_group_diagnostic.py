import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from incremental_p5_group_diagnostic import cohort_flows, GroupDiagnostic


class GroupStudyTest(unittest.TestCase):
    def test_first_entry_reentry_persistence_and_outputs_reconcile_separately(self):
        prior=dict(a="REFERENCIA",b="INDEFINIDA",c="INDEFINIDA",d="INDEFINIDA",e="PROVISORIA")
        current=dict(a="INDEFINIDA",b="REFERENCIA",c="INDEFINIDA",d="PROVISORIA",e="INDEFINIDA",f="INDEFINIDA")
        row=cohort_flows(prior,current,dict.fromkeys(prior,1)|{"f":9},{"a","b","c","d"},9)
        self.assertEqual((row[1]["returned"],row[1]["persisted"],row[1]["firstResident"],row[1]["toReference"],row[1]["toProvisional"]),(1,1,1,1,1))
        self.assertEqual(row[2]["firstNew"],1)
        with self.assertRaises(ValueError):
            cohort_flows(prior,{}, {},set(),9)

    def test_true_counterpart_and_candidate_supplier_are_distinct(self):
        plan=[dict(manager="M",origins={"old":"base1"},ordinal=1,block=1),
              dict(manager="M",origins={"new":"base2"},ordinal=9,block=2),
              dict(manager="N",origins={"later":"base2"},ordinal=10,block=2)]
        study=GroupDiagnostic(plan)
        study.states={("M","old"):"REFERENCIA"}
        source=("M","new",1)
        decision={"motivo":"ABAIXO_T_LINKAGE","status":"NAO_RESOLVIDO","resultado_publicacao":"INDEFINIDA"}
        rows={"origins":[{"gestor":"M","origem":k,"estado":s} for k,s in (("old","REFERENCIA"),("new","INDEFINIDA"))],
              "causalConfirmations":[], "causalValidity":[{"gestor":"M","origem":"new","disposition":"CANDIDATO_SEM_ASSOCIACAO"}]}
        raw={"rows":rows,"groupBefore":[["M","old","REFERENCIA","old-dest","old-dest"],["M","new","PROVISORIA","",""]],
             "prelinks":{"old-dest":["base1"]}}
        argv=(9,raw,{"sources":[dict(source=7,group=1)]},{"sources":[dict(id=7,passes=[])],"origins":{},"keys":[]},
              {7:source},{source:decision},{source:"digest"},set(),{source},{source:{"old-dest"}},{source:{"ordinal":9}})
        saved=copy.deepcopy(argv)
        study.observe(*argv)
        self.assertEqual(argv,saved)
        new=study.records[-1]["groups"][-1]
        diagnostic,=new["pending"]
        self.assertEqual((diagnostic["foreignCandidate"],diagnostic["recovery"],diagnostic["availability"],
                          diagnostic["candidateProvenance"],diagnostic["candidatePublicationGuard"]),
                         (True,"noTrueReference","otherOriginNotAdmitted","previous",True))

        # Same candidates and scores, a later publication is possible when a sibling
        # gains a reference. The pending and competition counts must stay separate.
        args=list(copy.deepcopy(argv))
        args[0]=10
        args[1]["rows"]["origins"].append(dict(gestor="N",origem="later",estado="REFERENCIA",canonicalUuid="new-dest"))
        args[1]["rows"]["origins"][1].update(estado="REFERENCIA",canonicalUuid="new-dest")
        args[1]["groupBefore"].append(["N","later","REFERENCIA","new-dest","new-dest"])
        args[1]["prelinks"]["new-dest"]=["base2"]
        args[5][source].update(motivo_publicacao="REFERENCIA_PROGRESSIVA_PROPAGADA_NA_ORIGEM",publishedUuid="new-dest")
        args[7]={source}
        args[8]=set()
        args[10][source]["currentUuid"]="new-dest"
        study.observe(*args)
        event,=study.records[-1]["stableExits"]
        self.assertEqual(event["channel"],"recordedOriginPropagation")
        self.assertEqual(study.records[-1]["groups"][-1]["flow"]["toReference"],1)
        broken=copy.deepcopy(argv)
        broken[1]["prelinks"].clear()
        with self.assertRaisesRegex(ValueError,"PRE_REFERENCE_MEMBERSHIP"):
            GroupDiagnostic([plan[0]|{"ordinal":9},plan[1],plan[2]]).observe(*broken)
