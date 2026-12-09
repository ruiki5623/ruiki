"""Test imports in a fresh interpreter, without test-suite sys.path edits."""
import os
from pathlib import Path
import subprocess
import sys
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[1]


class CleanRuntimeImportTests(TestCase):
    def test_clean_checkout_runtime_imports(self):
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        proc = subprocess.run(
            [sys.executable, "-B", "-c",
             "from scripts.diagnose_r25 import verified_install; "
             "from ruiki.desktop import start_model; print('IMPORT OK')"],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("IMPORT OK", proc.stdout)

    def test_evaluator_direct_script_help(self):
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT/"scripts"/"evaluate_ai.py"), "--help"],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("usage:", proc.stdout)
