"""Owner-reviewed multi-slot distillation; synthetic, not live semantic accuracy."""
import io
import json
import subprocess
from unittest import TestCase, mock
from ruiki import chat
from ruiki.session_knowledge_r27 import SessionKnowledge, fact_candidates

SOURCE='Project uses MCU-17 and 24V.'
DOC={'facts':[{'key':'project.mcu','value':'MCU-17'},{'key':'project.power','value':'24V'}]}


class SessionLearningTests(TestCase):
    def test_grounding_and_reject_invented_ambiguous_values(self):
        rows=fact_candidates(SOURCE,DOC)
        self.assertEqual([SOURCE[s:e] for s,e in [r['span'] for r in rows]],['MCU-17','24V'])
        for bad in ({'facts':[{'key':'project.mcu','value':'FAKE'}]},
                    {'facts':[{'key':'project.mcu','value':'MCU-17'}]*2},
                    {'facts':[{'key':'project.mcu','value':'MCU-17','approve':True}]}):
            with self.assertRaises(ValueError):
                fact_candidates(SOURCE,bad)
        with self.assertRaisesRegex(ValueError,'LEARN_UNBOUND'):
            fact_candidates('MCU-17 or MCU-17',{'facts':[DOC['facts'][0]]})

    def test_atomic_batch_quota_and_stale(self):
        k=SessionKnowledge()
        for i in range(7):
            k.set_fact('k'+str(i),'x')
        old=k.facts()
        with self.assertRaisesRegex(ValueError,'FACT_QUOTA'):
            k.preview_learning(SOURCE,DOC)
        self.assertEqual(k.facts(),old)
        epoch,rows=k.preview_learning('y',{'facts':[{'key':'k0','value':'y'}]})
        k.set_fact('k1','z')
        with self.assertRaisesRegex(ValueError,'FACT_STALE'):
            k.set_facts([(rows[0]['key'],rows[0]['value'])],expected_turn=epoch)
        self.assertEqual(k.get_fact('k0')['value'],'x')

    def test_revision_preview_and_exact_lookup(self):
        k=SessionKnowledge()
        k.set_fact('project.mcu','OLD-1')
        epoch,rows=k.preview_learning(SOURCE,DOC)
        self.assertEqual(rows[0]['previous'],'OLD-1')
        self.assertEqual(k.get_fact('project.mcu')['value'],'OLD-1')
        k.set_facts([(r['key'],r['value']) for r in rows],expected_turn=epoch)
        self.assertEqual(k.get_fact('project.mcu')['revision'],2)
        self.assertEqual(k.get_fact('project.power')['value'],'24V')

    def test_owner_confirm_cancel_and_get_no_extra_model(self):
        for confirmation in ('yes','no'):
            router=mock.Mock(adaptive=True,conversation_preview=True)
            router.propose_facts.return_value={'document':DOC,'usage':None}
            session=chat.Session(structured=True)
            out=io.StringIO()
            chat.shell(router,io.StringIO('/learn '+SOURCE+'\n'+confirmation+'\n/get project.mcu\nquit\n'),
                       out,session=session,grounded_calculations=True)
            router.propose_facts.assert_called_once_with(SOURCE,[])
            router.route.assert_not_called()
            self.assertIn('session_learning_preview',out.getvalue())
            self.assertEqual(len(session.knowledge.facts()),2 if confirmation=='yes' else 0)

    def test_model_cannot_execute_and_parent_checks_source(self):
        result={'reply':{'kind':'answer','text':json.dumps(DOC)},'usage':None}
        with mock.patch.object(chat.subprocess,'run',return_value=subprocess.CompletedProcess([],0,json.dumps(result),'')) as run:
            router=chat.Router(8080,adaptive=True,conversation_preview=True)
            self.assertEqual(router.propose_facts(SOURCE,[])['document'],DOC)
            req=json.loads(run.call_args.kwargs['input'])
            self.assertTrue(req['fact_extract'])
            self.assertNotIn('history',req)
            with self.assertRaisesRegex(ValueError,'LEARN_UNBOUND'):
                router.propose_facts('Other facts',[])

    def test_extraction_is_separate_prompt_and_bounded(self):
        task=json.dumps({'source':SOURCE,'existing_keys':['project.mcu']})
        response=mock.Mock(status=200)
        response.getheader.return_value='identity'
        response.read.return_value=json.dumps({'choices':[{'finish_reason':'stop','message':{'content':json.dumps(DOC)}}]}).encode()
        with mock.patch.object(chat.http.client,'HTTPConnection') as conn:
            conn.return_value.getresponse.return_value=response
            chat.request_route(8080,'local',task,adaptive=True,plain_chat=True,fact_extract=True)
            payload=json.loads(conn.return_value.request.call_args.args[2])
            self.assertEqual(payload['max_tokens'],256)
            self.assertEqual(len(payload['messages']),2)
            self.assertIn('exact quote',payload['messages'][0]['content'])
            self.assertNotIn('tools',payload)
        with self.assertRaisesRegex(ValueError,'LEARN_MODE'):
            chat.request_route(8080,'local',task,adaptive=True,plain_chat=True,fact_extract=True,history=[])
