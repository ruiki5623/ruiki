import copy
import unittest
import zlib
from ruiki.abstraction import pack, unpack, encode, shape


def corpus(n):
    return [{'id':f'claim{i}', 'domain':('cad','drawing','photo')[i%3],
             'expr':['mul','mm',['ref','mm',f'length{i}'],['div','ratio',['ref','mm',f'target{i}'],['ref','mm',f'base{i}']]],
             'guards':['uniform',f'calibrated_{i%3}'], 'sources':[f'fixture:{i}']} for i in range(n)]


class Tests(unittest.TestCase):
    def test_roundtrip(self):
        for n in (1,2,10,100,1000):
            records=corpus(n); self.assertEqual(encode(unpack(pack(records))),encode(records))
    def test_savings(self):
        records=corpus(100); self.assertLess(len(encode(pack(records))),len(encode({'templates':[],'records':records})))
    def test_single(self): self.assertEqual(pack(corpus(1))['templates'],[])
    def test_conditions(self):
        records=corpus(100); records[3]['guards']=['not_uniform']; records[4]['sources']=['counterexample']
        self.assertEqual(unpack(pack(records)),records)
    def test_repeated(self):
        p,b=shape(['add','mm',['ref','mm','a'],['ref','mm','a']]); self.assertEqual(p[2],p[3]); self.assertEqual(b,['a'])
        p,b=shape(['add','mm',['ref','mm','a'],['ref','mm','b']]); self.assertNotEqual(p[2],p[3])
    def test_wrong_type(self):
        r=corpus(1); r[0]['expr'][2][1]='ratio'
        with self.assertRaisesRegex(ValueError,'TYPE'): pack(r)
    def test_duplicate(self):
        r=corpus(2); r[1]['id']=r[0]['id']
        with self.assertRaisesRegex(ValueError,'DUPLICATE'): pack(r)
    def test_missing_guards(self):
        r=corpus(1); r[0]['guards']=[]
        with self.assertRaisesRegex(ValueError,'METADATA'): pack(r)
    def test_invalid_slot(self):
        b=pack(corpus(100)); b['templates'][0][2][3]=999
        with self.assertRaisesRegex(ValueError,'SLOT'): unpack(b)
    def test_unused_binding(self):
        b=pack(corpus(100)); b['records'][0]['bindings'].append('unused')
        with self.assertRaisesRegex(ValueError,'BINDINGS'): unpack(b)
    def test_literal(self):
        r=corpus(1); r[0]['expr'][3]=['lit','ratio',True]
        with self.assertRaisesRegex(ValueError,'LITERAL'): pack(r)
    def test_mixed(self):
        r=corpus(100); r[0]['expr']=['lit','mm',12.0]
        self.assertEqual(encode(unpack(pack(r))),encode(r))
    def test_no_mutation(self):
        r=corpus(100); before=copy.deepcopy(r); pack(r); self.assertEqual(r,before)
    def test_zlib_roundtrip(self):
        b=encode(pack(corpus(100))); self.assertEqual(zlib.decompress(zlib.compress(b,9)),b)
