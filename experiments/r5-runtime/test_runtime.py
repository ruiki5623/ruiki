import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from runtime import Runtime, Value as V

PLAN=[dict(id='out',op='scale',args=['length','factor'])]
INPUTS={'length':V('mm',12),'factor':V('ratio',2)}
GUARDS={'uniform':True}
CASES=[(INPUTS,GUARDS,{'out':V('mm',24)})]

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.path=Path(self.tmp.name)/'db'
        self.r=Runtime(self.path)
        for sid in ('a','b'):
            self.r.publish(sid,sid,1,'support')
            self.r.link('c',sid,1,'support','support')
    def tearDown(self): self.r.db.close(); self.tmp.cleanup()
    def stage(self,rev=1,sid='scale',dep=None,plan=PLAN): self.r.stage_plan(sid,rev,'c',plan,dep)
    def promote(self,rev=1,epoch=0,sid='scale'): self.r.promote(sid,rev,epoch,True,CASES)
    def ready(self): self.stage(); self.promote()
    def run_skill(self,sid='scale'): return self.r.run(sid,INPUTS,GUARDS)
    def test_run(self): self.ready(); self.assertEqual(self.run_skill(),CASES[0][2])
    def test_unapproved(self):
        self.stage()
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.run_skill()
    def test_oracle_required(self):
        self.stage()
        with self.assertRaisesRegex(ValueError,'ORACLE_REQUIRED'): self.r.promote('scale',1,0,True)
    def test_oracle_failure(self):
        self.stage()
        with self.assertRaisesRegex(ValueError,'ORACLE_FAILED'): self.r.promote('scale',1,0,True,[(INPUTS,GUARDS,{'out':V('mm',12)})])
    def test_staged_older(self):
        self.stage(1); self.stage(2); self.promote(2)
        with self.assertRaisesRegex(ValueError,'NON_MONOTONIC'): self.promote(1,1)
    def test_rollback(self):
        self.ready(); self.stage(2); self.promote(2,1)
        self.r.rollback('scale',1,2,True)
        self.assertEqual(self.run_skill(),CASES[0][2])
        with self.assertRaisesRegex(ValueError,'NON_MONOTONIC'): self.promote(2,3)
    def test_contradiction_withdrawn(self):
        self.ready(); self.r.publish('x','x',1,'counter'); self.r.link('c','x',1,'contradict','counter')
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.run_skill()
        self.r.publish('x','x',2,'withdrawn',False)
        self.assertEqual(self.r.assess('c'),'supported')
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.run_skill()
        self.stage(2); self.promote(2,1); self.assertEqual(self.run_skill(),CASES[0][2])
    def test_source_revision(self):
        self.ready(); self.r.publish('a','a',2,'support'); self.r.link('c','a',2,'support','support')
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.run_skill()
    def test_dependency(self):
        self.ready(); self.stage(sid='child',dep=('scale',1)); self.promote(sid='child')
        self.stage(2); self.promote(2,1)
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.run_skill('child')
        self.r.rollback('scale',1,2,True); self.assertEqual(self.run_skill('child'),CASES[0][2])
    def test_reopen(self):
        self.ready(); self.r.publish('a','a',2,'new'); self.r.db.close(); self.r=Runtime(self.path)
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.run_skill()
    def test_duplicate_link(self):
        self.ready(); self.r.link('c','a',1,'support','support'); self.assertEqual(self.run_skill(),CASES[0][2])
    def test_tamper(self):
        self.ready(); self.r.db.execute("UPDATE plan SET body='[]'")
        with self.assertRaisesRegex(ValueError,'PLAN_INTEGRITY'): self.run_skill()
    def test_guard(self):
        self.ready()
        with self.assertRaisesRegex(ValueError,'GUARD'): self.r.run('scale',INPUTS,{})
    def test_bad_operator(self):
        self.stage(plan=[dict(id='out',op='shell',args=[])])
        with self.assertRaisesRegex(ValueError,'OP'): self.promote()
    def test_stale_approval(self):
        self.ready(); self.stage(2)
        with self.assertRaisesRegex(ValueError,'STALE_EPOCH'): self.promote(2,0)
    def test_no_approval(self):
        self.stage()
        with self.assertRaisesRegex(ValueError,'APPROVAL'): self.r.promote('scale',1,0,False,CASES)

if __name__=='__main__': unittest.main()
