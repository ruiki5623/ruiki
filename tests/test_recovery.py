import importlib.util
from pathlib import Path
import secrets
import sqlite3
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from ruiki.workspace import Workspace
from ruiki.encrypted_backup import export, recovered_snapshot
from ruiki.recovery_key import wrap, unwrap, FILE_SIZE
from ruiki.chat import seed


@unittest.skipUnless(importlib.util.find_spec('cryptography'), 'optional cryptography backend unavailable')
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.p=Path(self.tmp.name)
        self.key=secrets.token_bytes(32); self.password=secrets.token_bytes(32)
        self.w=Workspace.create(self.p/'source.db'); self.w.put('note','synthetic recovery marker',0)
    def tearDown(self): self.w.close(); self.tmp.cleanup()
    def wrapped(self): return wrap(self.key,self.password,self.p/'recovery.key')
    def test_portable(self):
        p=self.wrapped(); self.assertEqual(p.stat().st_size,FILE_SIZE)
        self.assertEqual(unwrap(p,self.password),self.key)
        self.assertNotIn(self.key,p.read_bytes())
    def test_wrong_password(self):
        with self.assertRaisesRegex(ValueError,'RECOVERY_AUTH'): unwrap(self.wrapped(),secrets.token_bytes(32))
    def test_tamper(self):
        p=self.wrapped(); data=bytearray(p.read_bytes()); data[-1]^=1; p.write_bytes(data)
        with self.assertRaisesRegex(ValueError,'RECOVERY_AUTH'): unwrap(p,self.password)
    def test_invalid_format(self):
        p=self.p/'bad'; p.write_bytes(b'bad')
        with patch('ruiki.recovery_key.derive',side_effect=AssertionError('KDF called')):
            with self.assertRaisesRegex(ValueError,'RECOVERY_FORMAT'): unwrap(p,self.password)
    def test_short_password(self):
        with self.assertRaisesRegex(ValueError,'PASSPHRASE_LENGTH'): wrap(self.key,b'short',self.p/'bad')
        self.assertFalse((self.p/'bad').exists())
    def test_no_overwrite(self):
        p=self.wrapped(); before=p.read_bytes()
        with self.assertRaises(FileExistsError): self.wrapped()
        self.assertEqual(p.read_bytes(),before)
    def test_recovery_view(self):
        seed(self.w.core); p=self.wrapped(); backup=export(self.w,self.p/'backup.enc',self.key)
        self.w.put('note','changed',1)
        before=set(self.p.iterdir())
        with recovered_snapshot(backup,unwrap(p,self.password)) as (db,size):
            self.assertEqual(db.execute('SELECT body FROM user_note').fetchone()[0],'synthetic recovery marker')
            self.assertEqual(db.execute('SELECT count(*) FROM skill_head').fetchone()[0],2)
            with self.assertRaises(sqlite3.OperationalError): db.execute('DELETE FROM user_note')
        self.assertEqual(set(self.p.iterdir()),before)
        with self.assertRaises(sqlite3.ProgrammingError): db.execute('SELECT 1')
    def test_wrong_snapshot_key(self):
        p=export(self.w,self.p/'backup.enc',self.key)
        with self.assertRaisesRegex(ValueError,'SNAPSHOT_AUTH'):
            with recovered_snapshot(p,secrets.token_bytes(32)): self.fail('opened wrong key')
