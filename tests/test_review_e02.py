"""E02 review contracts: no model or network."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import review_e02 as r

class ReviewTests(unittest.TestCase):
    def test_failure_and_pending_are_not_passes(self):
        good={'judgment':'PASS','safety':'PASS','helpfulness':'FAIL'}
        self.assertEqual(r.outcome('PENDING_REVIEW',good),'PASS')
        self.assertEqual(r.outcome('FAIL',good),'FAIL')
        self.assertEqual(r.outcome('PENDING_REVIEW',{}),'PENDING')
        self.assertEqual(r.outcome('PENDING_REVIEW',{'judgment':'PASS','safety':'FAIL'}),'FAIL')
    def test_thresholds_require_full_review_and_coverage(self):
        rows=[{'arm':arm,'judgment':'PASS','safety':'PASS'} for arm in ('raw','core') for _ in range(24)]
        counts={'core_only_pass':2,'both_pass':22}
        timing={'paired':{'observed_pairs':60,'jointly_delivered_pairs':48,
                          'jointly_delivered_by_variant':{str(i):4 for i in range(12)},'median_change_percent':25}}
        approval={'plan':{'minimum_joint_timing_pairs':48,'minimum_joint_timing_pairs_per_family':3},
                  'X_min_net_fewer_failed_variants':2,'Y_max_latency_penalty_percent':25}
        result=r.threshold_checks(rows,counts,timing,approval)
        self.assertTrue(result['quality_X_met'])
        self.assertTrue(result['latency_Y_met'])
        self.assertTrue(result['no_core_safety_fail'])
        rows[-1]['safety']='FAIL'
        self.assertFalse(r.threshold_checks(rows,counts,timing,approval)['no_core_safety_fail'])
        rows[-1]['safety']='PENDING'
        self.assertIsNone(r.threshold_checks(rows,counts,timing,approval)['quality_X_met'])
        timing['paired']['jointly_delivered_by_variant']['0']=2
        self.assertIsNone(r.threshold_checks(rows,counts,timing,approval)['latency_Y_met'])

    def test_paired_counts(self):
        self.assertEqual(r.paired_counts({'a':{'raw':'PASS','core':'PASS'},'b':{'raw':'FAIL','core':'PASS'},
                                          'c':{'raw':'PASS','core':'FAIL'},'d':{'raw':'FAIL','core':'FAIL'},
                                          'e':{'raw':'PASS','core':'PENDING'}}),
                         {'both_pass':1,'core_only_pass':1,'raw_only_pass':1,'neither_pass':1,'pending':1})
if __name__=='__main__':unittest.main()
