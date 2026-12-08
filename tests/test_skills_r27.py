from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from ruiki.workflow import PlanRun, Step
from ruiki.skills_r27 import SkillBook, derive, instantiate


def completed(text):
    p=PlanRun(text)
    while p.state=="READY":
        p.begin()
        p.finish(True,"fixture")
    return p


class SkillsTests(TestCase):
    def test_reuse_restart_and_new_argument(self):
        with TemporaryDirectory() as tmp:
            db=Path(tmp)/"data"/"skills.db"
            source="tìm file ESP32\ntra wikipedia ESP32"
            with SkillBook(db) as b:
                digest=b.save("research",completed(source),sample="ESP32",observed=True)
                self.assertEqual(len(digest),64)
            with SkillBook(db) as b:
                p=b.replay("research","Arduino")
                self.assertEqual(p.steps,(Step("files","Arduino"),Step("wiki","Arduino")))
                self.assertEqual(p.state,"READY")
                self.assertEqual(p.outcomes,[])
                self.assertEqual(len(b.list()),1)

    def test_denies_unobserved_failed_partial_and_duplicate(self):
        with TemporaryDirectory() as tmp, SkillBook(Path(tmp)/"skills.db") as b:
            with self.assertRaises(ValueError):
                b.save("a",completed("mở youtube"))
            p=PlanRun("mở youtube")
            with self.assertRaises(ValueError):
                b.save("a",p,observed=True)
            p.begin()
            p.finish(False,"failed")
            with self.assertRaises(ValueError):
                b.save("a",p,observed=True)
            p=completed("mở youtube")
            b.save("a",p,observed=True)
            with self.assertRaises(ValueError):
                b.save("a",p,observed=True)
            self.assertEqual(b.replay("a").steps,p.steps)

    def test_parameter_is_whole_argument_and_no_injection(self):
        for text,sample in [("mở nhạc ESP32","ESP32"),("tìm file ESP32.ino","ESP32"),("tra wikipedia {{input}}","")]:
            with self.subTest(text=text),self.assertRaises(ValueError):
                derive(text,sample)
        t,k=derive("tìm file ESP32\ntra wikipedia ESP32","ESP32")
        for value in ("","x\nmở chatgpt","x\u2028mở youtube","x\r","{{input}}","x\0y","x"*257):
            with self.subTest(value=value),self.assertRaises(ValueError):
                instantiate(t,k,value)

    def test_integrity_and_revoke(self):
        with TemporaryDirectory() as tmp, SkillBook(Path(tmp)/"skills.db") as b:
            p=completed("tìm file ESP32")
            b.save("a",p,sample="ESP32",observed=True)
            with b.db:
                b.db.execute("UPDATE skills SET template=? WHERE name='a'",("mở youtube",))
            with self.assertRaisesRegex(ValueError,"SKILL_INTEGRITY"):
                b.replay("a","Arduino")
            b.revoke("a")
            with self.assertRaisesRegex(ValueError,"SKILL_NOT_ACTIVE"):
                b.replay("a","Arduino")
            self.assertEqual(b.list()[0]["active"],0)

    def test_quota_and_changed_plan(self):
        with TemporaryDirectory() as tmp, SkillBook(Path(tmp)/"skills.db") as b:
            p=completed("tìm file ESP32")
            p.text="mở youtube"
            with self.assertRaisesRegex(ValueError,"PLAN_CHANGED"):
                b.save("a",p,observed=True)
            p=completed("mở youtube")
            b.save("a",p,observed=True)
            with mock.patch("ruiki.skills_r27.MAX_SKILLS",1),self.assertRaisesRegex(ValueError,"SKILL_QUOTA"):
                b.save("b",p,observed=True)

    def test_compose_pins_and_revoke(self):
        with TemporaryDirectory() as tmp, SkillBook(Path(tmp)/"skills.db") as b:
            b.save("a",completed("tìm file ESP32"),sample="ESP32",observed=True)
            b.save("b",completed("tra wikipedia PWM"),sample="PWM",observed=True)
            run=b.compose([("a","Arduino"),("b","UART")])
            self.assertEqual(run.steps,(Step("files","Arduino"),Step("wiki","UART")))
            self.assertEqual(run.state,"READY")
            self.assertEqual(len(run.pins),2)
            self.assertTrue(b.check_pins(run))
            while run.state=="READY":
                run.begin()
                run.finish(True,"fixture")
            with self.assertRaisesRegex(ValueError,"PINNED_REPLAY_NOT_NEW_SKILL"):
                b.save("c",run,observed=True)
            b.revoke("b")
            with self.assertRaisesRegex(ValueError,"SKILL_NOT_ACTIVE"):
                b.check_pins(run)

    def test_compose_bounded(self):
        with TemporaryDirectory() as tmp, SkillBook(Path(tmp)/"skills.db") as b:
            b.save("a",completed("\n".join(["mở youtube"]*4)),observed=True)
            with self.assertRaises(ValueError):
                b.compose([("a",""),("a","")])
