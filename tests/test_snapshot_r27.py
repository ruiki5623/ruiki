from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from ruiki.personal import Library
from ruiki.snapshot_r27 import snapshot_notes,eligible
from ruiki.workflow import PlanRun
from ruiki.skill_validation_r27 import run_validation


class SnapshotTests(TestCase):
    def test_multiple_keys_and_missing(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"notes.db"
            lib=Library(path)
            try:
                lib.put("a","first")
                lib.put("a","latest")
                lib.put("b","old")
                lib.put("b","",revoke=True)
            finally:
                lib.close()
            plan=PlanRun("đọc ghi chú a\nđọc ghi chú b\nđọc ghi chú a")
            original=path.read_bytes()
            result=snapshot_notes(path,plan)
            self.assertEqual(result["status"],"UNKNOWN")
            self.assertEqual(result["missing"],["b"])
            self.assertEqual(result["actual_reads"],2)
            self.assertEqual(result["rows"]["a"]["body"],"latest")
            self.assertEqual(path.read_bytes(),original)
            self.assertEqual(plan.state,"READY")
            baseline=snapshot_notes(path,plan,deduplicate=False)
            self.assertEqual(baseline["rows"],result["rows"])
            self.assertEqual(baseline["actual_reads"],3)

    def test_denies_mixed_or_started_plan(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"notes.db"
            lib=Library(path); lib.close()
            for text in ("đọc ghi chú a\nmở youtube","tìm ghi chú a","tra wikipedia a"):
                run=PlanRun(text)
                self.assertFalse(eligible(run))
                with self.assertRaisesRegex(ValueError,"SNAPSHOT_EXACT_NOTES_ONLY"):
                    snapshot_notes(path,run)
            run=PlanRun("đọc ghi chú a")
            run.begin()
            with self.assertRaises(ValueError):
                snapshot_notes(path,run)

    def test_synthetic_transfer_oracle(self):
        result=run_validation()
        self.assertEqual(result["status"],"PASS")
        self.assertEqual(len(result["cases"]),6)
        self.assertEqual(result["reads"],{"baseline":12,"candidate":6})
        self.assertTrue(result["dynamic_counterexample_detected"])
        self.assertEqual(result["promotion"],"NOT_AUTHORIZED")
