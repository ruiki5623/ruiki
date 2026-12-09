"""Adversarial synthetic checks at the real shell/worker/loopback boundary."""
import io
import json
import random
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import TestCase

from ruiki import chat
from ruiki.memory import encode
from ruiki.session_knowledge_r27 import (
    SessionKnowledge, fact_candidates, validate_context, MAX_EVENTS, EVENT_BYTES,
    FACT_BYTES, CONTEXT_BYTES,
)


class FakeModel(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_POST(self):
        request=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.requests.append(request)
        body=self.server.responses.pop(0)
        data=json.dumps(body,ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def answer(text,*,finish='stop',**extra):
    return {'choices':[{'finish_reason':finish,'message':{'content':text,**extra}}]}


class AdversarialSimulationTests(TestCase):
    def test_identifier_and_numeric_fragment_rejection(self):
        for source,value in (
            ('Nguồn 15V','5V'),('Vi điều khiển MCU-17','MCU-1'),
            ('Điện áp 12.5V','5V'),('Dùng ESP32-S3','ESP32'),
            ('Giá trị -12','12'),('Tần số 10.5','10'),
            ('Tỷ lệ 10/3','10'),('Giá trị 12,5V','5V'),
            ('Tên thiết bị X_17','17'),('Đơn vị 15VDC','15V'),
        ):
            with self.subTest(source=source,value=value),self.assertRaisesRegex(ValueError,'LEARN_UNBOUND'):
                fact_candidates(source,{'facts':[{'key':'fixture','value':value}]})
        for source,value in (
            ('Nguồn 15V.','15V'),('Vi điều khiển MCU-17','MCU-17'),
            ('Điện áp 12.5V, nguồn DC','12.5V'),('Dùng ESP32-S3','ESP32-S3'),
            ('Giá trị -12','-12'),('Nguồn: 5V','5V'),
        ):
            with self.subTest(source=source,value=value):
                row=fact_candidates(source,{'facts':[{'key':'fixture','value':value}]})[0]
                self.assertEqual(source[slice(*row['span'])],value)

    def test_randomized_memory_invariants(self):
        rng=random.Random(2704)
        k=SessionKnowledge()
        oracle={}
        for i in range(600):
            key='project.k'+str(rng.randrange(8))
            op=rng.randrange(5)
            if op==0:
                value='V'+str(rng.randrange(50))
                k.set_fact(key,value)
                oracle[key]=value
            elif op==1 and key in oracle:
                k.forget(key)
                del oracle[key]
            elif op==2:
                k.remember_user('project fixture '+str(i)+' x'*rng.randrange(100))
            elif op==3 and i%29==0:
                k.clear()
                oracle.clear()
            else:
                validate_context(k.select('project fixture',[]))
            self.assertEqual({r['key']:r['value'] for r in k.facts()},oracle)
            self.assertLessEqual(len(encode(k._events)),EVENT_BYTES)
            self.assertLessEqual(len(k._events),MAX_EVENTS)
            self.assertLessEqual(len(encode(list(k._facts.values()))),FACT_BYTES)
            self.assertLessEqual(len(encode(k.select('project fixture',[]))),CONTEXT_BYTES)

    def test_real_worker_and_shell_simulated_failures(self):
        server=HTTPServer(('127.0.0.1',0),FakeModel)
        server.requests=[]
        server.responses=[
            answer('Đã ghi nhận tên mới.'),
            answer('partial',finish='length'),
            answer('fake',tool_calls=[{'id':'fixture'}]),
            answer('{"kind":"calculation","proposal":{"goal":"rpm","inputs":{"frequency":10,"pulses":2}}}'),
            answer(json.dumps({'facts':[{'key':'project.power','value':'5V'}]})),
            answer(json.dumps({'facts':[{'key':'project.power','value':'15V'}]})),
        ]
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True)
        thread.start()
        try:
            session=chat.Session(structured=True)
            router=chat.Router(server.server_port,deadline=15,adaptive=True,conversation_preview=True)
            out=io.StringIO()
            script=('/fact project.name = LAB-7\n'
                    'Đổi nhãn thành LAB-8.\n'
                    'Tôi dùng nguồn 15V.\n'
                    'Giải thích kỹ hơn.\n'
                    'Trả lời bình thường.\n'
                    '/learn Nguồn 15V\n'
                    '/learn Nguồn 15V\nyes\n'
                    '/get project.power\n'
                    'Tính RPM với 10 Hz, 2 xung/vòng\nno\n'
                    'quit\n')
            chat.shell(router,io.StringIO(script),out,session=session,grounded_calculations=True)
            log=out.getvalue()
            self.assertEqual(len(server.requests),6)
            self.assertEqual(server.responses,[])
            self.assertEqual(log.count('Rejected: RESPONSE_SCHEMA'),2)
            self.assertIn('Rejected: LEARN_UNBOUND',log)
            self.assertEqual(log.count('Type yes to confirm values'),1)
            self.assertIn('"result": null',log)
            self.assertEqual(session.knowledge.get_fact('project.power')['value'],'15V')
            self.assertEqual(session.knowledge.get_fact('project.name')['value'],'LAB-7')
            self.assertTrue(any('Tôi dùng nguồn 15V.'==p[0] for p in session.history))
            self.assertTrue(all('tools' not in r for r in server.requests))
            self.assertEqual(server.requests[-1]['max_tokens'],256)
        finally:
            server.shutdown();thread.join();server.server_close()
