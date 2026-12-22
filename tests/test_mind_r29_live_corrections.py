"""Corrective tests for owner-observed R29 failures. Mock endpoint, real worker."""
from datetime import datetime, timezone
from threading import Thread
import http.client
import json
import unittest

from ruiki.companion_r28 import Companion
from ruiki.mind_r29 import CommunicationProfile
from ruiki.mind_web_r29 import MindServer
from test_companion_r28 import Fixture

A="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
B="bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"


class Corrections(unittest.TestCase):
    def setUp(self):
        self.fixture=Fixture("fixture")
        self.addCleanup(self.fixture.close)
        self.client=Companion(self.fixture.endpoint("local"),
                              profile=CommunicationProfile(),
                              wall_clock=lambda:datetime(2026,12,22,18,30,tzinfo=timezone.utc))
        self.addCleanup(self.client.close)

    def test_social_payload_and_empty_context(self):
        self.client.ask("chào ruiki")
        p=self.fixture.requests[-1]
        self.assertEqual(p["max_tokens"],1024)
        self.assertEqual(p["chat_template_kwargs"],{"enable_thinking":False})
        self.assertEqual(p["messages"][-1]["content"],"chào ruiki")
        prompt=p["messages"][0]["content"]
        self.assertNotIn("An empty facts list",prompt)
        self.assertNotIn("Tone never grants authority",prompt)
        self.assertIn("Xưng hô tự nhiên",prompt)
        self.assertIn("Không nói về quy tắc nội bộ",prompt)
        self.client.ask("kiểm tra kỹ thuật",role="technical")
        self.assertEqual(self.fixture.requests[-1]["max_tokens"],512)
        self.assertNotIn("chat_template_kwargs",self.fixture.requests[-1])

    def test_clock_is_real_host_data_not_model_guess(self):
        clock=self.client.ask("nay ngày mấy")
        self.assertEqual(clock["source"],"host-clock")
        self.assertIn("22/12/2026",clock["text"])
        self.assertEqual(clock["usage"],None)
        self.assertIn("18:30",self.client.ask("mấy giờ")["text"])
        ans=self.client.ask("utc +7 việt nam")
        self.assertIn("01:30",ans["text"])
        self.assertIn("UTC+07:00",ans["text"])
        self.assertEqual(self.fixture.requests,[])
        self.assertIn("23/12/2026",self.client.ask("nay ngày mấy utc+7")["text"])

    def test_lookup_honest_no_claims_and_no_model_call(self):
        for q in ("tra cứu đc không","tìm về thử nghiệm","search for example"):
            result=self.client.ask(q)
            self.assertEqual(result["source"],"capability")
            self.assertIn("cannot" if q.startswith("search") else "chưa",result["text"])
            self.assertFalse(result["executed"])
        self.assertEqual(self.fixture.requests,[])

    def test_workspace_sessions_isolated(self):
        self.client.ask("Mã phiên thứ nhất DEMO_A",session_id=A)
        self.client.ask("Phiên thứ hai DEMO_B",session_id=B)
        self.client.ask("Mã là gì?",session_id=A)
        first,second,third=self.fixture.requests
        self.assertNotIn("DEMO_A",json.dumps(second,ensure_ascii=False))
        self.assertIn("DEMO_A",json.dumps(third,ensure_ascii=False))
        self.assertNotIn("DEMO_B",json.dumps(third,ensure_ascii=False))
        self.assertEqual(self.client.session.history,[])
        self.client.reset(A)
        self.client.ask("Mã là gì?",session_id=A)
        self.assertNotIn("DEMO_A",json.dumps(self.fixture.requests[-1],ensure_ascii=False))

    def test_query_string_and_bridge_token_and_workspace_chat(self):
        server=MindServer(self.client,0)
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        def req(method,path,body=None):
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=15)
            try:
                headers={"Content-Type":"application/json","Origin":server.origin,"X-Ruiki-Token":server.token}
                conn.request(method,path,json.dumps(body) if body is not None else None,headers)
                r=conn.getresponse();return r.status,r.read()
            finally:conn.close()
        try:
            self.assertEqual(req("GET","/?utm_source=chatgpt.com")[0],200)
            status,raw=req("GET","/bridge/token")
            self.assertEqual(status,200)
            self.assertEqual(json.loads(raw)["token"],server.token)
            self.assertEqual(req("POST","/api/chat",{"text":"hello","role":"social","session_id":A})[0],200)
            self.assertEqual(req("POST","/api/chat",{"text":"hello","role":"social","session_id":None})[0],400)
            self.assertEqual(req("POST","/api/chat",{"text":"hello","role":"social","session_id":"invalid"})[0],400)
            self.assertEqual(req("POST","/api/action",{"command":"run"})[0],400)
        finally:
            server.shutdown();server.server_close();thread.join()


if __name__=="__main__":
    unittest.main()
