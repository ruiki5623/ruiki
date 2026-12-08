import unittest
from fractions import Fraction
from epistemic import Evidence,Ledger,binary_effect_bounds

K=('benefit','population-a'); J=('benefit','population-b'); B=('derived','population-a'); C=('next','population-a')
class TestLedger(unittest.TestCase):
    def setUp(self): self.l=Ledger()
    def add(self,n,k=K,p=True,o=None,v=True): self.l.observe(n,Evidence(k,p,o or n,v))
    def state(self,k=K): return self.l.status(k)[0]
    def test_empty_unknown(self): self.assertEqual(self.state(),'UNKNOWN')
    def test_user_assertions_unverified(self):
        for i in range(100): self.add(str(i),v=False)
        self.assertEqual(self.state(),'UNKNOWN')
    def test_scope_no_leak(self): self.add('a'); self.assertEqual(self.state(J),'UNKNOWN')
    def test_answerable_positive(self): self.add('a'); self.assertEqual(self.state(),'SUPPORTED')
    def test_answerable_negative(self): self.add('a',p=False); self.assertEqual(self.state(),'REFUTED')
    def test_repetition_does_not_outvote(self):
        for i in range(100): self.add(str(i),o='single-root')
        self.add('negative',p=False)
        state,roots=self.l.status(K); self.assertEqual(state,'CONFLICT');self.assertEqual(roots[True],{'single-root'})
    def test_conflicting_distinct_roots(self): self.add('a');self.add('b',p=False);self.assertEqual(self.state(),'CONFLICT')
    def test_revoke_root(self): self.add('a');self.l.revoke('a');self.assertEqual(self.state(),'UNKNOWN')
    def test_transitive_invalidation(self):
        self.add('a');self.l.derive('b',B,True,(('a',),));self.l.derive('c',C,True,(('b',),));self.assertEqual(self.state(C),'SUPPORTED');self.l.revoke('a');self.assertEqual(self.state(C),'UNKNOWN')
    def test_preserve_alternative(self):
        self.add('a');self.add('b');self.l.derive('d',B,True,(('a',),('b',)));self.l.revoke('a');self.assertEqual(self.l.status(B),('SUPPORTED',{True:{'b'},False:set()}))
    def test_conflicting_alternative_excluded_from_lineage(self):
        self.add("a");self.add("b",J);self.add("negative",p=False);self.l.derive("d",B,True,(("a",),("b",)));self.assertEqual(self.l.status(B),("SUPPORTED",{True:{"b"},False:set()}))
    def test_and_requires_all(self):
        self.add('a');self.add('b');self.l.derive('d',B,True,(('a','b'),));self.l.revoke('a');self.assertEqual(self.state(B),'UNKNOWN')
    def test_unverified_not_derived(self): self.add('a',v=False);self.l.derive('d',B,True,(('a',),));self.assertEqual(self.state(B),'UNKNOWN')
    def test_conflict_blocks_derivation(self): self.add('a');self.l.derive('d',B,True,(('a',),));self.add('negative',p=False);self.assertEqual(self.state(B),'UNKNOWN')
    def test_conflict_resolution_restores(self): self.add('a');self.l.derive('d',B,True,(('a',),));self.add('negative',p=False);self.l.revoke('negative');self.assertEqual(self.state(B),'SUPPORTED')
    def test_no_cycle_or_missing(self):
        with self.assertRaises(ValueError): self.l.derive('a',K,True,(('a',),))
    def test_duplicate_id(self):
        self.add('a')
        with self.assertRaises(ValueError): self.add('a',p=False)
    def test_budget(self):
        self.l=Ledger(1);self.add('a')
        with self.assertRaises(ValueError): self.add('b')
    def test_empty_support(self):
        with self.assertRaises(ValueError): self.l.derive('a',K,True,((),))
    def test_scope_conflict_is_local(self): self.add('a');self.add('b',J,False);self.assertEqual(self.state(),'SUPPORTED');self.assertEqual(self.state(J),'REFUTED')
    def test_malformed_boolean(self):
        with self.assertRaises(ValueError): self.add('a',v='true')

class TestBounds(unittest.TestCase):
    def test_hospital(self): self.assertEqual(binary_effect_bounds(82,100,67,100),(Fraction(-17,40),Fraction(23,40)))
    def test_extremes(self): self.assertEqual(binary_effect_bounds(1,1,0,1),(0,1))
    def test_invalid(self):
        for x in [(2,1,0,1),(0,0,1,1),(-1,3,1,3),(True,1,0,1)]:
            with self.assertRaises(ValueError): binary_effect_bounds(*x)
    def test_exhaustive_small_population(self):
        # Enumerate all assignments of missing potential outcomes for 1–3 individuals per arm.
        from itertools import product
        for t in range(1,4):
            for c in range(1,4):
                for ts in range(t+1):
                    for cs in range(c+1):
                        effects=[Fraction(ts+sum(m[:c])-cs-sum(m[c:]),t+c) for m in product((0,1),repeat=t+c)]
                        self.assertEqual(binary_effect_bounds(ts,t,cs,c),(min(effects),max(effects)))
if __name__=='__main__':unittest.main(verbosity=2)
