"""Language-routing contracts, not scores for naturalness."""
from dataclasses import replace
from datetime import datetime, timezone
import json
import unittest

from ruiki.companion_r28 import Companion
from ruiki.language_r29 import RegisterState, language_hint, turn_kind
from ruiki.mind_r29 import CommunicationProfile, local_answer
from test_companion_r28 import Fixture


A = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
B = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"


class LanguageCues(unittest.TestCase):
    def test_familiar_address_not_pipe_or_quotes(self):
        for text in ("chào ông", "ông sao rồi", "chao ong", "ÔNG ƠI :))", "ông nghĩ sao"):
            self.assertEqual(RegisterState().observe(text).value, "toi-ong")
        for text in ("ống sao rồi", "ông ấy làm gì?", "ông Nam là ai?", "Câu 'chào ông' nghĩa là gì?",
                     "print('chào ông')", "tong hop", "Don't call me ông"):
            self.assertEqual(RegisterState().observe(text).value, "adaptive")

    def test_explicit_register_and_corrections(self):
        r = RegisterState().observe("Gọi tôi là ông, xưng tôi nhé.")
        self.assertTrue(r.explicit)
        r = r.observe("Gọi tôi là bạn, xưng mình nhé!")
        self.assertEqual(r.value, "minh-ban")
        self.assertEqual(r.observe("ông sao rồi"), r)
        self.assertEqual(r.resolve("toi-ban"), "toi-ban")
        self.assertEqual(r.observe("xưng hô theo ngữ cảnh"), RegisterState())
        self.assertEqual(r.observe('Ví dụ: "gọi tôi là ông"'), r)

    def test_short_cues_do_not_override_open_tasks(self):
        for text, kind in (("chào ông :))", "greeting"), ("ông sao rồi", "checkin"),
                           ("ông có thể kể chuyện hài gì đó đc ko", "joke"),
                           ("ok rồi", "ack"), ("chào ông, giải thích PWM", "open"),
                           ("Nói về ống dẫn nhiệt", "open"),
                           ("Chỉ trả mã PYTHON_DEMO", "open")):
            self.assertEqual(turn_kind(text), kind, text)

    def test_native_hint_and_exact_format_priority(self):
        hint = language_hint("chào ông", [], "toi-ong")
        self.assertIn("Xưng tôi, gọi người dùng là ông", hint)
        self.assertIn("không kèm lời mời hỗ trợ", hint)
        self.assertIn("định dạng", hint)
        self.assertEqual(language_hint("Explain PWM in English", [], "toi-ong"), "")
        self.assertIn("Đáp ngắn", language_hint("ok", [["Tôi thấy ổn rồi", "yes"]], "toi-ong"))

    def test_read_only_answers_match_languages(self):
        now = lambda: datetime(2026, 12, 22, 18, 30, tzinfo=timezone.utc)
        self.assertIn("It is 18:30", local_answer("what time is it", now=now)[0])
        self.assertIn("It is 01:30", local_answer("UTC+7", "what time is it", now=now)[0])
        self.assertIn("Tôi chưa", local_answer("tra cứu đc ko", register="toi-ong")[0])
        self.assertIn("cannot", local_answer("can you browse")[0])
        self.assertIsNone(local_answer("what is 2 plus 2"))


class LanguageWorker(unittest.TestCase):
    def setUp(self):
        self.fixture = Fixture("fixture")
        self.addCleanup(self.fixture.close)
        self.client = Companion(self.fixture.endpoint("local"), profile=CommunicationProfile())
        self.addCleanup(self.client.close)

    def ask_prompt(self, text, **kwargs):
        self.client.ask(text, **kwargs)
        return self.fixture.requests[-1]["messages"][0]["content"]

    def test_register_sticks_in_session_without_inheriting_from_model(self):
        self.assertIn("Xưng tôi, gọi người dùng là ông", self.ask_prompt("chào ông", session_id=A))
        self.fixture.message = {"content": "Chào bạn! Mình là fixture."}
        self.assertIn("Xưng tôi, gọi người dùng là ông", self.ask_prompt("nay sao", session_id=A))
        self.assertNotIn("Xưng tôi, gọi người dùng là ông", self.ask_prompt("chào ruiki", session_id=B))
        # Evict the initial conversation: the register remains a bounded label.
        for _ in range(7):
            self.client.ask("tiếp đi", session_id=A)
        self.assertIn("Xưng tôi, gọi người dùng là ông", self.ask_prompt("nói tiếp đi", session_id=A))
        self.assertEqual(self.client._workspace_sessions[A].language.value, "toi-ong")
        self.assertEqual(self.client._workspace_sessions[B].language.value, "adaptive")
        self.client.reset(A)
        self.assertNotIn("Xưng tôi, gọi người dùng là ông", self.ask_prompt("chào ruiki", session_id=A))

    def test_register_commits_only_successful_turns(self):
        self.fixture.finish = "length"
        with self.assertRaisesRegex(ValueError, "MODEL_OUTPUT_LIMIT"):
            self.client.ask("chào ông", session_id=A)
        self.assertEqual(self.client._workspace_sessions[A].language, RegisterState())
        self.fixture.finish = "stop"
        self.assertNotIn("Xưng tôi, gọi người dùng là ông", self.ask_prompt("chào ruiki", session_id=A))

    def test_ui_fixed_register_and_explicit_correction(self):
        self.ask_prompt("Gọi tôi là ông, xưng tôi nhé.")
        self.assertIn("Xưng tôi, gọi người dùng là ông", self.ask_prompt("tiếp đi"))
        self.ask_prompt("xưng mình, gọi tôi là bạn")
        self.assertIn("Xưng mình, gọi người dùng là bạn", self.ask_prompt("ông nghĩ sao"))
        self.client.configure_communication(replace(CommunicationProfile(), register="toi-ban"), "on")
        self.assertIn("Xưng tôi, gọi người dùng là bạn", self.ask_prompt("chào ông"))
        self.client.configure_communication(CommunicationProfile(), "on")
        self.assertEqual(self.client.session.language, RegisterState())

    def test_language_trial_frozen_cases_and_model_metrics(self):
        from benchmarks.r29_language import CASES, compare
        cases = json.loads(CASES.read_text(encoding="utf-8"))
        self.assertEqual(len(cases), 16)
        self.assertEqual(len({row["id"] for row in cases}), len(cases))
        # Exercise actual worker and HTTP path rather than fabricate scores.
        blind, key = compare(self.fixture.endpoint("local"), cases[:1])
        self.assertEqual(len(blind[0]["answers"]["A"]), 4)
        self.assertNotIn("mapping", blind[0])
        self.assertEqual(key[0]["mapping"], {"A": "candidate"})
        self.assertTrue(all(row["executed"] is False for row in key[0]["telemetry"]["A"]))

    def test_original_text_and_single_model_call_no_execution(self):
        q = "Chỉ trả đúng mã DEMO-ỐNG_123, không giải thích."
        self.fixture.message = {"content": "DEMO-ỐNG_123"}
        result = self.client.ask(q)
        self.assertEqual(result["text"], "DEMO-ỐNG_123")
        self.assertEqual(len(self.fixture.requests), 1)
        self.assertEqual(self.fixture.requests[-1]["messages"][-1]["content"], q)
        self.assertFalse(result["executed"])
        self.assertEqual(result["usage"], {"prompt_tokens": 10})
        self.fixture.message = {"content": "/fact demo.key = no"}
        self.assertFalse(self.client.ask("thử làm việc")["executed"])
        self.assertEqual(self.client.facts(), [])


if __name__ == "__main__":
    unittest.main()
