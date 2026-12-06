"""Explicit local workspace and user notes; never injects notes into model prompts."""
import argparse
import json
import re
import sqlite3
import sys
from contextlib import closing, contextmanager
from pathlib import Path
from time import monotonic
from .core import Core, APP_ID, SCHEMA_VERSION

MAX_NOTES = 256
MAX_NOTE_BYTES = 4096
WORKSPACE_VERSION = 1
SCHEMA = '''CREATE TABLE workspace_meta(version INTEGER NOT NULL);
CREATE TABLE user_note(key TEXT PRIMARY KEY, rev INTEGER NOT NULL, body TEXT NOT NULL,
 deleted INTEGER NOT NULL CHECK(deleted IN (0,1)));'''
REQUIRED = {'source','source_rev','source_head','evidence','skill','approval','skill_head','revoked',
            'claim_generation','plan','catalog','catalog_fts','oracle_receipt','learning','proposal_batch',
            'workspace_meta','user_note'}


def check(db):
    if (db.execute('PRAGMA application_id').fetchone()[0], db.execute('PRAGMA user_version').fetchone()[0]) != (APP_ID, SCHEMA_VERSION):
        raise ValueError('MIGRATION_REQUIRED')
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not REQUIRED <= tables or db.execute('SELECT version FROM workspace_meta').fetchall() != [(WORKSPACE_VERSION,)]:
        raise ValueError('WORKSPACE_SCHEMA')
    if db.execute('PRAGMA quick_check').fetchall() != [('ok',)] or db.execute('PRAGMA foreign_key_check').fetchone() is not None:
        raise ValueError('DB_INTEGRITY')


def key_check(key):
    if type(key) is not str or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]{0,63}', key): raise ValueError('NOTE_KEY')


class Workspace:
    @classmethod
    def create(cls, path):
        path = Path(path).resolve()
        if path.exists(): raise FileExistsError(path)
        # Core creates the file exclusively. Concurrent initializers are not supported.
        r = Core(path)
        try:
            with r.tx():
                for sql in SCHEMA.split(';'):
                    if sql.strip(): r.db.execute(sql)
                r.db.execute('INSERT INTO workspace_meta VALUES(?)', (WORKSPACE_VERSION,))
        finally: r.close()
        return cls(path)

    def __init__(self, path):
        self.path = Path(path).resolve(strict=True)
        with closing(sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True)) as db:
            check(db)
        self.core = Core(self.path)

    def close(self): self.core.close()

    def get(self, key):
        key_check(key)
        with self.core.tx():
            row = self.core.db.execute('SELECT rev,body,deleted FROM user_note WHERE key=?',(key,)).fetchone()
            return None if row is None else {'key':key,'revision':row[0],'body':None if row[2] else row[1],'deleted':bool(row[2])}

    def _write(self, key, body, expected, deleted):
        key_check(key)
        if type(expected) is not int or not 0 <= expected < 2**31-1: raise ValueError('NOTE_REV')
        if type(body) is not str or len(body.encode('utf-8')) > MAX_NOTE_BYTES or (not deleted and not body.strip()): raise ValueError('NOTE_BODY')
        with self.core.tx():
            db=self.core.db
            row=db.execute('SELECT rev,deleted FROM user_note WHERE key=?',(key,)).fetchone()
            if expected != (row[0] if row else 0): raise ValueError('STALE_NOTE')
            if deleted and (row is None or row[1]): raise ValueError('NOTE_NOT_FOUND')
            if row is None and db.execute('SELECT count(*) FROM user_note').fetchone()[0] >= MAX_NOTES: raise ValueError('NOTE_QUOTA')
            db.execute('INSERT INTO user_note VALUES(?,?,?,?) ON CONFLICT(key) DO UPDATE SET rev=excluded.rev,body=excluded.body,deleted=excluded.deleted',(key,expected+1,body,int(deleted)))
            return expected+1

    def put(self,key,body,expected): return self._write(key,body,expected,False)
    def delete(self,key,expected): return self._write(key,'',expected,True)

    def status(self):
        with self.core.tx():
            db=self.core.db
            heads=db.execute('SELECT id,rev,epoch FROM skill_head ORDER BY id').fetchall()
            skills=[{'id':s,'revision':v,'epoch':e,'eligible':self.core._eligible(s,v)} for s,v,e in heads]
            return {'workspace_version':WORKSPACE_VERSION,'notes':db.execute('SELECT count(*) FROM user_note WHERE deleted=0').fetchone()[0], 'note_slots':db.execute('SELECT count(*) FROM user_note').fetchone()[0], 'skills':skills}

    def backup(self, destination):
        destination=Path(destination).resolve()
        # Reserve destination exclusively, including if it is the source file.
        with destination.open('xb'): pass
        try:
            deadline=monotonic()+30
            def progress(status,remaining,total):
                if monotonic()>deadline: raise ValueError('BACKUP_TIMEOUT')
            with closing(sqlite3.connect(destination)) as dst:
                self.core.db.backup(dst,pages=64,progress=progress,sleep=.05)
                check(dst)
            return destination
        except BaseException:
            destination.unlink(missing_ok=True)
            raise


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['init','status','put','get','delete','backup'])
    p.add_argument('path',type=Path); p.add_argument('--key'); p.add_argument('--expected',type=int); p.add_argument('--destination',type=Path)
    a=p.parse_args()
    try:
        w=Workspace.create(a.path) if a.command=='init' else Workspace(a.path)
        try:
            if a.command in ('init','status'): result=w.status()
            elif a.command=='get': result=w.get(a.key)
            elif a.command=='put': result={'revision':w.put(a.key,sys.stdin.read(MAX_NOTE_BYTES+1),a.expected)}
            elif a.command=='delete': result={'revision':w.delete(a.key,a.expected)}
            else:
                if a.destination is None: p.error('--destination required')
                result={'backup':str(w.backup(a.destination))}
            print(json.dumps(result,ensure_ascii=False,indent=2))
        finally: w.close()
    except (ValueError,OSError,sqlite3.Error) as exc:
        p.exit(1,'Rejected: '+str(exc)+'\n')

if __name__=='__main__': main()
