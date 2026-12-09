import json
import subprocess
from unittest import TestCase,mock
from ruiki import workflow,planner_budget,conductor_r27 as c

class ConductorTests(TestCase):
    def test_explicit_fast_path_and_unknown(self):
        result=workflow.deterministic_proposal("@local tìm file ESP32")
        self.assertEqual(result.text,"tìm file ESP32")
        self.assertEqual(result.model_requests,0)
        for text in ("@missing tìm file x","@local mở youtube","@local mở chatgpt"):
            with self.subTest(text=text),self.assertRaises(ValueError):
                workflow.deterministic_proposal(text)

    def test_catalog_scope_and_prompt_size(self):
        self.assertEqual({x.id for x in c.catalog("local")},{"files","note","notes"})
        self.assertNotIn("hỏi chatgpt",c.prompt("local"))
        self.assertLess(len(c.prompt("local").encode()),len(c.prompt("general").encode()))
        self.assertEqual(c.route("tìm file ESP32"),("general","tìm file ESP32"))
        for profile,text in (("media","mở google"),("research","mở youtube"),("handoff","tìm file x")):
            with self.assertRaisesRegex(ValueError,"PROFILE_SCOPE"):
                c.enforce(profile,workflow.compile_plan(text))

    def test_model_scoped_prompt_and_response(self):
        response=mock.Mock(status=200)
        response.getheader.return_value="identity"
        def result(step):
            return json.dumps({"choices":[{"finish_reason":"stop","message":{"content":json.dumps({"steps":[step]})}}]}).encode()
        with mock.patch.object(workflow.http.client,"HTTPConnection") as conn:
            conn.return_value.getresponse.return_value=response
            response.read.return_value=result("tìm file ESP32")
            out=workflow.model_proposal("@local hãy tìm tập tin ESP32")
            self.assertEqual(out.text,"tìm file ESP32")
            body=json.loads(conn.return_value.request.call_args.args[2])
            self.assertEqual(body["messages"][1]["content"],"hãy tìm tập tin ESP32")
            self.assertNotIn("mở youtube",body["messages"][0]["content"])
            response.read.return_value=result("mở youtube")
            with self.assertRaisesRegex(ValueError,"PROFILE_SCOPE"):
                workflow.model_proposal("@local hãy tìm tập tin ESP32")

    def test_parent_worker_scope_rechecked(self):
        doc={"text":"mở youtube","route":"local_model","elapsed_seconds":1,"model_requests":1,"usage":None}
        with mock.patch.object(planner_budget.subprocess,"run",return_value=subprocess.CompletedProcess([],0,json.dumps(doc).encode(),b"")):
            with self.assertRaisesRegex(ValueError,"PROFILE_SCOPE"):
                planner_budget.bounded_proposal("@local request")

    def test_no_implicit_profile_or_fallback(self):
        for task in ("@","@unknown request","@local","@local! request"):
            with self.subTest(task=task),self.assertRaises(ValueError):
                c.route(task)
        self.assertIsNone(workflow.deterministic_proposal("@research giúp tôi tổng hợp tài liệu"))
        self.assertEqual(c.route("@GENERAL mở youtube"),("general","mở youtube"))
