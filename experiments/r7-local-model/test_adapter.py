import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from types import SimpleNamespace
from adapter import LocalModel, dispatch, MAX_RESPONSE


def envelope(content, finish='stop', **extra):
    return json.dumps({'choices':[{'finish_reason':finish,'message':{'content':content,**extra}}]}).encode()


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.received = (self.path, json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        self.send_response(self.server.status)
        self.send_header('Content-Length', str(len(self.server.body)))
        self.end_headers()
        self.wfile.write(self.server.body)
    def log_message(self,*args): pass


class FakeRuntime:
    def __init__(self):
        self.hits = [SimpleNamespace(description='scale'), SimpleNamespace(description='rpm')]
        self.calls = []
        self.stale = False
    def search(self,query,domain): return self.hits
    def invoke(self,hit,inputs,guards):
        if self.stale: raise ValueError('STALE_HIT')
        self.calls.append((hit,inputs,guards))
        return hit.description


class Tests(unittest.TestCase):
    def setUp(self):
        self.server=HTTPServer(('127.0.0.1',0),Handler)
        self.server.body=envelope('{"index":1}'); self.server.status=200
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':0.01},daemon=True)
        self.thread.start(); self.model=LocalModel(self.server.server_port)
    def tearDown(self):
        self.server.shutdown(); self.thread.join(); self.server.server_close()
    def select(self): return self.model.select('choose skill',['scale','rpm'])
    def reject(self,content):
        self.server.body=envelope(content)
        with self.assertRaises(ValueError): self.select()
    def test_success(self):
        self.assertEqual(self.select(),1)
        path,body=self.server.received
        self.assertEqual(path,'/v1/chat/completions'); self.assertEqual(body['max_tokens'],64)
        self.assertFalse(body['stream'])
    def test_abstain(self): self.server.body=envelope('{"index":null}'); self.assertIsNone(self.select())
    def test_invalid_index(self):
        for x in ('true','-1','2','1.0','"1"'): self.reject('{"index":'+x+'}')
    def test_extra_fields(self): self.reject('{"index":0,"guards":{"uniform":true}}')
    def test_duplicate(self): self.reject('{"index":0,"index":1}')
    def test_nonfinite(self): self.reject('{"index":NaN}')
    def test_markdown(self): self.reject('```json\n{"index":0}\n```')
    def test_truncated(self):
        self.server.body=envelope('{"index":0}',finish='length')
        with self.assertRaisesRegex(ValueError,'RESPONSE_SCHEMA'): self.select()
    def test_tools(self):
        self.server.body=envelope('{"index":0}',tool_calls=[{'id':'x'}])
        with self.assertRaisesRegex(ValueError,'RESPONSE_SCHEMA'): self.select()
    def test_redirect(self):
        self.server.status=302
        with self.assertRaisesRegex(ValueError,'HTTP_STATUS'): self.select()
    def test_response_size(self):
        self.server.body=b'x'*(MAX_RESPONSE+1)
        with self.assertRaisesRegex(ValueError,'RESPONSE_SIZE'): self.select()
    def test_bad_envelope(self):
        self.server.body=b'{}'
        with self.assertRaisesRegex(ValueError,'RESPONSE_SCHEMA'): self.select()
    def test_no_hit(self):
        rt=FakeRuntime(); rt.hits=[]
        self.assertIsNone(dispatch(rt,self.model,'x','q','d',{},{})); self.assertFalse(hasattr(self.server,'received'))
    def test_dispatch(self):
        rt=FakeRuntime(); self.assertEqual(dispatch(rt,self.model,'x','q','d',{'f':10},{'tachometer':False}),'rpm')
        self.assertEqual(rt.calls[0][1:],({'f':10},{'tachometer':False}))
    def test_stale(self):
        rt=FakeRuntime(); rt.stale=True
        with self.assertRaisesRegex(ValueError,'STALE_HIT'): dispatch(rt,self.model,'x','q','d',{}, {})
        self.assertEqual(rt.calls,[])
    def test_host_unchanged(self):
        rt=FakeRuntime(); self.server.body=envelope('{"index":0,"guards":{"uniform":true}}')
        with self.assertRaises(ValueError): dispatch(rt,self.model,'x','q','d',{}, {'uniform':False})
        self.assertEqual(rt.calls,[])

if __name__=='__main__': unittest.main()
