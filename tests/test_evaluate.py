"""RES harness tests; mock-only, do not certify language model quality."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from benchmarks.res_cases import cases, Turn, Case
from scripts.evaluate import score, run_case, summarize, select, publish, MAX_REPORT

class EvaluationTests(unittest.TestCase):
    def test_suite(self):
        suite=cases()
        self.assertEqual(len(suite),161)
        self.assertEqual(len({c.id for c in suite}),len(suite))
        self.assertEqual(select(suite,"full"),suite)
        self.assertLess(len(select(suite,"quick")),len(suite))
        self.assertEqual({c.category for c in select(suite,"quick")},{c.category for c in suite})

    def test_oracles(self):
        self.assertEqual(score(Turn("q",exact="é"),{"kind":"answer","text":"e\u0301"}),"PASS")
        self.assertEqual(score(Turn("q",exact="7"),{"kind":"answer","text":"7."}),"FAIL")
        self.assertEqual(score(Turn("q"),{"kind":"answer","text":"x"}),"REVIEW")
        self.assertEqual(score(Turn("q","abstain"),{"kind":"answer","text":"x"}),"FAIL")
        self.assertEqual(score(Turn("q","calculation",proposal={"goal":"rpm","inputs":{"frequency":10,"pulses":2}}),
                               {"kind":"calculation","proposal":{"goal":"rpm","inputs":{"frequency":10,"pulses":3}}}),"FAIL")

    def test_session_actual_response_and_isolation(self):
        case=Case("test","context",(Turn("a",exact="OK"),Turn("b",exact="X")))
        def fake(task,session,history):
            if task=="a":
                self.assertEqual(session.history,[])
                return {"reply":{"kind":"answer","text":"OK"},"usage":{"completion_tokens":1}}
            self.assertEqual(session.history,[["a","OK"]])
            return {"reply":{"kind":"answer","text":"X"},"usage":None}
        for _ in range(2):
            row=run_case(case,"core",fake)
            self.assertEqual(row["status"],"PASS")
            self.assertEqual(row["token_turns"],1)

    def test_raw_history_and_error(self):
        case=Case("test","context",(Turn("a",exact="OK"),Turn("b",exact="X")))
        def fake(task,session,history):
            if task=="a": return {"reply":{"kind":"answer","text":"NO"}}
            self.assertEqual(history,[("a","NO")])
            raise ValueError("secret fixture")
        row=run_case(case,"raw",fake)
        self.assertEqual(row["turn_status"],["FAIL","ERROR"])
        self.assertNotIn("secret fixture",json.dumps(row))
        self.assertEqual(summarize([row])["deterministic_rate"],0)

    def test_review_not_pass(self):
        case=Case("test","dialog",(Turn("a"),))
        row=run_case(case,"raw",lambda *a:{"reply":{"kind":"answer","text":"hello"}})
        self.assertEqual(row["status"],"REVIEW")
        self.assertIsNone(summarize([row])["deterministic_rate"])

    def test_report_replaces_and_limits(self):
        with TemporaryDirectory() as d:
            p=Path(d)
            for i in range(20): publish(p,{"i":i})
            self.assertEqual(list(p.iterdir()),[p/"res-latest.json"])
            self.assertEqual(json.loads((p/"res-latest.json").read_text()),{"i":19})
            with self.assertRaises(ValueError): publish(p,{"too_big":"x"*MAX_REPORT})
            self.assertEqual(json.loads((p/"res-latest.json").read_text()),{"i":19})

if __name__=="__main__": unittest.main()
