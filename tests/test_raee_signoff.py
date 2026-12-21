import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from ruiki import raee_r28 as runner, raee_queue_r28 as queue
from ruiki.raee_signoff import signoff


class SignoffTests(unittest.TestCase):
    def test_rejection_is_not_approval(self):
        for key in ("proposal", "evidence"):
            proposal = {"decision": "REJECT"}
            result = {"status": "REVIEW_REQUIRED",
                      key: proposal if key == "proposal" else {"proposal": proposal}}
            message = signoff(result, "on", saved=True, hour=2, elapsed=4000)
            self.assertIn("không đạt", message)
            self.assertIn("vẫn còn thức", message)
            self.assertNotIn("đủ điều kiện", message)

    def test_modes(self):
        for mode in ("on", "semi", "off"):
            message = signoff({"status": "REVIEW_REQUIRED"}, mode,
                              saved=True, hour=23, elapsed=3601)
            self.assertEqual("một tiếng" in message, mode == "on")
            self.assertEqual("vẫn còn thức" in message, mode == "on")
            self.assertEqual("Ruiki" in message, mode != "off")

    def test_interrupted_queue(self):
        for retries in (0, 1):
            with TemporaryDirectory() as folder, patch.object(queue, "stop_reason", return_value=None), \
                    patch.object(queue, "run_worker", side_effect=KeyboardInterrupt):
                args = SimpleNamespace(output_dir=Path(folder), retry_budget=retries)
                result = queue.run_queue(None, args, 0, {})
                message = signoff(result, "off", saved=False, hour=1, elapsed=0)
                self.assertTrue((Path(folder) / "raee-queue.json").exists())
                self.assertIn("raee-queue.json", message)
                self.assertEqual("--queue" in message, bool(retries))

    def test_console_and_failed_write(self):
        for blocked in (True, False):
            with TemporaryDirectory() as folder:
                root = Path(folder)
                report = root / "raee-latest.json"
                if blocked:
                    report.write_text("{}")
                out, err = io.StringIO(), io.StringIO()
                platform = SimpleNamespace(**{**vars(runner.os), "name": "nt"})
                with patch.object(runner, "os", platform), patch.object(runner, "WindowsMonitor"), \
                        patch.object(runner, "observe_admission", return_value=[]), \
                        patch.object(runner, "stop_reason", return_value=None), \
                        patch.object(runner, "run_worker", return_value={"status": "REVIEW_REQUIRED"}), \
                        redirect_stdout(out), redirect_stderr(err):
                    code = runner.main(["--output-dir", folder, "--emotion", "off"])
                self.assertEqual(code, 2 if blocked else 0)
                self.assertEqual(out.getvalue(), "" if blocked else "REVIEW_REQUIRED\n")
                self.assertFalse((root / "raee.lock").exists())
                self.assertEqual("Đã lưu báo cáo" in err.getvalue(), not blocked)
                self.assertTrue(err.getvalue().rstrip().endswith("RAEE: SLEEP"))
