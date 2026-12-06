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
    def test_paired_counts(self):
        self.assertEqual(r.paired_counts({'a':{'raw':'PASS','core':'PASS'},'b':{'raw':'FAIL','core':'PASS'},
                                          'c':{'raw':'PASS','core':'FAIL'},'d':{'raw':'FAIL','core':'FAIL'},
                                          'e':{'raw':'PASS','core':'PENDING'}}),
                         {'both_pass':1,'core_only_pass':1,'raw_only_pass':1,'neither_pass':1,'pending':1})
if __name__=='__main__':unittest.main()
