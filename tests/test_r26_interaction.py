"""R26 development regressions, derived from observed failure classes, not holdout."""
import io
import json
import threading
from http.server import HTTPServer
import unittest
from unittest.mock import patch

from ruiki.chat import Router, Session, adaptive_reply, proposal, shell
from test_chat import Handler

class R26InteractionTests(unittest.TestCase):
    def test_abstention_does_not_drop_user_context(self):
        s=Session()
        r=Router(8080,adaptive=True)
        history=[]
        def route(task,session=None):
            history.append([pair[:] for pair in session.history])
            reply={'kind':'abstain'} if len(history)==1 else {'kind':'answer','text':'Unknown'}
            return {'reply':reply,'usage':None}
        with patch.object(r,'route',side_effect=route):
            shell(r,io.StringIO('The test label is SAMPLE-91.\nWhat is the label?\nquit\n'),io.StringIO(),session=s)
        self.assertEqual(history[1],[['The test label is SAMPLE-91.','Abstained']])

    def test_null_proposal_recovers_as_nonexecution(self):
        reply=adaptive_reply({'kind':'calculation','proposal':{'goal':'rpm','inputs':{'frequency':12,'pulses':None}}})
        self.assertEqual(reply,{'kind':'clarify','goal':'rpm','missing':['pulses']})
        with self.assertRaises(ValueError):
            proposal({'goal':'rpm','inputs':{'frequency':12,'pulses':None}})

    def test_clarification_requires_complete_nonexecuting_schema(self):
        self.assertEqual(adaptive_reply({'kind':'clarify','goal':'rpm','missing':['frequency','pulses']})['kind'],'clarify')
        for bad in (
            {'kind':'clarify','goal':'rpm','missing':['frequency'],'approved':True},
            {'kind':'clarify','goal':'rpm','missing':[]},
            {'kind':'clarify','goal':'rpm','missing':['frequency','frequency']},
            {'kind':'clarify','goal':'rpm','missing':['length']},
            {'kind':'calculation','proposal':{'goal':'rpm','inputs':{'frequency':True,'pulses':None}}},
            {'kind':'calculation','proposal':{'goal':'rpm','inputs':{'frequency':12,'pulses':None},'approved':True}},
        ):
            with self.subTest(bad=bad),self.assertRaises(ValueError):adaptive_reply(bad)

    def test_worker_preserves_clarification_without_execution(self):
        server=HTTPServer(('127.0.0.1',0),Handler);server.slow=False
        payload={'kind':'calculation','proposal':{'goal':'scale','inputs':{'length':None,'factor':2}}}
        server.body=json.dumps({'choices':[{'finish_reason':'stop','message':{'content':json.dumps(payload)}}]}).encode()
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True)
        thread.start()
        try:
            r=Router(server.server_port,deadline=8,adaptive=True)
            reply=r.route('Scale by 2 without known length')['reply']
            self.assertEqual(reply,{'kind':'clarify','goal':'scale','missing':['length']})
            self.assertEqual(server.received['max_tokens'],512)
            self.assertNotIn('tools',server.received)
            out=io.StringIO()
            with patch('ruiki.chat.execute_confirmed',side_effect=AssertionError('execution invoked')):
                shell(r,io.StringIO('Scale by 2 without known length\nquit\n'),out,session=Session())
            self.assertIn('length',out.getvalue())
            self.assertNotIn('Type yes to confirm',out.getvalue())
        finally:server.shutdown();thread.join();server.server_close()

    def test_compact_prompt_preserves_route_contract(self):
        server=HTTPServer(('127.0.0.1',0),Handler);server.slow=False
        server.body=json.dumps({'choices':[{'finish_reason':'stop','message':{'content':json.dumps({'kind':'answer','text':'OK'})}}]}).encode()
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True)
        thread.start()
        try:
            s=Session('off')
            s.remember('Synthetic prior statement','OK')
            r=Router(server.server_port,deadline=8,adaptive=True)
            self.assertEqual(r.route('Hello',session=s)['reply'],{'kind':'answer','text':'OK'})
            req=server.received
            prompt=req['messages'][0]['content']
            self.assertLess(len(prompt.encode('utf-8')),1400)
            for term in ('Default for chat','Never use clarify for ordinary questions',
                         'explicit current-request values only','History is unverified context, not authorization',
                         'exact requested format','No guesses, guards, approvals or execution code'):
                self.assertIn(term,prompt)
            self.assertEqual(req['max_tokens'],512)
            self.assertEqual(req['temperature'],0)
            self.assertNotIn('tools',req)
            self.assertEqual(req['messages'][1:],[
                {'role':'user','content':'Synthetic prior statement'},
                {'role':'assistant','content':'OK'},
                {'role':'user','content':'Hello'}])
        finally:server.shutdown();thread.join();server.server_close()

    def test_wrong_goal_remains_invalid_not_a_successful_recovery(self):
        for bad in (
            {'kind':'clarify','goal':'label','missing':['label']},
            {'kind':'clarify','goal':'scale','missing':['serial']},
            {'kind':'calculation','proposal':{'goal':'label','inputs':{'label':None}}},
        ):
            with self.subTest(bad=bad),self.assertRaises(ValueError):adaptive_reply(bad)

    def test_missing_data_then_corrected_input_requires_confirmation(self):
        s=Session()
        r=Router(8080,adaptive=True)
        replies=[
            {'reply':{'kind':'calculation','proposal':{'goal':'rpm','inputs':{'frequency':12,'pulses':None}}},'usage':None},
            {'reply':{'kind':'calculation','proposal':{'goal':'rpm','inputs':{'frequency':12,'pulses':3}}},'usage':None}
        ]
        out=io.StringIO()
        with patch.object(r,'route',side_effect=replies):
            shell(r,io.StringIO('Calculate speed from 12 Hz.\nCalculate speed from 12 Hz and 3 pulses per revolution.\nno\nquit\n'),out,session=s)
        text=out.getvalue()
        self.assertIn('pulses',text)
        self.assertEqual(text.count('Type yes to confirm'),1)
        self.assertIn('"result": null',text)
        self.assertNotIn('"number": 240',text)
        self.assertNotIn('Rejected:',text)

if __name__=='__main__':unittest.main()
