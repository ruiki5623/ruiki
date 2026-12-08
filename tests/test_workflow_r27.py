from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase,mock
from ruiki import workflow as w
from ruiki import native_handoff as n
from ruiki.personal import Library


class WorkflowTests(TestCase):
    def test_plan_precedence_and_state(self):
        p=w.PlanRun("tìm file main.ino\ntra wikipedia ESP32\nhỏi chatgpt giải thích PWM")
        self.assertEqual([s.kind for s in p.steps],["files","wiki","ask"])
        self.assertEqual(p.begin().kind,"files")
        with self.assertRaises(ValueError):
            p.begin()
        p.finish(True,"ok")
        self.assertEqual(p.begin().kind,"wiki")
        p.finish(False,"fail")
        self.assertEqual(p.state,"STOPPED")
        with self.assertRaises(ValueError):
            p.begin()

    def test_done(self):
        p=w.PlanRun("mở youtube")
        p.begin()
        p.finish(True,"launch requested")
        self.assertEqual(p.state,"DONE")

    def test_plan_schema(self):
        self.assertEqual(w.parse_suggestion('{"steps":["tìm file test.py"]}'),"tìm file test.py")
        for invalid in ('{"steps":[]}','{"steps":["powershell foo"]}','{"steps":["mở youtube\\nmở chatgpt"]}',
                        '{"steps":["mở youtube"],"approval":true}','{"steps":["mở youtube"],"steps":["mở chatgpt"]}'):
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                w.parse_suggestion(invalid)

    def test_file_scope_and_bounds(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)/"root"
            root.mkdir()
            (root/"a").mkdir()
            (root/"a"/"test.ino").write_text("code")
            (root/"other.txt").write_text("other")
            (Path(tmp)/"test-outside.ino").write_text("outside")
            result=w.find_files(root,"TEST")
            self.assertEqual(result["paths"],[str((root/"a"/"test.ino").resolve(strict=True))])
            self.assertTrue(Path(result["paths"][0]).samefile(root/"a"/"test.ino"))
            self.assertTrue(result["complete"])
            self.assertFalse(w.find_files(root,"test",max_entries=1)["complete"])

    def test_read_note_not_write(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"db"
            lib=Library(path)
            lib.put("device","OMEGA-52")
            lib.close()
            self.assertEqual(w.read_library(path,w.Step("note","device"))["body"],"OMEGA-52")
            self.assertIsNone(w.read_library(path,w.Step("note","missing")))

    def test_first_run_library_and_meter(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"data"/"notes.db"
            self.assertIsNone(w.read_library(path,w.Step("note","missing")))
            self.assertTrue(path.is_file())
        plan=w.PlanRun("mở youtube")
        with mock.patch.object(w,"monotonic",side_effect=[10,12.5]):
            plan.begin()
            plan.finish(True,"launch requested")
        self.assertEqual(plan.elapsed_seconds,2.5)

    def test_model_suggestion_rejects_truncation(self):
        response=mock.Mock()
        response.status=200
        response.getheader.return_value="identity"
        response.read.return_value=b'{"choices":[{"finish_reason":"length","message":{"content":"{}"}}]}'
        with mock.patch.object(w.http.client,"HTTPConnection") as connection:
            connection.return_value.getresponse.return_value=response
            with self.assertRaises(ValueError):
                w.suggest_plan("open")
            connection.return_value.close.assert_called_once()


class HandoffTests(TestCase):
    def control(self):
        elem=mock.Mock()
        elem.CurrentProcessId=99
        elem.GetRuntimeId.return_value=[1,2,3]
        elem.CurrentIsPassword=False
        elem.CurrentIsEnabled=True
        pattern=mock.Mock()
        pattern.CurrentIsReadOnly=False
        pattern.CurrentValue=""
        pattern.SetValue.side_effect=lambda v:setattr(pattern,"CurrentValue",v)
        c=mock.Mock()
        c.element_info.element=elem
        c.iface_value=pattern
        c.is_visible.return_value=True
        return c

    def test_write_and_verify(self):
        c=self.control()
        self.assertTrue(n.write_empty(c,(99,(1,2,3)),"code"))
        self.assertEqual(c.iface_value.CurrentValue,"code")
        with self.assertRaisesRegex(ValueError,"TARGET_NOT_EMPTY"):
            n.write_empty(c,(99,(1,2,3)),"other")

    def test_deny_stale_password_readonly(self):
        for mode in ("stale","password","readonly","disabled","hidden"):
            c=self.control()
            token=(99,(1,2,3))
            if mode=="stale": token=(98,(1,2,3))
            if mode=="password": c.element_info.element.CurrentIsPassword=True
            if mode=="readonly": c.iface_value.CurrentIsReadOnly=True
            if mode=="disabled": c.element_info.element.CurrentIsEnabled=False
            if mode=="hidden": c.is_visible.return_value=False
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                n.write_empty(c,token,"code")
            c.iface_value.SetValue.assert_not_called()

    def test_no_retry_on_unverified_write(self):
        c=self.control()
        c.iface_value.SetValue.side_effect=None
        with self.assertRaisesRegex(ValueError,"WRITE_UNVERIFIED"):
            n.write_empty(c,(99,(1,2,3)),"code")
        c.iface_value.SetValue.assert_called_once_with("code")
