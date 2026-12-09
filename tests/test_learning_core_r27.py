"""Synthetic learning receipt checks; owner judgment is not semantic proof."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from ruiki.workflow import PlanRun
from ruiki.skills_r27 import SkillBook
from ruiki.evolution_r27 import EvolutionBook,candidate_for


def complete(run):
    while run.state=="READY":
        run.begin()
        run.finish(True,"fixture")
    return run


class LearningCoreTests(TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"skills.db"
        with SkillBook(self.path) as book:
            book.save("fixture",complete(PlanRun("đọc ghi chú a\nđọc ghi chú a")),observed=True)

    def test_specialist_profile_not_silently_widened(self):
        with SkillBook(self.path) as book:
            run=complete(PlanRun.from_task("@local đọc ghi chú a"))
            with self.assertRaisesRegex(ValueError,"SKILL_PROFILE_NOT_PERSISTED"):
                book.save("scoped",run,observed=True)
            self.assertEqual(len(book.list()),1)

    def test_forged_history_rejected_by_save(self):
        with SkillBook(self.path) as book:
            run=complete(PlanRun("đọc ghi chú a"))
            run.attempt_log=[]
            with self.assertRaisesRegex(ValueError,"RUN_HISTORY"):
                book.save("invalid",run,observed=True)
            self.assertEqual(len(book.list()),1)

    def test_pin_copy_not_a_trial_origin(self):
        with EvolutionBook(self.path) as book:
            original=book.book.replay("fixture")
            substitute=complete(PlanRun("mở youtube"))
            substitute.pins=original.pins
            with self.assertRaisesRegex(ValueError,"TRIAL_ORIGIN_REQUIRED"):
                book.record(substitute,"PASS")
            self.assertEqual(book.stats("fixture")["baseline"]["count"],0)

    def test_candidate_requires_recorded_owner_pass(self):
        with EvolutionBook(self.path) as book:
            original=complete(book.book.replay("fixture"))
            candidate=complete(candidate_for(original))
            with self.assertRaisesRegex(ValueError,"BASELINE_OWNER_PASS_REQUIRED"):
                book.record(candidate,"PASS")
            book.record(original,"PASS")
            checked=complete(book.review_candidate(original))
            book.record(checked,"PASS")
            self.assertEqual(book.stats("fixture")["candidate"]["pass"],1)
            self.assertEqual(len(book.book.replay("fixture").steps),2)

    def test_invalid_attempt_order_rejected(self):
        with EvolutionBook(self.path) as book:
            run=complete(book.book.replay("fixture"))
            run.attempt_log.reverse()
            with self.assertRaisesRegex(ValueError,"RUN_HISTORY"):
                book.record(run,"PASS")

    def test_stopped_and_recovered_history_remain_valid(self):
        with EvolutionBook(self.path) as book:
            stopped=book.book.replay("fixture")
            stopped.stop()
            book.record(stopped,"UNKNOWN")
            run=book.book.replay("fixture")
            run.begin()
            run.finish(False,"fixture",failure_code="UNKNOWN")
            run.recover(approved=True)
            complete(run)
            run.check_history()
            book.record(run,"PASS")
            self.assertEqual(book.stats("fixture")["baseline"]["count"],2)
