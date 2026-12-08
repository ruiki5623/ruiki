from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,mock
from ruiki import personal as p


class PersonalTests(TestCase):
    def test_revision_restart_and_revoke(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"notes.db"
            db=p.Library(path)
            db.put("device","DELTA-11")
            db.put("device","OMEGA-52")
            db.close()
            db=p.Library(path)
            try:
                self.assertEqual(db.get("device")["body"],"OMEGA-52")
                self.assertEqual(db.search("DELTA"),[])
                self.assertEqual(len(db.search("OMEGA")),1)
                db.put("device","",revoke=True)
                self.assertIsNone(db.get("device"))
                self.assertEqual(db.search("OMEGA"),[])
                self.assertEqual(len(db.history("device")),3)
            finally:
                db.close()

    def test_scope_literal_and_diacritics(self):
        db=p.Library(":memory:")
        try:
            db.put("a","đèn thông minh")
            db.put("b","máy quạt")
            self.assertEqual([r["key"] for r in db.search("thong minh")],["a"])
            self.assertEqual(db.search('thong OR quat'),[])
            self.assertEqual(db.get("b")["body"],"máy quạt")
        finally:
            db.close()

    def test_quota_rollback(self):
        db=p.Library(":memory:")
        try:
            db.put("a","first")
            with mock.patch.object(p,"MAX_VERSIONS",1), self.assertRaises(ValueError):
                db.put("a","second")
            self.assertEqual(db.get("a")["body"],"first")
            self.assertEqual(len(db.history("a")),1)
        finally:
            db.close()

    def test_import_file_hash_and_limits(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"sample.ino"
            path.write_bytes(b"void setup() {}")
            text,source,digest=p.file_text(path)
            self.assertEqual(text,"void setup() {}")
            self.assertEqual(digest,p.sha256(path.read_bytes()).hexdigest())
            path.write_bytes(b"x"*(p.MAX_TEXT+1))
            with self.assertRaises(ValueError):
                p.file_text(path)
            with self.assertRaises(ValueError):
                p.file_text(Path(tmp)/"tool.exe")

    def test_wikipedia_mock(self):
        obj={"query":{"search":[{"title":"<b>ESP32</b>","snippet":"<span>Microcontroller</span>","pageid":123}]}}
        with mock.patch.object(p,"_get_json",return_value=obj) as get:
            rows=p.wikipedia("ESP32")
            self.assertEqual(rows[0]["title"],"ESP32")
            self.assertEqual(rows[0]["url"],"https://vi.wikipedia.org/?curid=123")
            self.assertEqual(get.call_args.args[0],"vi.wikipedia.org")
        with self.assertRaises(ValueError):
            p.wikipedia("test","evil.example")

    def test_youtube_valid_ids_and_key(self):
        obj={"items":[{"id":{"videoId":"dQw4w9WgXcQ"},"snippet":{"title":"Song","channelTitle":"Channel"}},
                      {"id":{"videoId":"https://evil.example"},"snippet":{}}]}
        with mock.patch.object(p,"_get_json",return_value=obj):
            rows=p.youtube("song","test-key")
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]["url"],"https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        with mock.patch.dict(p.os.environ,{},clear=True),self.assertRaises(ValueError):
            p.youtube("song")

    def test_no_redirect_or_unapproved_provider(self):
        with self.assertRaises(ValueError):
            p._get_json("evil.example","/",{})
        with mock.patch.object(p.http.client,"HTTPSConnection") as connection:
            connection.return_value.getresponse.return_value.status=302
            with self.assertRaisesRegex(ValueError,"PROVIDER_HTTP_302"):
                p._get_json("vi.wikipedia.org","/w/api.php",{})
            connection.return_value.close.assert_called_once()

    def test_revoke_at_quota(self):
        db=p.Library(":memory:")
        try:
            db.put("a","first")
            with mock.patch.object(p,"MAX_VERSIONS",1):
                db.put("a","",revoke=True)
                self.assertIsNone(db.get("a"))
                with self.assertRaises(ValueError):
                    db.put("a","",revoke=True)
                self.assertEqual(len(db.history("a")),2)
        finally:
            db.close()
