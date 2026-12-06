import io
import json
import threading
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from http.server import BaseHTTPRequestHandler, HTTPServer
from ruiki import Core, Value
from ruiki.chat import proposal, explicit, Router, shell, seed, execute_confirmed

VALID={'goal':'rpm','inputs':{'frequency':10,'pulses':2}}

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.received=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.send_response(200)
        self.send_header('Content-Length',str(len(self.server.body))); self.end_headers()
        try:
            if self.server.slow:
                for b in self.server.body:
                    self.wfile.write(bytes([b])); self.wfile.flush(); time.sleep(.05)
            else: self.wfile.write(self.server.body)
        except OSError: pass
    def log_message(self,*args): pass

class Tests(unittest.TestCase):
    def test_explicit(self): self.assertEqual(explicit('scale 7 3'),{'goal':'scale','inputs':{'length':7,'factor':3}})
    def test_invalid_values(self):
        for bad in (True,-1,1.5,float('nan')):
            with self.subTest(bad=bad), self.assertRaises(ValueError): proposal({'goal':'rpm','inputs':{'frequency':10,'pulses':bad}})
    def test_extra_fields(self):
        with self.assertRaisesRegex(ValueError,'PROPOSAL_SCHEMA'): proposal({**VALID,'guards':{'tachometer':True}})
    def test_missing_values(self):
        with self.assertRaisesRegex(ValueError,'PROPOSAL_SCHEMA'): proposal({'goal':'rpm','inputs':{'frequency':10}})
    def test_unknown_goal(self):
        with self.assertRaisesRegex(ValueError,'PROPOSAL_SCHEMA'): proposal({'goal':'delete','inputs':{}})
    def test_abstain(self): self.assertEqual(proposal({'goal':None,'inputs':{}})['goal'],None)
    def test_confirmation(self):
        with TemporaryDirectory() as d:
            r=Core(Path(d)/'db')
            try:
                seed(r)
                self.assertIsNone(execute_confirmed(r,VALID,False))
                self.assertIsNone(execute_confirmed(r,VALID,1))
                self.assertEqual(execute_confirmed(r,VALID,True)['out'],Value('rpm',300))
            finally:r.close()
    def test_command_session(self):
        out=io.StringIO(); shell(stdin=io.StringIO('scale 7 3\nyes\nrpm 10 2\nno\nquit\n'),stdout=out)
        self.assertIn('"number": 21.0',out.getvalue()); self.assertIn('"result": null',out.getvalue()); self.assertNotIn('"number": 300',out.getvalue())
    def test_oversize_line(self):
        out=io.StringIO(); shell(stdin=io.StringIO('x'*2050+'\nscale 7 3\nyes\n'),stdout=out)
        self.assertIn('LINE_SIZE',out.getvalue()); self.assertNotIn('"result"',out.getvalue())
    def with_server(self,content,callback,slow=False,usage=None,finish='stop'):
        server=HTTPServer(('127.0.0.1',0),Handler); server.slow=slow
        doc={'choices':[{'finish_reason':finish,'message':{'content':content}}]}
        if usage is not None: doc['usage']=usage
        server.body=json.dumps(doc).encode()
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True);thread.start()
        try: callback(Router(server.server_port,deadline=.5 if slow else 5),server)
        finally: server.shutdown();thread.join();server.server_close()
    def test_http_usage(self):
        def check(router,server):
            result=router.route('Tính RPM với 10 Hz, 2 xung/vòng')
            self.assertEqual(result['proposal'],VALID);self.assertEqual(result['usage'],{'prompt_tokens':100,'completion_tokens':20,'total_tokens':120})
            self.assertEqual(server.received['max_tokens'],128)
        self.with_server(json.dumps(VALID),check,usage={'prompt_tokens':100,'completion_tokens':20,'total_tokens':120})
    def test_http_no_usage(self):
        self.with_server(json.dumps(VALID),lambda r,s:self.assertIsNone(r.route('rpm task')['usage']))
    def test_http_injection(self):
        def check(r,s):
            with self.assertRaisesRegex(ValueError,'PROPOSAL_SCHEMA'): r.route('rpm task')
        self.with_server(json.dumps({**VALID,'approved':True}),check)
    def test_http_duplicate(self):
        def check(r,s):
            with self.assertRaisesRegex(ValueError,'JSON'): r.route('rpm task')
        self.with_server('{"goal":null,"goal":"rpm","inputs":{}}',check)
    def test_http_deadline(self):
        def check(r,s):
            start=time.monotonic()
            with self.assertRaisesRegex(ValueError,'MODEL_DEADLINE'): r.route('rpm task')
            self.assertLess(time.monotonic()-start,3)
        self.with_server(json.dumps(VALID),check,slow=True)
    def test_full_loopback_shell(self):
        def check(r,s):
            out=io.StringIO();shell(r,io.StringIO('Tính tốc độ quay\nyes\nquit\n'),out)
            self.assertIn('"number": 300.0',out.getvalue()); self.assertIn('loopback_endpoint',out.getvalue())
        self.with_server(json.dumps(VALID),check)
