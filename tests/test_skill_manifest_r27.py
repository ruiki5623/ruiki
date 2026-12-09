from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from ruiki.skills_r27 import SkillBook
from ruiki.workflow import PlanRun


class SkillManifestTests(TestCase):
    def test_manifest_static_references_and_configuration(self):
        with TemporaryDirectory() as tmp,SkillBook(Path(tmp)/"skills.db") as book:
            run=PlanRun("tìm file TRAIN\nđọc ghi chú TRAIN\ntìm file TRAIN\ntìm video TRAIN")
            while run.state=="READY":
                run.begin()
                run.finish(True,"synthetic fixture")
            digest=book.save("lookup",run,sample="TRAIN",observed=True)
            manifest=book.manifest("lookup",env={})
            self.assertEqual(manifest["digest"],digest)
            self.assertEqual(manifest["steps"],4)
            self.assertTrue(manifest["parameterized"])
            rel={r["capability"]:r for r in manifest["relations"]}
            self.assertEqual(set(rel),{"files","note","videos"})
            self.assertEqual(rel["files"]["step_numbers"],[1,3])
            self.assertEqual(rel["note"]["step_numbers"],[2])
            self.assertEqual(rel["videos"]["status"],"MISSING_CONFIGURATION")
            secret="test-secret-key"
            configured=book.manifest("lookup",env={"RUIKI_YOUTUBE_API_KEY":secret})
            self.assertEqual(configured["relations"][-1]["status"],"CONFIGURED_UNVERIFIED")
            self.assertNotIn(secret,str(configured))
            self.assertNotIn("TRAIN",str(manifest))
            self.assertEqual(book.replay("lookup","UART").state,"READY")
            book.revoke("lookup")
            with self.assertRaisesRegex(ValueError,"SKILL_NOT_ACTIVE"):
                book.manifest("lookup")

    def test_manifest_refuses_tampered_skill(self):
        with TemporaryDirectory() as tmp,SkillBook(Path(tmp)/"skills.db") as book:
            run=PlanRun("mở youtube")
            run.begin()
            run.finish(True,"synthetic fixture")
            book.save("media",run,observed=True)
            with book.db:
                book.db.execute("UPDATE skills SET digest=? WHERE name=?",("0"*64,"media"))
            with self.assertRaisesRegex(ValueError,"SKILL_INTEGRITY"):
                book.manifest("media")
