"""CP-01: real loopback/mock model, no real model or product acceptance."""
import importlib.util
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
import unittest
from unittest.mock import patch

from ruiki.chat import request_route, Router
from ruiki.companion_r28 import Companion, Endpoint, main


class Fixture:
    def __init__(self, text="fixture"):
        self.requests = []
        self.status = 200
        self.message = {"content": text}
        self.finish = "stop"
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                outer.requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(outer.status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"choices": [{"finish_reason": outer.finish,
                    "message": outer.message}], "usage": {"prompt_tokens": 10}}).encode())

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def endpoint(self, name):
        return Endpoint(self.server.server_port, name)

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()


class CompanionTests(unittest.TestCase):
    def setUp(self):
        self.social = Fixture("hello")
        self.technical = Fixture("answer")
        self.addCleanup(self.social.close)
        self.addCleanup(self.technical.close)
        self.time = 0
        self.c = Companion(self.social.endpoint("social-fixture"),
                           self.technical.endpoint("tech-fixture"), clock=lambda: self.time)
        self.addCleanup(self.c.close)

    def test_roles_and_shared_context(self):
        self.c.ask("Tên dự án là TEST42.")
        result = self.c.ask("Tên gì?", role="technical")
        self.assertEqual(result["model"], "tech-fixture")
        self.assertFalse(result["executed"])
        a, b = self.social.requests[0], self.technical.requests[0]
        self.assertEqual(a["model"], "social-fixture")
        self.assertEqual(b["model"], "tech-fixture")
        self.assertEqual(a["temperature"], .35)
        self.assertEqual(b["temperature"], .1)
        self.assertIn("friendly, candid technical colleague", a["messages"][0]["content"])
        self.assertIn("engineering colleague", b["messages"][0]["content"])
        self.assertIn("TEST42", json.dumps(b["messages"], ensure_ascii=False))
        self.assertIn("External actions are unavailable", b["messages"][0]["content"])

    def test_no_auto_failover(self):
        self.technical.status = 503
        with self.assertRaisesRegex(ValueError, "HTTP_STATUS"):
            self.c.ask("x", role="technical")
        self.assertEqual(self.social.requests, [])
        self.assertEqual(self.c.session.history, [])

    def test_model_command_text_never_executed(self):
        self.social.message = {"content": "/fact lab.x = fabricated"}
        self.assertEqual(self.c.ask("hello")["text"], "/fact lab.x = fabricated")
        self.assertEqual(self.c.facts(), [])

    def test_tool_call_and_truncated_output_rejected(self):
        self.social.message["tool_calls"] = [{"id": "fixture"}]
        with self.assertRaisesRegex(ValueError, "RESPONSE_SCHEMA"):
            self.c.ask("hello")
        del self.social.message["tool_calls"]
        self.social.finish = "length"
        with self.assertRaisesRegex(ValueError, "RESPONSE_SCHEMA"):
            self.c.ask("hello")
        self.assertEqual(self.c.session.history, [])

    def test_invalid_control_rejected(self):
        for text in ("bad\0", "\x1b[2J", ""):
            with self.assertRaises(ValueError):
                self.c.ask(text)
        self.social.message = {"content": "bad\0"}
        with self.assertRaisesRegex(ValueError, "COMPANION_TEXT"):
            self.c.ask("hello")
        self.assertEqual(self.c.session.history, [])

    def test_mode_decay_and_explicit_events(self):
        self.c.event("milestone")
        self.assertEqual(self.c.session.mood, "cheerful")
        for _ in range(3):
            self.c.ask("hello")
        self.assertEqual(self.c.session.mood, "calm")
        self.c.event("work")
        self.time = 301
        self.c.ask("hello")
        self.assertEqual(self.c.session.mood, "calm")
        self.c.set_emotion("off")
        self.c.event("milestone")
        self.assertEqual(self.c.session.mood, "calm")

    def test_failure_does_not_consume_mood_turn(self):
        self.c.event("milestone")
        self.social.status = 503
        with self.assertRaises(ValueError):
            self.c.ask("x")
        self.assertEqual(self.c.session.mood, "cheerful")
        self.assertEqual(self.c._mood_turns, 3)

    def test_distress_restrains_current_turn_without_inferred_persistent_profile(self):
        self.c.event("milestone")
        self.c.ask("Tôi thấy tuyệt vọng")
        self.assertIn("mood: concerned", self.social.requests[0]["messages"][0]["content"])
        self.assertEqual(self.c.session.mood, "cheerful")

    def test_facts_and_reset(self):
        self.c.fact("lab.test", "ALPHA")
        self.c.fact("lab.test", "BETA")
        self.c.ask("lab.test?")
        sent = json.dumps(self.social.requests[0], ensure_ascii=False)
        self.assertIn("BETA", sent)
        self.assertNotIn("ALPHA", sent)
        self.c.reset()
        self.assertEqual(self.c.facts(), [])
        self.assertEqual(self.c.session.history, [])

    @unittest.skipUnless(importlib.util.find_spec("cryptography"), "optional crypto unavailable")
    def test_checkpoint_roundtrip(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "slot.rks"
            password = b"synthetic long passphrase"
            self.c.fact("lab.test", "FIXTURE42")
            self.c.ask("temporary utterance")
            self.c.checkpoint(path, password)
            self.assertNotIn(b"FIXTURE42", path.read_bytes())
            with self.assertRaises(FileExistsError):
                self.c.checkpoint(path, password)
            with self.assertRaisesRegex(ValueError, "CHECKPOINT_SESSION_NOT_EMPTY"):
                self.c.checkpoint(path, password, restore=True)
            self.c.reset()
            self.c.checkpoint(path, password, restore=True)
            self.assertEqual(self.c.facts()[0]["value"], "FIXTURE42")
            self.assertEqual(self.c.session.history, [])

    def test_nudge_rate_limit_off_and_reset(self):
        self.c.set_goal("Review the synthetic example")
        self.assertIsNone(self.c.nudge())
        self.time = 300
        self.assertIn("Review", self.c.nudge())
        self.assertIsNone(self.c.nudge())
        self.assertEqual(self.social.requests, [])
        self.c.reset()
        self.time = 1000
        self.assertIsNone(self.c.nudge())
        other = Companion(self.social.endpoint("social"), initiative="off", clock=lambda:self.time)
        self.addCleanup(other.close)
        other.set_goal("fixture")
        self.time = 1400
        self.assertIsNone(other.nudge())

    def test_cancel_close_and_explicit_roles(self):
        canceled = Event()
        canceled.set()
        with self.assertRaisesRegex(ValueError, "MODEL_CANCELED"):
            self.c.ask("hello", stop=canceled)
        with self.assertRaisesRegex(ValueError, "COMPANION_ROLE"):
            self.c.ask("hello", role="auto")
        self.assertEqual(self.social.requests, [])
        self.c.close()
        with self.assertRaisesRegex(ValueError, "MODEL_CANCELED"):
            self.c.ask("hello")

    def test_late_cancellation_never_commits(self):
        stop = Event()
        router = self.c._routers["social"]
        def late(*args, **kwargs):
            stop.set()
            return {"reply":{"kind":"answer","text":"late"}, "usage":None}
        with patch.object(router, "route", side_effect=late):
            with self.assertRaisesRegex(ValueError, "MODEL_CANCELED"):
                self.c.ask("hello", stop=stop)
        self.assertEqual(self.c.session.history, [])
        self.assertEqual(self.c.facts(), [])

    def test_same_endpoint_is_explicit_default(self):
        other = Companion(self.social.endpoint("shared"))
        self.addCleanup(other.close)
        self.assertEqual(other.ask("test", role="technical")["model"], "shared")
        self.assertEqual(len(self.social.requests), 1)
        self.assertEqual(self.technical.requests, [])

    def test_serial_state_and_gate(self):
        self.assertIs(self.c._routers["social"].gate, self.c._routers["technical"].gate)
        self.c._lock.acquire()
        try:
            with self.assertRaisesRegex(ValueError, "MODEL_BUSY"):
                self.c.ask("x")
            with self.assertRaisesRegex(ValueError, "MODEL_BUSY"):
                self.c.fact("lab.test", "X")
        finally:
            self.c._lock.release()

    def test_opt_in_isolated_from_nonchat_paths(self):
        for options in ({}, {"adaptive":True}, {"adaptive":True,"plain_chat":True,"translation":["en","vi"]},
                        {"adaptive":True,"plain_chat":True,"fact_extract":True},
                        {"adaptive":True,"plain_chat":True,"memory":"{}"}):
            with self.assertRaisesRegex(ValueError, "COMPANION_MODE"):
                request_route(self.social.server.server_port,"local","test",companion_style="social",**options)
        with self.assertRaisesRegex(ValueError,"COMPANION_MODE"):
            Router(8080).route("test",companion_style="social")
        self.assertEqual(self.social.requests, [])

    def test_cli_requires_approval_and_endpoint_pair(self):
        with patch("sys.stderr"):
            for args in ([], ["--approve-local-context","--technical-port","8081"]):
                with self.assertRaises(SystemExit):
                    main(args)


if __name__ == "__main__":
    unittest.main()
