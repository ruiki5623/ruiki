from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,mock
from ruiki.workflow import PlanRun
from ruiki.skills_r27 import SkillBook
from ruiki.evolution_r27 import EvolutionBook,candidate_for

def complete(run):
    while run.state=="READY":
        run.begin()
        run.finish(True,"fixture")
    return run

class EvolutionTests(TestCase):
    def test_persistent_reviews_and_candidate(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"skills.db"
            with SkillBook(path) as book:
                book.save("notes",complete(PlanRun("đọc ghi chú ESP32\nđọc ghi chú ESP32\ntra wikipedia ESP32")),sample="ESP32",observed=True)
                baseline=complete(book.replay("notes","Arduino"))
            with EvolutionBook(path) as book:
                with self.assertRaises(ValueError):
                    book.review_candidate(baseline)
                book.record(baseline,"PASS")
                with self.assertRaisesRegex(ValueError,"TRIAL_ALREADY_RECORDED"):
                    book.record(baseline,"PASS")
                candidate=book.review_candidate(baseline)
                self.assertEqual(len(candidate.steps),2)
                self.assertEqual(candidate.pins,baseline.pins)
                self.assertEqual(candidate.state,"READY")
                self.assertEqual(candidate.variant,"candidate")
                book.record(complete(candidate),"PASS")
            with EvolutionBook(path) as book:
                stats=book.stats("notes")
                self.assertEqual(stats["baseline"]["pass"],1)
                self.assertEqual(stats["candidate"]["pass"],1)
                self.assertEqual(stats["baseline"]["attempts"],3)
                self.assertEqual(stats["candidate"]["attempts"],2)
                self.assertEqual(len(book.book.replay("notes","UART").steps),3)
                # User text and result text are not in trial rows.
                self.assertNotIn("Arduino",str([tuple(x) for x in book.db.execute("SELECT * FROM skill_trials")]))

    def test_no_external_or_nonadjacent_simplification(self):
        for text in ("mở youtube\nmở youtube","tra wikipedia ESP32\ntra wikipedia ESP32","đọc ghi chú a\nđọc ghi chú b\nđọc ghi chú a"):
            run=complete(PlanRun(text))
            run.pins=(("fixture","x"),)
            self.assertIsNone(candidate_for(run))

    def test_failure_and_revocation(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"skills.db"
            with SkillBook(path) as book:
                book.save("a",complete(PlanRun("đọc ghi chú a")),observed=True)
                run=book.replay("a")
            run.begin()
            run.finish(False,"fixture",failure_code="UNKNOWN")
            with EvolutionBook(path) as book:
                with self.assertRaises(ValueError):
                    book.record(run,"PASS")
                book.record(run,"FAIL")
                self.assertEqual(book.stats("a")["baseline"]["fail"],1)
                book.book.revoke("a")
                with self.assertRaises(ValueError):
                    book.review_candidate(run)

    def test_review_bound_to_recorded_plan_and_pin(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"skills.db"
            with SkillBook(path) as b:
                b.save("a",complete(PlanRun("đọc ghi chú a\nđọc ghi chú a")),observed=True)
                b.save("b",complete(PlanRun("đọc ghi chú b\nđọc ghi chú b")),observed=True)
                original=complete(b.replay("a"))
                substitute=complete(b.replay("b"))
            with EvolutionBook(path) as b:
                b.record(original,"PASS")
                substitute.run_id=original.run_id
                with self.assertRaisesRegex(ValueError,"TRIAL_BINDING_CHANGED"):
                    b.review_candidate(substitute)
                changed=complete(PlanRun("đọc ghi chú other\nđọc ghi chú other"))
                changed.pins=original.pins
                changed.run_id=original.run_id
                with self.assertRaisesRegex(ValueError,"TRIAL_BINDING_CHANGED"):
                    b.review_candidate(changed)
                self.assertIsNotNone(b.review_candidate(original))

    def test_quota(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"skills.db"
            with SkillBook(path) as book:
                book.save("a",complete(PlanRun("đọc ghi chú a")),observed=True)
                run=complete(book.replay("a"))
            with EvolutionBook(path) as book,mock.patch("ruiki.evolution_r27.MAX_RECORDS",0):
                with self.assertRaisesRegex(ValueError,"TRIAL_QUOTA"):
                    book.record(run,"PASS")
