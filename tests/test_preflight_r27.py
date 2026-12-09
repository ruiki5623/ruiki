from pathlib import Path
from unittest import TestCase,mock
from ruiki import preflight_r27 as p


class PreflightTests(TestCase):
    def test_offline_scope_and_optional_checks(self):
        with mock.patch.object(p,"chrome_path",return_value=None), mock.patch.object(p.importlib.util,"find_spec",return_value=None):
            report=p.preflight(Path("nonexistent-baseline"))
        self.assertEqual(report["checks"]["sqlite_fts5"]["status"],"PASS")
        self.assertEqual(report["checks"]["synthetic_transfer"]["status"],"PASS")
        self.assertEqual(report["checks"]["baseline_hashes"]["status"],"NOT_RUN")
        self.assertEqual(report["checks"]["tk_root"]["status"],"NOT_RUN")
        self.assertEqual(report["model_status"],"NOT_VERIFIED")
        self.assertEqual(report["acceptance"],"NOT_ASSESSED")
        self.assertEqual(report["holdout"],"NOT_ACCESSED")
        self.assertEqual(report["live_data_security"]["status"],"BLOCKED")
        self.assertTrue(report["live_data_security"]["encrypted_backup_is_not_live_encryption"])
        self.assertEqual(report["checks"]["synthetic_transfer"]["detail"]["reads"],{"baseline":12,"candidate":6})
    def test_baseline_failure_separate_from_offline(self):
        report=p.preflight(Path("nonexistent-baseline"),verify_baseline=True)
        self.assertEqual(report["checks"]["baseline_hashes"]["status"],"FAIL")
        self.assertFalse(report["checks"]["baseline_hashes"]["required"])
        self.assertEqual(report["model_status"],"NOT_VERIFIED")
        self.assertEqual(report["checks"]["synthetic_transfer"]["status"],"PASS")
