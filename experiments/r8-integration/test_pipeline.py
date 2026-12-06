import json
import threading
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from pipeline import SearchRuntime, LocalModel, Value as V, run_request

PLAN = [dict(id='out',op='scale',args=['length','factor'])]
VALUES = {'length': V('mm',12), 'factor': V('ratio',2)}
GUARDS = {'uniform':True}
CASES = [(VALUES,GUARDS,{'out':V('mm',24)})]
REQUEST = {'task':'Tính kích thước theo tỉ lệ','query':'ti le','domain':'cad','inputs':{'length':{'kind':'mm','number':12},'factor':{'kind':'ratio','number':2}}}

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.calls += 1
        self.server.received = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.server.action:
            try: self.server.action()
            except Exception as exc: self.server.error = exc
        body=json.dumps({'choices':[{'finish_reason':'stop','message':{'content':self.server.reply}}]}).encode()
        self.send_response(200); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self,*args): pass

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.path=Path(self.tmp.name)/'db'; self.r=SearchRuntime(self.path)
        for s in ('a','b'):
            self.r.publish(s,s,1,'support'); self.r.link('claim',s,1,'support','support')
        self.install(self.r,1,0)
        self.server=HTTPServer(('127.0.0.1',0),Handler); self.server.action=None; self.server.calls=0; self.server.reply='{"index":0}'; self.server.error=None
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':0.01},daemon=True); self.thread.start()
        self.model=LocalModel(self.server.server_port)
    def tearDown(self):
        self.server.shutdown(); self.thread.join(); self.server.server_close(); self.r.db.close(); self.tmp.cleanup()
        if self.server.error: raise self.server.error
    def install(self,r,rev,epoch):
        r.stage_plan('scale',rev,'claim',PLAN); r.catalog_skill('scale',rev,'cad','tỉ lệ kích thước'); r.promote('scale',rev,epoch,True,CASES)
    def call(self,doc=REQUEST,guards=GUARDS): return run_request(self.r,self.model,json.dumps(doc).encode(),guards)
    def mutate(self,action):
        def apply():
            r=SearchRuntime(self.path)
            try: action(r)
            finally: r.db.close()
        self.server.action=apply
    def test_full_path(self):
        self.assertEqual(self.call(),{'out':V('mm',24)})
        self.assertEqual(self.server.calls,1)
        self.assertEqual(json.loads(self.server.received['messages'][1]['content'])['candidates'],['tỉ lệ kích thước'])
    def test_abstain(self): self.server.reply='{"index":null}'; self.assertIsNone(self.call())
    def test_no_hit(self): self.assertIsNone(self.call({**REQUEST,'query':'missing'})); self.assertEqual(self.server.calls,0)
    def test_host_schema(self):
        with self.assertRaisesRegex(ValueError,'HOST_SCHEMA'): self.call({**REQUEST,'guards':GUARDS})
        self.assertEqual(self.server.calls,0)
    def test_wrong_type(self):
        with self.assertRaisesRegex(ValueError,'TYPE'): self.call({**REQUEST,'inputs':{**REQUEST['inputs'],'length':{'kind':'hz','number':12}}})
    def test_false_guard(self):
        with self.assertRaisesRegex(ValueError,'GUARD'): self.call(guards={'uniform':False})
    def test_model_guard_injection(self):
        self.server.reply='{"index":0,"guards":{"uniform":true}}'
        with self.assertRaisesRegex(ValueError,'SELECTION'): self.call(guards={'uniform':False})
    def test_version_during_http(self):
        self.mutate(lambda r:self.install(r,2,1))
        with self.assertRaisesRegex(ValueError,'STALE_HIT'): self.call()
        self.assertEqual(self.r.search('ti le','cad')[0].rev,2)
    def test_evidence_during_http(self):
        def change(r): r.publish('x','x',1,'counter'); r.link('claim','x',1,'contradict','counter')
        self.mutate(change)
        with self.assertRaisesRegex(ValueError,'BLOCKED'): self.call()
        self.assertEqual(self.r.search('ti le','cad'),[])
    def test_rollback_during_http(self):
        self.install(self.r,2,1); self.mutate(lambda r:r.rollback('scale',1,2,True))
        with self.assertRaisesRegex(ValueError,'STALE_HIT'): self.call()
        self.assertEqual(self.r.search('ti le','cad')[0].rev,1)
    def test_duplicate_host_key(self):
        with self.assertRaisesRegex(ValueError,'JSON'): run_request(self.r,self.model,b'{"task":"a","task":"b"}',GUARDS)
        self.assertEqual(self.server.calls,0)
    def test_boolean_number(self):
        with self.assertRaisesRegex(ValueError,'VALUE'): self.call({**REQUEST,'inputs':{**REQUEST['inputs'],'length':{'kind':'mm','number':True}}})
        self.assertEqual(self.server.calls,0)
    def test_host_guard_schema(self):
        with self.assertRaisesRegex(ValueError,'HOST_GUARDS'): self.call(guards={'uniform':1})
        self.assertEqual(self.server.calls,0)
    def test_oversize(self):
        with self.assertRaisesRegex(ValueError,'HOST_SIZE'): run_request(self.r,self.model,b'x'*16385,GUARDS)
        self.assertEqual(self.server.calls,0)

if __name__=='__main__': unittest.main()
