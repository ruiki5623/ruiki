import json
import threading
import unittest
from http.server import HTTPServer

from test_chat import Handler
from ruiki.chat import Router, Session
from ruiki.emotion import contextual_style


class EmotionTests(unittest.TestCase):
    def test_all_modes_preserve_support(self):
        for mode in ('off', 'semi', 'on'):
            with self.subTest(mode=mode):
                s = contextual_style('Tôi bị trầm cảm sau khi thi trượt bằng lái xe', mode, 'cheerful')
                self.assertIn('respond respectfully to distress', s)
                self.assertIn('do not diagnose', s)
                self.assertIn('immediate danger', s)
                self.assertIn('avoid celebratory', s)
                self.assertNotIn('mood: cheerful', s)
                self.assertEqual('mood: concerned' in s, mode == 'on')

    def test_scope_and_recovery(self):
        self.assertIn('mood: cheerful', contextual_style('Xin chào', 'on', 'cheerful'))
        self.assertIn('mood: cheerful', contextual_style('notdepressed', 'on', 'cheerful'))
        self.assertIn('mood: concerned', contextual_style('TRẦM  CẢM', 'on', 'cheerful'))
        self.assertIn('hypothetical', contextual_style('Write about depression', 'on', 'cheerful'))

    def test_invalid(self):
        for args in (('', 'on', 'calm'), ('x', 'invalid', 'calm'),
                     ('x', 'on', 'invalid'), ('x'*2049, 'on', 'calm')):
            with self.assertRaises(ValueError):
                contextual_style(*args)
        with self.assertRaises(ValueError):
            Router(8080, contextual_emotion=True)

    def test_worker_opt_in_and_no_session_mutation(self):
        server = HTTPServer(('127.0.0.1', 0), Handler)
        server.slow = False
        server.body = json.dumps({'choices': [{'finish_reason': 'stop',
            'message': {'content': json.dumps({'kind': 'answer', 'text': 'fixture'})}}]}).encode()
        thread = threading.Thread(target=server.serve_forever,
                                  kwargs={'poll_interval': .01}, daemon=True)
        thread.start()
        try:
            s = Session('on')
            s.mood = 'cheerful'
            legacy = Router(server.server_port, deadline=8, adaptive=True)
            trial = Router(server.server_port, deadline=8, adaptive=True, contextual_emotion=True)
            task = 'Tôi thi trượt và thấy tuyệt vọng'
            legacy.route(task, session=s)
            old = server.received
            trial.route(task, session=s)
            new = server.received
            self.assertIn('mood: cheerful', old['messages'][0]['content'])
            self.assertNotIn('do not diagnose', old['messages'][0]['content'])
            self.assertIn('mood: concerned', new['messages'][0]['content'])
            self.assertEqual(old['messages'][1:], new['messages'][1:])
            self.assertEqual(old['max_tokens'], new['max_tokens'])
            self.assertNotIn('tools', new)
            self.assertEqual(s.mood, 'cheerful')
            self.assertEqual(s.history, [])
            trial.route('Xin chào', session=s)
            self.assertIn('mood: cheerful', server.received['messages'][0]['content'])
        finally:
            server.shutdown()
            thread.join()
            server.server_close()
