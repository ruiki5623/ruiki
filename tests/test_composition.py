import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from copy import deepcopy
from ruiki import Core, Value
from ruiki.composition import authorize, invoke, compile_record

DOMAINS={
 'cad': ('part','target','base','dimension_verified'),
 'drawing': ('line','new_reference','old_reference','paper_scale_verified'),
 'photo': ('image_length','new_reference','old_reference','same_plane'),
 'architecture': ('plan_length','site_reference','plan_reference','drawing_scale_verified'),
}

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.r=Core(Path(self.tmp.name)/'test.db')
    def tearDown(self): self.r.close(); self.tmp.cleanup()
    def fixture(self,domain='cad'):
        x,a,b,g=DOMAINS[domain]
        record=dict(id=domain,domain=domain,expr=['mul','mm',['ref','mm','x'],['div','ratio',['ref','mm','a'],['ref','mm','b']]],guards=['uniform','calibrated'],sources=[domain+'a',domain+'b'])
        adapter=dict(domain=domain,mapping={'x':x,'a':a,'b':b},guards=[g])
        for source in record['sources']:
            self.r.publish(source,source,1,'synthetic support'); self.r.link(domain,source,1,'support','synthetic support')
        ticket=authorize(self.r,record,adapter,True)
        return ticket,record,adapter,{x:Value('mm',12),a:Value('mm',10),b:Value('mm',5)},{'uniform':True,'calibrated':True,g:True}
    def test_domains(self):
        for domain in DOMAINS:
            t,r,a,v,g=self.fixture(domain); names=list(a['mapping'].values())
            for i in range(1,26):
                v.update({names[0]:Value('mm',3*i),names[1]:Value('mm',2*i),names[2]:Value('mm',5)})
                self.assertAlmostEqual(invoke(self.r,t,r,a,v,g).number,6*i*i/5)
    def test_compile(self):
        _,r,a,v,_=self.fixture(); nodes,_,out=compile_record(r,a,v)
        self.assertEqual([n['op'] for n in nodes],['ratio','scale']); self.assertEqual(out,nodes[-1]['id'])
    def test_missing_guard(self):
        t,r,a,v,g=self.fixture('photo'); del g['same_plane']
        with self.assertRaisesRegex(ValueError,'DOMAIN_GUARD'): invoke(self.r,t,r,a,v,g)
    def test_false_guard(self):
        t,r,a,v,g=self.fixture(); g['uniform']=False
        with self.assertRaisesRegex(ValueError,'DOMAIN_GUARD'): invoke(self.r,t,r,a,v,g)
    def test_boolean_guard(self):
        t,r,a,v,g=self.fixture(); g['calibrated']=1
        with self.assertRaisesRegex(ValueError,'DOMAIN_GUARD'): invoke(self.r,t,r,a,v,g)
    def test_wrong_unit(self):
        t,r,a,v,g=self.fixture(); v['part']=Value('hz',12)
        with self.assertRaisesRegex(ValueError,'TYPE'): invoke(self.r,t,r,a,v,g)
    def test_zero_denominator(self):
        t,r,a,v,g=self.fixture(); v['base']=Value('mm',0)
        with self.assertRaisesRegex(ValueError,'RANGE'): invoke(self.r,t,r,a,v,g)
    def test_changed_adapter(self):
        t,r,a,v,g=self.fixture(); a['guards']=[]
        with self.assertRaisesRegex(ValueError,'STALE_TICKET'): invoke(self.r,t,r,a,v,g)
    def test_changed_record(self):
        t,r,a,v,g=self.fixture(); r['guards']=[]
        with self.assertRaisesRegex(ValueError,'STALE_TICKET'): invoke(self.r,t,r,a,v,g)
    def test_source_change(self):
        t,r,a,v,g=self.fixture(); self.r.publish('cada','cada',2,'new support'); self.r.link('cad','cada',2,'support','new support')
        with self.assertRaisesRegex(ValueError,'STALE_EVIDENCE'): invoke(self.r,t,r,a,v,g)
    def test_counterevidence(self):
        t,r,a,v,g=self.fixture(); self.r.publish('x','x',1,'counter'); self.r.link('cad','x',1,'contradict','counter')
        with self.assertRaisesRegex(ValueError,'EVIDENCE'): invoke(self.r,t,r,a,v,g)
    def test_source_mismatch(self):
        _,r,a,_,_=self.fixture(); r['sources']=['missing']
        with self.assertRaisesRegex(ValueError,'EVIDENCE'): authorize(self.r,r,a,True)
    def test_approval(self):
        _,r,a,_,_=self.fixture()
        with self.assertRaisesRegex(ValueError,'APPROVAL'): authorize(self.r,r,a,False)
    def test_duplicate_mapping(self):
        _,r,a,v,_=self.fixture(); a['mapping']['a']='part'; del v['target']
        with self.assertRaisesRegex(ValueError,'MAPPING'): compile_record(r,a,v)
