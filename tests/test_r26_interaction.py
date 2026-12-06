"""R26 development regressions, derived from observed failure classes, not holdout."""
import io
import unittest
from unittest.mock import patch

from ruiki.chat import Router, Session, adaptive_reply, proposal, shell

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
