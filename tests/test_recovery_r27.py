from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,mock
from ruiki.workflow import PlanRun,find_files
from ruiki.result_check import check_result
from ruiki.recovery import advice,exception_code
from ruiki.skills_r27 import SkillBook


class RecoveryR27Tests(TestCase):
    def test_real_file_recovery_and_no_replay_of_completed_step(self):
        with TemporaryDirectory() as tmp:
            a=Path(tmp)/"empty"
            b=Path(tmp)/"correct"
            a.mkdir(); b.mkdir()
            (b/"ESP32.ino").write_text("fixture")
            p=PlanRun("đọc ghi chú thiết bị\ntìm file ESP32")
            p.begin()
            p.finish(True,"fixture note")
            step=p.begin()
            check=check_result(step,find_files(a,step.value),root=a)
            self.assertEqual(check.label,"NOT_FOUND")
            p.finish(check.ok,check.detail,failure_code=check.label)
            self.assertEqual(p.recovery_advice().category,"LOCAL_SCOPE")
            with self.assertRaises(ValueError):
                p.recover()
            p.recover(approved=True)
            self.assertEqual(p.cursor,1)
            self.assertEqual(p.begin(),step)
            check=check_result(step,find_files(b,step.value),root=b)
            self.assertTrue(check.ok)
            p.finish(True,check.detail)
            self.assertEqual(p.state,"DONE")
            self.assertEqual([r[0] for r in p.attempt_log],[0,1,1])
            self.assertEqual([r[2] for r in p.attempt_log],[True,False,True])
            with SkillBook(Path(tmp)/"skills.db") as book:
                with self.assertRaises(ValueError):
                    book.save("recovered",p,observed=True)

    def test_limits_and_manual_stop(self):
        p=PlanRun("tìm file a\ntìm file b\ntìm file c")
        for _ in range(2):
            p.begin()
            p.finish(False,"not found",failure_code="NOT_FOUND")
            p.recover(approved=True)
            p.begin()
            p.finish(True,"found")
        p.begin()
        p.finish(False,"not found",failure_code="NOT_FOUND")
        self.assertIsNone(p.recovery_advice())
        with self.assertRaises(ValueError):
            p.recover(approved=True)
        p=PlanRun("tìm file a")
        p.begin()
        p.finish(False,"not found",failure_code="NOT_FOUND")
        p.stop()
        self.assertIsNone(p.recovery_advice())

    def test_single_retry_and_no_write_or_integrity_recovery(self):
        p=PlanRun("tra wikipedia ESP32")
        p.begin()
        p.finish(False,"network",failure_code="PROVIDER_TRANSPORT")
        p.recover(approved=True)
        p.begin()
        p.finish(False,"network",failure_code="PROVIDER_TRANSPORT")
        self.assertIsNone(p.recovery_advice())
        for kind,code in (("open","PROVIDER_TRANSPORT"),("ask","NOT_FOUND"),("wiki","SOURCE_MISMATCH"),("files","SCOPE_MISMATCH"),("videos","PROVIDER_HTTP_429"),("wiki","PROVIDER_JSON"),("files","UNCLASSIFIED")):
            with self.subTest(kind=kind,code=code):
                self.assertIsNone(advice(kind,code))

    def test_exact_error_codes(self):
        self.assertEqual(exception_code(ValueError("PROVIDER_TRANSPORT")),"PROVIDER_TRANSPORT")
        self.assertEqual(exception_code(ValueError("YOUTUBE_API_KEY_REQUIRED: use browser search instead")),"YOUTUBE_API_KEY_REQUIRED")
        self.assertEqual(exception_code(ValueError("PROVIDER_TRANSPORT extra")),"UNCLASSIFIED")
        self.assertEqual(exception_code(RuntimeError("PROVIDER_TRANSPORT")),"UNCLASSIFIED")

    def test_partial_scan_not_absence(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"a").mkdir()
            (root/"b").mkdir()
            p=PlanRun("tìm file missing")
            step=p.begin()
            scan=find_files(root,step.value,max_entries=1)
            check=check_result(step,scan,root=root)
            self.assertEqual(check.label,"SCAN_INCOMPLETE")
            self.assertFalse(check.ok)

    def test_provider_transport_vs_bad_json(self):
        from ruiki import personal
        with mock.patch.object(personal.http.client,"HTTPSConnection") as conn:
            conn.return_value.request.side_effect=OSError("network")
            with self.assertRaisesRegex(ValueError,"^PROVIDER_TRANSPORT$"):
                personal.wikipedia("ESP32")
        with mock.patch.object(personal.http.client,"HTTPSConnection") as conn:
            response=conn.return_value.getresponse.return_value
            response.status=200
            response.getheader.return_value="identity"
            response.read.return_value=b"{invalid"
            with self.assertRaisesRegex(ValueError,"^PROVIDER_JSON$"):
                personal.wikipedia("ESP32")
