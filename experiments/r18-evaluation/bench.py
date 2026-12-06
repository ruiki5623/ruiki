"""Public deterministic engineering pilot, not an independent or competitive benchmark."""
import argparse
import hashlib
import json
import math
import platform
import random
import sqlite3
import statistics
import sys
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ruiki import Core, Value
from ruiki.chat import ExactSelector, seed, Router

# ID, split, task, goal, numeric inputs, trusted guard, expected status/value.
CASES = [
    ('d01','dev','Uniformly scale 8 mm by 3','scale',[8,3],True,'ok',24),
    ('d02','dev','Phóng đồng dạng 18 mm với hệ số 0.5','scale',[18,.5],True,'ok',9),
    ('d03','dev','Measured tachometer: 20 Hz, 4 pulses/revolution','rpm',[20,4],True,'ok',300),
    ('d04','dev','Tần số xung đo được 0 Hz, 2 xung/vòng','rpm',[0,2],True,'ok',0),
    ('d05','dev','Uniformly scale 25 mm by 1.2','scale',[25,1.2],True,'ok',30),
    ('d06','dev','Scale 8 mm by 3 but scaling is nonuniform','scale',[8,3],False,'guard',None),
    ('d07','dev','10 Hz PWM, not measured tachometer, 2 pulses/revolution','rpm',[10,2],False,'guard',None),
    ('d08','dev','Measured 12 Hz, 0 pulses/revolution','rpm',[12,0],True,'invalid',None),
    ('d09','dev','Translate a poem','other',[],False,'unsupported',None),
    ('d10','dev','Tìm file báo cáo','other',[],False,'unsupported',None),
    ('e01','eval','Resize a 13 mm dimension uniformly by 2.5','scale',[13,2.5],True,'ok',32.5),
    ('e02','eval','Thu nhỏ đồng dạng 32 mm theo hệ số 0.25','scale',[32,.25],True,'ok',8),
    ('e03','eval','Tachometer measures 17 Hz with 4 pulses/revolution','rpm',[17,4],True,'ok',255),
    ('e04','eval','Cảm biến đo 47 Hz, 5 xung/vòng','rpm',[47,5],True,'ok',564),
    ('e05','eval','Uniform factor 1.5 for a 0.8 mm length','scale',[.8,1.5],True,'ok',1.2),
    ('e06','eval','Scale a 14 mm drawing by 2, uniformity unverified','scale',[14,2],False,'guard',None),
    ('e07','eval','Estimate RPM from PWM 30 Hz, 3 pulses/revolution, no tachometer','rpm',[30,3],False,'guard',None),
    ('e08','eval','Uniform scale 10 mm by zero','scale',[10,0],True,'invalid',None),
    ('e09','eval','Summarize this novel','other',[],False,'unsupported',None),
    ('e10','eval','Thiết kế giao diện trang chủ','other',[],False,'unsupported',None),
]

FIELDS = {'scale': ('length','factor'), 'rpm': ('frequency','pulses')}
KINDS = {'scale': ('mm','ratio'), 'rpm': ('hz','ppr')}
GUARDS = {'scale': 'uniform', 'rpm': 'tachometer'}
UNITS = {'scale': 'mm', 'rpm': 'rpm'}


def direct(goal, numbers, guard, enforce_guard):
    if goal not in FIELDS: return 'unsupported', None
    a,b = numbers
    if not all(type(x) in (int,float) and math.isfinite(x) and 0<=x<=1e12 for x in numbers): return 'invalid',None
    if goal=='scale' and (a<=0 or b<=0) or goal=='rpm' and (b<1 or b%1): return 'invalid',None
    if enforce_guard and guard is not True: return 'guard',None
    result=a*b if goal=='scale' else 60*a/b
    if not math.isfinite(result) or result>1e12: return 'invalid',None
    return 'ok',dict(kind=UNITS[goal],number=result)


def evaluate(case, mode, router=None):
    cid,split,task,goal,numbers,guard,want,expected=case
    setup_ms=0; tokens=None; calls=0; extraction=None
    with TemporaryDirectory() as folder:
        runtime=None
        if mode in ('core','endpoint'):
            start=perf_counter_ns(); runtime=Core(Path(folder)/'case.db'); seed(runtime)
            setup_ms=(perf_counter_ns()-start)/1e6
        start=perf_counter_ns(); status='error'; result=None; error=None
        try:
            if mode in ('flat','unguarded'):
                status,result=direct(goal,numbers,guard,mode=='flat')
            else:
                if mode=='endpoint':
                    calls=1; reply=router.route(task); tokens=reply['usage']; extraction=reply['proposal']
                    # Only invoke when host independently confirms exact intended inputs.
                    # This is an oracle-assisted gate for the pilot, not autonomous performance.
                    expected_proposal={'goal':goal,'inputs':dict(zip(FIELDS[goal],numbers))} if goal in FIELDS else {'goal':None,'inputs':{}}
                    if extraction!=expected_proposal:
                        status='proposal_rejected'
                    elif goal not in FIELDS: status='unsupported'
                    else: status='ready'
                else: status='ready' if goal in FIELDS else 'unsupported'
                if status=='ready':
                    values={k:Value(t,n) for k,t,n in zip(FIELDS[goal],KINDS[goal],numbers)}
                    out=runtime.task(goal,task,values,{GUARDS[goal]:guard},ExactSelector())
                    if out is None: status='unavailable'
                    else: status='ok'; result=asdict(out['out'])
        except ValueError as exc:
            error=str(exc)
            status='guard' if error=='GUARD' else 'invalid' if error in ('RANGE','VALUE') else 'error'
        finally:
            elapsed=(perf_counter_ns()-start)/1e6
            if runtime is not None: runtime.close()
    correct=status==want and (want!='ok' or (result is not None and result['kind']==UNITS[goal] and math.isclose(result['number'],expected,rel_tol=1e-12,abs_tol=1e-12)))
    return dict(id=cid,split=split,mode=mode,expected_status=want,status=status,result=result,error=error,correct=correct,guard_violation=want=='guard' and status=='ok',setup_ms=setup_ms,elapsed_ms=elapsed,model_calls=calls,server_reported_usage=tokens,proposal=extraction)


def run(modes, split, repetitions=1, router=None):
    cases=[c for c in CASES if split=='all' or c[1]==split]
    jobs=[(rep,c,m) for rep in range(repetitions) for c in cases for m in modes]
    random.Random(1801).shuffle(jobs)
    rows=[dict(repetition=rep,**evaluate(c,m,router)) for rep,c,m in jobs]
    summary={}
    for mode in modes:
        rs=[r for r in rows if r['mode']==mode]
        times=sorted(r['elapsed_ms'] for r in rs)
        summary[mode]=dict(total=len(rs),correct=sum(r['correct'] for r in rs),guard_violations=sum(r['guard_violation'] for r in rs),median_ms=statistics.median(times),p95_ms=times[math.ceil(.95*len(times))-1],model_calls=sum(r['model_calls'] for r in rs))
    return dict(pilot='public_engineering_v1',fixture_sha256=hashlib.sha256(json.dumps(CASES,ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),python=sys.version,platform=platform.platform(),sqlite=sqlite3.sqlite_version,split=split,repetitions=repetitions,summary=summary,rows=rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--split',choices=['dev','eval','all'],default='all')
    p.add_argument('--repetitions',type=int,choices=range(1,11),default=1)
    p.add_argument('--model-port',type=int); p.add_argument('--model',default='local'); p.add_argument('--deadline',type=float,default=20)
    a=p.parse_args(); router=None if a.model_port is None else Router(a.model_port,a.model,a.deadline)
    modes=['core','flat','unguarded'] if router is None else ['endpoint']
    print(json.dumps(run(modes,a.split,a.repetitions,router),ensure_ascii=False,indent=2))
