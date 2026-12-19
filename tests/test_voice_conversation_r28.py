"""Contract tests for the optional voice boundary (no microphone needed)."""
import unittest
from ruiki.voice_conversation_r28 import VoiceConversation, normalize_transcript


class VoiceConversationTests(unittest.TestCase):
    def test_turn_calls_adapters_once(self):
        spoken = []
        turns = []
        def respond(text):
            turns.append(text)
            return "Xin chào!"
        result = VoiceConversation(lambda: "  Chào   Ruiki  ", respond, spoken.append).turn()
        self.assertEqual(result.transcript, "Chào Ruiki")
        self.assertEqual(result.reply, "Xin chào!")
        self.assertEqual(turns, ["Chào Ruiki"])
        self.assertEqual(spoken, ["Xin chào!"])

    def test_rejects_invalid_transcripts(self):
        for value in ("", "  ", "x" * 2049, None):
            with self.subTest(value=str(value)[:10]), self.assertRaises(ValueError):
                normalize_transcript(value)

    def test_no_speech_on_invalid_reply(self):
        spoken = []
        with self.assertRaises(ValueError):
            VoiceConversation(lambda: "hello", lambda _: "", spoken.append).turn()
        self.assertEqual(spoken, [])

    def test_adapter_required(self):
        with self.assertRaises(TypeError):
            VoiceConversation(None, lambda _: "ok", print)


if __name__ == "__main__":
    unittest.main()
