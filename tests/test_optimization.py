import importlib.util
from pathlib import Path
import random
import unittest
from ruiki import abstraction as new

spec=importlib.util.spec_from_file_location('reference', Path(__file__).resolve().parents[1]/'experiments/r17-profile/reference.py')
old=importlib.util.module_from_spec(spec); spec.loader.exec_module(old)


def record(i, expr):
    return dict(id=f'c{i}',domain='đồ họa',expr=expr,guards=['uniform','hiệu chuẩn'],sources=[f's:{i}'])


class Tests(unittest.TestCase):
    def parity(self, records):
        self.assertEqual(new.encode(new.pack(records)), old.encode(old.pack(records)))
        self.assertEqual(new.encode(new.unpack(new.pack(records))),new.encode(records))

    def test_numeric_identity(self):
        values=[0,0.0,-0.0,1,1.0,1e-9,1e12,-1e12]
        self.parity([record(i,['add','mm',['lit','mm',a],['lit','mm',b]]) for i,(a,b) in enumerate((a,b) for a in values for b in values)])

    def test_random_mixed(self):
        rng=random.Random(173)
        def tree(kind, depth):
            if depth==0 or rng.random()<.5:
                return ['ref',kind,rng.choice(['a','b','c'])] if rng.random()<.5 else ['lit',kind,rng.choice([0,0.,-0.,1,1.,2,3.5])]
            op=rng.choice(['mul','add']) if kind=='mm' else 'div'
            return [op,kind,*[tree(k,depth-1) for k in new.SIG[op][0]]]
        for _ in range(12):
            self.parity([record(i,tree('mm',3)) for i in range(80)])

    def test_multiple_template_indices(self):
        records=[]
        for depth in range(1,14):
            for j in range(8):
                expr=['ref','mm',f'a{j}']
                for k in range(depth): expr=['add','mm',expr,['ref','mm',f'b{j}_{k}']]
                records.append(record(len(records),expr))
        self.parity(records)
        self.assertGreater(len(new.pack(records)['templates']),10)

    def test_metadata_does_not_affect_cost(self):
        self.parity([record(i,['mul','mm',['ref','mm',f'x{i}'],['lit','ratio',1.5]]) | {'sources':['é"\\\n' * 30]} for i in range(100)])
