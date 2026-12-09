from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
from unittest import TestCase,mock
from ruiki import planner_budget as p
from ruiki.workflow import PlanRun,parse_suggestion
from ruiki.skills_r27 import SkillBook

class PlannerBudgetTests(TestCase):
    def test_worker_success_and_usage(self):
        doc={"text":"mở youtube","route":"local_model","elapsed_seconds":1.2,"model_requests":1,"usage":{"total_tokens":100}}
        with mock.patch.object(p.subprocess,"run",return_value=subprocess.CompletedProcess([],0,json.dumps(doc).encode(),b"")) as call:
            result=p.bounded_proposal("hãy mở trang video")
            self.assertEqual(result.usage,{"total_tokens":100})
            self.assertEqual(result.model_requests,1)
            self.assertEqual(call.call_args.kwargs["timeout"],25)
            self.assertFalse(call.call_args.kwargs["shell"])
            self.assertNotIn("hãy mở trang video",call.call_args.args[0])

    def test_timeout_releases_gate_and_no_retry(self):
        with mock.patch.object(p.subprocess,"run",side_effect=subprocess.TimeoutExpired("worker",25)) as call:
            with self.assertRaisesRegex(ValueError,"PLANNER_DEADLINE"):
                p.bounded_proposal("request")
            call.assert_called_once()
        self.assertTrue(p._GATE.acquire(blocking=False))
        try:
            with mock.patch.object(p.subprocess,"run") as call:
                with self.assertRaisesRegex(ValueError,"PLANNER_BUSY"):
                    p.bounded_proposal("request")
                call.assert_not_called()
        finally:
            p._GATE.release()

    def test_invalid_worker_and_multiline_step(self):
        with mock.patch.object(p.subprocess,"run",return_value=subprocess.CompletedProcess([],0,'{"text":"mở youtube"}'.encode(),b"")):
            with self.assertRaises(ValueError):
                p.bounded_proposal("request")
        for sep in ("\u2028","\u2029","\x0b","\x0c","\x1c","\x85","\n","\r"):
            with self.subTest(sep=repr(sep)),self.assertRaises(ValueError):
                parse_suggestion(json.dumps({"steps":["mở youtube"+sep+"mở chatgpt"]}))

    def test_local_skill_retrieval_and_revoke(self):
        with TemporaryDirectory() as tmp,SkillBook(Path(tmp)/"skills.db") as book:
            for name in ("Arduino research","Arduino","ESP32 research"):
                run=PlanRun("tìm file TRAIN")
                run.begin()
                run.finish(True,"fixture")
                book.save(name,run,sample="TRAIN",observed=True)
            self.assertEqual([r["name"] for r in book.find("arduino")],["Arduino","Arduino research"])
            self.assertEqual([r["name"] for r in book.find("research ESP32")],["ESP32 research"])
            replay=book.replay(book.find("arduino")[0]["name"],"UART")
            self.assertEqual(replay.state,"READY")
            self.assertEqual(replay.cursor,0)
            self.assertTrue(replay.pins)
            book.revoke("Arduino")
            self.assertEqual([r["name"] for r in book.find("arduino")],["Arduino research"])
            self.assertEqual(book.find("unknown"),[])
