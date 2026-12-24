"""Development trial must preserve evidence without scoring failed replies."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from benchmarks.social import r29_dev_trial as trial
from ruiki.companion_r28 import Endpoint
from ruiki.mind_r29 import CommunicationProfile
from test_companion_r28 import Fixture


def case(name="case"):
    return {"id":name,"category":"synthetic","review":"review",
            "turns":["hello","next","last"]}


def arm_result(c, error=None):
    rows=[{"user":q,"reply":"ok","error":None} for q in c["turns"]]
    if error:
        rows[1].update(reply=None,error=error)
        for row in rows[2:]:
            row.update(reply=None,error="NOT_RUN_AFTER_ERROR")
    return rows,[{} for _ in rows]


class Recovery(unittest.TestCase):
    def test_real_worker_records_limit_and_skips_dependent_turns(self):
        f=Fixture("fixture")
        self.addCleanup(f.close)
        f.finish="length"
        rows,stats=trial.arm(f.endpoint("local"),case(),CommunicationProfile(),30,trial.ROOT)
        self.assertEqual([r["error"] for r in rows],
                         ["MODEL_OUTPUT_LIMIT","NOT_RUN_AFTER_ERROR","NOT_RUN_AFTER_ERROR"])
        self.assertEqual(len(f.requests),1)
        self.assertTrue(all(r["reply"] is None for r in rows))
        self.assertIsNone(stats[0]["usage"])

    def test_limit_does_not_stop_independent_arms(self):
        c,d=case("one"),case("two")
        with patch.object(trial,"arm",side_effect=[arm_result(c,"MODEL_OUTPUT_LIMIT"),arm_result(c),
                                                  arm_result(d),arm_result(d)]) as call:
            blind,key=trial.paired(Endpoint(8080,"local"),[c,d],CommunicationProfile(),30,2910,Path("/baseline"))
        self.assertEqual(call.call_count,4)
        self.assertFalse(blind[0]["comparable"])
        self.assertTrue(blind[1]["comparable"])
        self.assertEqual(blind[0]["answers"]["A"][0]["reply"],"ok")
        self.assertEqual(blind[0]["answers"]["A"][1]["error"],"MODEL_OUTPUT_LIMIT")
        self.assertNotIn("mapping",blind[0])
        self.assertEqual(set(key[0]["mapping"].values()),{"baseline","candidate"})

    def test_transport_stops_but_keeps_prior_evidence(self):
        c,d=case("one"),case("two")
        with patch.object(trial,"arm",side_effect=[arm_result(c),arm_result(c),
                                                  arm_result(d,"TRANSPORT")]) as call:
            with self.assertRaises(trial.TrialStopped) as caught:
                trial.paired(Endpoint(8080,"local"),[c,d],CommunicationProfile(),30,2910,Path("/baseline"))
        self.assertEqual(call.call_count,3)
        self.assertEqual(str(caught.exception),"TRANSPORT")
        self.assertTrue(caught.exception.blind[0]["comparable"])
        self.assertFalse(caught.exception.blind[1]["comparable"])
        self.assertEqual(caught.exception.blind[1]["answers"]["A"][0]["reply"],"ok")

    def test_main_writes_reports_for_both_failure_types(self):
        for error,code,state in [("MODEL_OUTPUT_LIMIT",2,"completed_with_errors"),
                                 ("TRANSPORT",1,"stopped")]:
            with self.subTest(error=error), TemporaryDirectory() as tmp:
                out=Path(tmp)/"run"
                with patch.object(trial,"health"), patch.object(trial,"arm",
                    side_effect=lambda ep,c,*args:arm_result(c,error)):
                    rc=trial.main(["--output-dir",str(out),"--reported-model-sha256","a"*64,
                                   "--limit","2","--approve-local-context"])
                self.assertEqual(rc,code)
                status=json.loads((out/"run-status.json").read_text(encoding="utf-8"))
                self.assertEqual(status["state"],state)
                self.assertEqual(status["comparable_cases"],0)
                self.assertEqual(status["recorded_cases"],2 if code==2 else 1)
                self.assertTrue((out/"owner-key.json").exists())
                rows=json.loads((out/"review.json").read_text(encoding="utf-8"))
                self.assertEqual(rows[0]["answers"]["A"][1]["error"],error)
