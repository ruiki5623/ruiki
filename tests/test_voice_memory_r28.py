import unittest
from unittest.mock import patch
from ruiki.product_runtime import ProductRuntime


class VoiceMemoryTests(unittest.TestCase):
    def setUp(self):
        self.runtime = ProductRuntime()
        self.session = self.runtime.session

    def test_both_directions_without_shell_execution(self):
        self.session.remember('typed', 'first')
        with patch.object(self.runtime.router, '_request',
                          return_value={'reply': {'kind': 'answer', 'text': 'second'}}) as send:
            self.assertEqual(self.runtime.voice_reply(' /reset '), 'second')
            self.assertEqual(send.call_args.args[0]['history'], [['typed', 'first']])
            self.runtime.router.route('next', session=self.session)
            self.assertEqual(send.call_args.args[0]['history'][-1], ['/reset', 'second'])
            self.session.reset()
            self.assertEqual(self.session.history, [])

    def test_late_or_invalid_response_never_commits(self):
        with patch.object(self.runtime.router, 'route') as route:
            route.return_value = {'reply': {'kind': 'answer', 'text': 'bad\0'}}
            with self.assertRaisesRegex(ValueError, 'VOICE_REPLY'):
                self.runtime.voice_reply('hello')
            route.return_value = {'reply': {'kind': 'answer', 'text': 'late'}}
            self.runtime.cancel()
            with self.assertRaisesRegex(ValueError, 'MODEL_CANCELED'):
                self.runtime.voice_reply('hello')
        self.assertEqual(self.session.history, [])

    def test_model_disabled(self):
        with self.assertRaisesRegex(ValueError, 'MODEL_DISABLED'):
            ProductRuntime(no_model=True).voice_reply('hello')
