import importlib.util
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
from ruiki import Core
from ruiki.chat import seed

spec=importlib.util.spec_from_file_location('r18',Path(__file__).resolve().parents[1]/'benchmarks/r18.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)

class RouterFixture:
    def __init__(self,proposal): self.proposal=proposal;self.calls=0
    def route(self,task):
        self.calls+=1
        return {'proposal':self.proposal,'usage':None}

class Tests(unittest.TestCase):
    def test_command(self):
        s=b.run('command')['score'];self.assertEqual((s['correct'],s['positive_correct'],s['false_accepts']),(14,4,0))
    def test_abstain(self):
        s=b.run('abstain')['score'];self.assertEqual((s['correct'],s['positive_correct']),(10,0))
    def test_coverage(self):
        with self.assertRaisesRegex(ValueError,'COVERAGE'): b.score([],b.load(b.ORACLE))
    def test_duplicate(self):
        rows=b.run('abstain')['rows'];rows.append(rows[0])
        with self.assertRaisesRegex(ValueError,'COVERAGE'):b.score(rows,b.load(b.ORACLE))
    def test_false_accept(self):
        rows=b.run('abstain')['rows'];rows[10]['result']={'status':'ok','goal':'scale','kind':'mm','number':24}
        self.assertEqual(b.score(rows,b.load(b.ORACLE))['false_accepts'],1)
    def test_invalid_numeric(self):
        rows=b.run('command')['rows'];rows[0]['result']['number']=True
        with self.assertRaisesRegex(ValueError,'RESULT'):b.score(rows,b.load(b.ORACLE))
    def test_wrong_goal(self):
        rows=b.run('command')['rows'];rows[0]['result']['goal']='rpm'
        self.assertEqual(b.score(rows,b.load(b.ORACLE))['positive_correct'],3)
    def test_router_boundary(self):
        tasks=b.load(b.TASKS);router=RouterFixture({'goal':'scale','inputs':{'length':18,'factor':2.5}})
        with TemporaryDirectory() as d:
            r=Core(Path(d)/'test.db')
            try:
                seed(r)
                self.assertEqual(b.evaluate(tasks[4],r,router)['result']['number'],45)
                self.assertEqual(b.evaluate(tasks[12],r,router)['result'],{'status':'abstain'})
                self.assertEqual(router.calls,2)
            finally:r.close()
