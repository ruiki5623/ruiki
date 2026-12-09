"""One-use reviewed tickets; reset/replay, substitution and withdrawal quotas."""
from dataclasses import replace
import io
from unittest import TestCase, mock
from ruiki import chat
from ruiki.memory import encode
from ruiki.session_knowledge_r27 import SessionKnowledge, FACT_BYTES, reserved_fact_size

DOC={'facts':[{'key':'lab.code','value':'NEW-7'}]}


class LearningTicketTests(TestCase):
    def test_reset_aba(self):
        k=SessionKnowledge()
        k.set_fact('lab.code','OLD-1')
        ticket=k.preview_learning('NEW-7',DOC)
        k.clear()
        k.set_fact('lab.code','OTHER-2')
        self.assertEqual(k._turn,ticket.turn)
        with self.assertRaisesRegex(ValueError,'FACT_STALE'):
            k.commit_learning(ticket)
        self.assertEqual(k.get_fact('lab.code')['value'],'OTHER-2')

    def test_identity_and_public_mutation(self):
        k=SessionKnowledge()
        ticket=k.preview_learning('NEW-7',DOC)
        public=ticket.public()
        public[0]['value']='UNREVIEWED'
        public[0]['span'][0]=999
        other=SessionKnowledge()
        other.preview_learning('NEW-7',DOC)
        for host,t in ((other,ticket),(k,replace(ticket))):
            with self.assertRaisesRegex(ValueError,'FACT_STALE'):
                host.commit_learning(t)
        k.commit_learning(ticket)
        self.assertEqual(k.get_fact('lab.code')['value'],'NEW-7')

    def test_replay_even_idempotent_and_cancel(self):
        k=SessionKnowledge()
        k.set_fact('lab.code','NEW-7')
        ticket=k.preview_learning('NEW-7',DOC)
        before=k._turn
        k.commit_learning(ticket)
        self.assertEqual(k._turn,before)
        with self.assertRaisesRegex(ValueError,'FACT_STALE'):
            k.commit_learning(ticket)
        ticket=k.preview_learning('NEW-7',DOC)
        k.cancel_learning(ticket)
        with self.assertRaisesRegex(ValueError,'FACT_STALE'):
            k.commit_learning(ticket)

    def test_user_turn_forget_and_replacement_invalidate(self):
        for op in ('remember','forget','preview'):
            k=SessionKnowledge()
            k.set_fact('lab.code','OLD')
            ticket=k.preview_learning('NEW-7',DOC)
            if op=='remember': k.remember_user('Other task')
            elif op=='forget': k.forget('lab.code')
            else: k.preview_learning('NEW-7',DOC)
            with self.assertRaisesRegex(ValueError,'FACT_STALE'):
                k.commit_learning(ticket)

    def test_shell_cancellation_and_eof(self):
        for tail in ('no\nquit\n',''):
            r=mock.Mock(adaptive=True,conversation_preview=True)
            r.propose_facts.return_value={'document':DOC,'usage':None}
            s=chat.Session(structured=True)
            chat.shell(r,io.StringIO('/learn NEW-7\n'+tail),io.StringIO(),
                       session=s,grounded_calculations=True)
            self.assertIsNone(s.knowledge._pending)
            self.assertEqual(s.knowledge.facts(),[])

    def test_withdrawal_reserve(self):
        k=SessionKnowledge()
        # Fill close to the admission limit, retaining small values.
        for i in range(8):
            try: k.set_fact('k'+str(i),'x' if i%2 else 'y'*150)
            except ValueError as exc: self.assertEqual(str(exc),'FACT_QUOTA')
        keys=[r['key'] for r in k.facts()]
        self.assertGreater(len(keys),1)
        for i in range(110):
            k.remember_user('event '+str(i))
        for key in keys:
            k.forget(key)
            self.assertLessEqual(len(encode(list(k._facts.values()))),FACT_BYTES)
            self.assertLessEqual(reserved_fact_size(k._facts),FACT_BYTES)
        self.assertEqual(k.facts(),[])
