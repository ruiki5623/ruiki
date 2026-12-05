"""R2 reference: version-pinned pure skills with transactional invalidation."""
import sqlite3
import hashlib

SCHEMA = '''
CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY, rev INTEGER NOT NULL, active INTEGER NOT NULL, digest TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS skills(id TEXT PRIMARY KEY, op TEXT NOT NULL, status TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS evidence(skill TEXT REFERENCES skills(id), source TEXT REFERENCES sources(id), rev INTEGER NOT NULL, PRIMARY KEY(skill,source));
CREATE TABLE IF NOT EXISTS edges(skill TEXT REFERENCES skills(id), dependency TEXT REFERENCES skills(id), PRIMARY KEY(skill,dependency));
'''

class Core:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript(SCHEMA)

    def transaction(self, action):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            result = action()
            self.db.commit()
            return result
        except BaseException:
            self.db.rollback()
            raise

    def update_source(self, sid, rev, body, active=True):
        def action():
            old = self.db.execute('SELECT rev FROM sources WHERE id=?',(sid,)).fetchone()
            if old and rev <= old[0]: raise ValueError('STALE_REVISION')
            self.db.execute('INSERT INTO sources VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET rev=excluded.rev,active=excluded.active,digest=excluded.digest', (sid,rev,int(active),hashlib.sha256(body.encode()).hexdigest()))
            self.db.execute('''WITH RECURSIVE affected(id) AS (
                SELECT skill FROM evidence WHERE source=?
                UNION SELECT e.skill FROM edges e JOIN affected a ON e.dependency=a.id
            ) UPDATE skills SET status='stale' WHERE id IN (SELECT id FROM affected)''',(sid,))
        self.transaction(action)

    def add_skill(self, sid, op, pins, deps=()):
        def action():
            if op not in ('double','increment','pipeline'): raise ValueError('OP')
            if not pins and not deps: raise ValueError('NO_PROVENANCE')
            if op=='pipeline' and len(deps)!=1 or op!='pipeline' and deps: raise ValueError('ARITY')
            self.db.execute("INSERT INTO skills VALUES(?,?,'staged')",(sid,op))
            self.db.executemany('INSERT INTO evidence VALUES(?,?,?)',[(sid,s,r) for s,r in pins])
            self.db.executemany('INSERT INTO edges VALUES(?,?)',[(sid,d) for d in deps])
        self.transaction(action)

    def _current(self, sid, seen=frozenset()):
        if sid in seen: return False
        row=self.db.execute('SELECT status FROM skills WHERE id=?',(sid,)).fetchone()
        if row is None or row[0]!='active': return False
        bad=self.db.execute('SELECT 1 FROM evidence e LEFT JOIN sources s ON s.id=e.source WHERE e.skill=? AND (s.id IS NULL OR s.active!=1 OR s.rev!=e.rev)',(sid,)).fetchone()
        if bad: return False
        return all(self._current(d,seen|{sid}) for (d,) in self.db.execute('SELECT dependency FROM edges WHERE skill=?',(sid,)))

    def promote(self, sid, approved):
        def action():
            if approved is not True: raise ValueError('APPROVAL')
            if self.db.execute('SELECT status FROM skills WHERE id=?',(sid,)).fetchone()!=('staged',): raise ValueError('NOT_STAGED')
            self.db.execute("UPDATE skills SET status='active' WHERE id=?",(sid,))
            if not self._current(sid): raise ValueError('STALE_EVIDENCE')
        self.transaction(action)

    def run(self, sid, value):
        def action():
            if type(value) is not int: raise ValueError('TYPE')
            if not self._current(sid): raise ValueError('BLOCKED')
            def evaluate(k,x):
                op=self.db.execute('SELECT op FROM skills WHERE id=?',(k,)).fetchone()[0]
                if op=='double': return 2*x
                if op=='increment': return x+1
                if op=='pipeline':
                    d=self.db.execute('SELECT dependency FROM edges WHERE skill=?',(k,)).fetchone()[0]
                    return evaluate(d,x)+1
                raise ValueError('OP')
            return evaluate(sid,value)
        return self.transaction(action)
