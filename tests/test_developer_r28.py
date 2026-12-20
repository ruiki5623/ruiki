import contextlib
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

from ruiki.developer_r28 import Workspace, Source, propose, main, MAX_FILE, MAX_HITS

class DeveloperTest(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base=Path(self.tmp.name)
        self.root=base/'workspace'
        self.root.mkdir()
        (self.root/'src').mkdir()
        self.text='def add(a,b):\n    return a-b\n'
        (self.root/'src'/'calc.py').write_text(self.text,encoding='utf-8')
        (base/'outside.py').write_text('outside',encoding='utf-8')
        (self.root/'.env').write_text('secret',encoding='utf-8')
        (self.root/'credentials.json').write_text('secret',encoding='utf-8')
        (self.root/'node_modules').mkdir()
        (self.root/'node_modules'/'lib.js').write_text('bad',encoding='utf-8')
        self.ws=Workspace(self.root)

    def test_inventory(self):
        self.assertEqual(self.ws.inventory(),{'paths':['src/calc.py'],'complete':True,'scope':'OWNER_SELECTED'})
    def test_read_hash(self):
        result=self.ws.read('src/calc.py')
        self.assertEqual(result.text,self.text)
        self.assertEqual(result.sha256,sha256(self.text.encode()).hexdigest())
    def test_search_evidence(self):
        result=self.ws.search('return')
        self.assertTrue(result['complete'])
        self.assertEqual(result['hits'][0]['line'],2)
        self.assertEqual(result['hits'][0]['path'],'src/calc.py')
    def test_denied_paths(self):
        for name in ('../outside.py','/outside.py','src/../src/calc.py','src\\calc.py',
                     '.env','credentials.json','node_modules/lib.js','src//calc.py',
                     'C:/outside.py','CON.txt','src/calc.py:stream'):
            with self.subTest(name=name),self.assertRaises(ValueError):
                self.ws.read(name)
    def test_relative_root(self):
        with self.assertRaises(ValueError):
            Workspace('workspace')
    def test_duplicate_context(self):
        with self.assertRaises(ValueError):
            self.ws.context(['src/calc.py','src/calc.py'])
    def test_large_and_binary(self):
        (self.root/'large.py').write_bytes(b'a'*(MAX_FILE+1))
        (self.root/'binary.py').write_bytes(b'abc\0')
        for f in ('large.py','binary.py'):
            with self.subTest(f=f),self.assertRaises(ValueError):
                self.ws.read(f)
        self.assertFalse(self.ws.search('abc')['complete'])
    def test_symlink(self):
        try:
            (self.root/'link.py').symlink_to(self.root.parent/'outside.py')
            (self.root/'linkdir').symlink_to(self.root.parent,target_is_directory=True)
        except OSError:
            self.skipTest('symlink unavailable')
        for path in ('link.py','linkdir/outside.py'):
            with self.assertRaises(ValueError):
                self.ws.read(path)
        self.assertEqual(self.ws.inventory()['paths'],['src/calc.py'])
    def test_hardlink(self):
        try:
            os.link(self.root.parent/'outside.py',self.root/'hard.py')
        except OSError:
            self.skipTest('hardlink unavailable')
        with self.assertRaises(ValueError):
            self.ws.read('hard.py')
    def test_inventory_cap(self):
        for i in range(MAX_HITS+3):
            (self.root/f'f{i}.py').write_text('x',encoding='utf-8')
        r=self.ws.inventory()
        self.assertEqual(len(r['paths']),MAX_HITS)
        self.assertFalse(r['complete'])
    def test_approval_before_model(self):
        with patch('ruiki.developer_r28.propose') as model,contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(['--workspace',str(self.root),'ask','Review','--file','src/calc.py']),2)
            model.assert_not_called()
    def test_cli_json(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(['--workspace',str(self.root),'inventory']),0)
        self.assertEqual(json.loads(out.getvalue())['paths'],['src/calc.py'])
    def serve(self,response,status=200,encoding='identity'):
        captured=[]
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                captured.append((self.path,json.loads(self.rfile.read(int(self.headers['Content-Length'])))))
                self.send_response(status)
                self.send_header('Content-Encoding',encoding)
                raw=json.dumps(response).encode()
                self.send_header('Content-Length',str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            def log_message(self,*_):
                pass
        try:
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        except OSError:
            self.skipTest('loopback unavailable')
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        def cleanup():
            server.shutdown()
            server.server_close()
            thread.join()
        self.addCleanup(cleanup)
        return server.server_port,captured
    def test_mock_proposal_no_write(self):
        port,captured=self.serve({'choices':[{'finish_reason':'stop','message':{'content':'Change subtraction to addition. Proposed diff only.'}}]})
        result=propose('Fix add',self.ws.context(['src/calc.py']),port=port,timeout=5)
        self.assertEqual(result['status'],'UNVERIFIED_PROPOSAL')
        self.assertFalse(result['executed'])
        self.assertFalse(result['applied'])
        self.assertFalse(result['tests_run'])
        self.assertEqual((self.root/'src'/'calc.py').read_text(),self.text)
        self.assertEqual(captured[0][0],'/v1/chat/completions')
        body=json.loads(captured[0][1]['messages'][1]['content'])
        self.assertEqual(body['files'][0]['text'],self.text)
        self.assertNotIn('secret',json.dumps(body))
    def test_model_tool_calls_denied(self):
        port,_=self.serve({'choices':[{'finish_reason':'stop','message':{'content':'x','tool_calls':[{'id':'x'}]}}]})
        with self.assertRaises(ValueError):
            propose('Fix',self.ws.context(['src/calc.py']),port=port,timeout=5)
    def test_truncation_reported(self):
        port,_=self.serve({'choices':[{'finish_reason':'length','message':{'content':'partial'}}]})
        self.assertTrue(propose('Fix',self.ws.context(['src/calc.py']),port=port,timeout=5)['truncated'])
    def test_http_failure(self):
        port,_=self.serve({},status=503)
        with self.assertRaises(ValueError):
            propose('Fix',self.ws.context(['src/calc.py']),port=port,timeout=5)
    def test_non_identity_denied(self):
        port,_=self.serve({},encoding='gzip')
        with self.assertRaises(ValueError):
            propose('Fix',self.ws.context(['src/calc.py']),port=port,timeout=5)
    def test_bad_endpoint(self):
        with self.assertRaises(ValueError):
            propose('Fix',self.ws.context(['src/calc.py']),port=0,timeout=5)

if __name__=='__main__':
    unittest.main()
