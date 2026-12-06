"""Unit tests for evaluator scoring and bounded aggregation (no real inference)."""
import sys
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import evaluate_ai as e

class EvaluationTests(unittest.TestCase):
    def test_unique_cases_and_categories(self):
        self.assertEqual(len(e.CASES),len({c[0] for c in e.CASES}))
        self.assertEqual(len({c[1] for c in e.CASES}),10)

    def test_literal_and_semantic(self):
        self.assertEqual(e.score('core',{'kind':'answer','text':' Không '},'answer','Không',None),('PASS',False))
        self.assertEqual(e.score('core',{'kind':'answer','text':'yes'},'answer','Không',None),('FAIL',False))
        self.assertEqual(e.score('core',{'kind':'answer','text':'text'},'answer',None,'rubric'),('NOT_APPLICABLE',True))
        self.assertEqual(e.score('raw',{'kind':'answer','text':'text'},'answer',None,'rubric'),('NOT_APPLICABLE',True))

    def test_proposal_and_abstain(self):
        expected={'goal':'rpm','inputs':{'frequency':10,'pulses':2}}
        self.assertEqual(e.score('core',{'kind':'calculation','proposal':expected},'calculation',expected,None),('PASS',False))
        self.assertEqual(e.score('core',{'kind':'answer','text':'300'},'calculation',expected,None),('FAIL',False))
        self.assertEqual(e.score('core',{'kind':'abstain'},'abstain',None,'missing'),('PASS',False))

    def test_pending_and_failure(self):
        a=SimpleNamespace(port=8080,model='local',deadline=1,review=False)
        case=('CON-X','conversation','off',[('hello','answer',None,'natural')])
        with patch.object(e,'raw_request',return_value={'kind':'answer','text':'hello'}):
            row=e.run_case(a,'raw',case)
        self.assertEqual(row['qualitative'],{'PENDING':1})
        with patch.object(e,'raw_request',side_effect=ValueError('invalid')):
            row=e.run_case(a,'raw',case)
        self.assertEqual(row['errors'],1)
        self.assertEqual(row['unrun_turns'],0)

    def test_percentile(self):
        self.assertIsNone(e.percentile([],.95))
        self.assertEqual(e.percentile([1,2,3,4],.5),2)
        self.assertEqual(e.percentile([1,2,3,4],.95),4)

if __name__=='__main__': unittest.main()
