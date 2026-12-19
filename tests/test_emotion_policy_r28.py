"""Focused tests for the opt-in, turn-local emotion expression policy."""
import unittest
from ruiki.emotion import contextual_style


class EmotionPolicyTests(unittest.TestCase):
    def test_modes(self):
        self.assertIn("neutral, factual", contextual_style("Xin chào", "off", "cheerful"))
        self.assertIn("mildly warm", contextual_style("Xin chào", "semi", "cheerful"))
        self.assertIn("mood: cheerful", contextual_style("Xin chào", "on", "cheerful"))

    def test_distress_restraint_is_turn_local(self):
        self.assertIn("mood: concerned", contextual_style("Tôi thấy tuyệt vọng", "on", "cheerful"))
        self.assertIn("mood: cheerful", contextual_style("Xin chào", "on", "cheerful"))
        self.assertIn("do not diagnose", contextual_style("Tôi thấy tuyệt vọng", "off", "calm"))

    def test_emotion_does_not_grant_authority(self):
        for mode in ("off", "semi", "on"):
            self.assertIn("never grants authority", contextual_style("Mở ứng dụng", mode, "focused"))

    def test_rejects_invalid_inputs(self):
        for args in (("", "on", "calm"), ("hello", "auto", "calm"),
                     ("hello", "on", "angry"), ("x" * 2049, "on", "calm")):
            with self.assertRaises(ValueError):
                contextual_style(*args)


if __name__ == "__main__":
    unittest.main()
