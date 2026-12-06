import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from bench import run, DeadlineModel


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers['Content-Length']))
        body=json.dumps({'choices':[{'finish_reason':'stop','message':{'content':'{"index":1}'}}]}).encode()
        self.send_response(200); self.send_header('Content-Length',str(len(body))); self.end_headers()
        try:
            if self.server.slow:
                for byte in body:
                    self.wfile.write(bytes([byte])); self.wfile.flush(); time.sleep(0.05)
            else: self.wfile.write(body)
        except OSError: pass
    def log_message(self,*args): pass


class Tests(unittest.TestCase):
    def test_reference(self): self.assertEqual(run('reference')['correct'],9)
    def test_first(self):
        result=run('first'); self.assertEqual(result['correct'],4)
        row=next(r for r in result['rows'] if r['id']=='scale_en')
        self.assertEqual(row['status'],'ok'); self.assertFalse(row['correct'])
    def test_abstain(self): self.assertEqual(run('abstain')['correct'],3)
    def test_no_hit(self):
        row=run('first')['rows'][-1]; self.assertEqual(row['status'],'no_hit'); self.assertFalse(row['invoked'])
    def test_guard(self):
        rows=run('reference')['rows']; self.assertEqual([r['status'] for r in rows[6:8]],['GUARD','GUARD'])
    def test_no_fake_telemetry(self):
        result=run('reference'); self.assertFalse(result['identity']['endpoint_binding_verified']); self.assertTrue(all(r['token_usage'] is None for r in result['rows']))
    def server_test(self,slow):
        server=HTTPServer(('127.0.0.1',0),Handler); server.slow=slow
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':0.01},daemon=True); thread.start()
        try:
            model=DeadlineModel(server.server_port,'local',0.5 if slow else 5)
            if slow:
                start=time.monotonic()
                with self.assertRaisesRegex(ValueError,'MODEL_DEADLINE'): model.select('task',['scale','rpm'])
                self.assertLess(time.monotonic()-start,3)
            else: self.assertEqual(model.select('task',['scale','rpm']),1)
        finally: server.shutdown(); thread.join(); server.server_close()
    def test_http_worker(self): self.server_test(False)
    def test_slow_drip_deadline(self): self.server_test(True)

if __name__=='__main__': unittest.main()
