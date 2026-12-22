"""Offline observation pipeline contracts; no actual livestream capture/training."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json
import sqlite3
import unittest

from ruiki.social_learning import (Lab, demo, digest, json_bytes, pack, pair_candidates,
                                    srt_to_turns, validate_bundle, safe_write, propose_draft)
from test_companion_r28 import Fixture


def bundle(source="demo", session="s1", batch="b1", *, user="Ông sửa bug chưa?", response="Tôi sửa bug rồi."):
    return {"version":1,"source_id":source,"session_id":session,"batch_id":batch,
            "language":"vi","chat":[{"at_ms":1000,"text":user}],
            "transcript":[{"start_ms":3000,"end_ms":5000,"text":response}]}


class SocialLabTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/"lab"
        self.lab=Lab(self.root,create=True)
        self.addCleanup(self.lab.close)
        self.lab.register("demo","synthetic","fixture",confirmed=True)

    def ingest(self,data):
        return self.lab.ingest(json_bytes(data))

    def ids(self,state="pending"):
        return [r["id"] for r in self.lab.list(state,100)]

    def test_registration_requires_attestation(self):
        with self.assertRaisesRegex(ValueError,"SOURCE_PERMISSION_REQUIRED"):
            self.lab.register("real","authorized","consent")
        with self.assertRaisesRegex(ValueError,"SOURCE_NOT_AUTHORIZED"):
            self.ingest(bundle(source="real"))
        self.assertEqual(self.lab.status()["batches"],0)
        self.lab.register("real","authorized","consent",confirmed=True)
        self.assertEqual(self.ingest(bundle(source="real"))["new"],1)

    def test_database_format_guard(self):
        other=self.root.parent/"other"
        other.mkdir();(other/"inbox").mkdir()
        with closing(sqlite3.connect(other/"social.sqlite3")) as c:
            c.execute("CREATE TABLE unrelated(id)")
        with self.assertRaisesRegex(ValueError,"LAB_DATABASE_FORMAT"):
            Lab(other,create=True)
        with closing(sqlite3.connect(other/"social.sqlite3")) as c:
            self.assertEqual(c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(),[("unrelated",)])

    def test_validation_privacy_timing_schema_and_size(self):
        for bad in ("name@example.com","@someone hi","https://example.com","0912 345 678","a\0b"):
            with self.assertRaises(ValueError):
                self.ingest(bundle(response=bad))
        x=bundle();x["chat"][0]["username"]="private"
        with self.assertRaisesRegex(ValueError,"SCHEMA"):
            self.ingest(x)
        x=bundle();x["transcript"][0]["end_ms"]=1
        with self.assertRaises(ValueError):
            self.ingest(x)
        x=bundle();x["chat"][0]["at_ms"]=True
        with self.assertRaises(ValueError):
            self.ingest(x)
        self.assertEqual(self.lab.status()["batches"],0)

    def test_pairing_not_just_nearest_and_never_future(self):
        x=bundle(response="Tôi sửa bug PWM rồi.")
        x["chat"]=[
            {"at_ms":0,"text":"Chào"},
            {"at_ms":1000,"text":"Bug PWM sao rồi?"},
            {"at_ms":2900,"text":"Cảm ơn"},
            {"at_ms":4000,"text":"Tôi sửa bug PWM rồi."},
        ]
        row=list(pair_candidates(validate_bundle(x)))[0]
        self.assertEqual(row["options"][0]["text"],"Bug PWM sao rồi?")
        self.assertNotIn(4000,[c["at_ms"] for c in row["options"]])
        self.assertEqual(row["options"][0]["delta_ms"],2000)

    def test_merge_subtitle_continuation_and_no_chat_monologue(self):
        x=bundle()
        x["chat"]=[]
        x["transcript"]=[{"start_ms":0,"end_ms":1000,"text":"Tôi đang thử"},
                         {"start_ms":1500,"end_ms":2400,"text":"màu tím."},
                         {"start_ms":3000,"end_ms":4000,"text":"Giờ đổi chủ đề."}]
        self.assertEqual(self.ingest(x)["new"],2)
        one=self.lab.show(self.ids()[0])
        self.assertEqual(one["options"],[])
        self.assertEqual(one["hint"],"initiative")
        with self.assertRaisesRegex(ValueError,"CHOICE"):
            self.lab.review(one["id"],accept=True,skill="initiative",choice=1)
        self.assertEqual(self.lab.review(one["id"],accept=True,skill="initiative",
                                         draft={"user":"Nay nói chuyện gì?","assistant":"Ta bàn cách phối màu nhé."}),"approved")

    def test_batch_identity_dedup_and_conflict(self):
        self.assertEqual(self.ingest(bundle())["status"],"imported")
        self.assertEqual(self.ingest(bundle())["status"],"duplicate")
        with self.assertRaisesRegex(ValueError,"BATCH_CONFLICT"):
            self.ingest(bundle(response="Different"))
        self.assertEqual(len(self.ids()),1)

    def test_scan_blocks_invalid_bundle_independently(self):
        safe_write(self.lab.inbox/"good.json",json_bytes(bundle()))
        safe_write(self.lab.inbox/"bad.json",b"oops")
        safe_write(self.lab.inbox/"unknown.json",json_bytes(bundle(source="other")))
        first=self.lab.scan()
        self.assertEqual([r["status"] for r in first],["blocked","imported","blocked"])
        self.assertEqual(self.lab.scan()[1]["status"],"duplicate")
        self.assertEqual(self.lab.status()["candidates"]["pending"],1)

    def test_pack_srt_chat_offset(self):
        srt=self.root/"a.srt";srt.write_text("1\n00:00:03,000 --> 00:00:04,000\nChào ông!\n",encoding="utf-8")
        chat=self.root/"a.jsonl";chat.write_text('{"at_ms":500,"text":"Chào Ruiki"}\n',encoding="utf-8")
        args=SimpleNamespace(chat=chat,srt=srt,chat_offset_ms=500,source="demo",session="srt",batch="b1",language="vi")
        self.assertIn("queued",pack(self.lab,args))
        with self.assertRaises(FileExistsError):
            pack(self.lab,args)
        self.assertEqual(self.lab.scan()[0]["new"],1)
        row=self.lab.show(self.ids()[0])
        self.assertEqual(row["options"][0]["at_ms"],1000)
        self.assertEqual(row["response"],"Chào ông!")
        with self.assertRaises(ValueError):
            srt_to_turns(b"Invalid")

    def test_review_requires_explicit_pair_and_skill(self):
        self.ingest(bundle())
        cid=self.ids()[0]
        with self.assertRaises(ValueError):
            self.lab.review(cid,accept=True)
        with self.assertRaises(ValueError):
            self.lab.review(cid,accept=True,skill="other",choice=10)
        self.assertEqual(self.lab.show(cid)["status"],"pending")
        self.assertEqual(self.lab.review(cid,accept=True,skill="technical",choice=1),"approved")
        self.assertEqual(self.lab.show(cid)["origin"],"authorized_source_pair")
        with self.assertRaisesRegex(ValueError,"ALREADY_REVIEWED"):
            self.lab.review(cid,accept=False)

    def test_no_training_export_without_reviewed_groups(self):
        self.ingest(bundle())
        self.ingest(bundle(session="s2"))
        out=self.root/"export"
        with self.assertRaisesRegex(ValueError,"NEED_TWO_REVIEWED_SESSIONS"):
            self.lab.export(out)
        self.assertFalse(out.exists())
        for cid in self.ids():
            self.lab.review(cid,accept=True,skill="technical",choice=1)
        # Identical samples across sessions deduped before splitting.
        with self.assertRaisesRegex(ValueError,"NEED_TWO_REVIEWED_SESSIONS"):
            self.lab.export(out)

    def test_export_is_review_only_with_group_holdout_and_provenance(self):
        for x in (bundle(session="s1"),bundle(session="s1",batch="b2",user="Chào ông",response="Chào!"),
                  bundle(session="s2",user="Nay rảnh không?",response="Tôi đang nghe."),
                  bundle(session="s3",user="Mẫu chưa duyệt",response="Không xuất.")):
            self.ingest(x)
        for r in self.lab.list(limit=100):
            if r["session"]!="s3":
                self.lab.review(r["id"],accept=True,skill="other",choice=1)
        out=self.root/"export"
        result=self.lab.export(out)
        self.assertEqual(sum(result.values()),3)
        m=json.loads((out/"manifest.json").read_bytes())
        self.assertEqual(len(m["samples"]),3)
        session_sets={s:{r["session"] for r in m["samples"] if r["split"]==s} for s in result}
        self.assertFalse(session_sets["train"]&session_sets["validation"])
        for name,count in result.items():
            raw=(out/(name+".jsonl")).read_bytes()
            self.assertEqual(digest(raw),m["files"][name])
            self.assertEqual(len(raw.splitlines()),count)
            self.assertNotIn("Mẫu chưa duyệt",raw.decode())
            for line in raw.splitlines():
                row=json.loads(line)
                self.assertEqual([t["role"] for t in row["messages"]],["user","assistant"])
        with self.assertRaises(FileExistsError):
            self.lab.export(out)

    def test_revoke_removes_active_records_and_blocks_reingestion(self):
        self.ingest(bundle())
        self.lab.review(self.ids()[0],accept=True,skill="technical",choice=1)
        self.lab.revoke("demo")
        self.assertEqual(self.lab.status()["candidates"]["approved"],0)
        with self.assertRaisesRegex(ValueError,"SOURCE_NOT_AUTHORIZED"):
            self.ingest(bundle())
        with self.assertRaisesRegex(ValueError,"SOURCE_CONFLICT_OR_REVOKED"):
            self.lab.register("demo","synthetic","fixture",confirmed=True)

    def test_annotation_proposes_not_approves_and_requires_local_consent(self):
        self.ingest(bundle())
        self.ingest(bundle(session="s2",user="Nay sao?",response="Vẫn đây."))
        fixture=Fixture('{"choice":1,"skill":"technical","reason":"Likely response."}')
        self.addCleanup(fixture.close)
        with self.assertRaisesRegex(ValueError,"LOCAL_CONTEXT_APPROVAL_REQUIRED"):
            self.lab.annotate(self.ids()[0],port=fixture.server.server_port,model="local")
        self.assertEqual(fixture.requests,[])
        result=self.lab.annotate_pending(port=fixture.server.server_port,model="local",approved=True)
        self.assertEqual([r["status"] for r in result],["suggested","suggested"])
        self.assertEqual(self.lab.status()["candidates"]["approved"],0)
        self.assertEqual(self.lab.show(self.ids()[0])["annotation"]["status"],"unverified_suggestion")
        self.assertEqual(len(fixture.requests),2)
        # Already annotated rows are not sent again.
        self.assertEqual(self.lab.annotate_pending(port=fixture.server.server_port,model="local",approved=True),[])

    def test_annotation_rejects_tools_or_bad_choice(self):
        self.ingest(bundle())
        fixture=Fixture('{"choice":2,"skill":"technical","reason":"Invalid."}')
        self.addCleanup(fixture.close)
        cid=self.ids()[0]
        with self.assertRaisesRegex(ValueError,"MODEL_CHOICE"):
            self.lab.annotate(cid,port=fixture.server.server_port,model="local",approved=True)
        fixture.message={"content":'{"choice":1,"skill":"technical","reason":"Yes."}',"tool_calls":[{"id":"fake"}]}
        with self.assertRaisesRegex(ValueError,"MODEL_SCHEMA"):
            self.lab.annotate(cid,port=fixture.server.server_port,model="local",approved=True)
        self.assertIsNone(self.lab.show(cid)["annotation"])

    def test_original_draft_only_abstract_skill_sent_and_review_required(self):
        self.ingest(bundle(user="MÃ_NGUỒN gốc",response="Đây là nội dung NGUỒN-GỐC."))
        cid=self.ids()[0]
        fixture=Fixture('{"user":"Lại lỗi à ông?", "assistant":"Chắc nó giận tôi rồi, để kiểm tra."}')
        self.addCleanup(fixture.close)
        with self.assertRaisesRegex(ValueError,"LOCAL_CONTEXT_APPROVAL_REQUIRED"):
            propose_draft(self.lab,cid,"humor","Lỗi lập trình nhỏ",port=fixture.server.server_port,model="local")
        result=propose_draft(self.lab,cid,"humor","Lỗi lập trình nhỏ",port=fixture.server.server_port,model="local",approved=True)
        self.assertNotIn("NGUỒN",json.dumps(fixture.requests,ensure_ascii=False))
        self.assertEqual(self.lab.show(cid)["status"],"pending")
        fixture.message={"content":'{"user":"MÃ_NGUỒN gốc","assistant":"Khác."}'}
        with self.assertRaisesRegex(ValueError,"DRAFT_EQUALS_SOURCE"):
            propose_draft(self.lab,cid,"humor","Lỗi lập trình nhỏ",port=fixture.server.server_port,model="local",approved=True)
        self.lab.review(cid,accept=True,skill="humor",draft=result)
        self.assertEqual(self.lab.show(cid)["origin"],"reviewed_draft")

    def test_demo_reproducibility(self):
        # A new lab uses its own synthetic source and never downloads samples.
        with closing(Lab(self.root.parent/"demo2",create=True)) as lab:
            demo(lab);demo(lab)
            self.assertEqual(sum(r["new"] for r in lab.scan()),2)
            self.assertEqual(lab.status()["candidates"]["pending"],2)


if __name__=="__main__":
    unittest.main()
