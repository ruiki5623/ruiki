from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from ruiki import goal_review_r27 as g
from ruiki.personal import Library
from ruiki.workflow import PlanRun


class GoalReviewTests(TestCase):
    def test_paired_fixture(self):
        report = g.batch_experiment()
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(len(report["cases"]), 6)
        self.assertEqual(report["baseline_selects"], 15)
        self.assertEqual(report["candidate_selects"], 6)
        self.assertTrue(all(c["pass"] for c in report["cases"]))
        self.assertEqual(report["promotion"], "NOT_AUTHORIZED")

    def test_scope_and_exact_missing(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.db"
            lib = Library(path)
            try:
                lib.put("device", "old")
                lib.put("device", "mới")
            finally:
                lib.close()
            run = PlanRun("đọc ghi chú device\nđọc ghi chú absent")
            result = g.batch_snapshot(path, run)
            self.assertEqual(result["rows"]["device"]["body"], "mới")
            self.assertEqual(result["missing"], ["absent"])
            self.assertEqual(result["status"], "UNKNOWN")
            for invalid in (PlanRun("đọc ghi chú device\nmở youtube"),
                            PlanRun("tìm ghi chú device")):
                with self.assertRaisesRegex(ValueError, "SNAPSHOT_EXACT_NOTES_ONLY"):
                    g.batch_snapshot(path, invalid)
            run.begin()
            with self.assertRaises(ValueError):
                g.batch_snapshot(path, run)

    def test_no_acceptance_and_failed_gate(self):
        r = g.review()
        self.assertEqual(r["status"], "PASS_SYNTHETIC_ONLY")
        self.assertEqual(r["acceptance"], "NOT_ASSESSED")
        self.assertEqual(r["holdout"], "NOT_ACCESSED")
        self.assertEqual(r["promotion"], "NOT_AUTHORIZED")
        with mock.patch.object(g, "batch_experiment", return_value={
            "status": "FAIL", "baseline_selects": 1, "candidate_selects": 1, "cases": []}):
            self.assertEqual(g.review()["status"], "FAIL")
