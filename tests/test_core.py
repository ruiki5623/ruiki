import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from ruiki import Core, Value
from ruiki.__main__ import demo, DemoSelector

TRACE=[({'length':['mm',12],'factor':['ratio',2]},{'uniform':True},{'out':['mm',24]})]
RPM=[({'frequency':['hz',10],'pulses':['ppr',2]},{'tachometer':True},{'out':['rpm',300]})]


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.path=Path(self.tmp.name)/'db'; self.r=Core(self.path)
        for s in ('a','b'):
            self.r.publish(s,s,1,'support'); self.r.link('c',s,1,'support','support')
    def tearDown(self): self.r.close(); self.tmp.cleanup()
    def propose(self): return self.r.propose('scale','c',TRACE,'engineering scale')
    def ready(self):
        good,bad=self.propose(); self.r.inspect('scale',good); self.r.inspect('scale',bad); self.r.promote('scale',good,0,True)
        return good,bad
    def task(self): return self.r.task('scale','scale',{'length':Value('mm',7),'factor':Value('ratio',3)},{'uniform':True},DemoSelector())
    def test_demo(self): self.assertEqual(demo()['result']['out']['number'],21)
    def test_duplicate(self):
        a=self.propose(); self.assertEqual(self.propose(),a)
        self.assertEqual(self.r.db.execute('SELECT count(*) FROM learning').fetchone()[0],2)
    def test_duplicate_restart(self):
        a=self.propose(); self.r.close(); self.r=Core(self.path); self.assertEqual(self.propose(),a)
    def test_trace_integrity(self):
        self.ready(); self.r.db.execute("UPDATE proposal_batch SET trace='[]'")
        with self.assertRaisesRegex(ValueError,'TRACE_INTEGRITY'): self.task()
    def test_quota_atomic(self):
        with patch('ruiki.core.MAX_CANDIDATES',1):
            with self.assertRaisesRegex(ValueError,'CANDIDATE_QUOTA'): self.propose()
        self.assertEqual(self.r.db.execute('SELECT count(*) FROM skill').fetchone()[0],0)
    def test_schema_reject_legacy(self):
        p=Path(self.tmp.name)/'legacy'; c=sqlite3.connect(p); c.execute('CREATE TABLE legacy(x)'); c.close(); old=p.read_bytes()
        with self.assertRaisesRegex(ValueError,'MIGRATION_REQUIRED'): Core(p)
        self.assertEqual(p.read_bytes(),old)
    def test_schema_reject_future(self):
        self.r.db.execute('PRAGMA user_version=2')
        with self.assertRaisesRegex(ValueError,'MIGRATION_REQUIRED'): Core(self.path)
    def test_contract(self):
        self.ready(); rev=self.r.propose('rpm','c',RPM,'engineering rpm')[0]; self.r.inspect('rpm',rev); self.r.promote('rpm',rev,0,True)
        self.assertEqual(self.task()['out'],Value('mm',21))
        self.assertEqual(self.r.task('rpm','rpm',{'frequency':Value('hz',10),'pulses':Value('ppr',2)},{'tachometer':True},DemoSelector())['out'],Value('rpm',300))
    def test_extra_input(self):
        self.ready()
        with self.assertRaisesRegex(ValueError,'TASK_INPUTS'): self.r.task('scale','scale',{'length':Value('mm',7),'factor':Value('ratio',3),'frequency':Value('hz',10)},{'uniform':True},DemoSelector())
    def test_trace_guard(self):
        with self.assertRaisesRegex(ValueError,'TRACE'): self.r.propose('scale','c',[(TRACE[0][0],{'uniform':1},TRACE[0][2])],'engineering scale')
    def test_evidence(self):
        self.ready(); self.r.publish('a','a',2,'changed'); self.assertIsNone(self.task())
    def test_restart_approved(self):
        self.ready(); self.r.close(); self.r=Core(self.path); self.assertEqual(self.task()['out'],Value('mm',21))
    def test_unknown_goal(self): self.assertIsNone(self.r.task('translate','translate',{}, {},DemoSelector()))
    def test_epoch_new_batch(self):
        first,_=self.ready(); self.assertGreater(self.propose()[0],first)
    def test_guard(self):
        self.ready()
        with self.assertRaisesRegex(ValueError,'GUARD'): self.r.task('scale','scale',{'length':Value('mm',7),'factor':Value('ratio',3)},{'uniform':False},DemoSelector())
