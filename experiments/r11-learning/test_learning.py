import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from learning import LearningRuntime, Value, induce, dispatch_goal

TRACE=[({'length':['mm',12],'factor':['ratio',2]}, {'uniform':True}, {'out':['mm',24]})]
RPM=[({'frequency':['hz',10],'pulses':['ppr',2]}, {'tachometer':True}, {'out':['rpm',300]})]
INPUTS={'length':Value('mm',7),'factor':Value('ratio',3),'frequency':Value('hz',10),'pulses':Value('ppr',2)}
GUARDS={'uniform':True,'tachometer':True}

class Selector:
    def __init__(self,index=0): self.index=index; self.calls=[]
    def select(self,task,descriptions): self.calls.append(descriptions); return self.index

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.path=Path(self.tmp.name)/'db'; self.r=LearningRuntime(self.path)
        for s in ('a','b'):
            self.r.publish(s,s,1,'support'); self.r.link('c',s,1,'support','support')
    def tearDown(self): self.r.db.close(); self.tmp.cleanup()
    def propose(self): return self.r.propose('scale','c',TRACE,'engineering scale')
    def ready(self,epoch=0):
        good,bad=self.propose(); self.r.inspect('scale',good); self.r.inspect('scale',bad); self.r.promote('scale',good,epoch,True); return good,bad
    def test_ambiguity(self): self.assertEqual(len(induce('scale',TRACE)),2)
    def test_quarantine(self):
        good,bad=self.propose(); self.assertEqual(self.r.inspect('scale',good),'verified'); self.assertEqual(self.r.inspect('scale',bad),'quarantined')
        with self.assertRaisesRegex(ValueError,'NOT_VERIFIED'): self.r.promote('scale',bad,0,True)
    def test_hidden(self):
        good,_=self.propose(); self.r.inspect('scale',good); self.assertEqual(self.r.search('engineering','engineering'),[])
    def test_approval(self):
        good,_=self.propose(); self.r.inspect('scale',good)
        with self.assertRaisesRegex(ValueError,'APPROVAL'): self.r.promote('scale',good,0,False)
    def test_run(self):
        self.ready(); self.assertEqual(self.r.run('scale',INPUTS,GUARDS)['out'],Value('mm',21))
    def test_regression(self):
        old,_=self.ready(); good,bad=self.propose(); self.r.inspect('scale',bad)
        with self.assertRaisesRegex(ValueError,'NOT_VERIFIED'): self.r.promote('scale',bad,1,True)
        self.assertEqual(self.r.search('engineering','engineering')[0].rev,old)
    def test_stale_epoch(self):
        a,_=self.propose(); b,_=self.propose(); self.r.inspect('scale',a); self.r.inspect('scale',b); self.r.promote('scale',a,0,True)
        with self.assertRaisesRegex(ValueError,'STALE_EPOCH'): self.r.promote('scale',b,1,True)
    def test_evidence(self):
        good,_=self.propose(); self.r.inspect('scale',good); self.r.publish('a','a',2,'changed')
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.r.promote('scale',good,0,True)
        self.assertEqual(self.r.db.execute('SELECT count(*) FROM approval').fetchone()[0],0)
        self.assertEqual(self.r.db.execute('SELECT state FROM learning WHERE rev=?',(good,)).fetchone(),('verified',))
    def test_rollback(self):
        old,_=self.ready(); new,_=self.ready(1); self.r.rollback('scale',old,2,True)
        self.assertEqual(self.r.search('engineering','engineering')[0].rev,old)
        self.assertNotEqual(old,new)
    def test_persistence(self):
        _,bad=self.ready(); self.r.db.close(); self.r=LearningRuntime(self.path)
        self.assertEqual(self.r.db.execute('SELECT state FROM learning WHERE rev=?',(bad,)).fetchone(),('quarantined',))
        self.assertEqual(len(self.r.search('engineering','engineering')),1)
    def test_goal_filter(self):
        self.ready(); rev=self.r.propose('rpm','c',RPM,'engineering rpm')[0]; self.r.inspect('rpm',rev); self.r.promote('rpm',rev,0,True)
        s=Selector(); self.assertEqual(dispatch_goal(self.r,s,'scale','scale',INPUTS,GUARDS)['out'],Value('mm',21))
        self.assertEqual(s.calls,[['engineering scale']])
    def test_goal_guard(self):
        self.ready(); s=Selector()
        with self.assertRaisesRegex(ValueError,'GUARD'): dispatch_goal(self.r,s,'scale','scale',INPUTS,{'uniform':False,'tachometer':True})
        self.assertEqual(s.calls,[])
    def test_unknown_goal(self):
        self.ready(); s=Selector(); self.assertIsNone(dispatch_goal(self.r,s,'poem','translate',INPUTS,GUARDS)); self.assertEqual(s.calls,[])
    def test_receipt_tamper(self):
        self.ready(); self.r.db.execute("UPDATE learning SET trace_hash='fake'")
        with self.assertRaisesRegex(ValueError,'RECEIPT_INTEGRITY'): self.r.search('engineering','engineering')
    def test_no_match(self):
        self.assertEqual(self.r.propose('scale','c',[(TRACE[0][0],TRACE[0][1],{'out':['mm',999]})],'engineering scale'),[])

if __name__=='__main__': unittest.main()
