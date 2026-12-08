"""Synthetic, loopback-only diagnostics tests. No real model."""
import http.client
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import diagnose_r25 as d

def response(content='OK',finish='stop'):
    return json.dumps({'choices':[{'finish_reason':finish,'message':{'content':content}}],
                       'usage':{'prompt_tokens':12,'completion_tokens':5,'total_tokens':17}}).encode()

class DiagnosticTests(unittest.TestCase):
    def test_inspection_and_limits(self):
        r=d.inspect_response(200,'identity',response('hello','length'),100,1.25)
        self.assertEqual(r['finish_reason'],'length')
        self.assertEqual(r['response_schema'],'NON_STOP_FINISH')
        self.assertEqual(r['usage']['prompt_tokens'],12)
        self.assertEqual(d.inspect_response(200,'identity',response(''),1,1)['response_schema'],'EMPTY_CONTENT')
        self.assertEqual(d.inspect_response(200,'identity',b'{}',1,1)['response_schema'],'INVALID_RESPONSE_SCHEMA')
        self.assertEqual(d.inspect_response(200,'identity',b'x'*(d.MAX_RESPONSE+1),1,1)['response_schema'],'RESPONSE_SIZE')
        self.assertIsNone(d.inspect_response(500,'identity',b'private',1,1)['preview'])
        r=d.inspect_response(200,'identity',response('é'*3000),100,1)
        self.assertTrue(r['preview_truncated'])
        self.assertLessEqual(len(json.dumps(r['preview'],ensure_ascii=True)),d.MAX_PREVIEW)

    def test_all_response_usage_including_rejected_and_missing(self):
        events=[{'response_schema':'NON_STOP_FINISH','usage':{'prompt_tokens':49,'completion_tokens':512,'total_tokens':561}},
                {'response_schema':'CONTENT_PRESENT','usage':{'prompt_tokens':229,'completion_tokens':26,'total_tokens':255}},
                {'response_schema':'UPSTREAM_TRANSPORT'}]
        actual=d.account_responses(events)
        self.assertEqual(actual['server_reported_totals'],{'prompt_tokens':278,'completion_tokens':538,'total_tokens':816})
        self.assertEqual(actual['complete_usage_samples'],2)
        self.assertEqual(actual['missing_usage_samples'],1)
        self.assertEqual(actual['coverage'],'PARTIAL')

    def test_offload_and_unstarted_sampler(self):
        self.assertEqual(d.offload_count('load_tensors: offloaded 33/33 layers to GPU')['offloaded_layers'],33)
        self.assertIsNone(d.offload_count('requested -ngl 99'))
        self.assertIsNone(d.offload_count('offloaded 99/33 layers to GPU'))
        d.Sampler(0).close()

    def test_core_fingerprint_scoped(self):
        with TemporaryDirectory() as td:
            p=Path(td).resolve();(p/'ruiki').mkdir()
            f=p/'ruiki/core.py';f.write_text('x=1')
            first=d.core_digest(p);(p/'report.json').write_text('{}')
            self.assertEqual(first,d.core_digest(p))
            f.write_text('x=2')
            self.assertNotEqual(first,d.core_digest(p))

    def test_proxy_preserves_request_and_response(self):
        seen=[]
        body=response('sample','length')
        class Fake(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                seen.append(self.rfile.read(int(self.headers['Content-Length'])))
                self.send_response(200)
                self.send_header('Content-Length',str(len(body)))
                self.end_headers();self.wfile.write(body)
        upstream=HTTPServer(('127.0.0.1',0),Fake)
        thread=threading.Thread(target=upstream.serve_forever,daemon=True);thread.start()
        sampler=Mock()
        try:
            case=next(c for c in d.evaluator.CASES if c[0]=='REC-01')
            payload=json.dumps({'model':'local','stream':False,'temperature':0,'max_tokens':512,
                'messages':[{'role':'user','content':case[3][0][0]}]}).encode()
            with d.diagnostic_proxy(upstream.server_port,sampler) as (port,events):
                conn=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
                try:
                    conn.request('POST','/v1/chat/completions',payload)
                    res=conn.getresponse()
                    self.assertEqual(res.status,200);self.assertEqual(res.read(),body)
                    self.assertEqual(seen,[payload])
                    self.assertEqual(events[0]['finish_reason'],'length')
                    conn.request('POST','/v1/chat/completions',b'{}')
                    res=conn.getresponse();self.assertEqual(res.status,400);res.read()
                    self.assertEqual(len(seen),1)
                finally:conn.close()
            sampler.begin.assert_called_once();sampler.end.assert_called_once()
        finally:upstream.shutdown();upstream.server_close();thread.join(timeout=2)

if __name__=='__main__':unittest.main()
