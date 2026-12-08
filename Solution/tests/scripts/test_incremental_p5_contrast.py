import json
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from incremental_p5_contrast import compare, tie_counts
from incremental_p5_corpus import WINNER


class ProspectiveBatchTests(unittest.TestCase):
    def test_equal_at_display_precision_is_not_a_tie(self):
        edges = {(1,2):Decimal("1.00000000001"),(1,3):Decimal("1.00000000002")}
        edges.update({(b,a):v for (a,b),v in list(edges.items())})
        self.assertEqual(tie_counts(edges)["tiedEdges"],0)
        edges[1,3]=edges[3,1]=edges[1,2]
        self.assertEqual(tie_counts(edges)["observationsWithIncidentTie"],1)

    def test_canonical_membership_detects_tied_partner_change_and_score_tampering(self):
        cuts=[dict(origins=dict(a="X",b="Y",c="X"))]
        keys=[(1,"SMS",c) for c in "abc"]
        publications=dict(zip(keys,("x",None,"x")))
        directions=[dict(source=a,target=b,odds=5) for a,b in ((1,3),(3,1),(2,3),(3,2))]
        def arm(membership):
            return dict(model=WINNER,minimumOdds=4,edges=2,directions=directions,
                        decisions=[dict(position=i,group=g,target=g,status="RESOLVIDO")
                                   for i,g in enumerate(membership,1)])
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"batch-sealed.json").write_text(json.dumps(arm([1,2,1])))
            path=root/"batch-reversed.json"
            reverse=arm([1,2,2])
            path.write_text(json.dumps(reverse))
            r=compare(root,cuts,keys,publications)
            self.assertEqual((r["changedGroupMembers"],r["newlyInMixedGroup"],r["bothResolved"]),(3,2,2))
            reverse["directions"][0]["odds"]=6
            path.write_text(json.dumps(reverse))
            with self.assertRaisesRegex(ValueError,"ORDER_CHANGED_GRAPH_OR_SCORE"):
                compare(root,cuts,keys,publications)
