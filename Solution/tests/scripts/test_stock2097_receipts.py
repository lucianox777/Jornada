import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from stock2097_receipts import summarize, paired_differences, KINDS


def receipt():
    census = dict(CandidatePeople=1, SecureRecords=1, ComparedRecords=1,
                  ScoreableRecords=1, PeopleWithoutScoreableEvidence=0)
    evidence = dict(CandidateIncidences=1, WithoutOrigins=0, WithoutSecureRecords=0,
                    WithSecureRecords=1, AllSecureRecordsAbstained=0, SecureRecords=1,
                    ComparedRecords=1, ScoreableRecords=1, ExplicitLimit=False,
                    CandidateReasons={}, ExcludedOriginReasons={})
    return dict(stock2097=True, result=dict(Avaliados=2),
                observations=[dict(ObservationId=i, Census=copy.deepcopy(census)) for i in (1, 2)],
                stockEvidence={str(i):copy.deepcopy(evidence) for i in (1, 2)},
                stockProposals=[dict(id=i, leader=1, kind=KINDS[1], size=2, group='private-group') for i in (1, 2)])


class Stock2097ReceiptsTests(unittest.TestCase):
    def test_preserves_candidate_record_group_and_publication_units(self):
        result = summarize(receipt(), {1:KINDS[1], 2:KINDS[1]}, 16)
        self.assertEqual(result['candidateIncidences']['CandidateIncidences'], 2)
        self.assertEqual(result['publishedObservations'], 2)
        self.assertEqual(result['cohesiveGroupsCreated'], 1)
        self.assertEqual(result['cohesiveGroupSizes'], {'2':1})
        self.assertNotIn('private-group', repr(result))

    def test_zero_records_and_nominal_abstention_are_distinct_and_balanced(self):
        r = receipt()
        r['observations'][0]['Census'].update(SecureRecords=0, ComparedRecords=0, ScoreableRecords=0, PeopleWithoutScoreableEvidence=1)
        r['stockEvidence']['1'].update(WithoutSecureRecords=1, WithSecureRecords=0, SecureRecords=0,
                                      ComparedRecords=0, ScoreableRecords=0, CandidateReasons={'NO_B1_AUTHORITY':1})
        r['observations'][1]['Census'].update(ScoreableRecords=0, PeopleWithoutScoreableEvidence=1)
        r['stockEvidence']['2'].update(ScoreableRecords=0, AllSecureRecordsAbstained=1)
        r['stockProposals'] = []
        result = summarize(r, {}, 16)
        self.assertEqual(result['candidateIncidences']['WithoutSecureRecords'], 1)
        self.assertEqual(result['candidateIncidences']['AllSecureRecordsAbstained'], 1)
        self.assertEqual(result['zeroSecureRecordCandidateReasons'], {'NO_B1_AUTHORITY':1})

    def test_rejects_unexplained_secondary_census_summaries(self):
        for change in (dict(WithoutSecureRecords=1), dict(ComparedRecords=0), dict(ScoreableRecords=0),
                       dict(AllSecureRecordsAbstained=1), dict(CandidateReasons={'fake':1})):
            with self.subTest(change=change):
                r = receipt(); r['stockEvidence']['1'].update(change)
                with self.assertRaises(ValueError): summarize(r, {}, 16)

    def test_rejects_boolean_negative_and_noninteger_counts(self):
        for value in (True, -1, .5, '1', None):
            with self.subTest(value=value):
                r = receipt(); r['stockEvidence']['1']['CandidateIncidences'] = value
                with self.assertRaises(ValueError): summarize(r, {}, 16)
                r = receipt(); r['observations'][0]['Census']['CandidatePeople'] = value
                with self.assertRaises(ValueError): summarize(r, {}, 16)

    def test_rejects_missing_duplicated_or_forged_members_and_publications(self):
        for field in ('stockEvidence', 'stockProposals'):
            r = receipt()
            if field == 'stockEvidence': del r[field]['1']
            else: r[field].pop()
            with self.assertRaises(ValueError): summarize(r, {}, 16)
        with self.assertRaises(ValueError): summarize(receipt(), {3:KINDS[1]}, 16)
        with self.assertRaises(ValueError): summarize(receipt(), {1:KINDS[0]}, 16)
        with self.assertRaises(ValueError): summarize(receipt(), {}, 1)
        r = receipt(); r['stockProposals'][1]['leader'] = 2
        with self.assertRaises(ValueError): summarize(r, {}, 16)


    def test_compares_all_shared_measures_and_preserves_experimental_diagnostics(self):
        a = dict(pendingOrigins=20, rawReasons={'old':3}, r1Reasons={}, originStates={'INDEFINIDA':20})
        b = dict(pendingOrigins=10, rawReasons={'new':4}, r1Reasons={}, originStates={'INDEFINIDA':10},
                 stock2097={'cohesiveGroupsCreated':2})
        before = copy.deepcopy((a,b))
        result = paired_differences(a,b)
        self.assertEqual(result['pendingOrigins']['absolute'],-10)
        self.assertEqual(result['rawReasons']['old']['experimental'],0)
        self.assertEqual(result['rawReasons']['new']['reference'],0)
        self.assertEqual((a,b),before)
        self.assertNotIn('stock2097',result)
        for broken in (dict(b,unexpectedMetric=2), {k:v for k,v in b.items() if k!='pendingOrigins'},
                       {k:v for k,v in b.items() if k!='stock2097'}):
            with self.assertRaises(ValueError): paired_differences(a,broken)
        for value in (True,-1,'3',None):
            broken=copy.deepcopy(b);broken['rawReasons']['new']=value
            with self.assertRaises(ValueError): paired_differences(a,broken)

    def test_creation_comparison_retains_b_only_kinds_in_each_group_without_hiding_other_fields(self):
        own = {'NOVA_IDENTIDADE_'+kind:dict(created=1) for kind in KINDS}
        a = dict(allCreations=dict(created=3),groups={'1':dict(allCreations=dict(created=2))})
        b = dict(allCreations=dict(created=5),stock2097Creations=copy.deepcopy(own),
                 groups={'1':dict(allCreations=dict(created=4),stock2097Creations=copy.deepcopy(own))})
        before=copy.deepcopy((a,b))
        result=paired_differences(a,b,creation=True)
        self.assertEqual(result['allCreations']['created']['absolute'],2)
        self.assertEqual(result['groups']['1']['allCreations']['created']['absolute'],2)
        self.assertEqual((a,b),before)
        broken=copy.deepcopy(b);broken['groups']['1']['allCreations']['extra']=1
        with self.assertRaises(ValueError): paired_differences(a,broken,creation=True)
        broken=copy.deepcopy(b);broken['stock2097Creations'].pop(next(iter(own)))
        with self.assertRaises(ValueError): paired_differences(a,broken,creation=True)


if __name__ == '__main__': unittest.main()
