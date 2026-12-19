import socket
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from ruiki.desktop import port_available, wait_for_model_port
from ruiki.music_intent_r28 import music_search


class StartupTests(unittest.TestCase):
    @patch('ruiki.desktop.time.sleep')
    @patch('ruiki.desktop.port_available', side_effect=[False, False, True])
    def test_transient_bind_retries(self, probe, sleep):
        wait_for_model_port(8080)
        self.assertEqual(probe.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_live_listener_still_denied(self):
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            listener.listen()
            self.assertFalse(port_available(listener.getsockname()[1]))


class MusicTests(unittest.TestCase):
    def test_natural_request_produces_only_search(self):
        for text in ('Ruiki ơi, mở giúp tôi bài hát Mây Xanh nhé',
                     'Phát bài Mây Xanh trên YouTube', 'mở nhạc Mây Xanh'):
            url = urlsplit(music_search(text))
            self.assertEqual((url.scheme, url.hostname, url.path),
                             ('https', 'www.youtube.com', '/results'))
            self.assertEqual(parse_qs(url.query), {'search_query': ['Mây Xanh']})

    def test_quoted_or_hypothetical_commands_remain_chat(self):
        for text in ('Đừng mở bài Mây Xanh', 'Nếu mở bài Mây Xanh thì sao?',
                     '"mở bài Mây Xanh"', 'mở bài'):
            self.assertIsNone(music_search(text))
