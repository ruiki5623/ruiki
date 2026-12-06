import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from scripts.verify import Summary, publish, MAX_REPORT
from scripts.bootstrap import provision


class Tests(unittest.TestCase):
    def test_report_replaced(self):
        with TemporaryDirectory() as d:
            for i in range(100): publish(d, {'run': i})
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()), ['latest.json'])
            self.assertEqual(json.loads((Path(d)/'latest.json').read_bytes()), {'run': 99})
    def test_failed_replace_preserves_old(self):
        with TemporaryDirectory() as d:
            p = publish(d, {'run': 1})
            with patch('scripts.verify.os.replace', side_effect=OSError):
                with self.assertRaises(OSError): publish(d, {'run': 2})
            self.assertEqual(json.loads(p.read_bytes()), {'run': 1})
            self.assertEqual(len(list(Path(d).iterdir())), 1)
    def test_report_limit(self):
        with TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, 'REPORT_LIMIT'): publish(d, {'large': 'x'*MAX_REPORT})
            self.assertEqual(list(Path(d).iterdir()), [])
    def test_status_not_pass_on_skip_or_zero(self):
        r = Summary(); self.assertEqual(r.summary()['status'], 'INCOMPLETE')
        r.addSkip(self, 'private marker'); self.assertEqual(r.summary()['status'], 'INCOMPLETE')
        self.assertNotIn('private marker', str(r.summary()))
        r.addFailure(self, None); self.assertEqual(r.summary()['status'], 'FAIL')
    def test_bounded_issues(self):
        r = Summary()
        for _ in range(100): r.addError(self, None)
        self.assertEqual(r.summary()['errors'], 100); self.assertEqual(len(r.issues), 64)
        self.assertTrue(r.summary()['issue_count_truncated'])
    def test_disk_reject_before_creation(self):
        with TemporaryDirectory() as d:
            p = Path(d)/'venv'
            with patch('scripts.bootstrap.shutil.disk_usage') as usage:
                usage.return_value.free = 1
                with self.assertRaisesRegex(ValueError, 'DISK_SPACE'): provision(p, True)
            self.assertFalse(p.exists())
    def test_setup_plan_no_write(self):
        with TemporaryDirectory() as d:
            p = Path(d)/'venv'; result = provision(p)
            self.assertEqual(result['status'], 'plan'); self.assertFalse(p.exists())
            self.assertGreaterEqual(result['disk_free_bytes'], result['minimum_free_bytes'])
