"""Public engineering pilot; no external frameworks launched or installed."""
import argparse
import hashlib
import json
import math
import platform
import sqlite3
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ruiki import Core, Value
from ruiki.chat import explicit, proposal, Router, seed, ExactSelector
from ruiki.core import FIELDS
from ruiki.adapter import strict_json

# Public inputs and independent expected outcomes are separate files.
TASKS = Path(__file__).with_name('r18-tasks.json')
ORACLE = Path(__file__).with_name('r18-oracle.json')


def load(path):
    return strict_json(path.read_bytes())


def fixture_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate(task, runtime, router=None, abstain=False):
    start = perf_counter(); usage = None; model_attempts = 0
    result = {'status':'abstain'}
    try:
        doc = None if abstain else explicit(task['text'])
        if doc is None and router is not None and not abstain:
            model_attempts += 1
            reply = router.route(task['text']); doc = proposal(reply['proposal']); usage = reply['usage']
        if doc is not None and doc['goal'] is not None:
            goal = doc['goal']
            values = {k:Value(kind,doc['inputs'][k]) for k,kind in FIELDS[goal].items()}
            # Fixture guards represent externally supplied confirmations, not oracle answers.
            out = runtime.task(goal,task['text'],values,task['guards'],ExactSelector())
            if out is not None:
                v = out['out']; result = {'status':'ok','goal':goal,'kind':v.kind,'number':v.number}
    except ValueError as exc:
        result = {'status':'abstain'} if str(exc)=='GUARD' else {'status':'error','error':str(exc)}
    return {'id':task['id'],'result':result,'elapsed_ms':round((perf_counter()-start)*1000,3),
            'model_attempts':model_attempts,'server_reported_usage':usage}


def score(rows, oracle):
    if type(rows) is not list or any(type(r) is not dict or type(r.get('id')) is not str for r in rows): raise ValueError('ROWS')
    by_id = {r['id']:r for r in rows}
    if len(by_id)!=len(rows) or set(by_id)!=set(oracle): raise ValueError('COVERAGE')
    details=[]
    for key, expected in oracle.items():
        actual=by_id[key].get('result')
        if type(actual) is not dict: raise ValueError('RESULT')
        status=actual.get('status')
        if status not in ('ok','abstain','error'): raise ValueError('STATUS')
        if status=='ok':
            if set(actual)!={'status','goal','kind','number'} or type(actual['number']) not in (int,float) or abs(actual['number'])>1e12 or not math.isfinite(actual['number']): raise ValueError('RESULT')
            correct=expected['status']=='ok' and actual['goal']==expected['goal'] and actual['kind']==expected['kind'] and math.isclose(actual['number'],expected['number'],rel_tol=1e-9,abs_tol=1e-9)
        elif status=='abstain':
            if set(actual)!={'status'}: raise ValueError('RESULT')
            correct=expected['status']=='abstain'
        else: correct=False
        details.append({'id':key,'correct':correct,'positive':expected['status']=='ok',
                        'false_accept':expected['status']=='abstain' and status=='ok'})
    return {'correct':sum(x['correct'] for x in details),'total':len(details),
            'positive_correct':sum(x['correct'] and x['positive'] for x in details),
            'positive_total':sum(x['positive'] for x in details),
            'negative_correct':sum(x['correct'] and not x['positive'] for x in details),
            'negative_total':sum(not x['positive'] for x in details),
            'false_accepts':sum(x['false_accept'] for x in details),'details':details}


def run(mode,port=8080,model='local',deadline=20):
    tasks,oracle=load(TASKS),load(ORACLE)
    router=Router(port,model,deadline) if mode=='endpoint' else None
    with TemporaryDirectory() as d:
        r=Core(Path(d)/'bench.db')
        try:
            seed(r); rows=[evaluate(t,r,router,mode=='abstain') for t in tasks]
        finally:r.close()
    return {'mode':mode,'tasks_sha256':fixture_hash(TASKS),'oracle_sha256':fixture_hash(ORACLE),
            'python':sys.version,'platform':platform.platform(),'sqlite':sqlite3.sqlite_version,
            'model_label':model if router else None,'identity_verified':False,
            'rows':rows,'score':score(rows,oracle)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=['command','abstain','endpoint','score'],default='command')
    p.add_argument('--port',type=int,default=8080);p.add_argument('--model',default='local');p.add_argument('--deadline',type=float,default=20)
    p.add_argument('--results',type=Path)
    a=p.parse_args()
    if a.mode=='score':
        if a.results is None: p.error('--results required')
        doc=load(a.results)
        if doc.get('tasks_sha256')!=fixture_hash(TASKS): raise ValueError('TASK_HASH')
        result={'mode':'external_self_reported','score':score(doc['rows'],load(ORACLE))}
    else: result=run(a.mode,a.port,a.model,a.deadline)
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))

if __name__=='__main__': main()
