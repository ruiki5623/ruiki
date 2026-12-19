import unittest
from threading import Event
from unittest.mock import patch
from ruiki.interpreter_r28 import offline_vi


class OfflineTests(unittest.TestCase):
    def test_cancel_before_spawn(self):
        stop = Event()
        stop.set()
        with self.assertRaisesRegex(ValueError, 'CANCEL'):
            offline_vi('region', b'', stop)

    @patch('ruiki.product_tasks_r28.run_owned_worker')
    def test_errors_and_limit(self, worker):
        worker.return_value.returncode = 1
        for action, code in [('region', 'OCR'), ('speak', 'VOICE')]:
            with self.assertRaisesRegex(ValueError, code):
                offline_vi(action, b'', Event())
        worker.return_value.returncode = 0
        worker.return_value.stdout = b'x' * 2049
        with self.assertRaisesRegex(ValueError, 'LIMIT'):
            offline_vi('region', b'', Event())
        worker.return_value.stdout = 'Xin chào'.encode()
        self.assertEqual(offline_vi('region', b'', Event()), 'Xin chào')
