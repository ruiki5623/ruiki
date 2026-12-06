import unittest
from kernel import Value as V, run

def node(id,op,*args): return dict(id=id,op=op,args=list(args))

class KernelTests(unittest.TestCase):
    def setUp(self):
        self.p=[node('total','add_length','scaled','extra'),node('scaled','scale','target','factor'),node('factor','ratio','new','old')]
        self.i=dict(new=V('mm',10),old=V('mm',5),target=V('mm',12),extra=V('mm',3))
        self.g=dict(calibrated=True,uniform=True)
    def test_composition(self):
        for i in range(1,101):
            vals={**self.i,'new':V('mm',i),'target':V('mm',2*i)}
            self.assertAlmostEqual(run(self.p,vals,self.g)['total'].number,2*i*i/5+3)
    def test_rpm(self):
        for i in range(100):
            self.assertAlmostEqual(run([node('r','rpm','f','p')],{'f':V('hz',i),'p':V('ppr',3)},{'tachometer':True})['r'].number,20*i)
    def test_type(self):
        with self.assertRaisesRegex(ValueError,'TYPE'): run(self.p,{**self.i,'target':V('hz',12)},self.g)
    def test_guard(self):
        with self.assertRaisesRegex(ValueError,'GUARD'): run(self.p,self.i,{'calibrated':True,'uniform':1})
    def test_missing(self):
        with self.assertRaisesRegex(ValueError,'MISSING'): run(self.p,{k:v for k,v in self.i.items() if k!='extra'},self.g)
    def test_budget(self):
        with self.assertRaisesRegex(ValueError,'BUDGET'): run(self.p,self.i,self.g,2)
    def test_cycle(self):
        with self.assertRaisesRegex(ValueError,'CYCLE'): run([node('a','add_length','b','extra'),node('b','add_length','a','extra')],self.i,self.g)
    def test_unknown_op(self):
        with self.assertRaisesRegex(ValueError,'OP'): run([node('x','shell')],{}, {})
    def test_schema(self):
        with self.assertRaisesRegex(ValueError,'SCHEMA'): run([{**self.p[0],'effect':'write'}],self.i,self.g)
    def test_zero(self):
        with self.assertRaisesRegex(ValueError,'RANGE'): run(self.p,{**self.i,'old':V('mm',0)},self.g)
    def test_nonfinite(self):
        with self.assertRaisesRegex(ValueError,'VALUE'): run(self.p,{**self.i,'old':V('mm',float('nan'))},self.g)
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,'ID'): run(self.p+[self.p[0]],self.i,self.g)
    def test_bool(self):
        with self.assertRaisesRegex(ValueError,'VALUE'): run(self.p,{**self.i,'old':V('mm',True)},self.g)
    def test_overflow(self):
        with self.assertRaisesRegex(ValueError,'VALUE'): run(self.p,{**self.i,'new':V('mm',1e12),'target':V('mm',1e12)},self.g)
    def test_fractional_ppr(self):
        with self.assertRaisesRegex(ValueError,'RANGE'): run([node('r','rpm','f','p')],{'f':V('hz',10),'p':V('ppr',2.5)},{'tachometer':True})
    def test_arity(self):
        with self.assertRaisesRegex(ValueError,'ARITY'): run([node('r','rpm','f')],{}, {'tachometer':True})

if __name__=='__main__': unittest.main()
