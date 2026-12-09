"""Fail-closed backend selection and revision identity regressions."""
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from ruiki import cipher_probe_r27 as p
from ruiki.personal import Library
from ruiki.workflow import Step, read_library


class SecurityCoreTests(TestCase):
    def test_stock_sqlite_rejected_before_disk(self):
        with mock.patch.object(p,"TemporaryDirectory") as directory:
            report=p.evaluate(sqlite3)
            directory.assert_not_called()
        self.assertEqual(report["status"],"FAIL")
        self.assertEqual(report["failed_stage"],"cipher_backend")
        self.assertEqual(report["live_data_security"],"BLOCKED")

    def test_missing_backend_no_fallback(self):
        with mock.patch.object(p.importlib,"import_module",side_effect=ImportError("fixture")),mock.patch.object(p,"evaluate") as evaluate:
            report=p.run()
            evaluate.assert_not_called()
        self.assertEqual(report["status"],"NOT_RUN")
        self.assertEqual(report["reason"],"BACKEND_UNAVAILABLE")

    def test_key_validation_and_marker_detection(self):
        with mock.patch.object(p,"_cipher_version"), mock.patch.object(sqlite3,"connect") as connect:
            with self.assertRaisesRegex(ValueError,"KEY_LENGTH"):
                p._key(connect,b"x")
            connect.execute.assert_not_called()
        with TemporaryDirectory() as tmp:
            directory=Path(tmp)
            (directory/"fixture.db").write_bytes(b"syntheticmarker")
            with self.assertRaisesRegex(ValueError,"PLAINTEXT_MARKER"):
                p._inspect(directory,"syntheticmarker")

    def test_current_key_mismatch_not_returned_or_revoked(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"notes.db"
            lib=Library(path)
            try:
                lib.put("a","alpha marker")
                lib.put("b","beta marker")
                lib.db.execute("UPDATE current SET revision=(SELECT revision FROM current WHERE key='b') WHERE key='a'")
                lib.db.commit()
                self.assertIsNone(lib.get("a"))
                self.assertEqual(lib.search("alpha"),[])
                self.assertEqual([r["key"] for r in lib.search("beta")],["b"])
                self.assertIsNone(read_library(path,Step("note","a")))
                with self.assertRaisesRegex(ValueError,"NO_ACTIVE_REVISION"):
                    lib.put("a","",revoke=True)
                self.assertEqual(lib.get("b")["body"],"beta marker")
            finally:
                lib.close()
