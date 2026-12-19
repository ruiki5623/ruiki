"""Tests for the conservative local AI planning profile."""
import unittest

from ruiki.local_ai_profile import LocalAIProfile, DEFAULT_BALANCED_PROFILE


class LocalAIProfileTests(unittest.TestCase):
    def test_default_budget(self):
        self.assertEqual(DEFAULT_BALANCED_PROFILE.model_and_cache_budget_mib, 6656)
        self.assertEqual(DEFAULT_BALANCED_PROFILE.max_parallel_requests, 1)
        self.assertEqual(DEFAULT_BALANCED_PROFILE.model_id, "Qwen3.5-4B")
        self.assertEqual(DEFAULT_BALANCED_PROFILE.context_tokens, 2048)

    def test_rejects_overcommitted_reserve(self):
        with self.assertRaises(ValueError):
            LocalAIProfile(vram_reserve_mib=8192).validate()

    def test_rejects_parallel_inference(self):
        with self.assertRaises(ValueError):
            LocalAIProfile(max_parallel_requests=2).validate()


if __name__ == "__main__":
    unittest.main()
