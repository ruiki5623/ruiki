"""R11: bounded trace induction and transactional learning; trusted host API."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'r9-verified'))
from verified import VerifiedRuntime, Value, execute
from oracle import suite, canonical, hash_text, CONTRACTS

SCHEMA = '''CREATE TABLE IF NOT EXISTS learning(
 id TEXT, rev INTEGER, state TEXT NOT NULL CHECK(state IN ('pending','verified','quarantined','approved')),
 epoch INTEGER NOT NULL, trace_hash TEXT NOT NULL, review_hash TEXT,
 PRIMARY KEY(id,rev), FOREIGN KEY(id,rev) REFERENCES skill(id,rev));'''

# Grammar is intentionally tiny; no generated Python or external effects.
GRAMMAR = {
 'scale': [[dict(id='out',op='scale',args=['length','factor'])],
           [dict(id='out',op='add_length',args=['length','length'])]],
 'rpm': [[dict(id='out',op='rpm',args=['frequency','pulses'])]],
}
GUARD = {'scale':'uniform','rpm':'tachometer'}


def check(plan, cases):
    for inputs, guards, expected in cases:
        try:
            actual = execute(plan,{k:Value(*v) for k,v in inputs.items()},guards)
        except ValueError:
            return False
        if actual != {k:Value(*v) for k,v in expected.items()}: return False
    return True


def induce(sid, traces):
    if sid not in GRAMMAR or type(traces) is not list or not 1 <= len(traces) <= 16:
        raise ValueError('TRACE')
    return [p for p in GRAMMAR[sid] if check(p,traces)]


def review_cases(sid):
    # Separate from supplied traces and R9 examples; public, not blind.
    if sid == 'scale':
        return [({'length':['mm',a],'factor':['ratio',b]}, {'uniform':True},
                 {'out':['mm',a*b]}) for a,b in [(9,1.5),(11,4),(2,0.25),(31,3)]]
    if sid == 'rpm':
        return [({'frequency':['hz',f],'pulses':['ppr',p]}, {'tachometer':True},
                 {'out':['rpm',60*f/p]}) for f,p in [(13,2),(19,5),(0,4),(23,3)]]
    raise ValueError('UNKNOWN_CONTRACT')


def review(plan,sid):
    cases=review_cases(sid)
    if not check(plan,suite(sid)+cases): return False
    inputs,_,_=cases[0]
    for guards in ({},{GUARD[sid]:False}):
        try: execute(plan,{k:Value(*v) for k,v in inputs.items()},guards)
        except ValueError as exc:
            if str(exc)=='GUARD': continue
        return False
    return True


def review_hash(sid):
    return hash_text(canonical([suite(sid),review_cases(sid),GUARD[sid], 'review-v1']))


class LearningRuntime(VerifiedRuntime):
    def __init__(self,path):
        super().__init__(path); self.db.executescript(SCHEMA)

    def stage_plan(self,*args,**kwargs): raise ValueError('USE_PROPOSE')
    def catalog_skill(self,*args,**kwargs): raise ValueError('USE_PROPOSE')

    def propose(self,sid,claim,traces,description):
        if type(description) is not str or not 1 <= len(description) <= 512 or not claim:
            raise ValueError('METADATA')
        if len(canonical(traces).encode()) > 16384: raise ValueError('TRACE_SIZE')
        candidates=induce(sid,traces)
        trace_hash=hash_text(canonical(traces)); revisions=[]
        with self.tx():
            state,fp=self._claim(claim)
            if state!='supported': raise ValueError('CLAIM')
            high=self.db.execute('SELECT coalesce(max(rev),0) FROM skill WHERE id=?',(sid,)).fetchone()[0]
            epoch=self._epoch(sid)
            for plan in candidates:
                high+=1; body=canonical(plan)
                self.db.execute('INSERT INTO skill VALUES(?,?,?,?,?,?,?)',(sid,high,'dag',claim,fp,None,None))
                self.db.execute('INSERT INTO plan VALUES(?,?,?,?)',(sid,high,body,hash_text(body)))
                self.db.execute('INSERT INTO catalog VALUES(?,?,?,?)',(sid,high,'engineering',description))
                self.db.execute('INSERT INTO learning VALUES(?,?,?,?,?,NULL)',(sid,high,'pending',epoch,trace_hash))
                revisions.append(high)
        return revisions

    def inspect(self,sid,rev):
        with self.tx():
            row=self.db.execute('SELECT state FROM learning WHERE id=? AND rev=?',(sid,rev)).fetchone()
            if row!=('pending',): raise ValueError('NOT_PENDING')
            passed=review(self._plan(sid,rev),sid)
            state='verified' if passed else 'quarantined'
            self.db.execute('UPDATE learning SET state=?,review_hash=? WHERE id=? AND rev=?',(state,review_hash(sid),sid,rev))
            return state

    def _receipt_body(self,sid,rev):
        base=super()._receipt_body(sid,rev)
        row=self.db.execute('SELECT epoch,trace_hash,review_hash FROM learning WHERE id=? AND rev=?',(sid,rev)).fetchone()
        if not row or row[2]!=review_hash(sid): raise ValueError('REVIEW_INTEGRITY')
        return canonical([base,*row])

    def _eligible(self,sid,rev,seen=frozenset(),require_head=True):
        if self.db.execute('SELECT state FROM learning WHERE id=? AND rev=?',(sid,rev)).fetchone()!=('approved',): return False
        return super()._eligible(sid,rev,seen,require_head)

    def promote(self,sid,rev,expected_epoch,approved):
        if approved is not True: raise ValueError('APPROVAL')
        with self.tx():
            row=self.db.execute('SELECT state,epoch,review_hash FROM learning WHERE id=? AND rev=?',(sid,rev)).fetchone()
            if not row or row[0]!='verified': raise ValueError('NOT_VERIFIED')
            if row[1]!=expected_epoch or self._epoch(sid)!=expected_epoch: raise ValueError('STALE_EPOCH')
            high=self.db.execute('SELECT max(rev) FROM approval WHERE id=?',(sid,)).fetchone()[0]
            if high is not None and rev<=high: raise ValueError('NON_MONOTONIC')
            if row[2]!=review_hash(sid) or not review(self._plan(sid,rev),sid): raise ValueError('REVIEW_FAILED')
            body=self._receipt_body(sid,rev)
            self.db.execute('INSERT INTO oracle_receipt VALUES(?,?,?,?)',(sid,rev,body,hash_text(body)))
            self.db.execute('INSERT INTO approval VALUES(?,?)',(sid,rev))
            self.db.execute("UPDATE learning SET state='approved' WHERE id=? AND rev=?",(sid,rev))
            if not self._eligible(sid,rev,require_head=False): raise ValueError('BLOCKED')
            self._set_head(sid,rev,expected_epoch+1)


def dispatch_goal(runtime,selector,goal,task,inputs,guards):
    # Goal comes from trusted host, not a language classifier or model output.
    if goal not in CONTRACTS: return None
    if guards.get(GUARD[goal]) is not True: raise ValueError('GUARD')
    hits=[h for h in runtime.search('engineering','engineering',limit=8) if h.id==goal]
    if not hits: return None
    idx=selector.select(task,[h.description for h in hits])
    if idx is None: return None
    if type(idx) is not int or not 0<=idx<len(hits): raise ValueError('SELECTION')
    return runtime.invoke(hits[idx],inputs,guards)
