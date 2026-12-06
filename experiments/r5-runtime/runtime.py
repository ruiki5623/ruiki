"""R5 integration pilot: R3 evidence + R4 pure typed plans, trusted local callers."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'r3-store'), str(ROOT / 'r4-kernel')]
from store import Store, digest
from kernel import run as execute, valid_id, Value

SCHEMA = '''
CREATE TABLE IF NOT EXISTS claim_generation(claim TEXT PRIMARY KEY, generation INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS plan(id TEXT, rev INTEGER, body TEXT NOT NULL, hash TEXT NOT NULL,
 PRIMARY KEY(id,rev), FOREIGN KEY(id,rev) REFERENCES skill(id,rev));
CREATE TRIGGER IF NOT EXISTS generation_link AFTER INSERT ON evidence BEGIN
 INSERT INTO claim_generation VALUES(NEW.claim,1)
 ON CONFLICT(claim) DO UPDATE SET generation=generation+1;
END;
CREATE TRIGGER IF NOT EXISTS generation_head AFTER UPDATE OF rev ON source_head BEGIN
 INSERT INTO claim_generation SELECT DISTINCT claim,1 FROM evidence WHERE id=NEW.id
 ON CONFLICT(claim) DO UPDATE SET generation=generation+1;
END;
'''

class Runtime(Store):
    def __init__(self, path):
        super().__init__(path)
        if self.db.execute('SELECT 1 FROM skill LIMIT 1').fetchone() and not self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='plan'").fetchone():
            self.db.close()
            raise ValueError('MIGRATION_REQUIRED')
        self.db.executescript(SCHEMA)

    def _claim(self, claim):
        state, fp = super()._claim(claim)
        row = self.db.execute('SELECT generation FROM claim_generation WHERE claim=?',(claim,)).fetchone()
        return state, digest(json.dumps([fp, row[0] if row else 0]))

    def stage(self, *args, **kwargs):
        raise ValueError('USE_STAGE_PLAN')

    def stage_plan(self, sid, rev, claim, plan, dep=None):
        if not valid_id(sid) or type(rev) is not int or not 1 <= rev <= 2**31-1 or not claim:
            raise ValueError('SKILL')
        body = json.dumps(plan, sort_keys=True, separators=(',',':'), allow_nan=False)
        if len(body.encode()) > 16384: raise ValueError('SIZE')
        with self.tx():
            old = self.db.execute('SELECT max(rev) FROM skill WHERE id=?',(sid,)).fetchone()[0]
            if old is not None and rev <= old: raise ValueError('STALE_SKILL')
            state,fp = self._claim(claim)
            if state != 'supported': raise ValueError('CLAIM')
            if dep and (dep[0]==sid or not self._eligible(*dep)): raise ValueError('DEPENDENCY')
            self.db.execute('INSERT INTO skill VALUES(?,?,?,?,?,?,?)',(sid,rev,'dag',claim,fp,*(dep or (None,None))))
            self.db.execute('INSERT INTO plan VALUES(?,?,?,?)',(sid,rev,body,digest(body)))

    def _plan(self, sid, rev):
        row = self.db.execute('SELECT body,hash FROM plan WHERE id=? AND rev=?',(sid,rev)).fetchone()
        if not row or digest(row[0]) != row[1]: raise ValueError('PLAN_INTEGRITY')
        return json.loads(row[0])

    def promote(self, sid, rev, expected_epoch, approved, cases=()):
        with self.tx():
            if approved is not True: raise ValueError('APPROVAL')
            if self._epoch(sid)!=expected_epoch: raise ValueError('STALE_EPOCH')
            high = self.db.execute('SELECT max(rev) FROM approval WHERE id=?',(sid,)).fetchone()[0]
            if high is not None and rev<=high: raise ValueError('NON_MONOTONIC')
            if not 1 <= len(cases) <= 16: raise ValueError('ORACLE_REQUIRED')
            plan = self._plan(sid,rev)
            for inputs,guards,expected in cases:
                if execute(plan,inputs,guards) != expected: raise ValueError('ORACLE_FAILED')
            self.db.execute('INSERT INTO approval VALUES(?,?)',(sid,rev))
            if not self._eligible(sid,rev,require_head=False): raise ValueError('BLOCKED')
            self._set_head(sid,rev,expected_epoch+1)

    def run(self, sid, inputs, guards):
        with self.tx():
            head = self.db.execute('SELECT rev FROM skill_head WHERE id=?',(sid,)).fetchone()
            if not head or not self._eligible(sid,head[0]): raise ValueError('BLOCKED')
            return execute(self._plan(sid,head[0]),inputs,guards)
