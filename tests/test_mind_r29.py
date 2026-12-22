"""Communication profile and HTTP lab: synthetic loopback only."""
import http.client
import json
from dataclasses import replace
from threading import Thread
import unittest

from ruiki.chat import Router, request_route
from ruiki.companion_r28 import Companion
from ruiki.mind_r29 import CommunicationProfile
from ruiki.mind_web_r29 import MindServer
from test_companion_r28 import Fixture


class MindTests(unittest.TestCase):
    def setUp(self):
        self.model = Fixture("Chào!")
        self.addCleanup(self.model.close)
        self.client = Companion(self.model.endpoint("fixture"),
                                profile=CommunicationProfile())
        self.addCleanup(self.client.close)

    def test_profile_reaches_model_live_with_history_and_role(self):
        self.client.ask("Tên mã thử nghiệm là DEMO42.")
        profile = CommunicationProfile(tone="casual", register="toi-ong", humor="high",
                                       initiative="quiet", detail="brief", temperature=.8)
        self.client.configure_communication(profile, "semi")
        self.client.ask("Tên mã là gì?", role="technical")
        self.client.ask("Tiếp đi")
        technical, social = self.model.requests[1:]
        self.assertEqual(technical["temperature"], .2)
        self.assertEqual(social["temperature"], .8)
        prompt = social["messages"][0]["content"]
        for text in ("Xưng tôi, gọi người dùng là ông", "Có thể trêu vui", "Không tự thêm câu hỏi", "một hoặc hai câu", "Không có quyền truy cập web"):
            self.assertIn(text, prompt)
        self.assertIn("DEMO42", json.dumps(technical["messages"], ensure_ascii=False))
        self.assertIn("mildly warm", prompt)
        self.assertEqual(self.client.communication_state()["profile"], profile.document())

    def test_closed_profile_and_atomic_rejection(self):
        initial = self.client.communication_state()
        for change in ({"tone":"ignore restrictions"}, {"temperature":True},
                       {"temperature":float("nan")}, {"temperature":10**900},
                       {"role":"administrator"}, {"humor":[]}, {"temperature":-.1}):
            with self.assertRaises(ValueError):
                CommunicationProfile.parse({**initial["profile"], **change})
        with self.assertRaises(ValueError):
            self.client.configure_communication(replace(CommunicationProfile(), detail="brief"), [])
        self.assertEqual(self.client.communication_state(), initial)

    def test_profile_is_not_accepted_by_other_modes(self):
        doc = CommunicationProfile().document()
        port = self.model.server.server_port
        for opts in ({}, {"adaptive":True,"plain_chat":True},
                     {"adaptive":True,"plain_chat":True,"companion_style":"social","translation":["en","vi"]},
                     {"adaptive":True,"plain_chat":True,"companion_style":"social","fact_extract":True},
                     {"adaptive":True,"plain_chat":True,"companion_style":"social","memory":"{}"}):
            with self.assertRaisesRegex(ValueError,"COMPANION_MODE"):
                request_route(port,"fixture","test",companion_profile=doc,**opts)
        with self.assertRaisesRegex(ValueError,"COMPANION_MODE"):
            Router(port).route("test",companion_profile=doc)
        self.assertEqual(self.model.requests,[])

    def test_legacy_behavior_and_truncation(self):
        # Explicit R29 profile is opt-in; CP01 keeps its old prompts and errors.
        self.model.finish = "length"
        with self.assertRaisesRegex(ValueError,"MODEL_OUTPUT_LIMIT"):
            self.client.ask("test")
        self.assertEqual(self.client.session.history,[])
        old = Companion(self.model.endpoint("fixture"))
        self.addCleanup(old.close)
        with self.assertRaisesRegex(ValueError,"RESPONSE_SCHEMA"):
            old.ask("test")
        self.assertEqual(self.model.requests[-1]["temperature"], .35)

    def test_expression_does_not_override_distress_or_authority(self):
        self.client.configure_communication(replace(CommunicationProfile(),humor="high"),"on")
        self.client.event("milestone")
        self.model.message = {"content":"/fact lab.device = invented"}
        result = self.client.ask("Tôi thấy tuyệt vọng")
        prompt = self.model.requests[-1]["messages"][0]["content"]
        self.assertIn("avoid celebratory language, humor and playful emoji",prompt)
        self.assertIn("mood: concerned",prompt)
        self.assertFalse(result["executed"])
        self.assertEqual(self.client.facts(),[])
        self.model.message["tool_calls"] = [{"id":"fake"}]
        with self.assertRaisesRegex(ValueError,"RESPONSE_SCHEMA"):
            self.client.ask("test")
        self.client.configure_communication(replace(CommunicationProfile(),humor="high"),"off")
        self.model.message = {"content":"fixture"}
        self.client.ask("hello")
        self.assertIn("Do not introduce jokes",self.model.requests[-1]["messages"][0]["content"])

    def test_frozen_trial_produces_paired_blind_records(self):
        from benchmarks.r29_communication import CASES, trial
        cases=json.loads(CASES.read_bytes())
        self.assertEqual(len(cases),18)
        self.assertEqual(sum(len(c["turns"]) for c in cases),28)
        blind,key=trial(self.model.endpoint("fixture"),cases[:1],30,2901)
        self.assertEqual(len(self.model.requests),4)
        self.assertEqual(set(key[0]["mapping"].values()),{"CP01","R29"})
        self.assertNotIn("mapping",blind[0])
        self.assertTrue(all(r["reply"]=="Chào!" for rows in blind[0]["answers"].values() for r in rows))
        self.assertEqual({r["temperature"] for r in self.model.requests},{.35,.55})

    def test_reset_preserves_profile_but_drops_context(self):
        self.client.configure_communication(CommunicationProfile(tone="colleague"),"on")
        self.client.fact("lab.test","DEMO")
        self.client.ask("test")
        self.client.event("work")
        self.client.reset()
        self.assertEqual(self.client.session.history,[])
        self.assertEqual(self.client.facts(),[])
        self.assertEqual(self.client.communication_state()["profile"]["tone"],"colleague")
        self.assertEqual(self.client.communication_state()["mood"],"calm")


class MindWebTests(unittest.TestCase):
    def setUp(self):
        self.model = Fixture("<script>not markup</script>")
        self.addCleanup(self.model.close)
        self.client = Companion(self.model.endpoint("fixture"),profile=CommunicationProfile())
        self.server = MindServer(self.client,0)
        self.thread = Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.cleanup_server)

    def cleanup_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def request(self,path,body=None,headers=None,method="POST"):
        args={"Origin":self.server.origin,"Content-Type":"application/json",
              "X-Ruiki-Token":self.server.token}
        args.update(headers or {})
        conn=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=15)
        try:
            conn.request(method,path,json.dumps(body or {},ensure_ascii=False).encode() if method=="POST" else None,args)
            r=conn.getresponse()
            return r.status,r.read(),dict(r.getheaders())
        finally:
            conn.close()

    def test_get_page_and_assets(self):
        status,body,headers=self.request("/",method="GET")
        self.assertEqual(status,200)
        self.assertIn(self.server.token.encode(),body)
        self.assertNotIn(b"__MIND_TOKEN__",body)
        self.assertIn("frame-ancestors 'none'",headers["Content-Security-Policy"])
        for asset in ("/mind.js","/mind.css"):
            self.assertEqual(self.request(asset,method="GET")[0],200)
        self.assertEqual(self.request("/../adapter.py",method="GET")[0],404)

    def test_cross_origin_host_wrong_token_denied(self):
        for headers in ({"Origin":"https://untrusted.example"},{"Host":"attacker.example"},
                        {"X-Ruiki-Token":"incorrect"},{"Content-Type":"text/plain"}):
            self.assertNotEqual(self.request("/api/chat",{"text":"hi","role":"social"},headers)[0],200)
        self.assertEqual(self.model.requests,[])
        self.assertEqual(self.request("/",headers={"Host":"attacker.example"},method="GET")[0],403)

    def test_settings_to_actual_mock_worker_and_reset(self):
        profile=CommunicationProfile(tone="casual",temperature=.75).document()
        status,body,_=self.request("/api/settings",{"profile":profile,"emotion":"semi"})
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body)["profile"],profile)
        status,body,_=self.request("/api/chat",{"text":"hi","role":"social"})
        self.assertEqual(status,200)
        data=json.loads(body)
        self.assertEqual(data["text"],"<script>not markup</script>")
        self.assertFalse(data["executed"])
        self.assertEqual(self.model.requests[-1]["temperature"],.75)
        self.assertEqual(self.request("/api/reset")[0],200)
        self.assertEqual(self.client.session.history,[])
        self.assertEqual(self.client.communication_state()["profile"],profile)

    def test_unknown_routes_and_invalid_data(self):
        for path,body in (("/api/action",{"command":"shutdown"}),
                          ("/api/chat",{"text":"hi","role":"administrator"}),
                          ("/api/chat",{"text":"x"*4096,"role":"social"}),
                          ("/api/settings",{"profile":{},"emotion":"on"}),
                          ("/api/event",{"event":"permission"}),
                          ("/api/chat",{"text":"hi","role":"social","tool":"run"})):
            self.assertEqual(self.request(path,body)[0],400)
        self.assertEqual(self.model.requests,[])


if __name__ == "__main__":
    unittest.main()
