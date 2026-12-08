from pathlib import Path
from tempfile import TemporaryDirectory
import json
from unittest import TestCase,mock
from ruiki import workflow as w
from ruiki.personal import Library

class OptimizationTests(TestCase):
    def test_scan_filters_before_explicit_stat(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"sub").mkdir()
            for n in range(100):
                (root/f"unrelated-{n}.txt").touch()
            (root/"sub"/"ESP32.ino").touch()
            result=w.find_files(root,"ESP32")
            self.assertTrue(result["complete"])
            self.assertEqual(result["scanned"],102)
            self.assertEqual(result["entry_metadata_checks"],2)
            self.assertEqual(result["paths"],[str((root/"sub"/"ESP32.ino").resolve())])

    def test_readonly_existing_library(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"notes.db"
            lib=Library(path)
            try:
                lib.put("a","ESP32 old")
                lib.put("a","ESP32 latest")
            finally:
                lib.close()
            before=path.read_bytes()
            with mock.patch.object(w,"Library",side_effect=AssertionError("write initializer")):
                self.assertEqual(w.read_library(path,w.Step("note","a"))["body"],"ESP32 latest")
                self.assertEqual(len(w.read_library(path,w.Step("notes","ESP32"))),1)
            self.assertEqual(path.read_bytes(),before)

    def test_direct_route_never_calls_model(self):
        with mock.patch.object(w.http.client,"HTTPConnection",side_effect=AssertionError("network")):
            p=w.deterministic_proposal("đọc ghi chú thiết bị\ntìm file ESP32")
            self.assertEqual(p.model_requests,0)
            self.assertEqual(p.usage["total_tokens"],0)
            self.assertEqual(w.PlanRun(p.text).state,"READY")
            self.assertIsNone(w.deterministic_proposal("hãy giải thích cho tôi về PWM"))

    def test_observed_usage_not_invented(self):
        doc={"choices":[{"finish_reason":"stop","message":{"content":'{"steps":["mở youtube"]}'}}],
             "usage":{"prompt_tokens":123,"completion_tokens":9,"total_tokens":132}}
        response=mock.Mock(status=200)
        response.getheader.return_value="identity"
        with mock.patch.object(w.http.client,"HTTPConnection") as conn:
            conn.return_value.getresponse.return_value=response
            response.read.return_value=json.dumps(doc).encode()
            result=w.model_proposal("hãy mở trang video")
            self.assertEqual(result.route,"local_model")
            self.assertEqual(result.model_requests,1)
            self.assertEqual(result.usage["total_tokens"],132)
            conn.return_value.request.assert_called_once()
            del doc["usage"]
            response.read.return_value=json.dumps(doc).encode()
            self.assertIsNone(w.model_proposal("hãy mở trang video").usage)
