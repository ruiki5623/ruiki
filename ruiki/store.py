"""R3 reference store: trusted annotation input, pure integer skills, stdlib."""
import hashlib
import json
import sqlite3
from contextlib import contextmanager

SCHEMA = '''
CREATE TABLE IF NOT EXISTS source(id TEXT PRIMARY KEY, origin TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS source_rev(id TEXT REFERENCES source(id), rev INTEGER, body TEXT NOT NULL, digest TEXT NOT NULL, active INTEGER NOT NULL CHECK(active IN (0,1)), PRIMARY KEY(id,rev));
CREATE TABLE IF NOT EXISTS source_head(id TEXT PRIMARY KEY, rev INTEGER NOT NULL, FOREIGN KEY(id,rev) REFERENCES source_rev(id,rev));
CREATE TABLE IF NOT EXISTS evidence(claim TEXT, id TEXT, rev INTEGER, stance TEXT CHECK(stance IN ('support','contradict')), span TEXT NOT NULL, PRIMARY KEY(claim,id,rev,stance,span), FOREIGN KEY(id,rev) REFERENCES source_rev(id,rev));
CREATE TABLE IF NOT EXISTS skill(id TEXT, rev INTEGER, op TEXT NOT NULL, claim TEXT NOT NULL, fingerprint TEXT NOT NULL, dep TEXT, dep_rev INTEGER, PRIMARY KEY(id,rev), FOREIGN KEY(dep,dep_rev) REFERENCES skill(id,rev));
CREATE TABLE IF NOT EXISTS approval(id TEXT, rev INTEGER, PRIMARY KEY(id,rev), FOREIGN KEY(id,rev) REFERENCES skill(id,rev));
CREATE TABLE IF NOT EXISTS skill_head(id TEXT PRIMARY KEY, rev INTEGER NOT NULL, epoch INTEGER NOT NULL, FOREIGN KEY(id,rev) REFERENCES skill(id,rev));
CREATE TABLE IF NOT EXISTS revoked(id TEXT, rev INTEGER, PRIMARY KEY(id,rev), FOREIGN KEY(id,rev) REFERENCES skill(id,rev));
'''

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

class Store:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript(SCHEMA)

    @contextmanager
    def tx(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def publish(self, sid, origin, rev, body, active=True):
        if type(rev) is not int or rev < 1 or not sid or not origin or type(active) is not bool:
            raise ValueError('SOURCE')
        with self.tx():
            self.db.execute('INSERT OR IGNORE INTO source VALUES(?,?)',(sid,origin))
            if self.db.execute('SELECT origin FROM source WHERE id=?',(sid,)).fetchone() != (origin,):
                raise ValueError('ORIGIN')
            old=self.db.execute('SELECT rev FROM source_head WHERE id=?',(sid,)).fetchone()
            if old and rev <= old[0]: raise ValueError('STALE_SOURCE')
            self.db.execute('INSERT INTO source_rev VALUES(?,?,?,?,?)',(sid,rev,body,digest(body),int(active)))
            self.db.execute('INSERT INTO source_head VALUES(?,?) ON CONFLICT(id) DO UPDATE SET rev=excluded.rev',(sid,rev))

    def link(self, claim, sid, rev, stance, span):
        with self.tx():
            row=self.db.execute('SELECT body FROM source_rev WHERE id=? AND rev=?',(sid,rev)).fetchone()
            if not claim or stance not in ('support','contradict') or not row or not span or span not in row[0]:
                raise ValueError('EVIDENCE')
            self.db.execute('INSERT OR IGNORE INTO evidence VALUES(?,?,?,?,?)',(claim,sid,rev,stance,span))

    def _claim_snapshot(self, claim):
        # Do not silently discard damaged relationships in an inner join.
        rows=self.db.execute('''SELECT e.id,e.rev,e.stance,e.span,s.origin,r.body,r.digest,r.active,h.rev,hr.rev
            FROM evidence e LEFT JOIN source s ON s.id=e.id
            LEFT JOIN source_rev r ON r.id=e.id AND r.rev=e.rev
            LEFT JOIN source_head h ON h.id=e.id
            LEFT JOIN source_rev hr ON hr.id=h.id AND hr.rev=h.rev
            WHERE e.claim=? ORDER BY e.id,e.rev,e.stance,e.span''',(claim,))
        support=set(); contrary=set(); current=[]
        stale=inactive=0
        for sid,rev,stance,span,origin,body,hash_,active,head,head_revision in rows:
            if (type(sid) is not str or not sid or type(rev) is not int or rev<1
                or stance not in ('support','contradict') or type(span) is not str or not span
                or type(origin) is not str or not origin or type(body) is not str
                or type(active) is not int or active not in (0,1)
                or type(head) is not int or head<rev or head_revision!=head
                or digest(body)!=hash_ or span not in body):
                raise ValueError('INTEGRITY')
            # Categories are disjoint: obsolete revision takes precedence.
            if rev!=head:
                stale+=1
                continue
            if not active:
                inactive+=1
                continue
            (support if stance=='support' else contrary).add(origin)
            current.append([sid,rev,stance,span,origin,hash_])
        state='contested' if contrary else 'supported' if len(support)>=2 else 'partial' if support else 'unknown'
        fp=digest(json.dumps(current,ensure_ascii=False,separators=(',',':')))
        return state,fp,{'current_links':len(current),'stale_links':stale,
                         'inactive_links':inactive,'support_origins':len(support),
                         'contradict_origins':len(contrary),
                         'overlap_origins':len(support & contrary)}

    def _claim(self, claim):
        state,fp,_=self._claim_snapshot(claim)
        return state,fp

    def explain_claim(self, claim):
        """Read-only evidence status; distinct origins are not proof of independence."""
        if type(claim) is not str or not 1<=len(claim)<=128:
            raise ValueError('CLAIM')
        with self.tx():
            state,fp,counts=self._claim_snapshot(claim)
            return {'state':state,'active_evidence_fingerprint':fp,**counts,
                    'policy':'two_distinct_origin_labels_no_active_contradiction',
                    'semantic_truth_verified':False}

    def assess(self, claim):
        with self.tx(): return self._claim(claim)[0]

    def stage(self, sid, rev, op, claim, dep=None):
        if not sid or type(rev) is not int or rev<1 or op not in ('double','increment','pipeline') or not claim:
            raise ValueError('SKILL')
        if (op=='pipeline') != (dep is not None): raise ValueError('ARITY')
        with self.tx():
            old=self.db.execute('SELECT max(rev) FROM skill WHERE id=?',(sid,)).fetchone()[0]
            if old is not None and rev<=old: raise ValueError('STALE_SKILL')
            state,fp=self._claim(claim)
            if state!='supported': raise ValueError('CLAIM')
            if dep and (dep[0]==sid or not self._eligible(*dep)): raise ValueError('DEPENDENCY')
            self.db.execute('INSERT INTO skill VALUES(?,?,?,?,?,?,?)',(sid,rev,op,claim,fp,*(dep or (None,None))))

    def _eligible(self, sid, rev, seen=frozenset(), require_head=True):
        key=(sid,rev)
        if key in seen or len(seen)>=32: return False
        row=self.db.execute('''SELECT s.claim,s.fingerprint,s.dep,s.dep_rev FROM skill s JOIN approval a USING(id,rev)
            LEFT JOIN revoked r USING(id,rev) WHERE s.id=? AND s.rev=? AND r.id IS NULL''',key).fetchone()
        if not row: return False
        if require_head and self.db.execute('SELECT rev FROM skill_head WHERE id=?',(sid,)).fetchone()!=(rev,): return False
        claim,fp,dep,dep_rev=row
        if self._claim(claim)!=('supported',fp): return False
        return dep is None or self._eligible(dep,dep_rev,seen|{key})

    def _epoch(self, sid):
        row=self.db.execute('SELECT epoch FROM skill_head WHERE id=?',(sid,)).fetchone()
        return row[0] if row else 0

    def _set_head(self, sid, rev, epoch):
        self.db.execute('INSERT INTO skill_head VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET rev=excluded.rev,epoch=excluded.epoch',(sid,rev,epoch))

    def promote(self, sid, rev, expected_epoch, approved):
        with self.tx():
            if approved is not True: raise ValueError('APPROVAL')
            if self._epoch(sid)!=expected_epoch: raise ValueError('STALE_EPOCH')
            if self.db.execute('SELECT 1 FROM approval WHERE id=? AND rev=?',(sid,rev)).fetchone(): raise ValueError('ALREADY_APPROVED')
            self.db.execute('INSERT INTO approval VALUES(?,?)',(sid,rev))
            if not self._eligible(sid,rev,require_head=False): raise ValueError('BLOCKED')
            self._set_head(sid,rev,expected_epoch+1)

    def rollback(self, sid, fallback, expected_epoch, approved):
        with self.tx():
            if approved is not True: raise ValueError('APPROVAL')
            if self._epoch(sid)!=expected_epoch: raise ValueError('STALE_EPOCH')
            head=self.db.execute('SELECT rev FROM skill_head WHERE id=?',(sid,)).fetchone()
            if not head or fallback>=head[0] or not self._eligible(sid,fallback,require_head=False): raise ValueError('BLOCKED')
            self.db.execute('INSERT INTO revoked VALUES(?,?)',(sid,head[0]))
            self._set_head(sid,fallback,expected_epoch+1)

    def run(self, sid, value):
        with self.tx():
            if type(value) is not int or abs(value)>10**9: raise ValueError('INPUT')
            head=self.db.execute('SELECT rev FROM skill_head WHERE id=?',(sid,)).fetchone()
            if not head or not self._eligible(sid,head[0]): raise ValueError('BLOCKED')
            def evaluate(k,r):
                op,dep,dep_rev=self.db.execute('SELECT op,dep,dep_rev FROM skill WHERE id=? AND rev=?',(k,r)).fetchone()
                if op=='double': return 2*value
                if op=='increment': return value+1
                if op=='pipeline': return evaluate(dep,dep_rev)+1
                raise ValueError('OP')
            return evaluate(sid,head[0])
