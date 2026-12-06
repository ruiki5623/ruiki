import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from ruiki import Core, Value
from ruiki.chat import seed, ExactSelector, execute_confirmed


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.r=Core(Path(self.tmp.name)/'db'); seed(self.r)
    def tearDown(self): self.r.close(); self.tmp.cleanup()
    def scale(self, selector=None, guards=None):
        return self.r.task('scale','scale',{'length':Value('mm',7),'factor':Value('ratio',3)}, {'uniform':True} if guards is None else guards,selector)
    def test_parity(self):
        for i in range(1,51):
            for goal,values,guards in [('scale',{'length':Value('mm',i),'factor':Value('ratio',1.5)},{'uniform':True}),('rpm',{'frequency':Value('hz',i),'pulses':Value('ppr',2)},{'tachometer':True})]:
                self.assertEqual(self.r.task(goal,goal,values,guards),self.r.task(goal,goal,values,guards,ExactSelector()))
    def test_no_search(self):
        with patch.object(self.r,'search',side_effect=AssertionError('FTS called')):
            self.assertEqual(self.scale()['out'],Value('mm',21))
            self.assertEqual(execute_confirmed(self.r,{'goal':'scale','inputs':{'length':7,'factor':3}},True)['out'],Value('mm',21))
    def test_guard(self):
        for guards in ({},{'uniform':False},{'uniform':1}):
            with self.subTest(guards=guards), self.assertRaises(ValueError): self.scale(guards=guards)
    def test_stale(self):
        self.r.publish('scalea','scalea',2,'changed')
        self.assertIsNone(self.scale()); self.assertIsNone(self.scale(ExactSelector()))
    def test_trace_integrity(self):
        self.r.db.execute("UPDATE proposal_batch SET trace='[]' WHERE id='scale'")
        with self.assertRaisesRegex(ValueError,'TRACE_INTEGRITY'): self.scale()
    def test_plan_integrity(self):
        self.r.db.execute("UPDATE plan SET body='[]' WHERE id='scale'")
        with self.assertRaisesRegex(ValueError,'PLAN_INTEGRITY'): self.scale()
    def test_no_head(self):
        self.r.db.execute("DELETE FROM skill_head WHERE id='scale'");self.assertIsNone(self.scale())
    def test_description_not_authority(self):
        self.r.db.execute("UPDATE catalog SET description='custom' WHERE id='scale'")
        self.assertEqual(self.scale()['out'],Value('mm',21))
    def test_wrong_domain(self):
        self.r.db.execute("UPDATE catalog SET domain='other' WHERE id='scale'");self.assertIsNone(self.scale())
    def test_unknown(self):
        self.assertIsNone(self.r.task('unknown','unknown',{},{}))
