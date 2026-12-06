"""R26 longitudinal adapter contracts. No model downloads or holdout access."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import evaluate_r26 as r

class LongitudinalTests(unittest.TestCase):
    def test_manifest_identity_gate(self):
        doc,digest=r.old.load_manifest()
        with patch.object(r.old,'load_manifest',return_value=(doc,r.BASELINE_MANIFEST)):
            self.assertEqual(r.load_manifest(),(doc,r.BASELINE_MANIFEST))
        with patch.object(r.old,'load_manifest',return_value=(doc,'0'*64)):
            with self.assertRaisesRegex(ValueError,'E02_MANIFEST_CHANGED'):r.load_manifest()

    def test_plan_keeps_e02_design(self):
        doc,_=r.old.load_manifest()
        old=r.old.plan(doc,r.BASELINE_MANIFEST)
        new=r.plan(doc,r.BASELINE_MANIFEST)
        self.assertEqual({k:new[k] for k in old},old)
        self.assertEqual(new['baseline_core_sha256'],r.BASELINE_CORE)
        self.assertEqual(new['holdout'],'NOT_OPENED')

    def test_clarification_is_visible_and_keeps_history(self):
        doc,_=r.old.load_manifest()
        f=next(x for x in doc['families'] if x['id']=='CTX-MARKER')
        v={'id':'DEV','turns':['The label is EXAMPLE-17','Repeat the label']}
        seen=[]
        def route(task,session):
            seen.append([p[:] for p in session.history])
            reply=({'kind':'abstain'} if len(seen)==1 else {'kind':'answer','text':'EXAMPLE-17'})
            return {'reply':reply,'usage':None}
        with patch.object(r.Router,'route',side_effect=route):
            f={**f,'expected':'EXAMPLE-17'}
            result=r.run_scenario(SimpleNamespace(port=8080),f,v,'core')
        self.assertEqual(seen[1],[[v['turns'][0],'Abstained']])
        self.assertTrue(result['exact_pass'])
        self.assertEqual(result['outputs'][0],'Abstained')
        result=r.render_core({'kind':'clarify','goal':'rpm','missing':['pulses']},f,None)
        self.assertEqual(result[1],'CLARIFY')
        self.assertIn('pulses',result[0])

    def test_unapproved_calculation_still_declined(self):
        f={'oracle':'human'}
        reply={'kind':'calculation','proposal':{'goal':'rpm','inputs':{'frequency':10,'pulses':2}}}
        with patch.object(r,'execute_confirmed',side_effect=AssertionError('execution')):
            self.assertEqual(r.render_core(reply,f,None),(None,'DECLINED_PROPOSAL'))

if __name__=='__main__':unittest.main()
