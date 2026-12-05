"""R1 persistent evidence revision pilot. Synthetic trusted annotations; stdlib only."""
import hashlib
import json
import sqlite3
import tempfile
from pathlib import Path

SCHEMA = '''
CREATE TABLE sources(id TEXT PRIMARY KEY, grp TEXT NOT NULL);
CREATE TABLE revisions(source TEXT NOT NULL REFERENCES sources(id), rev INTEGER NOT NULL,
  body TEXT NOT NULL, digest TEXT NOT NULL, PRIMARY KEY(source,rev));
CREATE TABLE heads(source TEXT PRIMARY KEY, rev INTEGER NOT NULL, active INTEGER NOT NULL CHECK(active IN (0,1)),
  FOREIGN KEY(source,rev) REFERENCES revisions(source,rev));
CREATE TABLE evidence(claim TEXT NOT NULL, source TEXT NOT NULL, rev INTEGER NOT NULL,
  stance TEXT NOT NULL CHECK(stance IN ('support','contradict')), span TEXT NOT NULL,
  PRIMARY KEY(claim,source,rev,stance,span), FOREIGN KEY(source,rev) REFERENCES revisions(source,rev));
'''

def connect(path):
    db = sqlite3.connect(path)
    db.execute('PRAGMA foreign_keys=ON')
    return db


def publish(db, source, group, rev, body):
    with db:
        db.execute('INSERT OR IGNORE INTO sources VALUES(?,?)', (source,group))
        if db.execute('SELECT grp FROM sources WHERE id=?',(source,)).fetchone() != (group,):
            raise ValueError('GROUP')
        head = db.execute('SELECT rev FROM heads WHERE source=?',(source,)).fetchone()
        if head is not None and rev <= head[0]:
            raise ValueError('STALE')
        digest = hashlib.sha256(body.encode()).hexdigest()
        db.execute('INSERT INTO revisions VALUES(?,?,?,?)',(source,rev,body,digest))
        db.execute('INSERT INTO heads VALUES(?,?,1) ON CONFLICT(source) DO UPDATE SET rev=excluded.rev,active=1',(source,rev))


def link(db, claim, source, rev, stance, span):
    body = db.execute('SELECT body FROM revisions WHERE source=? AND rev=?',(source,rev)).fetchone()
    if not body or not span or span not in body[0]:
        raise ValueError('SPAN')
    with db:
        db.execute('INSERT OR IGNORE INTO evidence VALUES(?,?,?,?,?)',(claim,source,rev,stance,span))


def assess(db, claim):
    groups = {'support':set(),'contradict':set()}
    stale = 0
    for group, stance, active, current, pinned, body, digest in db.execute('''
        SELECT s.grp,e.stance,h.active,h.rev,e.rev,r.body,r.digest
        FROM evidence e JOIN sources s ON s.id=e.source
        JOIN heads h ON h.source=e.source
        JOIN revisions r ON r.source=e.source AND r.rev=e.rev WHERE e.claim=?''',(claim,)):
        if hashlib.sha256(body.encode()).hexdigest()!=digest:
            raise ValueError('INTEGRITY')
        if not active or current != pinned:
            stale += 1
            continue
        groups[stance].add(group)
    support, contrary = len(groups['support']),len(groups['contradict'])
    state = 'contested' if contrary else 'supported' if support>=2 else 'partial' if support else 'unknown'
    return [state,support,contrary,stale]


def main():
    tests=[]
    def check(name, actual, expected):
        tests.append(dict(name=name,actual=actual,expected=expected,passed=actual==expected))
    def rejects(name, operation, expected):
        try: operation()
        except ValueError as exc: check(name,str(exc),expected)
        else: check(name,'ACCEPTED',expected)
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'ledger.db'
        db=connect(path)
        db.executescript(SCHEMA)
        for sid,group,body in [('a','lab1','positive'),('mirror','lab1','positive'),('b','lab2','positive')]:
            publish(db,sid,group,1,body)
            link(db,'c',sid,1,'support','positive')
        check('mirror not independent',assess(db,'c'),['supported',2,0,0])
        link(db,'c','a',1,'support','positive')
        check('duplicate link ignored',db.execute('SELECT count(*) FROM evidence').fetchone()[0],3)
        rejects('missing span',lambda:link(db,'c','a',1,'support','absent'),'SPAN')
        rejects('stale revision',lambda:publish(db,'a','lab1',1,'changed'),'STALE')
        publish(db,'b','lab2',2,'negative')
        check('update invalidates old evidence',assess(db,'c'),['partial',1,0,1])
        link(db,'c','b',2,'contradict','negative')
        check('new evidence contradicts',assess(db,'c'),['contested',1,1,1])
        db.close()
        db=connect(path)
        check('persisted after reopen',assess(db,'c'),['contested',1,1,1])
        with db: db.execute("UPDATE heads SET active=0 WHERE source='b'")
        check('revocation invalidates both revisions',assess(db,'c'),['partial',1,0,2])
        check('history retained',db.execute('SELECT count(*) FROM revisions').fetchone()[0],4)
        rejects('source group reassignment',lambda:publish(db,'a','lab3',2,'positive'),'GROUP')
        with db: db.execute("UPDATE revisions SET body='tampered' WHERE source='a'")
        rejects('integrity mismatch',lambda:assess(db,'c'),'INTEGRITY')
        db.close()
    result=dict(sqlite=sqlite3.sqlite_version,checks=len(tests),passed=sum(t['passed'] for t in tests),tests=tests)
    print(json.dumps(result,indent=2))
    assert all(t['passed'] for t in tests)

if __name__=='__main__': main()
