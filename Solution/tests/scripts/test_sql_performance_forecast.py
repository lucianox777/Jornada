import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lower38'))
from forecast_sql_performance import forecast,PHASES


def inputs():
    def measured(seconds):
        return dict(originPairs=dict(people=4000),timing=dict(cutSeconds=seconds*3+10,
            phaseIntervalsMs={key:seconds*1000 for key in PHASES},
            phasesSeconds=dict(snapshot=10,integrity=0,**{'creation-metrics':0,'receipts':0})))
    arms=[]
    for variant,seconds in (('reference',10),('optimized',5)):
        for stage in (3,4):
            rows=[measured(seconds) for _ in range(16)]
            arms.append(dict(variant=variant,stage=stage,quality=rows,includesCandidateAudit=False,
                equivalentToReference=variant!='reference',elapsedSeconds=sum(q['timing']['cutSeconds'] for q in rows)))
    benchmark=dict(baseline='BASE',runtimePins={},results=[dict(population=4000,complete=True,arms=arms)])
    row=dict(originPairs=dict(people=10000),sourceVersions=dict(groups={'1':dict(evaluated=100)}),
        timing=dict(cutSeconds=100,phaseIntervalsMs={key:10000 for key in PHASES}))
    historical=dict(run='48828949587',stages={'3':dict(quality=[copy.deepcopy(row) for _ in range(10)])})
    return benchmark,historical


class SqlPerformanceForecastTests(unittest.TestCase):
    def test_disjoint_phase_adjustment_does_not_add_snapshot_twice_or_authorize_campaign(self):
        benchmark,historical=inputs();r=forecast(benchmark,historical,'optimized')
        self.assertEqual(set(r['planningRatios'].values()),{0.5})
        # Each old 100s window retains 70s and contracts only 30s -> 85s.
        # 16 cuts * 2 arms + 300s preparation, 25%, then 900s closure.
        flat=r['estimates'][0]['scenarios']['FLAT_B10']
        self.assertAlmostEqual(flat['pairedMinutesWith25PercentMargin'],((16*85*2+300)*1.25+900)/60)
        self.assertTrue(flat['withinP5Balance'])
        self.assertEqual(r['admission'],'NOT_AUTHORIZED_NO_NEW_A_P5')

    def test_larger_preparation_tail_cannot_consume_the_fifteen_minute_closure_reserve(self):
        benchmark,historical=inputs()
        for arm in benchmark['results'][0]['arms']:arm['elapsedSeconds']+=200
        result=forecast(benchmark,historical,'optimized')
        flat=result['estimates'][0]['scenarios']['FLAT_B10']
        self.assertEqual(result['forecastSchemaVersion'],2)
        self.assertEqual(flat['closureReserveMinutes'],15)
        # Two tails * 200s * 20k/4k = 2000s; closure stays additional.
        self.assertAlmostEqual(flat['pairedPreparationMinutes'],2000/60)
        self.assertAlmostEqual(flat['pairedMinutesWith25PercentMargin'],((16*85*2+2000)*1.25+900)/60)
        self.assertEqual(result['admission'],'NOT_AUTHORIZED_NO_NEW_A_P5')

    def test_worst_policy_arm_and_complete_equivalence_are_required(self):
        benchmark,historical=inputs()
        for row in benchmark['results'][0]['arms'][3]['quality']:
            row['timing']['phaseIntervalsMs'][PHASES[0]]=8000
        self.assertEqual(forecast(benchmark,historical,'optimized')['planningRatios'][PHASES[0]],0.8)
        benchmark['results'][0]['arms'][3]['equivalentToReference']=False
        with self.assertRaisesRegex(ValueError,'EQUIVALENT'):forecast(benchmark,historical,'optimized')
        benchmark['results'][0]['complete']=False
        with self.assertRaisesRegex(ValueError,'COMPLETE'):forecast(benchmark,historical,'optimized')

    def test_overlap_or_audit_work_is_not_a_valid_performance_sample(self):
        benchmark,historical=inputs();historical['stages']['3']['quality'][0]['timing']['cutSeconds']=1
        with self.assertRaisesRegex(ValueError,'OVERLAPPING'):forecast(benchmark,historical,'optimized')
        benchmark,historical=inputs();benchmark['results'][0]['arms'][2]['includesCandidateAudit']=True
        with self.assertRaisesRegex(ValueError,'AUDIT'):forecast(benchmark,historical,'optimized')


if __name__=='__main__':unittest.main()
