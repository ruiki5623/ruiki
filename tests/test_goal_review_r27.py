import json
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

    def test_profile_and_negative_control(self):
        r=g.profile_snapshot(2)
        self.assertEqual(r["status"],"PASS")
        self.assertEqual(len(r["cases"]),5)
        self.assertEqual(r["latency_acceptance"],"NOT_ASSESSED")
        for c in r["cases"]:
            self.assertEqual(len(c["pairs"]),2)
            self.assertEqual(c["pairs"][0]["order"],["baseline","candidate"])
            self.assertEqual(c["pairs"][1]["order"],["candidate","baseline"])
            self.assertTrue(c["source_unchanged"])
        real=g.batch_snapshot
        def broken(*args,**kw):
            result=real(*args,**kw)
            result["rows"]={}
            return result
        with mock.patch.object(g,"batch_snapshot",side_effect=broken):
            failed=g.profile_snapshot(2)
            self.assertEqual(failed["status"],"FAIL")
            self.assertTrue(all("median_paired_change_percent" not in c for c in failed["cases"]))
        for n in (True,1,101):
            with self.assertRaisesRegex(ValueError,"PROFILE_SAMPLE_LIMIT"):
                g.profile_snapshot(n)

    def test_recovery_cost_and_latest_report(self):
        from ruiki.distill_d01 import experiment
        r=g.recovery_cost(experiment())
        self.assertEqual((r["raw_bytes"],r["initial_bytes"],r["all_projected_recovered_bytes"]),
                         (2709,966,3503))
        self.assertAlmostEqual(r["break_even_recovery_fraction"],1743/2537)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"reports"/"latest.json"
            g.write_latest(path,{"status":"FAIL"})
            g.write_latest(path,{"status":"PASS"})
            self.assertEqual(json.loads(path.read_text()),{"status":"PASS"})
            self.assertEqual(list(path.parent.iterdir()),[path])

    def test_no_acceptance_and_failed_gate(self):
        r = g.review()
        self.assertEqual(r["status"], "PASS_SYNTHETIC_ONLY")
        self.assertEqual(r["acceptance"], "NOT_ASSESSED")
        self.assertEqual(r["holdout"], "NOT_ACCESSED")
        self.assertEqual(r["promotion"], "NOT_AUTHORIZED")
        with mock.patch.object(g, "batch_experiment", return_value={
            "status": "FAIL", "baseline_selects": 1, "candidate_selects": 1, "cases": []}):
            self.assertEqual(g.review()["status"], "FAIL")
