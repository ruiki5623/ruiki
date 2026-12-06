"""Trusted local facade: versioned DB, deduplicated proposals, explicit task contracts."""
from pathlib import Path
from contextlib import closing
import sqlite3
from .learning import LearningRuntime, induce, dispatch_goal, GUARD
from .oracle import canonical, hash_text, CONTRACTS
from .kernel import Value, validate_value, run as execute

APP_ID = 0x5255494B
SCHEMA_VERSION = 1
MAX_CANDIDATES = 128
FIELDS = {'scale': {'length':'mm','factor':'ratio'}, 'rpm': {'frequency':'hz','pulses':'ppr'}}
OUTPUT = {'scale':'mm','rpm':'rpm'}
SCHEMA = '''CREATE TABLE IF NOT EXISTS proposal_batch(
 key TEXT PRIMARY KEY, trace TEXT NOT NULL, trace_hash TEXT NOT NULL,
 id TEXT NOT NULL, first_rev INTEGER NOT NULL, last_rev INTEGER NOT NULL);'''


def validate_traces(sid, traces):
    if type(sid) is not str or sid not in FIELDS or type(traces) is not list or not 1 <= len(traces) <= 16:
        raise ValueError('TRACE')
    for case in traces:
        if type(case) not in (list, tuple) or len(case)!=3: raise ValueError('TRACE')
        inputs,guards,outputs=case
        if type(inputs) is not dict or set(inputs)!=set(FIELDS[sid]) or type(guards) is not dict or guards!={GUARD[sid]:True} or guards[GUARD[sid]] is not True:
            raise ValueError('TRACE')
        if type(outputs) is not dict or set(outputs)!={'out'}: raise ValueError('TRACE')
        for key,kind in FIELDS[sid].items():
            pair=inputs[key]
            if type(pair) not in (list,tuple) or len(pair)!=2 or pair[0]!=kind: raise ValueError('TRACE')
            validate_value(Value(*pair))
        pair=outputs['out']
        if type(pair) not in (list,tuple) or len(pair)!=2 or pair[0]!=OUTPUT[sid]: raise ValueError('TRACE')
        validate_value(Value(*pair))


class Core(LearningRuntime):
    def __init__(self,path):
        p=Path(path).resolve()
        try:
            with p.open('xb'): pass
            fresh=True
        except FileExistsError: fresh=False
        if not fresh:
            with closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as db:
                if (db.execute('PRAGMA application_id').fetchone()[0],db.execute('PRAGMA user_version').fetchone()[0])!=(APP_ID,SCHEMA_VERSION):
                    raise ValueError('MIGRATION_REQUIRED')
        super().__init__(p)
        self.db.executescript(SCHEMA)
        if fresh:
            with self.tx():
                self.db.execute(f'PRAGMA application_id={APP_ID}')
                self.db.execute(f'PRAGMA user_version={SCHEMA_VERSION}')

    def close(self): self.db.close()

    def propose(self,sid,claim,traces,description):
        validate_traces(sid,traces)
        if type(claim) is not str or not 1<=len(claim)<=128 or type(description) is not str or not 1<=len(description)<=512:
            raise ValueError('METADATA')
        raw=canonical(traces)
        if len(raw.encode())>16384: raise ValueError('TRACE_SIZE')
        candidates=induce(sid,traces); th=hash_text(raw)
        with self.tx():
            state,fp=self._claim(claim)
            if state!='supported': raise ValueError('CLAIM')
            epoch=self._epoch(sid)
            key=hash_text(canonical([sid,claim,fp,epoch,th,description]))
            row=self.db.execute('SELECT trace,trace_hash,first_rev,last_rev FROM proposal_batch WHERE key=?',(key,)).fetchone()
            if row:
                if row[:2]!=(raw,th): raise ValueError('TRACE_INTEGRITY')
                return list(range(row[2],row[3]+1))
            if not candidates: return []
            count=self.db.execute('SELECT count(*) FROM learning').fetchone()[0]
            if count+len(candidates)>MAX_CANDIDATES: raise ValueError('CANDIDATE_QUOTA')
            high=self.db.execute('SELECT coalesce(max(rev),0) FROM skill WHERE id=?',(sid,)).fetchone()[0]
            start=high+1
            for plan in candidates:
                high+=1; body=canonical(plan)
                self.db.execute('INSERT INTO skill VALUES(?,?,?,?,?,?,?)',(sid,high,'dag',claim,fp,None,None))
                self.db.execute('INSERT INTO plan VALUES(?,?,?,?)',(sid,high,body,hash_text(body)))
                self.db.execute('INSERT INTO catalog VALUES(?,?,?,?)',(sid,high,'engineering',description))
                self.db.execute('INSERT INTO learning VALUES(?,?,?,?,?,NULL)',(sid,high,'pending',epoch,th))
            self.db.execute('INSERT INTO proposal_batch VALUES(?,?,?,?,?,?)',(key,raw,th,sid,start,high))
            return list(range(start,high+1))

    def _receipt_body(self,sid,rev):
        base=super()._receipt_body(sid,rev)
        rows=self.db.execute('SELECT b.trace,b.trace_hash,l.trace_hash FROM proposal_batch b JOIN learning l ON l.id=b.id WHERE b.id=? AND l.rev=? AND l.rev BETWEEN b.first_rev AND b.last_rev',(sid,rev)).fetchall()
        if len(rows)!=1 or hash_text(rows[0][0])!=rows[0][1] or rows[0][1]!=rows[0][2]: raise ValueError('TRACE_INTEGRITY')
        return base

    def task(self,goal,task,inputs,guards,selector=None):
        if type(goal) is not str or goal not in CONTRACTS: return None
        if type(task) is not str or not 1<=len(task)<=2048: raise ValueError('TASK')
        if type(inputs) is not dict or set(inputs)!=set(FIELDS[goal]): raise ValueError('TASK_INPUTS')
        for key,kind in FIELDS[goal].items():
            if validate_value(inputs[key]).kind!=kind: raise ValueError('TYPE')
        if type(guards) is not dict or any(k not in set(GUARD.values()) or type(v) is not bool for k,v in guards.items()): raise ValueError('HOST_GUARDS')
        inputs, guards = dict(inputs), dict(guards)
        if selector is not None:
            return dispatch_goal(self,selector,goal,task,inputs,guards)
        # A confirmed, exact contract needs neither lexical ranking nor a selector.
        # Resolve and execute the current approved head within one transaction.
        if guards.get(GUARD[goal]) is not True: raise ValueError('GUARD')
        with self.tx():
            row=self.db.execute("""SELECT h.rev FROM skill_head h JOIN catalog c
                ON h.id=c.id AND h.rev=c.rev WHERE h.id=? AND c.domain='engineering'""",(goal,)).fetchone()
            if row is None or not self._eligible(goal,row[0]): return None
            return execute(self._plan(goal,row[0]),inputs,guards)
