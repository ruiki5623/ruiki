from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from hashlib import sha256
from ruiki.personal import Library
from ruiki.workflow import PlanRun
from ruiki.knowledge_links_r27 import read_link_snapshot,build_links

class KnowledgeLinksTests(TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"notes.db"
        self.put("Board","Điện áp xem [[Power]]; [[Power]]; [[Outside]]; [[Board]]")
        self.put("Power","12 V; điều kiện nguồn ổn định")
        self.put("Outside","not selected")
    def put(self,key,body,**kw):
        lib=Library(self.path)
        try:
            return lib.put(key,body,**kw)
        finally:
            lib.close()
    def test_exact_evidence_and_scope(self):
        plan=PlanRun("đọc ghi chú Board\nđọc ghi chú Power\nđọc ghi chú Board")
        before=self.path.read_bytes()
        data,graph=read_link_snapshot(self.path,plan)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertEqual(data["actual_reads"],2)
        self.assertEqual([n["key"] for n in graph["nodes"]],["Board","Power"])
        self.assertEqual(len(graph["edges"]),1)
        e=graph["edges"][0]
        self.assertEqual((e["from"],e["to"],e["kind"]),("Board","Power","literal_reference"))
        text=data["rows"]["Board"]["body"]
        self.assertEqual(text[slice(*e["span"])],"[[Power]]")
        self.assertEqual(e["source_body_sha256"],sha256(text.encode()).hexdigest())
        self.assertEqual(e["from_revision"],data["rows"]["Board"]["id"])
        self.assertEqual(e["to_revision"],data["rows"]["Power"]["id"])
        self.assertEqual(graph["unresolved_occurrences"],1)
        self.assertEqual(graph["status"],"PARTIAL")
        self.assertNotIn("Outside",str(graph))
        self.assertEqual(plan.state,"READY")
    def test_update_and_revoke_refresh(self):
        plan=PlanRun("đọc ghi chú Board\nđọc ghi chú Power")
        _,old=read_link_snapshot(self.path,plan)
        new=self.put("Power","24 V")
        _,updated=read_link_snapshot(self.path,plan)
        self.assertEqual(updated["edges"][0]["to_revision"],new)
        self.assertNotEqual(old["edges"][0]["to_revision"],new)
        self.put("Power","",revoke=True)
        _,revoked=read_link_snapshot(self.path,plan)
        self.assertEqual(revoked["edges"],[])
        self.assertEqual(revoked["missing"],["Power"])
        self.assertEqual(revoked["unresolved_occurrences"],3)
        self.put("Board","no links")
        _,fresh=read_link_snapshot(self.path,PlanRun("đọc ghi chú Board"))
        self.assertEqual(fresh["status"],"OBSERVED")
        self.assertEqual(fresh["edges"],[])
    def test_no_inferred_links_and_wrong_scope(self):
        self.put("Board","Power is mentioned; [[power]]")
        _,graph=read_link_snapshot(self.path,PlanRun("đọc ghi chú Board\nđọc ghi chú Power"))
        self.assertEqual(graph["edges"],[])
        self.assertEqual(graph["unresolved_occurrences"],1)
        with self.assertRaises(ValueError):
            read_link_snapshot(self.path,PlanRun("đọc ghi chú Board\nmở youtube"))
        with self.assertRaises(ValueError):
            build_links({})
