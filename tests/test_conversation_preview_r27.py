"""Synthetic regressions for opt-in separation of chat and execution."""
import io
import json
import subprocess
from unittest import TestCase, mock
from ruiki import chat


class ConversationPreviewTests(TestCase):
    def test_plain_text_is_never_executable(self):
        for text in ('DNS phân giải tên miền.', '{"kind":"calculation","proposal":{"goal":"rpm","inputs":{"frequency":10,"pulses":2}}}'):
            response=mock.Mock(status=200)
            response.getheader.return_value='identity'
            response.read.return_value=json.dumps({'choices':[{'finish_reason':'stop','message':{'content':text}}]}).encode()
            with mock.patch.object(chat.http.client,'HTTPConnection') as conn:
                conn.return_value.getresponse.return_value=response
                result=chat.request_route(8080,'local','fixture',adaptive=True,plain_chat=True)
                self.assertEqual(result['reply'],{'kind':'answer','text':text})
                request=json.loads(conn.return_value.request.call_args.args[2])
                self.assertIn('Ruiki',request['messages'][0]['content'])
                self.assertNotIn('tools',request)

    def test_parent_rejects_calculation_on_plain_route(self):
        doc={'reply':{'kind':'calculation','proposal':{'goal':'rpm','inputs':{'frequency':10,'pulses':2}}},'usage':None}
        with mock.patch.object(chat.subprocess,'run',return_value=subprocess.CompletedProcess([],0,json.dumps(doc),'')):
            with self.assertRaisesRegex(ValueError,'CHAT_OUTPUT'):
                chat.Router(8080,adaptive=True,conversation_preview=True).route('fixture')

    def test_identifiers_are_chat_not_calculation(self):
        for text in ('Tên máy là ALPHA-17.', 'Đổi mã thành BETA-24.', 'Chỉ trả lời tên máy.', 'DNS có nhiệm vụ gì?'):
            self.assertIsNone(chat.preview_calculation(text))
        self.assertEqual(chat.preview_calculation('Tính RPM với 10 Hz.')['missing'],['pulses'])
        self.assertEqual(chat.preview_calculation('Tính RPM với 10 Hz, 2 xung/vòng')['proposal']['inputs'],{'frequency':10,'pulses':2})

    def test_failure_retains_unverified_user_turn(self):
        router=mock.Mock(adaptive=True,conversation_preview=True)
        router.route.side_effect=ValueError('JSON')
        s=chat.Session()
        out=io.StringIO()
        chat.shell(router,io.StringIO('Đổi mã thành BETA-24.\nquit\n'),out,session=s,grounded_calculations=True)
        self.assertEqual(s.history[0][0],'Đổi mã thành BETA-24.')
        self.assertIn('unverified',s.history[0][1])
        self.assertIn('Rejected: JSON',out.getvalue())

    def test_explicit_calculation_no_model_and_requires_confirmation(self):
        router=mock.Mock(adaptive=True,conversation_preview=True)
        out=io.StringIO()
        chat.shell(router,io.StringIO('Tính RPM với 10 Hz.\nTính RPM với 10 Hz, 2 xung/vòng\nyes\nTính RPM với 10 Hz, 2 xung/vòng\nno\nquit\n'),out,grounded_calculations=True)
        router.route.assert_not_called()
        self.assertIn('số xung/vòng',out.getvalue())
        self.assertIn('"source_fields"',out.getvalue())
        self.assertIn('"number": 300.0',out.getvalue())
        self.assertIn('"result": null',out.getvalue())

    def test_recall_not_plain_chat(self):
        with self.assertRaisesRegex(ValueError,'CHAT_MODE'):
            chat.request_route(8080,'local','fixture',adaptive=True,memory='{}',plain_chat=True)
