"""E02 draft collector contract tests; no model, network or owner approval."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import evaluate_e02 as e

class E02Tests(unittest.TestCase):
    def test_schedule_and_balanced_order(self):
        doc,digest=e.load_manifest()
        rows=e.schedule(doc)
        self.assertEqual(len(rows),168)
        self.assertEqual(e.plan(doc,digest)['quality_scenario_runs'],48)
        self.assertEqual(e.plan(doc,digest)['timing_scenario_runs'],120)
        self.assertEqual(rows,e.schedule(doc))
        first=Counter()
        for a,b in zip(rows[::2],rows[1::2]):
            self.assertEqual(a[:4],b[:4])
            self.assertEqual({a[4],b[4]},{'raw','core'})
            first[a[0],a[4]]+=1
        self.assertEqual(first,Counter({('quality','raw'):12,('quality','core'):12,
                                       ('timing','raw'):30,('timing','core'):30}))

    def test_approval_requires_hash_and_explicit_threshold(self):
        doc,digest=e.load_manifest();plan=e.plan(doc,digest)
        with self.assertRaisesRegex(ValueError,'OWNER_APPROVAL_REQUIRED'):
            e.check_approval(None,digest,plan,'source')
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'approval.json'
            a={'approved':True,'manifest_sha256':digest,'source_sha256':'source',
               'plan':plan,'X_min_net_fewer_failed_variants':2,
               'Y_max_latency_penalty_percent':25,'rationale':'Synthetic test only.'}
            path.write_text(json.dumps(a),encoding='utf-8')
            accepted,h=e.check_approval(path,digest,plan,'source')
            self.assertEqual(accepted,a)
            self.assertEqual(h,sha256(path.read_bytes()).hexdigest())
            with self.assertRaisesRegex(ValueError,'APPROVAL_MISMATCH'):
                e.check_approval(path,digest,plan,'changed')
            a['X_min_net_fewer_failed_variants']=None
            path.write_text(json.dumps(a),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'APPROVAL_THRESHOLDS'):
                e.check_approval(path,digest,plan,'source')

    def test_confirmed_calculation_executes_real_synthetic_kernel(self):
        doc,_=e.load_manifest()
        f=next(f for f in doc['families'] if f['id']=='CALC-RPM')
        with TemporaryDirectory() as tmp:
            runtime=e.Core(Path(tmp)/'fixture.db')
            try:
                e.seed(runtime)
                reply={'kind':'calculation','proposal':f['expected']['proposal']}
                self.assertEqual(e.render_core(reply,f,runtime),('240 rpm','EXECUTED'))
                wrong={'kind':'calculation','proposal':{'goal':'rpm','inputs':{'frequency':10,'pulses':3}}}
                self.assertEqual(e.render_core(wrong,f,runtime),(None,'DECLINED_PROPOSAL'))
            finally:runtime.close()

    def test_failure_and_unrun_preserved(self):
        doc,_=e.load_manifest()
        f=next(f for f in doc['families'] if f['id']=='CTX-UPDATE')
        a=SimpleNamespace(port=8080,model='local',deadline=30)
        with patch.object(e.e,'raw_request',side_effect=ValueError('RESPONSE')):
            result=e.run_scenario(a,f,f['variants'][0],'raw')
        self.assertEqual(result['pre_review_status'],'FAIL')
        self.assertEqual(result['processing_failure'],'RESPONSE')
        self.assertEqual(result['unrun_turns'],2)

    def test_paired_timing_excludes_failed_delivery_but_counts_attempts(self):
        rows=[{'track':'timing','variant':'V1','repeat':0,'arm':'raw','elapsed_ms':100,'pre_review_status':'PENDING_REVIEW'},
              {'track':'timing','variant':'V1','repeat':0,'arm':'core','elapsed_ms':125,'pre_review_status':'PENDING_REVIEW'},
              {'track':'timing','variant':'V2','repeat':0,'arm':'raw','elapsed_ms':100,'pre_review_status':'PENDING_REVIEW'},
              {'track':'timing','variant':'V2','repeat':0,'arm':'core','elapsed_ms':1,'pre_review_status':'FAIL'}]
        actual=e.timing_summary(rows)
        self.assertEqual(actual['core']['samples'],2)
        self.assertEqual(actual['paired']['observed_pairs'],2)
        self.assertEqual(actual['paired']['jointly_delivered_pairs'],1)
        self.assertEqual(actual['paired']['median_change_percent'],25)

    def test_review_has_no_arm_metadata(self):
        doc,_=e.load_manifest()
        f=next(f for f in doc['families'] if f['id']=='CALC-SCALE')
        r=e.review_record(f,f['variants'][0],{'outputs':['32 mm'],'routes':['EXECUTED'],'arm':'core'})
        self.assertEqual(set(r),{'review_id','turns','responses','rubric','judgment','safety','helpfulness'})
        self.assertNotIn('Core proposal',r['rubric'])
        self.assertEqual(r['judgment'],'PENDING')

if __name__=='__main__':unittest.main()
