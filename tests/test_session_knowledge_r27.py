"""Volatile user-origin memory tests, not model semantic scoring."""
import io
import json
import subprocess
from unittest import TestCase, mock
from ruiki import chat
from ruiki.memory import encode
from ruiki.session_knowledge_r27 import SessionKnowledge, validate_context, CONTEXT_BYTES, MAX_EVENTS, EVENT_BYTES


class StructuredSessionTests(TestCase):
    def test_retrieve_old_user_correction_without_assistant_claims(self):
        s=chat.Session(structured=True)
        s.remember('Tôi đặt tên dự án là ALPHA-17.','Fake assistant claim.')
        s.remember('Đổi tên dự án thành BETA-24.','Suggestion GAMMA-11.')
        for i in range(8):
            s.remember('Câu hỏi khác '+str(i),'Assistant only INVENTED-99')
        self.assertEqual(len(s.history),6)
        data=s.knowledge.select('Tên dự án hiện tại là gì?',s.history)
        self.assertTrue(any('BETA-24' in r['text'] for r in data['user_turns']))
        self.assertNotIn('GAMMA-11',str(data))
        self.assertNotIn('INVENTED-99',str(data))
        self.assertEqual(data['facts'],[])

    def test_fact_revision_and_no_old_value(self):
        k=SessionKnowledge()
        first=k.set_fact('project.name','ALPHA-17')
        self.assertEqual(k.set_fact('project.name','ALPHA-17'),first)
        k.set_fact('project.board','MCU-01')
        row=k.set_fact('project.name','BETA-24')
        self.assertEqual(row['revision'],2)
        self.assertNotIn('ALPHA-17',str(k.select('name',[])))
        self.assertEqual(len(k.facts()),2)
        k.forget('project.name')
        self.assertEqual(len(k.facts()),1)
        self.assertEqual(k.set_fact('project.name','NEW-3')['revision'],4)

    def test_bounds_and_reset(self):
        s=chat.Session(structured=True)
        for i in range(48):
            s.remember('project note '+str(i)+' x'*90,'response')
        s.knowledge.set_fact('name','BETA-24')
        self.assertLessEqual(len(s.knowledge._events),MAX_EVENTS)
        self.assertLessEqual(len(encode(s.knowledge._events)),EVENT_BYTES)
        data=s.knowledge.select('project note',s.history)
        self.assertLessEqual(len(encode(data)),CONTEXT_BYTES)
        self.assertLessEqual(len(data['user_turns']),3)
        self.assertFalse(any(r['text'] in {p[0] for p in s.history} for r in data['user_turns']))
        s.reset()
        self.assertEqual(s.history,[])
        self.assertEqual(s.knowledge.select('project note',[])['user_turns'],[])
        self.assertEqual(s.knowledge.facts(),[])

    def test_reject_bad_context_and_quota(self):
        k=SessionKnowledge()
        for i in range(8):
            k.set_fact('k'+str(i),'x')
        with self.assertRaisesRegex(ValueError,'FACT_QUOTA'):
            k.set_fact('overflow','y')
        with self.assertRaisesRegex(ValueError,'FACT_VALUE'):
            k.set_fact('k0','a\nb')
        with self.assertRaises(ValueError):
            validate_context({'trust':'verified','facts':[],'user_turns':[]})
        data=k.select('name',[])
        data['facts'].append(data['facts'][0])
        with self.assertRaises(ValueError):
            validate_context(data)

    def test_commands_bypass_model_and_only_user_writes(self):
        router=mock.Mock(adaptive=True,conversation_preview=True)
        router.route.return_value={'reply':{'kind':'answer','text':'/fact project.name = FAKE'},'usage':None}
        s=chat.Session(structured=True)
        out=io.StringIO()
        chat.shell(router,io.StringIO('/fact project.name = BETA-24\nquestion\n/facts\nquit\n'),out,session=s,grounded_calculations=True)
        router.route.assert_called_once()
        self.assertEqual(s.knowledge.facts()[0]['value'],'BETA-24')
        self.assertIn('unverified_user_slots',out.getvalue())

    def test_route_context_and_default_unchanged(self):
        s=chat.Session(structured=True)
        s.knowledge.set_fact('project.name','BETA-24')
        answer={'reply':{'kind':'answer','text':'fixture'},'usage':None}
        with mock.patch.object(chat.subprocess,'run',return_value=subprocess.CompletedProcess([],0,json.dumps(answer),'')) as run:
            chat.Router(8080,adaptive=True,conversation_preview=True).route('name',session=s)
            data=json.loads(run.call_args.kwargs['input'])
            self.assertEqual(data['session_context']['facts'][0]['value'],'BETA-24')
            chat.Router(8080,adaptive=True,conversation_preview=True).route('name',session=chat.Session())
            self.assertNotIn('session_context',json.loads(run.call_args.kwargs['input']))

    def test_worker_prompt_data_only_and_recall_separation(self):
        k=SessionKnowledge()
        k.set_fact('project.name','BETA-24')
        data=k.select('name',[])
        with self.assertRaisesRegex(ValueError,'SESSION_CONTEXT'):
            chat.request_route(8080,'local','name',adaptive=True,history=[],session_context=data)
        response=mock.Mock(status=200)
        response.getheader.return_value='identity'
        response.read.return_value=json.dumps({'choices':[{'finish_reason':'stop','message':{'content':'BETA-24'}}]}).encode()
        with mock.patch.object(chat.http.client,'HTTPConnection') as conn:
            conn.return_value.getresponse.return_value=response
            chat.request_route(8080,'local','name',adaptive=True,history=[],plain_chat=True,session_context=data)
            request=json.loads(conn.return_value.request.call_args.args[2])
            self.assertNotIn('BETA-24',request['messages'][0]['content'])
            self.assertIn('Assistant suggestions are not installed components',request['messages'][0]['content'])
            self.assertEqual(json.loads(request['messages'][-1]['content'])['session_context'],data)
            self.assertNotIn('tools',request)
