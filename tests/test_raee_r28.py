import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from ruiki import raee_r28

from ruiki.raee_r28 import eligible, review, write_latest, SCHEMA


def evidence():
    batch = {"status": "PASS", "cases": [{"id": i, "pass": True}
                                         for i in range(1, 7)],
             "baseline_selects": 12, "candidate_selects": 6}
    profile = {"pairs_per_case": 20, "cases": [
        {"id": key, "status": "PASS", "source_unchanged": True,
         "warmups_per_arm": 2, "pairs": [{"oracle_pass": True} for _ in range(20)],
         "median_paired_change_percent": -10.0}
        for key in ("one", "two", "four", "duplicate", "missing")]}
    return batch, profile


class IdleGateTests(unittest.TestCase):
    def test_thresholds(self):
        self.assertTrue(eligible(900, 60, 2 * 1024**3))
        self.assertFalse(eligible(899, 20, 4 * 1024**3))
        self.assertFalse(eligible(900, 60.01, 4 * 1024**3))
        self.assertFalse(eligible(900, 20, 2 * 1024**3 - 1))

    def test_missing_and_invalid_telemetry(self):
        for sample in [(None, 20, 4 * 1024**3), (900, None, 4 * 1024**3),
                       (900, float("nan"), 4 * 1024**3), (900, -1, 4 * 1024**3),
                       (True, 20, 4 * 1024**3)]:
            self.assertFalse(eligible(*sample))


class ReviewTests(unittest.TestCase):
    def test_proposal_never_promotes(self):
        result = review(*evidence())
        self.assertEqual(result["decision"], "REVIEW_CANDIDATE")
        self.assertEqual(result["promotion"], "NOT_AUTHORIZED")
        self.assertEqual(result["independent_holdout"], "NOT_RUN")

    def test_failures_and_incomplete_evidence(self):
        batch, profile = evidence()
        profile["cases"][0]["pairs"][0]["oracle_pass"] = False
        self.assertEqual(review(batch, profile)["decision"], "REJECT")
        batch, profile = evidence()
        profile["cases"][0]["median_paired_change_percent"] = 25.01
        self.assertEqual(review(batch, profile)["decision"], "REJECT")
        batch, profile = evidence()
        profile["cases"].pop()
        self.assertEqual(review(batch, profile)["decision"], "REJECT")
        batch, profile = evidence()
        batch["candidate_selects"] = batch["baseline_selects"]
        self.assertEqual(review(batch, profile)["decision"], "REJECT")
        batch, profile = evidence()
        profile["cases"][0]["pairs"].pop()
        self.assertEqual(review(batch, profile)["decision"], "REJECT")


class ReportTests(unittest.TestCase):
    def test_bounded_latest_and_unrelated_file(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "raee-latest.json"
            path.write_text('{"unrelated": true}', encoding="utf-8")
            with self.assertRaises(ValueError):
                write_latest(path, {"schema": SCHEMA})
            self.assertEqual(json.loads(path.read_text()), {"unrelated": True})
            path.unlink()
            write_latest(path, {"schema": SCHEMA, "status": "first"})
            write_latest(path, {"schema": SCHEMA, "status": "second"})
            self.assertEqual(json.loads(path.read_text())["status"], "second")
            self.assertEqual(list(Path(folder).iterdir()), [path])


class SupervisorTests(unittest.TestCase):
    def test_spent_session_budget_prevents_worker_start(self):
        with TemporaryDirectory() as folder:
            args = SimpleNamespace(output_dir=Path(folder), min_free_disk_mib=1)
            with patch.object(raee_r28.mp, "get_context") as context:
                result = raee_r28.run_worker(None, args, session_end=0)
            self.assertEqual(result["status"], "CANCELED_DEADLINE")
            context.assert_not_called()

    def test_insufficient_worker_temp_volume_blocks_execution(self):
        with TemporaryDirectory() as folder:
            args = SimpleNamespace(output_dir=Path(folder), min_free_disk_mib=1)
            with patch.object(raee_r28.shutil, "disk_usage", side_effect=[
                    SimpleNamespace(free=2 * 1024**2), SimpleNamespace(free=0)]):
                self.assertEqual(raee_r28.stop_reason(args, float("inf")), "CANCELED_DISK")

    def test_stop_marker_and_ctrl_c_save_report_and_release_lock(self):
        for marker in (True, False):
            with self.subTest(marker=marker), TemporaryDirectory() as folder:
                output = Path(folder)
                if marker:
                    (output / "raee.stop").touch()
                platform = SimpleNamespace(**{**vars(raee_r28.os), "name": "nt"})
                # A non-Windows host conservatively reports a busy foreground.
                # Supply the idle Windows fixture so Ctrl+C reaches sample().
                with patch.object(raee_r28, "foreground_busy", return_value=False), \
                        patch.object(raee_r28, "WindowsMonitor") as monitor, \
                        patch.object(raee_r28, "os", platform):
                    monitor.return_value.sample.side_effect = KeyboardInterrupt
                    self.assertEqual(raee_r28.main(["--output-dir", folder]), 130)
                    self.assertEqual(monitor.return_value.sample.call_count, 0 if marker else 1)
                report = json.loads((output / "raee-latest.json").read_text())
                self.assertEqual(report["status"], "STOPPED_BY_OWNER")
                self.assertFalse((output / "raee.lock").exists())
                self.assertEqual((output / "raee.stop").exists(), marker)


if __name__ == "__main__":
    unittest.main()
