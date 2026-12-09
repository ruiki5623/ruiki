"""Consolidation regressions, no model or external filesystem."""
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,mock
from ruiki.product_runtime import ProductRuntime


class ConsolidationTests(TestCase):
    def setUp(self):
        self.r=ProductRuntime()
        self.p=self.r.plan
        self.out=[]
        self.addCleanup(self.p.reset)

    def cmd(self,task,answer='yes'):
        return self.p.command(task,self.out.append,lambda _:answer)

    def test_missing_directory_keeps_shell_alive(self):
        with TemporaryDirectory() as tmp:
            out=io.StringIO()
            missing=str(Path(tmp)/'nonexistent')
            self.r.run(io.StringIO('/plan tìm file alpha\nyes\n/plan-scope '+missing+'\n/plan-status\nquit\n'),out)
            self.assertIn('PLAN_SCOPE_UNAVAILABLE',out.getvalue())
            self.assertIn('"state": "READY"',out.getvalue())

    def test_scope_identity_rechecked_after_approval(self):
        with TemporaryDirectory() as tmp:
            self.cmd('/plan tìm file alpha')
            self.cmd('/plan-scope '+tmp)
            identity=self.p.scope_identity
            with mock.patch.object(self.p,'_scope_identity',side_effect=[identity,(identity[0],identity[1]+1)]), \
                    mock.patch('ruiki.product_plan.find_files') as find:
                with self.assertRaisesRegex(ValueError,'PLAN_SCOPE_CHANGED'):
                    self.cmd('/plan-next')
                find.assert_not_called()
            self.assertEqual(self.p.run.cursor,0)

    def test_scope_change_after_step_denied(self):
        with TemporaryDirectory() as tmp,TemporaryDirectory() as other:
            (Path(tmp)/'alpha.txt').touch()
            self.cmd('/plan tìm file alpha | tìm file beta')
            self.cmd('/plan-scope '+tmp)
            self.cmd('/plan-next')
            self.assertEqual(self.p.run.cursor,1)
            with self.assertRaisesRegex(ValueError,'PLAN_SCOPE_ALREADY_USED'):
                self.cmd('/plan-scope '+other)

    def test_path_budget_not_silent_success(self):
        with TemporaryDirectory() as tmp:
            (Path(tmp)/'alpha.txt').touch()
            self.cmd('/plan tìm file alpha')
            self.cmd('/plan-scope '+tmp)
            with mock.patch('ruiki.product_plan.MAX_PATH_OUTPUT_BYTES',1):
                self.cmd('/plan-next')
            self.assertEqual(self.p.run.state,'STOPPED')
            self.assertEqual(self.p.run.failure_code,'PARTIAL')
            self.assertEqual(self.p.run.cursor,0)

    def test_reviewed_run_cannot_recover(self):
        with TemporaryDirectory() as tmp:
            self.cmd('/plan tìm file alpha')
            self.cmd('/plan-scope '+tmp)
            self.cmd('/plan-next')
            self.cmd('/plan-review FAIL')
            with self.assertRaisesRegex(ValueError,'REVIEWED_RUN_TERMINAL'):
                self.cmd('/plan-recover')
            self.assertEqual(self.p.run.state,'STOPPED')

    def test_unknown_slash_never_sent_to_model(self):
        out=io.StringIO()
        with mock.patch.object(self.r.router,'route') as route:
            self.r.run(io.StringIO('/plan-nex\n/facts\nquit\n'),out)
            route.assert_not_called()
        self.assertIn('UNKNOWN_PRODUCT_COMMAND',out.getvalue())
