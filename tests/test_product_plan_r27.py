"""Product plan integration using existing engine, synthetic directories."""
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,mock
from ruiki.product_runtime import ProductRuntime
from ruiki.product_plan import ProductPlan
from ruiki.workflow import PlanProposal
from ruiki.session_goals_r27 import declare,observe


class ProductPlanTests(TestCase):
    def test_confirmed_multistep_name_lookup(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'alpha.txt').write_text('synthetic contents not disclosed')
            (root/'beta.txt').write_text('synthetic contents not disclosed')
            r=ProductRuntime()
            out=io.StringIO()
            events=[]
            with mock.patch.object(r.router,'route') as chat:
                r.run(io.StringIO('/plan tìm file alpha | tìm file beta\nyes\n/plan-scope '+tmp+'\nyes\n/plan-next\nyes\n/plan-next\nyes\nquit\n'),out,on_input=events.append)
            self.assertIn('"state": "DONE"',out.getvalue())
            self.assertIn('alpha.txt',out.getvalue())
            self.assertNotIn('synthetic contents not disclosed',out.getvalue())
            self.assertEqual(events.count('confirm'),4)
            chat.assert_not_called()

    def test_denied_step_and_partial_failure(self):
        with TemporaryDirectory() as tmp:
            r=ProductRuntime()
            p=r.plan
            out=[]
            p.command('/plan tìm file alpha',out.append,lambda _: 'yes')
            p.command('/plan-scope '+tmp,out.append,lambda _: 'yes')
            with mock.patch('ruiki.product_plan.find_files') as find:
                p.command('/plan-next',out.append,lambda _: 'no')
                find.assert_not_called()
            path=Path(tmp)/'alpha.txt'
            path.touch()
            with mock.patch('ruiki.product_plan.find_files',return_value={'paths':[str(path)],'root':tmp,'complete':False}):
                p.command('/plan-next',out.append,lambda _: 'yes')
            self.assertEqual(p.run.state,'STOPPED')
            self.assertEqual(p.run.failure_code,'PARTIAL')
            p.command('/plan-recover',out.append,lambda _: 'yes')
            self.assertEqual(p.run.state,'READY')
            p.command('/plan-next',out.append,lambda _: 'yes')
            self.assertEqual(p.run.state,'DONE')

    def test_goal_gate_and_revision(self):
        r=ProductRuntime()
        p=r.plan
        k=r.session.knowledge
        declare(k,'fan.temp','< 35 °C')
        yes=lambda _: 'yes'
        out=[]
        p.command('/plan tìm file alpha',out.append,yes)
        p.command('/plan-goal fan',out.append,yes)
        with self.assertRaisesRegex(ValueError,'PLAN_GOAL_NOT_MET'):
            p.command('/plan-next',out.append,yes)
        observe(k,'fan.temp','34 °C')
        declare(k,'fan.temp','< 33 °C')
        with self.assertRaisesRegex(ValueError,'PLAN_GOAL_CHANGED'):
            p.command('/plan-next',out.append,yes)
        self.assertEqual(p.run.cursor,0)

    def test_model_plan_non_file_rejected(self):
        r=ProductRuntime()
        p=r.plan
        with mock.patch('ruiki.product_plan.bounded_proposal',return_value=PlanProposal('mở google','local_model',0.1,1,None)):
            with self.assertRaisesRegex(ValueError,'PRODUCT_PLAN_FILE_LOOKUP_ONLY'):
                p.command('/plan-ai hãy lập kế hoạch',lambda x:None,lambda _:self.fail('unexpected approval'))
        self.assertIsNone(p.run)

    def test_reset_clears_plan(self):
        r=ProductRuntime()
        out=io.StringIO()
        r.run(io.StringIO('/plan tìm file alpha\nyes\n/reset\n/plan-status\nquit\n'),out)
        self.assertIn('"state": "NO_PLAN"',out.getvalue())
        self.assertIsNone(r.plan.run)
