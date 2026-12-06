"""R6: evidence-gated lexical search and exact-revision invocation (trusted local API)."""
from dataclasses import dataclass
from pathlib import Path
import re
import sys
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'r5-runtime'))
from runtime import Runtime, execute, valid_id, digest, Value

SCHEMA = '''
CREATE TABLE IF NOT EXISTS catalog(id TEXT NOT NULL, rev INTEGER NOT NULL,
 domain TEXT NOT NULL, description TEXT NOT NULL, PRIMARY KEY(id,rev),
 FOREIGN KEY(id,rev) REFERENCES skill(id,rev));
CREATE VIRTUAL TABLE IF NOT EXISTS catalog_fts USING fts5(id UNINDEXED, rev UNINDEXED,
 description, tokenize='unicode61 remove_diacritics 2');
CREATE TRIGGER IF NOT EXISTS catalog_insert AFTER INSERT ON catalog BEGIN
 INSERT INTO catalog_fts VALUES(NEW.id,NEW.rev,NEW.description);
END;
'''

@dataclass(frozen=True)
class Hit:
    id: str
    rev: int
    epoch: int
    plan_hash: str
    domain: str
    description: str


def match_query(query):
    if type(query) is not str or len(query)>256: raise ValueError('QUERY')
    tokens = re.findall(r'[^\W_]+', unicodedata.normalize('NFC',query))
    if not 1 <= len(tokens) <= 16: raise ValueError('QUERY')
    return ' AND '.join('"'+t+'"' for t in tokens)


class SearchRuntime(Runtime):
    def __init__(self,path):
        super().__init__(path)
        self.db.executescript(SCHEMA)

    def catalog_skill(self,sid,rev,domain,description):
        if not valid_id(sid) or type(rev) is not int or not valid_id(domain) or type(description) is not str or not 1 <= len(description) <= 512:
            raise ValueError('METADATA')
        with self.tx():
            if self.db.execute('SELECT 1 FROM approval WHERE id=? AND rev=?',(sid,rev)).fetchone():
                raise ValueError('IMMUTABLE')
            if not self.db.execute('SELECT 1 FROM plan WHERE id=? AND rev=?',(sid,rev)).fetchone():
                raise ValueError('UNKNOWN_PLAN')
            self.db.execute('INSERT INTO catalog VALUES(?,?,?,?)',(sid,rev,domain,unicodedata.normalize('NFC',description)))

    def search(self,query,domain,limit=4):
        q=match_query(query)
        if not valid_id(domain) or type(limit) is not int or not 1 <= limit <= 8: raise ValueError('SEARCH')
        with self.tx():
            rows=self.db.execute('''SELECT c.id,c.rev,h.epoch,p.hash,c.domain,c.description
            FROM catalog_fts f JOIN catalog c ON c.id=f.id AND c.rev=f.rev
            JOIN skill_head h ON h.id=c.id AND h.rev=c.rev
            JOIN plan p ON p.id=c.id AND p.rev=c.rev
            WHERE catalog_fts MATCH ? AND c.domain=?
            ORDER BY bm25(catalog_fts),c.id,c.rev LIMIT 128''',(q,domain)).fetchall()
            hits=[]
            for row in rows:
                if self._eligible(row[0],row[1]):
                    self._plan(row[0],row[1])
                    hits.append(Hit(*row))
                    if len(hits)==limit: break
            return hits

    def invoke(self,hit,inputs,guards):
        if type(hit) is not Hit: raise ValueError('HIT')
        with self.tx():
            head=self.db.execute('SELECT rev,epoch FROM skill_head WHERE id=?',(hit.id,)).fetchone()
            if head!=(hit.rev,hit.epoch): raise ValueError('STALE_HIT')
            if not self._eligible(hit.id,hit.rev): raise ValueError('BLOCKED')
            row=self.db.execute('SELECT hash FROM plan WHERE id=? AND rev=?',(hit.id,hit.rev)).fetchone()
            if row!=(hit.plan_hash,): raise ValueError('PLAN_CHANGED')
            return execute(self._plan(hit.id,hit.rev),inputs,guards)

    def rollback(self,sid,fallback,expected_epoch,approved):
        # R3 checks evidence eligibility; plan integrity is additionally checked
        # within that same transaction through the _eligible override below.
        return super().rollback(sid,fallback,expected_epoch,approved)

    def _eligible(self,sid,rev,seen=frozenset(),require_head=True):
        if not super()._eligible(sid,rev,seen,require_head): return False
        self._plan(sid,rev)
        return True
