"""Tests for the synthetic-only SL-02/03 A/B bridge (no model/network)."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from contextlib import closing

from ruiki.social_learning import Lab, demo
from ruiki.social.pilot import generate, review, show, read_run
from ruiki.social.paths import guarded
from ruiki.social.teachers.base import Teacher, TeacherResponse, PolicyError
from ruiki.social.teachers.local import LocalTeacher
from ruiki.social.teachers.budget import Budget
from ruiki.social.teachers.base import TeacherRequest, BudgetExceeded
from ruiki.social.provenance import Ledger
try:
    from cryptography.fernet import Fernet
except ImportError:
    Fernet=None

class Fake(Teacher):
    def __init__(self, response="Thôi, lần này cho bàn phím chịu trận nhé."):
        super().__init__("fake-teacher","synthetic-model")
        self.response=response
        self.calls=0
    def generate(self,req):
        self.calls+=1
        return TeacherResponse(self.response,self.teacher_id,self.model,0,0.01,{})

@unittest.skipUnless(Fernet, "optional cryptography missing")
class PilotTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.lab=self.root/"lab"
        self.key=Fernet.generate_key()
        with closing(Lab(self.lab,create=True)) as lab:
            demo(lab)
            lab.scan()
            self.candidate=lab.list()[0]["id"]
            lab.review(self.candidate,accept=True,choice=1,skill="humor")
    def generate(self, teacher=None):
        return generate(self.lab,self.candidate,self.root/"run",teacher or Fake(),approved=True,key=self.key)
    def test_actual_sl01_bridge_and_blind_review(self):
        teacher=Fake()
        before=(self.lab/"social.sqlite3").read_bytes()
        result=self.generate(teacher)
        self.assertEqual(result["status"],"pending_human")
        self.assertEqual(teacher.calls,1)
        visible=show(self.root/"run",self.key)
        self.assertNotIn("mapping",visible)
        _,led,ev,rid,r=read_run(self.root/"run",self.key)
        observed=next(k for k,v in r["mapping"].items() if v=="observed")
        result=review(self.root/"run",self.lab,observed,"Observed answer better",confirmed=True,key=self.key)
        self.assertEqual(result["status"],"reviewed")
        self.assertTrue(led.verify())
        self.assertEqual(before,(self.lab/"social.sqlite3").read_bytes())
        from ruiki.social.schema import sha256_text
        decision=ev.get(sha256_text("review:"+rid)[:32])
        self.assertEqual(decision["pair"]["provenance"]["chosen_origin"],"observed")
        self.assertEqual(decision["pair"]["status"],"approved")
        self.assertFalse(result["training_export"])
        with self.assertRaises(FileExistsError):
            review(self.root/"run",self.lab,"tie","second",confirmed=True,key=self.key)
    def test_consent_and_pending_blocked_before_call(self):
        teacher=Fake()
        with self.assertRaises(PolicyError):
            generate(self.lab,self.candidate,self.root/"run",teacher,key=self.key)
        with closing(Lab(self.lab)) as lab:
            pending=lab.list()[0]["id"]
        with self.assertRaises(PolicyError):
            generate(self.lab,pending,self.root/"run",teacher,approved=True,key=self.key)
        self.assertEqual(teacher.calls,0)
    def test_revocation_blocks_review(self):
        self.generate()
        with closing(Lab(self.lab)) as lab:
            lab.revoke("demo")
        with self.assertRaises(ValueError):
            review(self.root/"run",self.lab,"A","review",confirmed=True,key=self.key)
    def test_pii_blocks_candidate(self):
        result=self.generate(Fake("Email contact@example.invalid"))
        self.assertEqual(result["status"],"blocked")
        self.assertFalse((self.root/"run"/"index.json").exists())
        self.assertNotIn("contact@",(self.root/"run"/"ledger.jsonl").read_text())
    def test_tie_not_approved(self):
        self.generate()
        r=review(self.root/"run",self.lab,"tie","Similar quality",confirmed=True,key=self.key)
        self.assertEqual(r["status"],"tie")
    def test_tamper_blocks_show(self):
        self.generate()
        path=self.root/"run"/"ledger.jsonl"
        path.write_text(path.read_text().replace("teacher_started","teacher_revised"))
        with self.assertRaises(PolicyError):
            show(self.root/"run",self.key)
    def test_plaintext_not_on_disk(self):
        self.generate()
        for f in (self.root/"run").rglob("*"):
            if f.is_file():
                self.assertNotIn("bàn phím chịu trận".encode(),f.read_bytes())

class Contracts(unittest.TestCase):
    def test_no_cloud_or_scheme_redirect(self):
        for url in ("https://127.0.0.1:8080","http://localhost:8080","http://127.0.0.1:8080/foo","http://evil.invalid:8080"):
            with self.assertRaises(PolicyError):
                LocalTeacher("x",url)
    def test_budget_caps(self):
        teacher=Fake()
        b=Budget()
        b.guarded(teacher,TeacherRequest([]))
        with self.assertRaises(BudgetExceeded):
            b.guarded(teacher,TeacherRequest([]))
        self.assertEqual(teacher.calls,1)
    def test_path_protection(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for item in ("R25/models/db","SELECTED.GGUF"):
                with self.assertRaises(ValueError):
                    guarded(root/item)
            link=root/"link"
            link.symlink_to(root,target_is_directory=True)
            with self.assertRaises(ValueError):
                guarded(link/"file")

class TrialDataset(unittest.TestCase):
    def test_100_total_unique_synthetic_cases(self):
        from benchmarks.social.r29_dev_trial import CASES
        from benchmarks.r29_language import CASES as FROZEN
        import hashlib
        dev=json.loads(CASES.read_text(encoding="utf-8"))
        raw=FROZEN.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"7e9942f5b88e0cd701db6f12c96e405ac6bfeb1ee3e58820c00499e658796748")
        cases=dev+json.loads(raw)
        self.assertEqual(len(cases),100)
        self.assertEqual(len({c["id"] for c in cases}),100)
        self.assertEqual(len({tuple(c["turns"]) for c in cases}),100)
        self.assertEqual(len({c["category"] for c in dev}),14)
        self.assertTrue(all(c["turns"] and c["review"] for c in cases))

class LocalTransport(unittest.TestCase):
    def test_loopback_mock_server_contract(self):
        from http.server import HTTPServer, BaseHTTPRequestHandler
        import threading
        observed={}
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                observed["path"]=self.path
                observed["body"]=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                data=json.dumps({"model":"local","choices":[{"finish_reason":"stop","message":{"content":"Ổn ông ạ."}}],"usage":{"completion_tokens":4}},ensure_ascii=False).encode()
                self.send_response(200)
                self.send_header("Content-Length",str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            def log_message(self,*args):
                pass
        http=HTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=http.serve_forever,daemon=True)
        thread.start()
        try:
            t=LocalTeacher("mock",f"http://127.0.0.1:{http.server_port}","local")
            r=t.generate(TeacherRequest([{"role":"user","content":"chào"}],data_origin="synthetic",max_tokens=256))
            self.assertEqual(r.text,"Ổn ông ạ.")
            self.assertEqual(observed["path"],"/v1/chat/completions")
            self.assertFalse(observed["body"]["chat_template_kwargs"]["enable_thinking"])
            self.assertEqual(observed["body"]["max_tokens"],256)
        finally:
            http.shutdown()
            http.server_close()
            thread.join(timeout=2)
