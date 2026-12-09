from pathlib import Path
from tempfile import TemporaryDirectory
import json
from unittest import TestCase,mock
from ruiki.personal import Library
from ruiki.workflow import PlanRun
from ruiki import context_r27 as c
from ruiki.skills_r27 import SkillBook
from ruiki import planner_budget

class ContextTests(TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.notes=Path(self.tmp.name)/"notes.db"
        self.skills=Path(self.tmp.name)/"skills.db"
        self.put("device","OMEGA-52; 12 V; chỉ khi nguồn ổn định")
        self.put("other","not selected")
    def put(self,key,body,**kw):
        lib=Library(self.notes)
        try:
            lib.put(key,body,**kw)
        finally:
            lib.close()
    def test_exact_scope_dedup_and_provenance(self):
        run=PlanRun("đọc ghi chú device\nđọc ghi chú device")
        pack=c.prepare(self.notes,self.skills,run,"Tên thiết bị?")
        data=json.loads(pack.memory)
        self.assertEqual(data["trust"],"unverified_user_notes")
        self.assertEqual(pack.keys,("device",))
        self.assertEqual((pack.requested_reads,pack.actual_reads),(2,1))
        self.assertGreater(pack.duplicate_bytes,0)
        self.assertEqual(data["notes"][0]["body"],"OMEGA-52; 12 V; chỉ khi nguồn ổn định")
        self.assertEqual(data["notes"][0]["source"],"user")
        self.assertNotIn(b"not selected",pack.memory)
    def test_default_context_parity_and_count(self):
        from ruiki.memory import envelope
        from ruiki.snapshot_r27 import snapshot_notes
        self.put("second","thử nghiệm 42 °C")
        run=PlanRun("đọc ghi chú device\nđọc ghi chú second\nđọc ghi chú device\nđọc ghi chú second")
        before=self.notes.read_bytes()
        old=snapshot_notes(self.notes,run)
        with mock.patch.object(c,"snapshot_notes",wraps=snapshot_notes) as selected:
            pack=c.prepare(self.notes,self.skills,run,"question")
            selected.assert_called_once_with(self.notes,run)
        notes=[{"key":k,"revision":r["id"],"body":r["body"],"source":r["source"],
                "source_digest":r["digest"],"recorded":r["recorded"]}
               for k,r in old["rows"].items()]
        self.assertEqual(pack.memory,envelope(notes))
        self.assertEqual(pack.duplicate_bytes,len(envelope(notes+notes))-len(envelope(notes)))
        self.assertEqual((pack.requested_reads,pack.actual_reads,pack.sql_selects),(4,2,2))
        self.assertEqual(self.notes.read_bytes(),before)
        with mock.patch.object(c,"Router") as router:
            router.return_value.route.return_value={"reply":{"kind":"answer","text":"fixture"}}
            self.assertFalse(c.ask(self.notes,self.skills,run,pack,approved=True)["verified"])
        self.put("second","revised")
        with mock.patch.object(c,"Router") as router:
            with self.assertRaisesRegex(ValueError,"CONTEXT_STALE"):
                c.ask(self.notes,self.skills,run,pack,approved=True)
            router.assert_not_called()

    def test_batch_mismatched_current_key_does_not_substitute(self):
        import sqlite3
        from ruiki.snapshot_r27 import snapshot_notes,batch_snapshot
        self.put("second","unrelated")
        db=sqlite3.connect(self.notes)
        try:
            with db:
                db.execute("UPDATE current SET revision=(SELECT revision FROM current WHERE key='second') WHERE key='device'")
        finally:
            db.close()
        run=PlanRun("đọc ghi chú device\nđọc ghi chú second")
        old=snapshot_notes(self.notes,run)
        new=batch_snapshot(self.notes,run)
        self.assertEqual(old["rows"],new["rows"])
        self.assertEqual(new["missing"],["device"])
        self.assertEqual(new["status"],"UNKNOWN")
        self.assertIsNone(new["rows"]["device"])
        with self.assertRaisesRegex(ValueError,"CONTEXT_MISSING_OR_REVOKED"):
            c.prepare(self.notes,self.skills,run,"question")

    def test_missing_budget_and_wrong_scope(self):
        for text,code in [("đọc ghi chú missing","CONTEXT_MISSING_OR_REVOKED"),("đọc ghi chú device\nmở youtube","CONTEXT_EXACT_NOTES_ONLY")]:
            with self.assertRaisesRegex(ValueError,code):
                c.prepare(self.notes,self.skills,PlanRun(text),"question")
        self.put("device","é"*2000)
        with self.assertRaisesRegex(ValueError,"CONTEXT_BUDGET_EXCEEDED"):
            c.prepare(self.notes,self.skills,PlanRun("đọc ghi chú device"),"question")
    def test_approval_stale_and_success(self):
        run=PlanRun("đọc ghi chú device")
        pack=c.prepare(self.notes,self.skills,run,"Tên thiết bị?")
        with mock.patch.object(c,"Router") as router:
            with self.assertRaisesRegex(ValueError,"CONTEXT_APPROVAL_REQUIRED"):
                c.ask(self.notes,self.skills,run,pack)
            router.assert_not_called()
            self.put("device","OMEGA-53")
            with self.assertRaisesRegex(ValueError,"CONTEXT_STALE"):
                c.ask(self.notes,self.skills,run,pack,approved=True)
            router.assert_not_called()
            pack=c.prepare(self.notes,self.skills,run,"Tên thiết bị?")
            route=router.return_value.route
            route.return_value={"reply":{"kind":"answer","text":"OMEGA-53"},"usage":None}
            out=c.ask(self.notes,self.skills,run,pack,approved=True)
            route.assert_called_once_with(pack.query,memory=pack.memory.decode("utf-8"))
            self.assertFalse(out["verified"])
            self.assertEqual(run.state,"READY")
    def test_midflight_change_and_action_denied(self):
        run=PlanRun("đọc ghi chú device")
        pack=c.prepare(self.notes,self.skills,run,"question")
        with mock.patch.object(c,"Router") as router:
            route=router.return_value.route
            route.return_value={"reply":{"kind":"calculation","proposal":{"goal":"rpm","inputs":{"frequency":1,"pulses":1}}}}
            with self.assertRaisesRegex(ValueError,"CONTEXT_ACTION_DENIED"):
                c.ask(self.notes,self.skills,run,pack,approved=True)
            def change(*args,**kwargs):
                self.put("device","new")
                return {"reply":{"kind":"answer","text":"old"}}
            route.side_effect=change
            with self.assertRaisesRegex(ValueError,"CONTEXT_STALE_AFTER_INFERENCE"):
                c.ask(self.notes,self.skills,run,pack,approved=True)
    def test_shared_gate_and_revocation(self):
        run=PlanRun("đọc ghi chú device")
        run.begin()
        run.finish(True,"fixture")
        with SkillBook(self.skills) as book:
            book.save("fixture",run,observed=True)
            replay=book.replay("fixture")
        pack=c.prepare(self.notes,self.skills,replay,"question")
        with planner_budget.model_slot(),mock.patch.object(c,"Router") as router:
            with self.assertRaisesRegex(ValueError,"PLANNER_BUSY"):
                c.ask(self.notes,self.skills,replay,pack,approved=True)
            router.assert_not_called()
        with SkillBook(self.skills) as book:
            book.revoke("fixture")
        with mock.patch.object(c,"Router") as router:
            with self.assertRaisesRegex(ValueError,"SKILL_NOT_ACTIVE"):
                c.ask(self.notes,self.skills,replay,pack,approved=True)
            router.assert_not_called()
