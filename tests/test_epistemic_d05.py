from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,mock
from ruiki import epistemic_d05 as d
from ruiki.runtime import Runtime


class EpistemicTests(TestCase):
    def test_fixture(self):
        r=d.experiment()
        self.assertEqual(r["status"],"PASS")
        self.assertEqual(len(r["cases"]),7)
        self.assertEqual(r["promotion"],"NOT_AUTHORIZED")

    def test_integrity_and_budget(self):
        with TemporaryDirectory() as tmp:
            r=Runtime(Path(tmp)/"ledger.db")
            try:
                r.publish("a","origin",1,"supports")
                r.link("claim","a",1,"support","supports")
                with mock.patch.object(d,"MAX_LINKS",0):
                    with self.assertRaisesRegex(ValueError,"D05_BUDGET"):
                        d.explain(r,"claim")
                r.db.execute("UPDATE source_rev SET body='changed' WHERE id='a'")
                with self.assertRaisesRegex(ValueError,"INTEGRITY"):
                    d.explain(r,"claim")
                self.assertFalse(r.db.in_transaction)
            finally:
                r.db.close()
