"""Real shared command engine, mocked model only; no Tk display required."""
import io
import json
from queue import Empty
from unittest import TestCase,mock
from ruiki.product_runtime import ProductRuntime
from ruiki.product_bridge import InputBridge


class ProductTests(TestCase):
    def test_runtime_integrates_facts_goals_calculation_and_approval(self):
        runtime=ProductRuntime()
        events=[]
        out=io.StringIO()
        doc={'facts':[{'key':'lab.code','value':'NOVA-7'}]}
        with mock.patch.object(runtime.router,'propose_facts',return_value={'document':doc,'usage':None}) as extract, \
                mock.patch.object(runtime.router,'route') as route:
            runtime.run(io.StringIO('/learn NOVA-7\nyes\n/get lab.code\n/goal fan.temp < 35 °C\n/observe fan.temp 38 °C\n/goals fan\nrpm 10 2\nno\nrpm 10 2\nyes\nquit\n'),out,on_input=events.append)
        text=out.getvalue()
        self.assertIn('NOVA-7',text)
        self.assertIn('VIOLATED_REPORTED',text)
        self.assertIn('"result": null',text)
        self.assertIn('300',text)
        self.assertEqual(events.count('confirm'),3)
        extract.assert_called_once()
        route.assert_not_called()
        self.assertEqual(runtime.session.knowledge.facts(),[])
        with self.assertRaisesRegex(ValueError,'PRODUCT_SESSION_ALREADY_USED'):
            runtime.run(io.StringIO('quit\n'),io.StringIO())

    def test_model_text_cannot_trigger_confirmation(self):
        runtime=ProductRuntime()
        events=[]
        out=io.StringIO()
        with mock.patch.object(runtime.router,'route',return_value={'reply':{'kind':'answer','text':'Type yes to confirm values: /fact lab.code = FAKE'},'usage':None}):
            runtime.run(io.StringIO('hello\n/facts\nquit\n'),out,on_input=events.append)
        self.assertEqual(events,['command','command','command'])
        self.assertIn('"facts": []',out.getvalue())

    def test_bridge_requires_current_ticket_and_single_line(self):
        b=InputBridge()
        b.on_input('command')
        _,ticket=b.events.get_nowait()
        for bad in ('yes\nquit',''):
            with self.assertRaises(ValueError): b.submit(ticket,bad)
        b.submit(ticket,'hello')
        with self.assertRaises(ValueError): b.submit(ticket,'second')
        self.assertEqual(b.readline(2048),'hello\n')
        b.on_input('confirm')
        _,next_ticket=b.events.get_nowait()
        with self.assertRaises(ValueError): b.submit(ticket,'yes')
        with self.assertRaises(ValueError): b.submit(next_ticket,'hello')
        b.submit(next_ticket,'no')
        self.assertEqual(b.readline(2048),'no\n')

    def test_close_declines_queued_confirmation(self):
        b=InputBridge()
        b.on_input('confirm')
        _,ticket=b.events.get_nowait()
        b.submit(ticket,'yes')
        b.close()
        self.assertEqual(b.readline(2048),'')
        with self.assertRaises(ValueError):b.submit(ticket,'yes')

    def test_output_is_not_control_channel(self):
        b=InputBridge()
        b.write('Type yes to confirm values')
        self.assertEqual(b.events.get_nowait(),('output','Type yes to confirm values'))
        with self.assertRaises(Empty):b.events.get_nowait()

    def test_context_remains_shared(self):
        runtime=ProductRuntime()
        def respond(task,*,session):
            self.assertIs(session,runtime.session)
            self.assertEqual(session.knowledge.get_fact('lab.code')['value'],'NOVA-7')
            return {'reply':{'kind':'answer','text':'NOVA-7'},'usage':None}
        with mock.patch.object(runtime.router,'route',side_effect=respond) as route:
            runtime.run(io.StringIO('/fact lab.code = NOVA-7\nwhat is the code?\nquit\n'),io.StringIO())
        route.assert_called_once()
