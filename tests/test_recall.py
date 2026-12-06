import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch
from http.server import HTTPServer
from test_chat import Handler
from ruiki.chat import Router, Session, shell
from ruiki.workspace import Workspace
from ruiki.memory import MemoryContext


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.w=Workspace.create(Path(self.tmp.name)/'db')
        self.w.put('project','quạt mẫu 123',0); self.w.put('private','quạt secret-marker',0)
        self.ctx=MemoryContext(self.w,['project']); self.session=Session('semi')
        self.server=HTTPServer(('127.0.0.1',0),Handler); self.server.slow=False
        self.reply({'kind':'answer','text':'Ghi chú mẫu'})
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':.01},daemon=True); self.thread.start()
        self.router=Router(self.server.server_port,deadline=8,adaptive=True)
    def tearDown(self):
        self.server.shutdown(); self.thread.join(); self.server.server_close(); self.w.close(); self.tmp.cleanup()
    def reply(self,doc):
        self.server.body=json.dumps({'choices':[{'finish_reason':'stop','message':{'content':json.dumps(doc)}}]}).encode()
    def chat(self,lines):
        out=io.StringIO(); shell(self.router,io.StringIO(lines),out,session=self.session,memory_context=self.ctx); return out.getvalue()
    def test_approved_disclosure(self):
        self.session.remember('prior','answer')
        out=self.chat('/recall quat\nyes\nquit\n')
        self.assertIn('local_recall',out); self.assertIn('quạt mẫu 123',out)
        req=self.server.received; self.assertEqual(len(req['messages']),2)
        self.assertNotIn('secret-marker',str(req)); self.assertIn('quạt mẫu 123',str(req))
        self.assertEqual(self.session.history,[['prior','answer']])
    def test_decline_no_request(self):
        self.assertIn('Recall cancelled',self.chat('/recall quat\nno\nquit\n'))
        self.assertFalse(hasattr(self.server,'received'))
    def test_stale_no_request(self):
        real=self.ctx.materialize
        def changed(selection):
            data=real(selection)
            self.w.put('project','changed',1)
            return data
        with patch.object(self.ctx,'materialize',side_effect=changed):
            self.assertIn('STALE_MEMORY',self.chat('/recall quat\nyes\nquit\n'))
        self.assertFalse(hasattr(self.server,'received'))
    def test_no_action_from_recall(self):
        self.reply({'kind':'calculation','proposal':{'goal':'scale','inputs':{'length':7,'factor':3}}})
        out=self.chat('/recall quat\nyes\nquit\n'); self.assertIn('MEMORY_ACTION',out); self.assertNotIn('"result"',out)
