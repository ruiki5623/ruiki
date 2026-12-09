"""Supervised product reflection; existing skill/evolution validation in RAM."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from ruiki.product_runtime import ProductRuntime
from ruiki.product_reflection import reflection_report


class ProductReflectionTests(TestCase):
    def setUp(self):
        self.runtime=ProductRuntime()
        self.p=self.runtime.plan
        self.out=[]
        self.addCleanup(self.p.reset)

    def cmd(self,task,answer='yes'):
        self.p.command(task,self.out.append,lambda _:answer)

    def complete(self,root,term):
        self.cmd('/plan tìm file '+term)
        self.cmd('/plan-scope '+str(root))
        self.cmd('/plan-next')

    def test_reviewed_template_replay_and_trial(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'alpha.txt').touch()
            (root/'beta.txt').touch()
            self.complete(root,'alpha')
            self.assertEqual(self.p.run.state,'DONE')
            with self.assertRaisesRegex(ValueError,'OWNER_PASS_REQUIRED'):
                self.cmd('/skill-save lookup | alpha')
            self.cmd('/plan-review PASS')
            self.cmd('/skill-save lookup | alpha')
            self.cmd('/skill-replay lookup | beta')
            self.assertIsNone(self.p.scope)
            self.assertEqual(self.p.run.steps[0].value,'beta')
            with self.assertRaisesRegex(ValueError,'PLAN_SCOPE_REQUIRED'):
                self.cmd('/plan-next')
            self.cmd('/plan-scope '+tmp)
            self.cmd('/plan-next')
            self.cmd('/plan-review PASS')
            self.cmd('/skill-stats lookup')
            self.assertEqual(self.out[-1]['stats']['baseline']['pass'],1)
            self.assertEqual(self.out[-1]['promotion'],'NOT_AUTHORIZED')
            self.assertFalse(reflection_report(self.p.run)['semantic_success_verified'])
            self.assertEqual(self.p.reflection.registry().db.execute('PRAGMA database_list').fetchone()[2],'')

    def test_failed_plan_cannot_pass(self):
        with TemporaryDirectory() as tmp:
            self.complete(Path(tmp),'absent')
            self.assertEqual(self.p.run.state,'STOPPED')
            self.cmd('/plan-reflect')
            self.assertEqual(self.out[-1]['attempt_log'][0]['failure'],'NOT_FOUND')
            with self.assertRaisesRegex(ValueError,'INCOMPLETE_CANNOT_PASS'):
                self.cmd('/plan-review PASS')
            self.cmd('/plan-review FAIL')
            with self.assertRaisesRegex(ValueError,'OWNER_PASS_REQUIRED'):
                self.cmd('/skill-save bad | absent')

    def test_revoked_skill_cannot_execute(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'alpha.txt').touch()
            self.complete(root,'alpha')
            self.cmd('/plan-review PASS')
            self.cmd('/skill-save lookup | alpha')
            self.cmd('/skill-replay lookup | alpha')
            self.cmd('/plan-scope '+tmp)
            self.cmd('/skill-revoke lookup')
            with self.assertRaisesRegex(ValueError,'SKILL_NOT_ACTIVE'):
                self.cmd('/plan-next')
            self.assertEqual(self.p.run.cursor,0)

    def test_reset_closes_registry(self):
        self.cmd('/skills')
        self.p.reset()
        self.assertIsNone(self.p.reflection._registry)
        self.assertIsNone(self.p.run)

    def test_no_goal_bound_template(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'alpha.txt').touch()
            self.complete(root,'alpha')
            self.cmd('/plan-review PASS')
            self.p.goal_subject='fan'
            with self.assertRaisesRegex(ValueError,'SKILL_GOAL_BINDING_NOT_PERSISTED'):
                self.cmd('/skill-save lookup | alpha')
