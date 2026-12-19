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


class MicrophoneRecoveryTests(unittest.TestCase):
    def test_unplug_releases_stream_and_next_turn_reopens(self):
        import os
        from unittest.mock import MagicMock, Mock
        from ruiki.interpreter_r28 import microphone

        sd = MagicMock(PortAudioError=OSError)
        vosk = Mock()
        vosk.KaldiRecognizer.return_value.Result.return_value = '{"text":"hello"}'
        stream = sd.RawInputStream.return_value
        audio = stream.__enter__.return_value
        audio.active = True
        audio.read_available = 1600
        audio.read.side_effect = [OSError('disconnected'), (bytes(3200), False)]
        with patch.dict(os.environ, RUIKI_VOSK_VI='.'), patch.dict(
                'sys.modules', vosk=vosk, sounddevice=sd):
            with self.assertRaisesRegex(ValueError, 'MIC'):
                microphone('vi-VN', Event())
            stream.__exit__.assert_called_once()
            self.assertEqual(microphone('vi-VN', Event()), 'hello')
            audio.active = False
            with self.assertRaisesRegex(ValueError, 'MIC'):
                microphone('vi-VN', Event())
            self.assertEqual(stream.__exit__.call_count, 3)
            vosk.Model.side_effect = Exception('bad model')
            with self.assertRaisesRegex(ValueError, 'VOSK'):
                microphone('vi-VN', Event())
            self.assertEqual(sd.RawInputStream.call_count, 3)
