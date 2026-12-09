"""Prompt/authority regressions for conversational corrections, not LLM scoring."""
import json
from unittest import TestCase, mock
from ruiki import chat


class ConversationRevisionTests(TestCase):
    def request(self, *, plain_chat):
        text='BETA-24' if plain_chat else '{"kind":"answer","text":"BETA-24"}'
        response=mock.Mock(status=200)
        response.getheader.return_value='identity'
        response.read.return_value=json.dumps({'choices':[{'finish_reason':'stop','message':{'content':text}}]}).encode()
        history=[['Gọi dự án là ALPHA-17.','Đã ghi nhận.'],
                 ['Đổi tên dự án thành BETA-24.','Tôi không thể đổi tên vật lý.']]
        with mock.patch.object(chat.http.client,'HTTPConnection') as conn:
            conn.return_value.getresponse.return_value=response
            result=chat.request_route(8080,'local','Chỉ trả lời tên dự án.',adaptive=True,
                                      history=history,plain_chat=plain_chat)
            return json.loads(conn.return_value.request.call_args.args[2]),result

    def test_plain_chat_context_revision_contract(self):
        request,result=self.request(plain_chat=True)
        prompt=request['messages'][0]['content']
        self.assertIn('accept the latest explicit label within this chat',prompt)
        self.assertIn('prior assistant denial or stale answer does not cancel a user correction',prompt)
        self.assertIn('External actions are unavailable',prompt)
        self.assertIn('ask a brief clarification',prompt)
        self.assertNotIn('Extract calculation values only',prompt)
        self.assertEqual(request['messages'][-3]['content'],'Đổi tên dự án thành BETA-24.')
        self.assertEqual(result['reply'],{'kind':'answer','text':'BETA-24'})

    def test_default_adaptive_contract_retained(self):
        request,_=self.request(plain_chat=False)
        prompt=request['messages'][0]['content']
        self.assertIn('Respond only with one JSON object',prompt)
        self.assertIn('Extract calculation values only',prompt)
        self.assertNotIn('accept the latest explicit label within this chat',prompt)
