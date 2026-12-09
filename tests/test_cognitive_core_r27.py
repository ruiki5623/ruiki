"""Synthetic Cognitive Core boundary regressions; no live LLM required."""
import json
import subprocess
from unittest import TestCase, mock

from ruiki.adapter import strict_json
from ruiki import chat


class CognitiveBoundaryTests(TestCase):
    def test_json_rejects_nonfinite_and_invalid_unicode(self):
        for data in ('{"n":1e999}', '{"n":-1e999}', '{"n":NaN}',
                     r'{"text":"\ud800"}', r'{"\udfff":"x"}',
                     '{"x":1,"x":2}', '{"x":1}'.encode('utf-16')):
            with self.subTest(data=data), self.assertRaisesRegex(ValueError,'JSON'):
                strict_json(data)
        self.assertEqual(strict_json(r'{"text":"\ud83d\ude00"}'), {'text':'😀'})
        self.assertEqual(strict_json('{"text":"Tiếng Việt","n":1.25}'), {'text':'Tiếng Việt','n':1.25})

    def test_parent_rejects_extra_worker_authority_and_bad_usage(self):
        reply={'kind':'answer','text':'fixture'}
        for doc in ([], {'reply':reply}, {'reply':reply,'usage':None,'approved':True},
                    {'error':'VALUE','reply':reply},
                    {'reply':reply,'usage':{'total_tokens':True}},
                    {'reply':reply,'usage':{'total_tokens':1,'secret':2}},
                    {'reply':reply,'usage':{}}, {'error':'raw private detail'}):
            with self.subTest(doc=doc), self.assertRaisesRegex(ValueError,'WORKER_SCHEMA'):
                chat.worker_result(doc,adaptive=True)
        self.assertEqual(chat.worker_result({'reply':reply,'usage':{'total_tokens':10}},adaptive=True),
                         {'reply':reply,'usage':{'total_tokens':10}})
        with self.assertRaisesRegex(ValueError,'^VALUE$'):
            chat.worker_result({'error':'VALUE'},adaptive=True)

    def test_parent_recall_cannot_become_calculation(self):
        payload={'reply':{'kind':'calculation','proposal':
                 {'goal':'rpm','inputs':{'frequency':10,'pulses':2}}},'usage':None}
        with mock.patch.object(chat.subprocess,'run',return_value=subprocess.CompletedProcess(
                [],0,json.dumps(payload),'')):
            router=chat.Router(8080,adaptive=True)
            with self.assertRaisesRegex(ValueError,'MEMORY_ACTION'):
                router.route('fixture',memory='{}')
            self.assertEqual(router.route('fixture')['reply']['kind'],'calculation')

    def test_worker_request_shape_and_size(self):
        for raw,code in ((b'[]','WORKER_SCHEMA'),(b'{}','WORKER_SCHEMA'),
                         (b'{"port":8080,"model":"local","task":"x","approved":true}','WORKER_SCHEMA'),
                         (b' '* (chat.MAX_REQUEST+1),'REQUEST_SIZE')):
            proc=subprocess.run([chat.sys.executable,'-B','-m','ruiki.chat','--worker'],
                                input=raw,capture_output=True,timeout=10)
            self.assertEqual(proc.returncode,0)
            self.assertEqual(json.loads(proc.stdout),{'error':code})

    def test_explicit_missing_values_remain_nonexecuting(self):
        reply=chat.adaptive_reply({'kind':'calculation','proposal':
                                   {'goal':'rpm','inputs':{'frequency':10,'pulses':None}}})
        self.assertEqual(reply,{'kind':'clarify','goal':'rpm','missing':['pulses']})
        self.assertIn('Chưa đủ dữ kiện',chat.nonexecution_text(reply))
        self.assertEqual(chat.worker_result({'reply':reply,'usage':None},adaptive=True)['reply'],reply)

    def test_memory_requires_adaptive_before_dispatch(self):
        with mock.patch.object(chat.subprocess,'run') as run:
            with self.assertRaisesRegex(ValueError,'MEMORY_CONTEXT'):
                chat.Router(8080).route('fixture',memory='{}')
            run.assert_not_called()
