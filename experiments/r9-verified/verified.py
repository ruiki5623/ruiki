"""R9: atomic approval and version-bound oracle receipts for fixed pilot contracts."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'r8-integration'))
from pipeline import SearchRuntime, Value
from retrieval import execute
from oracle import CONTRACTS, suite, canonical, hash_text

SCHEMA = '''CREATE TABLE IF NOT EXISTS oracle_receipt(
 id TEXT, rev INTEGER, body TEXT NOT NULL, hash TEXT NOT NULL,
 PRIMARY KEY(id,rev), FOREIGN KEY(id,rev) REFERENCES skill(id,rev));'''
KERNEL_HASH = hash_text((ROOT / 'r4-kernel' / 'kernel.py').read_text(encoding='utf-8'))


class VerifiedRuntime(SearchRuntime):
    def __init__(self, path):
        super().__init__(path)
        self.db.executescript(SCHEMA)

    def _receipt_body(self, sid, rev):
        cases = suite(sid)
        row = self.db.execute('SELECT s.fingerprint,p.hash FROM skill s JOIN plan p USING(id,rev) WHERE s.id=? AND s.rev=?',(sid,rev)).fetchone()
        if not row: raise ValueError('UNKNOWN_PLAN')
        return canonical(dict(id=sid, rev=rev, evidence=row[0], plan=row[1],
                              contract=CONTRACTS[sid], suite=hash_text(canonical(cases)),
                              kernel=KERNEL_HASH, passed=len(cases)))

    def _eligible(self, sid, rev, seen=frozenset(), require_head=True):
        if not super()._eligible(sid,rev,seen,require_head): return False
        row = self.db.execute('SELECT body,hash FROM oracle_receipt WHERE id=? AND rev=?',(sid,rev)).fetchone()
        if not row: return False
        if row[1] != hash_text(row[0]) or row[0] != self._receipt_body(sid,rev):
            raise ValueError('RECEIPT_INTEGRITY')
        return True

    def promote(self, sid, rev, expected_epoch, approved):
        if approved is not True: raise ValueError('APPROVAL')
        cases = suite(sid)
        with self.tx():
            if self._epoch(sid)!=expected_epoch: raise ValueError('STALE_EPOCH')
            high = self.db.execute('SELECT max(rev) FROM approval WHERE id=?',(sid,)).fetchone()[0]
            if high is not None and rev<=high: raise ValueError('NON_MONOTONIC')
            plan = self._plan(sid,rev)
            for inputs, guards, expected in cases:
                actual = execute(plan,{k:Value(*v) for k,v in inputs.items()},guards)
                if actual != {k:Value(*v) for k,v in expected.items()}:
                    raise ValueError('ORACLE_FAILED')
            body = self._receipt_body(sid,rev)
            self.db.execute('INSERT INTO oracle_receipt VALUES(?,?,?,?)',(sid,rev,body,hash_text(body)))
            self.db.execute('INSERT INTO approval VALUES(?,?)',(sid,rev))
            if not self._eligible(sid,rev,require_head=False): raise ValueError('BLOCKED')
            self._set_head(sid,rev,expected_epoch+1)
