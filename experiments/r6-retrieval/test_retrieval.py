import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import replace
from retrieval import SearchRuntime, Value as V, match_query

PLAN=[dict(id='total',op='add_length',args=['scaled','extra']),dict(id='scaled',op='scale',args=['target','factor']),dict(id='factor',op='ratio',args=['new','old'])]
INPUTS=dict(new=V('mm',10),old=V('mm',5),target=V('mm',12),extra=V('mm',3))
GUARDS=dict(calibrated=True,uniform=True)
EXPECTED=dict(factor=V('ratio',2),scaled=V('mm',24),total=V('mm',27))
CASES=[(INPUTS,GUARDS,EXPECTED)]

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.path=Path(self.tmp.name)/'db'; self.r=SearchRuntime(self.path)
        for s in ('a','b','d','e'):
            self.r.publish(s,s,1,'support'); self.r.link('cad' if s in ('a','b') else 'photo',s,1,'support','support')
    def tearDown(self): self.r.db.close(); self.tmp.cleanup()
    def stage(self,sid='scale',rev=1,domain='cad',description='tỉ lệ kích thước scale model',claim='cad'):
        self.r.stage_plan(sid,rev,claim,PLAN); self.r.catalog_skill(sid,rev,domain,description)
    def ready(self,sid='scale',rev=1,epoch=0,**kw):
        self.stage(sid,rev,**kw); self.r.promote(sid,rev,epoch,True,CASES)
    def hit(self): return self.r.search('scale model','cad')[0]
    def test_multinode(self):
        self.ready(); self.assertEqual(self.r.invoke(self.hit(),INPUTS,GUARDS),EXPECTED)
    def test_numeric(self):
        self.ready(); hit=self.hit()
        for i in range(1,51):
            vals={**INPUTS,'new':V('mm',i),'target':V('mm',3*i)}
            self.assertAlmostEqual(self.r.invoke(hit,vals,GUARDS)['total'].number,3*i*i/5+3)
    def test_vietnamese(self):
        self.ready(); self.assertEqual(self.r.search('ti le','cad')[0].id,'scale')
    def test_domain(self):
        self.ready(); self.ready('camera',domain='photo',claim='photo')
        self.assertEqual([x.id for x in self.r.search('scale model','photo')],['camera'])
    def test_staged_hidden(self):
        self.stage(); self.assertEqual(self.r.search('scale','cad'),[])
    def test_update(self):
        self.ready(); hit=self.hit(); self.ready(rev=2,epoch=1)
        self.assertEqual(self.hit().rev,2)
        with self.assertRaisesRegex(ValueError,'STALE_HIT'): self.r.invoke(hit,INPUTS,GUARDS)
    def test_rollback_epoch(self):
        self.ready(); hit=self.hit(); self.ready(rev=2,epoch=1); self.r.rollback('scale',1,2,True)
        self.assertEqual(self.hit().rev,1)
        with self.assertRaisesRegex(ValueError,'STALE_HIT'): self.r.invoke(hit,INPUTS,GUARDS)
    def test_contradiction(self):
        self.ready(); hit=self.hit(); self.r.publish('x','x',1,'counter'); self.r.link('cad','x',1,'contradict','counter')
        self.assertEqual(self.r.search('scale','cad'),[])
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.r.invoke(hit,INPUTS,GUARDS)
    def test_other_claim(self):
        self.ready(); self.ready('camera',domain='photo',claim='photo'); self.r.publish('a','a',2,'changed')
        self.assertEqual(len(self.r.search('scale','photo')),1)
    def test_guard(self):
        self.ready()
        with self.assertRaisesRegex(ValueError,'GUARD'): self.r.invoke(self.hit(),INPUTS,{})
    def test_hash(self):
        self.ready(); hit=self.hit()
        with self.assertRaisesRegex(ValueError,'PLAN_CHANGED'): self.r.invoke(replace(hit,plan_hash='fake'),INPUTS,GUARDS)
    def test_tampered_fallback(self):
        self.ready(); self.ready(rev=2,epoch=1); self.r.db.execute("UPDATE plan SET body='[]' WHERE rev=1")
        with self.assertRaisesRegex(ValueError,'PLAN_INTEGRITY'): self.r.rollback('scale',1,2,True)
        self.assertEqual(self.hit().rev,2)
    def test_immutable_metadata(self):
        self.ready()
        with self.assertRaisesRegex(ValueError,'IMMUTABLE'): self.r.catalog_skill('scale',1,'cad','new')
    def test_literal_query(self):
        self.ready(); self.assertEqual(self.r.search('scale OR unknown','cad'),[])
        self.assertEqual(match_query('"scale" *'), '"scale"')
    def test_bad_query(self):
        for q in ('','***','x '*17,'x'*257):
            with self.assertRaisesRegex(ValueError,'QUERY'): self.r.search(q,'cad')
    def test_limit(self):
        for i in range(10): self.ready('s'+str(i))
        self.assertEqual(len(self.r.search('scale','cad',8)),8)
        with self.assertRaisesRegex(ValueError,'SEARCH'): self.r.search('scale','cad',9)
    def test_reopen(self):
        self.ready(); hit=self.hit(); self.r.db.close(); self.r=SearchRuntime(self.path)
        self.assertEqual(self.r.invoke(hit,INPUTS,GUARDS),EXPECTED)

if __name__=='__main__': unittest.main()
