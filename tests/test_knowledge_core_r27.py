"""Evidence integrity and revision invalidation; synthetic fixtures only."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from ruiki import Core, Value
from ruiki.store import Store, digest
from ruiki.chat import seed


class KnowledgeCoreTests(TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store=Store(Path(self.tmp.name)/"evidence.db")
        self.addCleanup(self.store.db.close)

    def add(self,sid,origin,rev=1,stance="support",active=True):
        self.store.publish(sid,origin,rev,"fixture",active=active)
        self.store.link("c",sid,rev,stance,"fixture")

    def test_distinct_origin_labels_and_fingerprint_parity(self):
        self.add("a","origin-a")
        self.add("alias","origin-a")
        self.assertEqual(self.store.explain_claim("c")["state"],"partial")
        self.add("b","origin-b")
        report=self.store.explain_claim("c")
        self.assertEqual(report["state"],"supported")
        self.assertEqual(report["support_origins"],2)
        self.assertEqual(report["current_links"],3)
        expected=[[sid,1,"support","fixture",origin,digest("fixture")]
                  for sid,origin in (("a","origin-a"),("alias","origin-a"),("b","origin-b"))]
        self.assertEqual(report["active_evidence_fingerprint"],
                         digest(json.dumps(expected,ensure_ascii=False,separators=(",",":"))))
        self.assertFalse(report["semantic_truth_verified"])

    def test_contradiction_and_inactive_revision(self):
        self.add("a","origin-a")
        self.add("b","origin-b")
        self.add("c","origin-a",stance="contradict")
        report=self.store.explain_claim("c")
        self.assertEqual(report["state"],"contested")
        self.assertEqual(report["overlap_origins"],1)
        self.add("c","origin-a",rev=2,stance="contradict",active=False)
        report=self.store.explain_claim("c")
        self.assertEqual(report["state"],"supported")
        self.assertEqual(report["stale_links"],1)
        self.assertEqual(report["inactive_links"],1)
        self.assertEqual(report["contradict_origins"],0)

    def test_missing_source_head_fails_closed_even_with_two_supports(self):
        self.add("a","a")
        self.add("b","b")
        self.add("c","c",stance="contradict")
        self.store.db.execute("DELETE FROM source_head WHERE id='c'")
        with self.assertRaisesRegex(ValueError,"INTEGRITY"):
            self.store.assess("c")

    def test_invalid_null_stance_and_dangling_revision(self):
        self.add("a","a")
        self.store.db.execute("UPDATE evidence SET stance=NULL WHERE id='a'")
        with self.assertRaisesRegex(ValueError,"INTEGRITY"):
            self.store.explain_claim("c")
        self.store.db.execute("UPDATE evidence SET stance='support' WHERE id='a'")
        self.store.db.execute("PRAGMA foreign_keys=OFF")
        self.store.db.execute("UPDATE source_head SET rev=99 WHERE id='a'")
        with self.assertRaisesRegex(ValueError,"INTEGRITY"):
            self.store.assess("c")

    def test_unknown_is_not_false(self):
        report=self.store.explain_claim("unknown")
        self.assertEqual(report["state"],"unknown")
        self.assertEqual(report["current_links"],0)
        self.assertFalse(report["semantic_truth_verified"])

    def test_approved_skill_not_automatically_reenabled(self):
        core=Core(Path(self.tmp.name)/"core.db")
        self.addCleanup(core.close)
        seed(core)
        def run():
            return core.task("rpm","fixture",{"frequency":Value("hz",10),"pulses":Value("ppr",2)},{"tachometer":True})
        self.assertEqual(run()["out"],Value("rpm",300))
        core.publish("counter","counter",1,"contrary")
        core.link("rpm","counter",1,"contradict","contrary")
        self.assertEqual(core.assess("rpm"),"contested")
        self.assertIsNone(run())
        core.publish("counter","counter",2,"withdrawn",active=False)
        self.assertEqual(core.assess("rpm"),"supported")
        # Generation changes are already tracked by Runtime; no resurrection.
        self.assertIsNone(run())
        self.assertEqual(core.explain_claim("rpm")["stale_links"],1)
