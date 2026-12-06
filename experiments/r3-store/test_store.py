import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from store import Store

class R3(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.path=Path(self.tmp.name)/'r3.db'; self.s=Store(self.path)
        for sid,origin in [('a','g1'),('b','g2'),('mirror','g1')]:
            self.s.publish(sid,origin,1,'positive'); self.s.link('c',sid,1,'support','positive')
        self.s.stage('base',1,'double','c'); self.s.promote('base',1,0,True)
        self.s.stage('child',1,'pipeline','c',('base',1)); self.s.promote('child',1,0,True)
        self.s.stage('grand',1,'pipeline','c',('child',1)); self.s.promote('grand',1,0,True)
    def tearDown(self): self.s.db.close(); self.tmp.cleanup()
    def blocked(self,sid):
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.s.run(sid,5)
    def test_composition(self): self.assertEqual(self.s.run('grand',5),12)
    def test_update(self):
        self.s.publish('b','g2',2,'new'); self.assertEqual(self.s.assess('c'),'partial'); self.blocked('grand')
    def test_revoke(self):
        self.s.publish('b','g2',2,'revoked',False); self.blocked('base')
    def test_contradiction(self):
        self.s.publish('z','g3',1,'negative'); self.s.link('c','z',1,'contradict','negative')
        self.assertEqual(self.s.assess('c'),'contested'); self.blocked('grand')
    def test_same_group(self):
        self.s.link('d','a',1,'support','positive'); self.s.link('d','mirror',1,'support','positive')
        self.assertEqual(self.s.assess('d'),'partial')
        with self.assertRaisesRegex(ValueError,'CLAIM'): self.s.stage('bad',1,'double','d')
    def test_history(self):
        self.s.publish('b','g2',2,'new'); self.assertEqual(self.s.db.execute("SELECT count(*) FROM source_rev WHERE id='b'").fetchone()[0],2)
        self.s.db.close(); self.s=Store(self.path); self.blocked('grand')
    def test_changed_supported_evidence(self):
        self.s.publish('z','g3',1,'positive'); self.s.link('c','z',1,'support','positive')
        self.assertEqual(self.s.assess('c'),'supported'); self.blocked('base')
    def test_staged_stale(self):
        self.s.stage('new',1,'double','c'); self.s.publish('b','g2',2,'new')
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.s.promote('new',1,0,True)
        self.assertEqual(self.s.db.execute("SELECT count(*) FROM approval WHERE id='new'").fetchone()[0],0)
    def test_approval(self):
        self.s.stage('new',1,'double','c')
        with self.assertRaisesRegex(ValueError,'APPROVAL'): self.s.promote('new',1,0,False)
        self.blocked('new')
    def test_dependency_pin_rollback(self):
        self.s.stage('base',2,'increment','c'); self.s.promote('base',2,1,True)
        self.assertEqual(self.s.run('base',5),6); self.blocked('grand')
        self.s.rollback('base',1,2,True); self.assertEqual(self.s.run('grand',5),12)
        self.assertEqual(self.s._epoch('base'),3)
        with self.assertRaisesRegex(ValueError,'ALREADY_APPROVED'): self.s.promote('base',2,3,True)
    def test_stale_rollback(self):
        self.s.stage('base',2,'increment','c'); self.s.promote('base',2,1,True)
        with self.assertRaisesRegex(ValueError,'STALE_EPOCH'): self.s.rollback('base',1,1,True)
        self.assertEqual(self.s.run('base',5),6)
    def test_block_rollback_on_changed_evidence(self):
        self.s.stage('base',2,'increment','c'); self.s.promote('base',2,1,True)
        self.s.publish('b','g2',2,'new')
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.s.rollback('base',1,2,True)
    def test_rebuild(self):
        self.s.publish('b','g2',2,'positive again'); self.s.link('c','b',2,'support','positive again')
        self.s.stage('base',2,'double','c'); self.s.promote('base',2,1,True)
        self.assertEqual(self.s.run('base',5),10); self.blocked('grand')
    def test_tamper(self):
        self.s.db.execute("UPDATE source_rev SET body='tampered' WHERE id='a'")
        with self.assertRaisesRegex(ValueError,'INTEGRITY'): self.s.run('base',5)
    def test_duplicate(self):
        self.s.link('c','a',1,'support','positive'); self.assertEqual(self.s.run('grand',5),12)
    def test_input(self):
        for v in (True,1.5,10**10):
            with self.assertRaisesRegex(ValueError,'INPUT'): self.s.run('base',v)

if __name__=='__main__': unittest.main(verbosity=2)
