import json
from unittest import TestCase
from ruiki import distill_live_d01 as e


class FixtureRouter:
    def __init__(self, *, guess=False, missing_usage=False):
        self.guess=guess
        self.missing_usage=missing_usage
    def route(self,question,*,memory):
        note=json.loads(memory)["notes"][0]
        row=json.loads(note["body"])
        field=question.removeprefix(e.PREFIX)
        if field=="diagnostic marker":
            if "diagnostic_detail" not in row:
                value="ASH-64" if self.guess else "RECOVER"
            else:
                value=row["diagnostic_detail"].split(";",1)[0].split("=",1)[1]
        else:
            value=row[field]
            value="UNKNOWN" if value is None else str(value)
        return {"reply":{"kind":"answer","text":value},
                "usage":None if self.missing_usage else {"prompt_tokens":100,"completion_tokens":10,"total_tokens":110}}


class LiveProbeTests(TestCase):
    def test_paired_recovery_and_accounting(self):
        r=e.evaluate(FixtureRouter(),1)
        self.assertEqual(r["status"],"COLLECTED_COMPLETE")
        self.assertEqual(r["comparable_pairs"],8)
        self.assertEqual(r["summary"]["raw"]["model_calls_attempted"],8)
        self.assertEqual(r["summary"]["projected"]["model_calls_attempted"],10)
        self.assertEqual(r["summary"]["projected"]["recoveries"],2)
        self.assertEqual(r["summary"]["projected"]["usage"]["total_tokens"],1100)
        self.assertEqual(r["promotion"],"NOT_AUTHORIZED")
        self.assertEqual(r["pairs"][0]["order"],["raw","projected"])
        self.assertEqual(r["pairs"][1]["order"],["projected","raw"])

    def test_guess_and_unknown_usage_not_accepted(self):
        r=e.evaluate(FixtureRouter(guess=True),1)
        self.assertEqual(r["status"],"INCOMPLETE_OR_FAILED")
        self.assertEqual(r["summary"]["projected"]["fail"],2)
        self.assertIsNone(r["median_paired_elapsed_change_percent"])
        r=e.evaluate(FixtureRouter(missing_usage=True),1)
        self.assertEqual(r["summary"]["raw"]["pass"],8)
        self.assertIsNone(r["summary"]["raw"]["usage"])
        self.assertEqual(r["comparable_pairs"],0)

    def test_action_not_executed_or_retried(self):
        class Bad:
            def route(self,*a,**kw):
                return {"reply":{"kind":"calculation","proposal":{"goal":"rpm","inputs":{"frequency":1,"pulses":1}}},
                        "usage":None}
        r=e.arm(Bad(),e.CASES[0],"projected")
        self.assertEqual(r["status"],"FAIL")
        self.assertEqual(r["model_calls_attempted"],1)

    def test_technical_error_stops_without_losing_planned_slots(self):
        class Broken:
            def __init__(self):
                self.calls=0
            def route(self,*a,**kw):
                self.calls+=1
                raise TimeoutError("fixture timeout")
        router=Broken()
        r=e.evaluate(router,2)
        self.assertEqual(router.calls,1)
        self.assertTrue(r["technical_stop"])
        self.assertEqual(r["warmups"][0]["status"],"ERROR")
        self.assertEqual(r["warmups"][1]["status"],"NOT_RUN")
        self.assertEqual(len(r["pairs"]),16)
        self.assertEqual(r["summary"]["raw"]["not_run"],16)
        self.assertEqual(r["summary"]["projected"]["not_run"],16)
        self.assertIsNone(r["median_paired_elapsed_change_percent"])

    def test_exact_answer_and_bad_variant(self):
        class ExtraSpace:
            def route(self,*a,**kw):
                return {"reply":{"kind":"answer","text":"375 "},"usage":None}
        self.assertEqual(e.arm(ExtraSpace(),e.CASES[0],"raw")["status"],"FAIL")
        with self.assertRaisesRegex(ValueError,"PROBE_VARIANT"):
            e.arm(ExtraSpace(),e.CASES[0],"unexpected")

    def test_fixture_size_and_bounded_repeats(self):
        for case in e.CASES+(e.WARMUP,):
            row,raw,packed,q=e.build(case)
            self.assertLess(len(packed),len(raw))
            self.assertLessEqual(len(e.memory(row,raw).encode("utf-8")),2048)
        with self.assertRaises(ValueError):
            e.evaluate(FixtureRouter(),4)
