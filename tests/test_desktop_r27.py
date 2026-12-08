"""Offline R27 preview tests. No browser launch, network or model inference."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit
from unittest import TestCase, mock
from ruiki import desktop as d


class DesktopTests(TestCase):
    def test_search_unicode_and_encoding(self):
        kind, url = d.parse_command("Tìm kiếm mạng & ESP32")
        self.assertEqual(kind, "open")
        self.assertEqual(urlsplit(url).hostname, "www.google.com")
        self.assertEqual(parse_qs(urlsplit(url).query)["q"], ["mạng & ESP32"])

    def test_youtube_and_chatgpt(self):
        self.assertEqual(d.parse_command("mở youtube"), ("open", d.YOUTUBE))
        self.assertEqual(d.parse_command("mở chatgpt"), ("open", d.CHATGPT))
        _, url = d.parse_command("mở nhạc bài hát")
        self.assertEqual(parse_qs(urlsplit(url).query)["search_query"], ["bài hát"])
        self.assertEqual(d.parse_command("hỏi chatgpt viết code ESP32"), ("ask", "viết code ESP32"))

    def test_video_url_allowlist(self):
        vid = "dQw4w9WgXcQ"
        self.assertEqual(d.watch_url("https://youtu.be/" + vid + "?t=1"), d.YOUTUBE + "watch?v=" + vid)
        for bad in ("https://evil.example/watch?v="+vid, "https://youtube.com.evil.example/watch?v="+vid,
                    "https://user@youtube.com/watch?v="+vid,"https://youtube.com:443/watch?v="+vid,
                    "https://www.youtube.com/watch?v="+vid+"&v="+vid, "file:///tmp/video","invalid"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                d.watch_url(bad)

    def test_unknown_commands_fail_closed(self):
        for bad in ("", "powershell -Command something", "https://example.org", "mở nhạc ", "x"*1600):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                d.parse_command(bad)

    def test_browser_launch_no_shell(self):
        with mock.patch.object(d,"chrome_path",return_value=Path("chrome.exe")), mock.patch.object(d.subprocess,"Popen") as launch:
            d.open_browser(d.CHATGPT)
            launch.assert_called_once_with(["chrome.exe", d.CHATGPT], shell=False)
            with self.assertRaises(ValueError):
                d.open_browser("https://chatgpt.com.evil.example/")
            self.assertEqual(launch.call_count, 1)

    def test_fallback_browser(self):
        with mock.patch.object(d,"chrome_path",return_value=None), mock.patch.object(d.webbrowser,"open",return_value=False):
            with self.assertRaises(RuntimeError):
                d.open_browser(d.YOUTUBE)

    def test_sketch_exclusive_write(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)/"Example"
            folder.mkdir()
            path = folder/"Example.ino"
            d.save_new_sketch(path, "void setup() {}\nvoid loop() {}\n")
            with self.assertRaises(FileExistsError):
                d.save_new_sketch(path, "other")
            self.assertTrue(path.read_text().startswith("void setup"))
            with self.assertRaises(ValueError):
                d.save_new_sketch(folder/"other.ino", "code")

    def test_code_bounds(self):
        for bad in ("", "  ", "\0", "x"*(d.MAX_CODE+1)):
            with self.assertRaises(ValueError):
                d.bounded_code(bad)
