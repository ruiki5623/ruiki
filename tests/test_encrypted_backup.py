import importlib.util
from pathlib import Path
import secrets
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from ruiki.workspace import Workspace
from ruiki.encrypted_backup import export, inspect_snapshot, MAGIC
from ruiki.chat import seed


@unittest.skipUnless(importlib.util.find_spec('cryptography'), 'optional cryptography backend unavailable')
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory(); self.p = Path(self.tmp.name)
        self.w = Workspace.create(self.p/'workspace.db'); self.key = secrets.token_bytes(32)
        self.w.put('note', 'private-marker-12345', 0)
    def tearDown(self): self.w.close(); self.tmp.cleanup()
    def create(self): return export(self.w, self.p/'backup.enc', self.key)
    def test_snapshot(self):
        seed(self.w.core); p = self.create()
        self.assertEqual(inspect_snapshot(p,self.key)['notes'],1)
        self.assertNotIn(b'private-marker-12345',p.read_bytes())
        self.assertNotIn(b'SQLite format 3',p.read_bytes())
    def test_wrong_key(self):
        p=self.create()
        with self.assertRaisesRegex(ValueError,'SNAPSHOT_AUTH'): inspect_snapshot(p,secrets.token_bytes(32))
    def test_tamper(self):
        p=self.create(); raw=bytearray(p.read_bytes()); raw[-1]^=1; p.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'SNAPSHOT_AUTH'): inspect_snapshot(p,self.key)
    def test_nonce(self):
        p=self.create(); q=export(self.w,self.p/'second.enc',self.key)
        self.assertNotEqual(p.read_bytes()[len(MAGIC):len(MAGIC)+12],q.read_bytes()[len(MAGIC):len(MAGIC)+12])
    def test_plaintext_rejected(self):
        with self.assertRaisesRegex(ValueError,'SNAPSHOT_FORMAT'): inspect_snapshot(self.w.path,self.key)
    def test_no_overwrite(self):
        p=self.create(); before=p.read_bytes()
        with self.assertRaises(FileExistsError): self.create()
        self.assertEqual(p.read_bytes(),before)
    def test_bad_key(self):
        with self.assertRaisesRegex(ValueError,'KEY_LENGTH'): export(self.w,self.p/'bad.enc',b'bad')
        self.assertFalse((self.p/'bad.enc').exists())
    def test_limit(self):
        with patch('ruiki.encrypted_backup.MAX_BYTES',1), self.assertRaisesRegex(ValueError,'SNAPSHOT_SIZE'): self.create()
        self.assertFalse((self.p/'backup.enc').exists())
    def test_truncated(self):
        p=self.create(); p.write_bytes(p.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError,'SNAPSHOT_AUTH'): inspect_snapshot(p,self.key)
    def test_snapshot_independent(self):
        p=self.create(); self.w.put('second','new data',0)
        self.assertEqual(inspect_snapshot(p,self.key)['notes'],1)
    def test_wal_snapshot(self):
        from ruiki.encrypted_backup import recovered_snapshot
        db = self.w.core.db
        self.assertEqual(db.execute('PRAGMA journal_mode=WAL').fetchone()[0], 'wal')
        db.execute('PRAGMA wal_autocheckpoint=0')
        self.w.put('walnote','committed after WAL mode',0)
        p = self.create()
        self.assertEqual(db.execute('PRAGMA journal_mode').fetchone()[0], 'wal')
        with recovered_snapshot(p,self.key) as (copy,_):
            self.assertEqual(copy.execute("SELECT body FROM user_note WHERE key='walnote'").fetchone()[0], 'committed after WAL mode')
        self.w.put('walnote','later update',1)
        with recovered_snapshot(p,self.key) as (copy,_):
            self.assertEqual(copy.execute("SELECT body FROM user_note WHERE key='walnote'").fetchone()[0], 'committed after WAL mode')
