"""Synthetic regression for the plan-to-execution scope binding."""
import os
from unittest import TestCase, mock

from ruiki.workflow import PlanRun, PlanProposal, Step, deterministic_proposal


class CoreBindingTests(TestCase):
    def test_manual_profile_and_unprefixed_plan(self):
        p = PlanRun.from_task("@local tìm file ESP32\nđọc ghi chú ESP32")
        self.assertEqual(p.profile, "local")
        self.assertEqual(p.proposal_route, "manual")
        self.assertEqual(p.begin(), Step("files", "ESP32"))
        p.finish(True, "synthetic")
        self.assertEqual(p.begin(), Step("note", "ESP32"))
        p.finish(True, "synthetic")
        self.assertEqual(p.state, "DONE")
        self.assertEqual(PlanRun.from_task("mở youtube").profile, "general")
        with self.assertRaisesRegex(ValueError, "PROFILE_SCOPE"):
            PlanRun.from_task("@local mở youtube")
        with self.assertRaisesRegex(ValueError, "UNKNOWN_PROFILE"):
            PlanRun.from_task("@unknown tìm file x")

    def test_model_configuration_rechecked_each_step(self):
        proposal = PlanProposal("tìm file ESP32\ntìm video ESP32", "local_model", 0.1, 1, None)
        with mock.patch.dict(os.environ, {"RUIKI_YOUTUBE_API_KEY": "synthetic"}, clear=True):
            p = PlanRun.from_proposal(proposal, "general")
            p.begin()
            p.finish(True, "synthetic")
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "CAPABILITY_NOT_CONFIGURED"):
                p.begin()
            self.assertEqual(p.state, "READY")
            self.assertEqual(p.cursor, 1)
            self.assertEqual(len(p.attempt_log), 1)

    def test_direct_missing_configuration_stays_explicit(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            p = PlanRun.from_proposal(deterministic_proposal("@media tìm video ESP32"), "media")
            self.assertEqual(p.proposal_route, "deterministic")
            self.assertEqual(p.begin().kind, "videos")

    def test_mutated_plan_rejected_without_transition(self):
        for field, value in (("text", "mở youtube"), ("steps", (Step("files", "changed"),))):
            p = PlanRun.from_task("@local tìm file original")
            setattr(p, field, value)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "PLAN_CHANGED"):
                p.begin()
            self.assertEqual(p.state, "READY")
            self.assertEqual(p.attempt_log, [])

    def test_proposal_scope_and_invalid_route(self):
        with self.assertRaisesRegex(ValueError, "PROFILE_SCOPE"):
            PlanRun.from_proposal(PlanProposal("mở youtube", "local_model", 0, 1, None), "local")
        with self.assertRaisesRegex(ValueError, "PLAN_ROUTE"):
            PlanRun("mở youtube", proposal_route="unexpected")

    def test_recovery_does_not_bypass_binding(self):
        p = PlanRun.from_task("@local tìm file original")
        p.begin()
        p.finish(False, "synthetic", failure_code="NOT_FOUND")
        p.recover(approved=True)
        p.text = "tìm file changed"
        with self.assertRaisesRegex(ValueError, "PLAN_CHANGED"):
            p.begin()
        self.assertEqual(len(p.attempt_log), 1)
