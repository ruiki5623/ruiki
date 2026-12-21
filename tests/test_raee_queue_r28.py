from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from ruiki import raee_r28 as supervisor
from ruiki import raee_queue_r28 as queue


class QueueTests(unittest.TestCase):
    def test_dag_validation_and_independent_task(self):
        with self.assertRaisesRegex(ValueError, "CYCLE"):
            queue.validate_registry((queue.Task("a", ("b",)), queue.Task("b", ("a",))))
        with self.assertRaisesRegex(ValueError, "INVALID"):
            queue.validate_registry((queue.Task("a"), queue.Task("a")))
        tasks = (queue.Task("a", priority=2), queue.Task("b", ("a",)), queue.Task("c"))
        queue.validate_registry(tasks)
        history = [{"task": "a", "status": "FAILED"}]
        self.assertEqual(queue.next_task(tasks, history, 1).name, "c")

    def test_interrupt_resume_and_deduplicate_completed_tasks(self):
        with TemporaryDirectory() as folder:
            args = SimpleNamespace(output_dir=Path(folder), retry_budget=1)
            diagnostics = supervisor.new_diagnostics()
            evidence = {"status": "PASS"}
            batch = {"status": "REVIEW_REQUIRED", "evidence": {"batch": evidence}}
            profile = {"status": "REVIEW_REQUIRED", "evidence": {"profile": evidence}}
            with patch.object(queue, "source_digest", return_value="fixed"), \
                    patch.object(queue, "stop_reason", return_value=None), \
                    patch.object(queue, "run_worker", side_effect=[
                        batch, {"status": "CANCELED_RESOURCE_OR_ACTIVITY"}, profile]) as worker:
                self.assertEqual(queue.run_queue(None, args, 0, diagnostics)["status"],
                                 "CANCELED_RESOURCE_OR_ACTIVITY")
                self.assertEqual(queue.run_queue(None, args, 0, diagnostics)["status"], "REVIEW_REQUIRED")
                self.assertEqual(queue.run_queue(None, args, 0, diagnostics)["status"], "REVIEW_REQUIRED")
            self.assertEqual([call.args[3] for call in worker.call_args_list], ["batch", "profile", "profile"])

    def test_crash_checkpoint_consumes_retry_and_fails_closed_when_source_changes(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            args = SimpleNamespace(output_dir=root, retry_budget=0)
            queue.write_latest(root / "raee-queue.json", {
                "schema": queue.SCHEMA, "source_sha256": "fixed", "max_attempts_per_task": 1,
                "attempts": [{"task": "batch", "status": "RUNNING"}],
            }, schema=queue.SCHEMA)
            with patch.object(queue, "source_digest", return_value="fixed"), \
                    patch.object(queue, "run_worker") as worker:
                result = queue.run_queue(None, args, 0, supervisor.new_diagnostics())
                self.assertEqual(result["status"], "QUEUE_INCOMPLETE")
                self.assertFalse(result["resumable"])
                worker.assert_not_called()
            with patch.object(queue, "source_digest", return_value="changed"):
                with self.assertRaisesRegex(ValueError, "IDENTITY"):
                    queue.run_queue(None, args, 0, supervisor.new_diagnostics())


class DiagnosticsTests(unittest.TestCase):
    @patch.object(supervisor, "foreground_busy", return_value=False)
    def test_reasons_are_independent_and_bounded(self, busy):
        args = SimpleNamespace(idle_minutes=1, cpu_percent=60, gpu_max_temp_c=80, vram_gb=6)
        monitor = Mock()
        monitor.sample.return_value = (3, 90, 0)
        diagnostics = supervisor.new_diagnostics()
        with patch.object(supervisor, "gpu_sample", return_value=(85, 4000)):
            for _ in range(100):
                reasons = supervisor.observe_admission(monitor, args, diagnostics)
        self.assertEqual(set(reasons), {"idle_threshold", "cpu_threshold", "ram_threshold",
                                        "gpu_temperature_threshold", "gpu_vram_threshold"})
        self.assertEqual(diagnostics["reasons"]["idle_threshold"], 100)
        self.assertEqual(len(diagnostics["extrema"]), 5)
        monitor.sample = Mock(side_effect=OSError)
        self.assertEqual(supervisor.observe_admission(monitor, args, diagnostics),
                         ["system_telemetry_unavailable"])

    def test_missing_individual_counters(self):
        self.assertEqual(supervisor.admission_reasons(None, None, None),
                         ["idle_unavailable", "cpu_unavailable", "ram_unavailable"])

    def test_foreground_preempts_sampling(self):
        monitor = Mock()
        diagnostics = supervisor.new_diagnostics()
        with patch.object(supervisor, "foreground_busy", return_value=True):
            self.assertEqual(supervisor.observe_admission(monitor, None, diagnostics),
                             ["foreground_busy"])
        monitor.sample.assert_not_called()
        self.assertEqual(diagnostics["reasons"]["foreground_busy"], 1)
