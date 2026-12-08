from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from ruiki.result_check import check_result
from ruiki.workflow import Step,find_files

class ResultCheckTests(TestCase):
    def test_file_present_missing_partial_and_scope(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)/"root"
            root.mkdir()
            path=root/"ESP32.ino"
            path.write_text("fixture")
            s=Step("files","ESP32")
            data=find_files(root,s.value)
            self.assertTrue(check_result(s,data,root=root).ok)
            data["complete"]=False
            self.assertEqual(check_result(s,data,root=root).label,"PARTIAL")
            outside=Path(tmp)/"ESP32.ino"
            outside.write_text("fixture")
            data["paths"]=[str(outside)]
            self.assertFalse(check_result(s,data,root=root).ok)
            data["paths"]=[str(path)]
            path.unlink()
            self.assertFalse(check_result(s,data,root=root).ok)

    def test_notes_and_browser(self):
        s=Step("note","device")
        self.assertFalse(check_result(s,None).ok)
        row={"key":"device","id":1,"revoked":0,"body":"OMEGA"}
        self.assertTrue(check_result(s,row).ok)
        row["revoked"]=1
        self.assertFalse(check_result(s,row).ok)
        self.assertFalse(check_result(Step("notes","x"),[]).ok)
        self.assertEqual(check_result(Step("open","https://chatgpt.com/"),True).label,"OBSERVATION_REQUIRED")

    def test_source_destinations(self):
        row={"title":"ESP32","url":"https://vi.wikipedia.org/?curid=123"}
        s=Step("wiki","ESP32")
        self.assertTrue(check_result(s,[row]).ok)
        for bad in ("http://vi.wikipedia.org/?curid=123","https://vi.wikipedia.org.evil.example/?curid=123","https://vi.wikipedia.org/?curid=123&x=1","https://vi.wikipedia.org/?curid=abc"):
            self.assertFalse(check_result(s,[dict(row,url=bad)]).ok)
        video=Step("videos","song")
        self.assertTrue(check_result(video,[{"title":"Song","url":"https://www.youtube.com/watch?v=dQw4w9WgXcQ"}]).ok)
        self.assertFalse(check_result(video,[]).ok)
