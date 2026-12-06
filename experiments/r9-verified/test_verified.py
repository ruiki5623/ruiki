import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from verified import VerifiedRuntime, Value
from cli import demo

PLAN=[dict(id='out',op='scale',args=['length','factor'])]
INPUTS={'length':Value('mm',12),'factor':Value('ratio',2)}

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.path=Path(self.tmp.name)/'db'; self.r=VerifiedRuntime(self.path)
        for s in ('a','b'):
            self.r.publish(s,s,1,'support'); self.r.link('c',s,1,'support','support')
    def tearDown(self): self.r.db.close(); self.tmp.cleanup()
    def stage(self,rev=1,plan=PLAN,sid='scale'):
        self.r.stage_plan(sid,rev,'c',plan); self.r.catalog_skill(sid,rev,'cad','scale')
    def ready(self,rev=1,epoch=0): self.stage(rev); self.r.promote('scale',rev,epoch,True)
    def test_receipt(self):
        self.ready(); self.assertEqual(self.r.run('scale',INPUTS,{'uniform':True})['out'].number,24)
        self.assertEqual(self.r.db.execute('SELECT count(*) FROM oracle_receipt').fetchone()[0],1)
    def test_wrong_candidate(self):
        self.stage(plan=[dict(id='out',op='add_length',args=['length','length'])])
        with self.assertRaisesRegex(ValueError,'ORACLE_FAILED'): self.r.promote('scale',1,0,True)
        for table in ('oracle_receipt','approval','skill_head'):
            self.assertEqual(self.r.db.execute('SELECT count(*) FROM '+table).fetchone()[0],0)
    def test_unknown_contract(self):
        self.stage(sid='other')
        with self.assertRaisesRegex(ValueError,'UNKNOWN_CONTRACT'): self.r.promote('other',1,0,True)
    def test_no_caller_cases(self):
        self.stage()
        with self.assertRaises(TypeError): self.r.promote('scale',1,0,True,[])
    def test_no_approval(self):
        self.stage()
        with self.assertRaisesRegex(ValueError,'APPROVAL'): self.r.promote('scale',1,0,False)
    def test_missing_receipt(self):
        self.ready(); self.r.db.execute('DELETE FROM oracle_receipt')
        self.assertEqual(self.r.search('scale','cad'),[])
    def test_tamper(self):
        self.ready(); self.r.db.execute("UPDATE oracle_receipt SET body='{}'")
        with self.assertRaisesRegex(ValueError,'RECEIPT_INTEGRITY'): self.r.search('scale','cad')
    def test_reopen(self):
        self.ready(); self.r.db.close(); self.r=VerifiedRuntime(self.path)
        self.assertEqual(len(self.r.search('scale','cad')),1)
    def test_evidence(self):
        self.ready(); self.r.publish('a','a',2,'changed')
        self.assertEqual(self.r.search('scale','cad'),[])
    def test_rollback(self):
        self.ready(); self.ready(2,1); self.r.rollback('scale',1,2,True)
        self.assertEqual(self.r.search('scale','cad')[0].rev,1)
    def test_rollback_missing_receipt(self):
        self.ready(); self.ready(2,1); self.r.db.execute('DELETE FROM oracle_receipt WHERE rev=1')
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.r.rollback('scale',1,2,True)
    def test_rpm(self):
        self.stage(sid='rpm',plan=[dict(id='out',op='rpm',args=['frequency','pulses'])]); self.r.promote('rpm',1,0,True)
        self.assertEqual(self.r.run('rpm',{'frequency':Value('hz',10),'pulses':Value('ppr',2)},{'tachometer':True})['out'].number,300)
    def test_demo(self):
        result=demo(); self.assertTrue(result['correct']); self.assertEqual(result['mode'],'deterministic_mock')
        self.assertIsNone(result['token_usage'])

if __name__=='__main__': unittest.main()
