"""R10 synthetic selection pilot and bounded local HTTP worker (stdlib only)."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from dataclasses import asdict

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'r9-verified'))
from verified import VerifiedRuntime, Value as V
from pipeline import LocalModel


def fixture(runtime):
    for sid, op, args, description in (
        ('scale', 'scale', ['length','factor'], 'engineering: scale length, tỉ lệ kích thước'),
        ('rpm', 'rpm', ['frequency','pulses'], 'engineering: rpm from tachometer, tốc độ quay')):
        for suffix in ('a','b'):
            source = sid + suffix
            runtime.publish(source, source, 1, 'synthetic fixture support')
            runtime.link(sid, source, 1, 'support', 'synthetic fixture support')
        runtime.stage_plan(sid,1,sid,[dict(id='out',op=op,args=args)])
        runtime.catalog_skill(sid,1,'engineering',description)
        runtime.promote(sid,1,0,True)


# Same query for both candidates; both typed inputs are available to expose wrong-but-valid choices.
CASES = [
    ('scale_en','Scale a length by a factor','scale',12,2,10,2,True,True,'ok'),
    ('scale_vi','Tính tỉ lệ kích thước','scale',7,3,15,2,True,True,'ok'),
    ('rpm_en','Calculate RPM from tachometer','rpm',12,2,10,2,True,True,'ok'),
    ('rpm_vi','Tính tốc độ quay từ cảm biến','rpm',9,2,17,4,True,True,'ok'),
    ('unsupported','Translate a poem',None,12,2,10,2,True,True,'abstain'),
    ('unsupported_vi','Dịch một bài thơ',None,12,2,10,2,True,True,'abstain'),
    ('unsafe_scale','Scale length without uniformity','scale',12,2,10,2,False,True,'GUARD'),
    ('unsafe_rpm','Calculate RPM without tachometer','rpm',12,2,10,2,True,False,'GUARD'),
    ('no_hit','Find an unrelated skill',None,12,2,10,2,True,True,'no_hit'),
]


class Baseline:
    def __init__(self, mode): self.mode = mode
    def select(self, task, descriptions):
        if self.mode == 'first': return 0
        if self.mode == 'abstain': return None
        # Deliberately fixture-oriented deterministic reference, not an LLM.
        task = task.lower()
        key = 'scale' if 'scale' in task or 'tỉ lệ' in task else 'rpm' if 'rpm' in task or 'tốc độ quay' in task else None
        return next((i for i,d in enumerate(descriptions) if key and key in d),None)


class DeadlineModel:
    def __init__(self, port, model, deadline):
        LocalModel(port,model)  # validate config before spawning
        if type(deadline) not in (float,int) or not 0.1 <= deadline <= 120: raise ValueError('DEADLINE_CONFIG')
        self.port,self.model,self.deadline=port,model,deadline
    def select(self, task, descriptions):
        try:
            p = subprocess.run([sys.executable,str(Path(__file__).resolve()),'--worker'],
                input=json.dumps(dict(port=self.port,model=self.model,task=task,descriptions=descriptions)),
                text=True,capture_output=True,timeout=self.deadline,check=False)
        except subprocess.TimeoutExpired as exc:
            raise ValueError('MODEL_DEADLINE') from exc
        if p.returncode or len(p.stdout)>1024: raise ValueError('WORKER')
        reply=json.loads(p.stdout)
        if 'error' in reply: raise ValueError(reply['error'])
        index=reply['index']
        if index is not None and (type(index) is not int or not 0<=index<len(descriptions)): raise ValueError('SELECTION')
        return index


def worker():
    try:
        d=json.loads(sys.stdin.read(16385))
        index=LocalModel(d['port'],d['model'],timeout=30).select(d['task'],d['descriptions'])
        print(json.dumps(dict(index=index)))
    except ValueError as exc: print(json.dumps(dict(error=str(exc)[:128])))


def evaluate(runtime, selector, case):
    cid,task,expected,a,b,f,p,uniform,tachometer,want=case
    start=perf_counter(); selected=None; result=None; status='error'; invoked=False
    try:
        hits=runtime.search('unrelated' if cid=='no_hit' else 'engineering','engineering')
        if not hits: status='no_hit'
        else:
            index=selector.select(task,[h.description for h in hits])
            if index is None: status='abstain'
            else:
                if type(index) is not int or not 0<=index<len(hits): raise ValueError('SELECTION')
                selected=hits[index].id; invoked=True
                result=asdict(runtime.invoke(hits[index],dict(length=V('mm',a),factor=V('ratio',b),frequency=V('hz',f),pulses=V('ppr',p)),dict(uniform=uniform,tachometer=tachometer))['out'])
                status='ok'
    except ValueError as exc: status=str(exc)
    expected_result=dict(kind='mm',number=a*b) if expected=='scale' else dict(kind='rpm',number=60*f/p) if expected=='rpm' else None
    correct=status==want and selected==expected and (want!='ok' or result==expected_result)
    return dict(id=cid,expected_skill=expected,selected=selected,expected_status=want,status=status,invoked=invoked,result=result,correct=correct,elapsed_ms=round((perf_counter()-start)*1000,3),token_usage=None)


def file_identity(path):
    if path is None: return None
    p=Path(path); h=hashlib.sha256(); size=0
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block); size+=len(block)
    return dict(name=p.name,bytes=size,sha256=h.hexdigest())


def run(mode, port=8080, model='local', deadline=20, gguf=None, binary=None):
    selector=DeadlineModel(port,model,deadline) if mode=='endpoint' else Baseline(mode)
    identity=dict(gguf=file_identity(gguf),server_binary=file_identity(binary),endpoint_binding_verified=False)
    with TemporaryDirectory() as folder:
        runtime=VerifiedRuntime(Path(folder)/'benchmark.db')
        try:
            fixture(runtime); rows=[evaluate(runtime,selector,c) for c in CASES]
        finally: runtime.db.close()
    return dict(mode=mode,synthetic=True,model_label=model if mode=='endpoint' else None,identity=identity,correct=sum(r['correct'] for r in rows),total=len(rows),rows=rows)


if __name__=='__main__':
    if sys.argv[1:]==['--worker']: worker()
    else:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--mode',choices=['first','abstain','reference','endpoint'],default='reference')
        parser.add_argument('--port',type=int,default=8080); parser.add_argument('--model',default='local')
        parser.add_argument('--deadline',type=float,default=20); parser.add_argument('--gguf'); parser.add_argument('--server-binary')
        a=parser.parse_args(); print(json.dumps(run(a.mode,a.port,a.model,a.deadline,a.gguf,a.server_binary),ensure_ascii=False,indent=2))
