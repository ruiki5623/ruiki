import io
import json
import threading
import unittest
from http.server import HTTPServer
from test_chat import Handler
from ruiki.chat import Router, Session, bounded_history, shell


class Tests(unittest.TestCase):
    def test_history_bound(self):
        s=Session()
        for i in range(8): s.remember(str(i),'answer')
        self.assertEqual(len(s.history),6); self.assertEqual(s.history[0][0],'2')
        s.remember('é'*2048,'x'*2048)
        self.assertEqual(s.history,[])
        with self.assertRaises(ValueError): bounded_history([['x','y']]*7)
    def test_modes(self):
        s=Session('on'); s.mood='cheerful'; s.set_emotion('semi')
        self.assertEqual(s.mood,'calm')
        with self.assertRaises(ValueError): s.set_emotion('invalid')
    def test_session_mock(self):
        server=HTTPServer(('127.0.0.1',0),Handler);server.slow=False
        server.body=json.dumps({'choices':[{'finish_reason':'stop','message':{'content':json.dumps({'kind':'answer','text':'Chào ông'})}}]}).encode()
        t=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True);t.start()
        try:
            s=Session('on'); s.mood='cheerful'
            out=io.StringIO();shell(Router(server.server_port,deadline=8,adaptive=True),io.StringIO('Xin chào\nTiếp tục\nquit\n'),out,session=s)
            req=server.received
            self.assertEqual(req['messages'][-3:], [{'role':'user','content':'Xin chào'},{'role':'assistant','content':'Chào ông'},{'role':'user','content':'Tiếp tục'}])
            self.assertIn('cheerful',req['messages'][0]['content']);self.assertNotIn('tools',req)
            self.assertEqual(len(s.history),2)
        finally:server.shutdown();t.join();server.server_close()
    def test_control_commands(self):
        s=Session('on'); s.remember('question','answer')
        out=io.StringIO(); shell(Router(8080,adaptive=True),io.StringIO('/mood cheerful\n/emotion off\n/reset\nscale 7 3\nyes\nquit\n'),out,session=s)
        self.assertEqual(s.history,[]);self.assertEqual(s.mood,'calm');self.assertEqual(s.emotion,'off')
        self.assertIn('21.0',out.getvalue())
