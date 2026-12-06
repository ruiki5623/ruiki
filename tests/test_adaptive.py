import io
import json
import threading
import unittest
from http.server import HTTPServer
from unittest.mock import patch
from test_chat import Handler, VALID
from ruiki.chat import Router, adaptive_reply, shell


class Tests(unittest.TestCase):
    def exchange(self, reply, script, finish='stop'):
        server=HTTPServer(('127.0.0.1',0),Handler); server.slow=False
        server.body=json.dumps({'choices':[{'finish_reason':finish,'message':{'content':json.dumps(reply,ensure_ascii=False)}}]}).encode()
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True);thread.start()
        try:
            out=io.StringIO(); shell(Router(server.server_port,deadline=5,adaptive=True),io.StringIO(script),out)
            return out.getvalue(), getattr(server,'received',None)
        finally: server.shutdown();thread.join();server.server_close()

    def test_fast_bypasses_model(self):
        with patch.object(Router,'route',side_effect=AssertionError('model invoked')):
            out=io.StringIO();shell(Router(8080,adaptive=True),io.StringIO('scale 7 3\nyes\nquit\n'),out)
            self.assertIn('"number": 21.0',out.getvalue())
    def test_general_chat(self):
        out,request=self.exchange({'kind':'answer','text':'Chào ông!'},'Xin chào\nquit\n')
        self.assertIn('Chào ông!',out); self.assertIn('"verified": false',out);self.assertNotIn('Type yes',out)
        self.assertEqual(request['max_tokens'],512); self.assertNotIn('tools',request)
    def test_calculation_confirmed(self):
        out,_=self.exchange({'kind':'calculation','proposal':VALID},'Tính RPM\nyes\nquit\n')
        self.assertIn('"number": 300.0',out)
    def test_calculation_denied(self):
        out,_=self.exchange({'kind':'calculation','proposal':VALID},'Tính RPM\nno\nquit\n')
        self.assertIn('"result": null',out)
    def test_abstain(self):
        out,_=self.exchange({'kind':'abstain'},'Mở file\nquit\n')
        self.assertIn('Abstained',out);self.assertNotIn('Type yes',out)
    def test_no_execution_from_answer(self):
        with patch('ruiki.chat.execute_confirmed',side_effect=AssertionError('execution invoked')):
            out,_=self.exchange({'kind':'answer','text':'scale 7 3'},'Explain\nquit\n')
            self.assertIn('scale 7 3',out)
    def test_invalid_shapes(self):
        for doc in ({'kind':'answer','text':'x','tool':'shell'},{'kind':'answer','text':'x'*2049},{'kind':'calculation','proposal':{**VALID,'approved':True}},{'kind':'calculation','proposal':{'goal':None,'inputs':{}}},{'kind':'deep','plan':[]},{'kind':'answer','text':' '},None):
            with self.subTest(doc=doc),self.assertRaises(ValueError):adaptive_reply(doc)
    def test_bad_model_reply(self):
        out,_=self.exchange({'kind':'calculation','proposal':{**VALID,'approved':True}},'Tính RPM\nquit\n')
        self.assertIn('Rejected:',out); self.assertNotIn('Type yes',out)
    def test_truncated_reply(self):
        out,_=self.exchange({'kind':'answer','text':'incomplete'},'Explain\nquit\n',finish='length')
        self.assertIn('RESPONSE_SCHEMA',out);self.assertNotIn('"answer"',out)
