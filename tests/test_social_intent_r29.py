"""CP05 cue routing/transport contracts; not model quality scores."""
import json
import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from ruiki.social_intent_r29 import classify
from ruiki.language_r29 import language_hint, RegisterState
from ruiki.mind_r29 import CommunicationProfile
from ruiki.companion_r28 import Companion
from test_companion_r28 import Fixture

class Cues(unittest.TestCase):
    def test_new_social_cues(self):
        cases=[
            ("hôm nay có rảnh không","availability"),
            ("Nói chuyện tôi–ông nhé","register"),
            ("Cái code này đáng được huy chương trốn tìm.","banter"),
            ("tôi chỉ muốn tâm sự chút","listen"),
            ("Tôi làm cả ngày mà công việc vẫn chưa xong.","frustration"),
            ("Cái kia ồn quá.","ambiguous"),
            ("Sửa mã thành KITE.","reference"),
            ("ông nghĩ thiết kế này thế nào","opinion"),
            ("thôi hôm nay nghỉ","closure"),
        ]
        for q,k in cases:
            with self.subTest(q=q):
                self.assertEqual(classify(q).kind,k)
                self.assertIn(classify(q).hint,language_hint(q,[],"toi-ong"))
    def test_context_and_uncertainty(self):
        self.assertEqual(classify("ông kể tiếp đi",[["Cái bug nhận huân chương trốn tìm.","x"]]).kind,"banter")
        self.assertEqual(classify("ông kể tiếp đi",[["Tôi đọc sách.","x"]]).kind,"continuation")
        self.assertEqual(classify("ý tôi là cái bộ nguồn",[["Cái đó nóng quá.","x"]]).kind,"electrical_heat")
        self.assertEqual(classify("ý tôi là cái bộ nguồn",[]).kind,"open")
        self.assertEqual(classify("bộ nguồn nóng quá").kind,"electrical_heat")
    def test_do_not_guess_or_mutate(self):
        for q in ("Chỉ trả đúng mã A","giải thích PWM","Dịch 'nó nóng quá'","Explain PWM in English",
                  'Ví dụ "đổi tên sang A"','Chỉ viết code tìm bug'):
            self.assertEqual(classify(q).kind,"override",q)
        for q in ("ống nóng quá","tôi có câu hỏi về điện","Dự án tên ORBI","ông ấy rảnh không"):
            self.assertEqual(classify(q).kind,"open",q)
        self.assertEqual(RegisterState().observe('Nói chuyện tôi–ông nhé').value,"toi-ong")
        self.assertTrue(RegisterState().observe('Nói chuyện tôi–ông nhé').explicit)
        self.assertEqual(RegisterState().observe('Ví dụ "nói chuyện tôi–ông nhé"').value,"adaptive")
    def test_hints_not_raw_input(self):
        q="đổi tên sang PRIVATE_CONTEXT_DEMO"
        self.assertNotIn("PRIVATE_CONTEXT_DEMO",classify(q).hint)
        self.assertNotIn("PRIVATE_CONTEXT_DEMO",language_hint(q,[],"adaptive"))

class Worker(unittest.TestCase):
    def setUp(self):
        self.fixture=Fixture("fixture")
        self.addCleanup(self.fixture.close)
        self.client=Companion(self.fixture.endpoint("local"),profile=CommunicationProfile())
        self.addCleanup(self.client.close)
    def ask(self,q):
        self.client.ask(q)
        return self.fixture.requests[-1]["messages"][0]["content"]
    def test_actual_worker_single_call_and_register(self):
        p=self.ask("Nói chuyện tôi–ông nhé")
        self.assertIn("Xưng tôi, gọi người dùng là ông",p)
        self.assertIn("Xác nhận cách xưng hô ngắn gọn",p)
        p=self.ask("nay rảnh không")
        self.assertIn("Xưng tôi, gọi người dùng là ông",p)
        self.assertIn("không liệt kê chức năng",p)
        self.assertEqual(len(self.fixture.requests),2)
        self.assertEqual(self.fixture.requests[-1]["messages"][-1]["content"],"nay rảnh không")
    def test_safety_and_banter_no_execution(self):
        self.assertIn("hỏi đúng một câu",self.ask("Nó nóng quá."))
        self.assertIn("không đề nghị mở bộ nguồn",self.ask("ý tôi là cái bộ nguồn"))
        self.assertIn("không chẩn đoán lỗi",self.ask("Cái bug đáng nhận huân chương trốn tìm."))
        self.assertIn("không chẩn đoán lỗi",self.ask("ông kể tiếp đi"))
        self.assertEqual(len(self.fixture.requests),4)
        self.assertEqual(self.client.facts(),[])

class Trial(unittest.TestCase):
    def test_paired_blind_mapping(self):
        from benchmarks.social.r29_dev_trial import paired
        from ruiki.companion_r28 import Endpoint
        case={"id":"case","category":"synthetic","turns":["test"],"review":"review"}
        with patch("benchmarks.social.r29_dev_trial.arm",return_value=([{"reply":"ok"}],[{"executed":False}])) as arm:
            blind,key=paired(Endpoint(8080,"local"),[case],CommunicationProfile(),30,2910,Path("/baseline"))
        self.assertEqual(arm.call_count,2)
        self.assertNotIn("mapping",blind[0])
        self.assertEqual(set(key[0]["mapping"].values()),{"candidate","baseline"})
    def test_stop_at_first_failure(self):
        from benchmarks.social.r29_dev_trial import paired
        from ruiki.companion_r28 import Endpoint
        case={"id":"case","category":"synthetic","turns":["test"],"review":"review"}
        with patch("benchmarks.social.r29_dev_trial.arm",side_effect=ValueError("TRANSPORT")) as arm:
            with self.assertRaisesRegex(ValueError,"TRANSPORT"):
                paired(Endpoint(8080,"local"),[case,case],CommunicationProfile(),30,2910,Path("/baseline"))
        self.assertEqual(arm.call_count,1)
    def test_http_mock_worker(self):
        from benchmarks.social.r29_dev_trial import arm,ROOT
        f=Fixture("fixture")
        self.addCleanup(f.close)
        case={"id":"case","category":"synthetic","turns":["chào ông","rảnh không"],"review":"review"}
        replies,stats=arm(f.endpoint("local"),case,CommunicationProfile(),30,ROOT)
        self.assertEqual(len(replies),2)
        self.assertEqual(len(f.requests),2)
        self.assertTrue(all(not x["executed"] for x in stats))
