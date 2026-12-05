import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from core import Core

class R2(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.path=Path(self.tmp.name)/'ledger.db'
        self.c=Core(self.path)
        self.c.update_source('a',1,'initial')
        self.c.update_source('b',1,'independent')
        self.c.add_skill('base','double',[('a',1)])
        self.c.promote('base',True)
        self.c.add_skill('child','pipeline',[],['base'])
        self.c.promote('child',True)
        self.c.add_skill('grand','pipeline',[],['child'])
        self.c.promote('grand',True)
        self.c.add_skill('other','increment',[('b',1)])
        self.c.promote('other',True)
    def tearDown(self):
        self.c.db.close(); self.tmp.cleanup()
    def test_initial(self): self.assertEqual(self.c.run('grand',5),12)
    def test_transitive(self):
        self.c.update_source('a',2,'corrected')
        for s in ('base','child','grand'):
            with self.assertRaisesRegex(ValueError,'BLOCKED'): self.c.run(s,5)
        self.assertEqual(self.c.run('other',5),6)
    def test_restart(self):
        self.c.update_source('a',2,'corrected'); self.c.db.close(); self.c=Core(self.path)
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.c.run('grand',5)
    def test_revoke(self):
        self.c.update_source('a',2,'revoked',False)
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.c.run('child',5)
    def test_stale_stage(self):
        self.c.add_skill('candidate','double',[('a',1)])
        self.c.update_source('a',2,'new')
        with self.assertRaisesRegex(ValueError,'NOT_STAGED'): self.c.promote('candidate',True)
    def test_wrong_pin(self):
        self.c.add_skill('candidate','double',[('a',9)])
        with self.assertRaisesRegex(ValueError,'STALE_EVIDENCE'): self.c.promote('candidate',True)
        self.assertEqual(self.c.db.execute("SELECT status FROM skills WHERE id='candidate'").fetchone()[0],'staged')
    def test_stale_revision(self):
        with self.assertRaisesRegex(ValueError,'STALE_REVISION'): self.c.update_source('a',1,'changed')
        self.assertEqual(self.c.run('grand',5),12)
    def test_no_approval(self):
        self.c.add_skill('candidate','double',[('a',1)])
        with self.assertRaisesRegex(ValueError,'APPROVAL'): self.c.promote('candidate',False)
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.c.run('candidate',5)
    def test_rebuild(self):
        self.c.update_source('a',2,'new')
        self.c.add_skill('base2','double',[('a',2)]); self.c.promote('base2',True)
        self.c.add_skill('child2','pipeline',[],['base2']); self.c.promote('child2',True)
        self.assertEqual(self.c.run('child2',5),11)
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.c.run('child',5)
    def test_read_gate(self):
        self.c.db.execute("UPDATE sources SET rev=2 WHERE id='a'")
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.c.run('grand',5)
    def test_invalid_op(self):
        with self.assertRaisesRegex(ValueError,'OP'): self.c.add_skill('x','shell',[('a',1)])
    def test_type(self):
        with self.assertRaisesRegex(ValueError,'TYPE'): self.c.run('base',True)

if __name__=='__main__': unittest.main(verbosity=2)
