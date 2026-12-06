import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from ruiki import Core, Value
from ruiki.chat import seed, ExactSelector
from ruiki.workspace import Workspace


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.path=Path(self.tmp.name)/'workspace.db'; self.w=Workspace.create(self.path)
    def tearDown(self): self.w.close(); self.tmp.cleanup()
    def test_empty(self):
        self.assertEqual(self.w.status(),{'workspace_version':1,'notes':0,'note_slots':0,'skills':[]})
    def test_persist(self):
        self.assertEqual(self.w.put('project','Ghi chú tiếng Việt',0),1)
        self.w.close(); self.w=Workspace(self.path)
        self.assertEqual(self.w.get('project')['body'],'Ghi chú tiếng Việt')
        self.assertEqual(self.w.put('project','updated',1),2)
    def test_conflict(self):
        self.w.put('project','original',0)
        with WorkspaceHandle(self.path) as other:
            with self.assertRaisesRegex(ValueError,'STALE_NOTE'): other.put('project','stale',0)
        self.assertEqual(self.w.get('project')['body'],'original')
    def test_delete(self):
        self.w.put('a','original',0); self.assertEqual(self.w.delete('a',1),2)
        self.assertEqual(self.w.get('a'),{'key':'a','revision':2,'body':None,'deleted':True})
        with self.assertRaisesRegex(ValueError,'STALE_NOTE'): self.w.put('a','stale',0)
        self.assertEqual(self.w.put('a','restored',2),3)
    def test_quota(self):
        with patch('ruiki.workspace.MAX_NOTES',1):
            self.w.put('a','first',0); self.w.delete('a',1)
            with self.assertRaisesRegex(ValueError,'NOTE_QUOTA'): self.w.put('b','second',0)
        self.assertEqual(self.w.status()['note_slots'],1)
    def test_boundaries(self):
        for key,body,rev in [('bad key','x',0),('a','é'*2049,0),('a',' ',0),('a','x',True)]:
            with self.subTest(key=key), self.assertRaises(ValueError): self.w.put(key,body,rev)
        self.assertEqual(self.w.status()['notes'],0)
    def test_existing(self):
        self.w.put('a','keep',0)
        with self.assertRaises(FileExistsError): Workspace.create(self.path)
        self.assertEqual(self.w.get('a')['body'],'keep')
    def test_legacy(self):
        p=Path(self.tmp.name)/'core.db'; c=Core(p); c.close(); before=p.read_bytes()
        with self.assertRaisesRegex(ValueError,'WORKSPACE_SCHEMA'): Workspace(p)
        self.assertEqual(p.read_bytes(),before)
    def test_missing(self):
        p=Path(self.tmp.name)/'missing.db'
        with self.assertRaises(FileNotFoundError): Workspace(p)
        self.assertFalse(p.exists())
    def test_bad_version(self):
        self.w.core.db.execute('UPDATE workspace_meta SET version=2')
        with self.assertRaisesRegex(ValueError,'WORKSPACE_SCHEMA'): Workspace(self.path)
    def test_backup(self):
        seed(self.w.core); self.w.put('a','snapshot',0)
        dest=Path(self.tmp.name)/'backup.db'; self.w.backup(dest); self.w.put('a','changed',1)
        with WorkspaceHandle(dest) as other:
            self.assertEqual(other.get('a')['body'],'snapshot')
            self.assertEqual(other.core.task('scale','scale',{'length':Value('mm',7),'factor':Value('ratio',3)},{'uniform':True},ExactSelector())['out'],Value('mm',21))
    def test_backup_no_overwrite(self):
        dest=Path(self.tmp.name)/'existing'; dest.write_bytes(b'keep')
        with self.assertRaises(FileExistsError): self.w.backup(dest)
        with self.assertRaises(FileExistsError): self.w.backup(self.path)
        self.assertEqual(dest.read_bytes(),b'keep')
    def test_note_not_evidence(self):
        self.w.put('claim','synthetic support',0)
        self.assertEqual(self.w.core.assess('claim'),'unknown')
        self.assertEqual(self.w.core.search('support','engineering'),[])
    def test_stale_skill_status(self):
        seed(self.w.core); self.w.core.publish('scalea','scalea',2,'changed')
        status={s['id']:s['eligible'] for s in self.w.status()['skills']}
        self.assertEqual(status,{'rpm':True,'scale':False})


class WorkspaceHandle:
    def __init__(self,path): self.w=Workspace(path)
    def __enter__(self): return self.w
    def __exit__(self,*args): self.w.close()
