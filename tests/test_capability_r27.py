import json
import subprocess
from unittest import TestCase,mock
from ruiki import conductor_r27 as c, workflow, planner_budget

class CapabilityTests(TestCase):
    def test_configuration_without_disclosing_value(self):
        missing=c.readiness("media",{})
        self.assertEqual(missing[0]["status"],"MISSING_CONFIGURATION")
        self.assertEqual([x.id for x in c.planning_catalog("media",{})],["youtube"])
        configured=c.readiness("media",{"RUIKI_YOUTUBE_API_KEY":"fixture-private-value"})
        self.assertEqual(configured[0]["status"],"CONFIGURED_UNVERIFIED")
        self.assertNotIn("fixture-private-value",str(configured))
        self.assertEqual(c.readiness("media",{"RUIKI_YOUTUBE_API_KEY":"   "})[0]["status"],"MISSING_CONFIGURATION")
        self.assertNotIn("tìm video TITLE",c.prompt("media",{}))
        self.assertIn("tìm video TITLE",c.prompt("media",{"RUIKI_YOUTUBE_API_KEY":"fixture"}))
    def test_unconfigured_model_result_denied(self):
        response=mock.Mock(status=200)
        response.getheader.return_value="identity"
        response.read.return_value=json.dumps({"choices":[{"finish_reason":"stop","message":{"content":json.dumps({"steps":["tìm video test"]})}}]}).encode()
        with mock.patch.dict(c.os.environ,{"RUIKI_YOUTUBE_API_KEY":""}),mock.patch.object(workflow.http.client,"HTTPConnection") as conn:
            conn.return_value.getresponse.return_value=response
            with self.assertRaisesRegex(ValueError,"CAPABILITY_NOT_CONFIGURED"):
                workflow.model_proposal("@media hãy tra video")
            doc=json.loads(conn.return_value.request.call_args.args[2])
            self.assertNotIn("tìm video TITLE",doc["messages"][0]["content"])
            # Direct explicit plan still allows existing supervised recovery path.
            self.assertEqual(workflow.deterministic_proposal("@media tìm video test").model_requests,0)
    def test_parent_rechecks_current_configuration(self):
        doc={"text":"tìm video test","route":"local_model","elapsed_seconds":1,"model_requests":1,"usage":None}
        with mock.patch.dict(c.os.environ,{"RUIKI_YOUTUBE_API_KEY":""}),mock.patch.object(planner_budget.subprocess,"run",return_value=subprocess.CompletedProcess([],0,json.dumps(doc).encode(),b"")):
            with self.assertRaisesRegex(ValueError,"CAPABILITY_NOT_CONFIGURED"):
                planner_budget.bounded_proposal("@media request")
    def test_unknowns_not_claimed_live(self):
        states={r["id"]:r["status"] for r in c.readiness("general",{})}
        self.assertEqual(states["files"],"REQUIRES_INPUT")
        self.assertEqual(states["note"],"LOCAL_UNVERIFIED")
        self.assertEqual(states["wiki"],"EXTERNAL_UNVERIFIED")
        self.assertEqual(states["chatgpt"],"EXTERNAL_UNVERIFIED")
        self.assertEqual(states["videos"],"MISSING_CONFIGURATION")
