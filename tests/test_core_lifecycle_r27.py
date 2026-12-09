"""Synthetic lifecycle and partial-result regression; no external calls."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from ruiki.workflow import PlanRun, Step, find_files
from ruiki.result_check import check_result
from ruiki.skills_r27 import SkillBook


class LifecycleTests(TestCase):
    def test_pause_resume_preserves_completed_steps(self):
        p = PlanRun.from_task("@local đọc ghi chú a\nđọc ghi chú b")
        p.begin()
        p.finish(True, "fixture")
        p.pause()
        self.assertEqual(p.state, "PAUSED")
        self.assertEqual(p.progress()["completed"], 1)
        with self.assertRaises(ValueError):
            p.begin()
        with self.assertRaisesRegex(ValueError, "RESUME_DENIED"):
            p.resume()
        p.resume(approved=True)
        self.assertEqual(p.begin(), Step("note", "b"))
        p.finish(True, "fixture")
        self.assertEqual(p.state, "DONE")
        self.assertEqual([r[0] for r in p.attempt_log], [0, 1])

    def test_pause_cannot_cancel_running_or_resume_stopped(self):
        p = PlanRun("đọc ghi chú a")
        p.begin()
        with self.assertRaises(ValueError):
            p.pause()
        with self.assertRaises(ValueError):
            p.stop()
        p.finish(False, "fixture")
        with self.assertRaises(ValueError):
            p.resume(approved=True)
        q = PlanRun("đọc ghi chú a")
        q.pause()
        q.stop()
        self.assertEqual(q.state, "STOPPED")
        with self.assertRaises(ValueError):
            q.resume(approved=True)

    def test_done_is_terminal(self):
        p = PlanRun("đọc ghi chú a")
        p.begin()
        p.finish(True, "fixture")
        original = p.progress()
        p.stop()
        self.assertEqual(p.progress(), original)
        with self.assertRaises(ValueError):
            p.resume(approved=True)

    def test_resume_rechecks_binding(self):
        p = PlanRun("đọc ghi chú a")
        p.pause()
        p.text = "đọc ghi chú b"
        with self.assertRaisesRegex(ValueError, "PLAN_CHANGED"):
            p.resume(approved=True)
        self.assertEqual(p.state, "PAUSED")

    def test_partial_hit_not_completed_or_learned(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"ESP32.ino").write_text("fixture")
            p = PlanRun("tìm file ESP32")
            s = p.begin()
            scan = find_files(root, s.value)
            scan["complete"] = False
            result = check_result(s, scan, root=root)
            self.assertEqual(result.label, "PARTIAL")
            self.assertFalse(result.ok)
            p.finish(result.ok, result.detail, failure_code=result.label)
            self.assertEqual(p.state, "STOPPED")
            self.assertEqual(p.cursor, 0)
            self.assertEqual(p.recovery_advice().category, "LOCAL_SCOPE")
            with SkillBook(root/"skills.db") as book:
                with self.assertRaises(ValueError):
                    book.save("partial", p, observed=True)
            p.recover(approved=True)
            self.assertEqual(p.begin(), s)
            complete = check_result(s, find_files(root, s.value), root=root)
            self.assertTrue(complete.ok)
            p.finish(complete.ok, complete.detail)
            self.assertEqual(p.state, "DONE")
            self.assertEqual([r[2] for r in p.attempt_log], [False, True])

    def test_attempt_budget_fail_closed(self):
        p = PlanRun("đọc ghi chú a")
        p.attempt_log = [(0, "note", False, "UNKNOWN", 0.0)] * p.progress()["max_attempts"]
        with self.assertRaisesRegex(ValueError, "PLAN_ATTEMPT_BUDGET"):
            p.begin()
        self.assertEqual(p.state, "READY")
