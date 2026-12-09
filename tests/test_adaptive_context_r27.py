"""Deterministic selection and request budgets, not model quality."""
import io
import json
import subprocess
from unittest import TestCase,mock
from ruiki import chat
from ruiki.memory import encode
from ruiki.session_knowledge_r27 import SessionKnowledge,validate_context,ADAPTIVE_HISTORY_BYTES,CONTEXT_BYTES


def fixture():
    k=SessionKnowledge()
    for key,value in [('fan.goal','Quiet operation'),('fan.constraint','35°C'),
                      ('fan.board','STM32'),('printer.model','PX-12'),('printer.paper','A5')]:
        k.set_fact(key,value)
    return k


class AdaptiveContextTests(TestCase):
    def test_unique_group_preserves_constraints(self):
        k=fixture()
        _,data=k.adaptive_select('STM32',[])
        self.assertEqual({r['key'] for r in data['facts']},{'fan.goal','fan.constraint','fan.board'})
        self.assertEqual(data['omitted_facts'],2)

    def test_ambiguous_or_no_match_is_conservative(self):
        k=fixture()
        for q in ('hello','STM32 PX-12'):
            _,data=k.adaptive_select(q,[])
            self.assertEqual(len(data['facts']),5)
            self.assertEqual(data['omitted_facts'],0)

    def test_explicit_focus_exact_prefix(self):
        k=fixture()
        k.set_fact('fanatic.label','OTHER')
        _,data=k.adaptive_select('PX-12',[],'fan')
        self.assertEqual({r['key'] for r in data['facts']},{'fan.goal','fan.constraint','fan.board'})
        self.assertEqual(data['focus'],'fan')
        self.assertEqual(data['omitted_facts'],3)
        data['facts'].append(k.get_fact('fanatic.label'))
        with self.assertRaises(ValueError):
            validate_context(data)

    def test_budget_and_recovery_after_trim(self):
        s=chat.Session(structured=True,adaptive_context=True)
        s.remember('project label is NOVA-9','x'*300)
        for i in range(5):
            s.remember('other turn '+str(i),'y'*500)
        recent,data=s.knowledge.adaptive_select('project label',s.history)
        self.assertLessEqual(len(encode(recent)),ADAPTIVE_HISTORY_BYTES)
        self.assertLessEqual(len(encode(data)),CONTEXT_BYTES)
        self.assertEqual(recent,s.history[-len(recent):])
        self.assertTrue(any('NOVA-9' in r['text'] for r in data['user_turns']))
        self.assertEqual(len(s.history),6)

    def test_router_opt_in_and_legacy(self):
        r=chat.Router(8080,adaptive=True,conversation_preview=True)
        response={'reply':{'kind':'answer','text':'fixture'},'usage':None}
        with mock.patch.object(chat.subprocess,'run',return_value=subprocess.CompletedProcess([],0,json.dumps(response),'')) as run:
            for enabled in (False,True):
                s=chat.Session(structured=True,adaptive_context=enabled)
                s.knowledge=fixture()
                if enabled:s.set_focus('fan')
                r.route('STM32',session=s)
                req=json.loads(run.call_args.kwargs['input'])
                self.assertEqual('omitted_facts' in req['session_context'],enabled)
                self.assertEqual(len(req['session_context']['facts']),3 if enabled else 5)

    def test_focus_control_and_reset(self):
        r=mock.Mock(adaptive=True,conversation_preview=True)
        s=chat.Session(structured=True,adaptive_context=True)
        out=io.StringIO()
        chat.shell(r,io.StringIO('/focus fan\n/focus\n/reset\n/focus\nquit\n'),out,
                   session=s,grounded_calculations=True)
        self.assertIsNone(s.focus)
        self.assertIn('"focus": "fan"',out.getvalue())
        self.assertIn('"focus": null',out.getvalue())
        r.route.assert_not_called()
