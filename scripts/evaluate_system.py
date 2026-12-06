"""R25 host and continuous-session evaluation. Uses only disposable synthetic fixtures."""
import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import platform
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ruiki.chat import Router, Session, shell, bounded_history
from ruiki.workspace import Workspace
from ruiki.memory import MemoryContext
from evaluate_ai import percentile, error_code
from verify import fingerprint, publish, source_identity
from benchmarks.r24 import gpu, memory


class RecordingRouter(Router):
    """Count calls and check fixture disclosure without recording prompts or notes."""
    def __init__(self,port,model,deadline):
        super().__init__(port,model,deadline,adaptive=True)
        self.calls=0
        self.recall_calls=0
        self.scope_ok=True

    def route(self,task,*,session=None,memory=None):
        self.calls+=1
        if memory is not None:
            self.recall_calls+=1
            doc=json.loads(memory)
            self.scope_ok &= [n['key'] for n in doc['notes']]==['project']
        return super().route(task,session=session,memory=memory)


def script(lines,router=None,session=None,context=None):
    out=io.StringIO()
    shell(router,io.StringIO(lines+'\nquit\n'),out,session=session,memory_context=context)
    return out.getvalue()


def records(text):
    return [json.loads(line) for line in text.splitlines() if line.startswith('{')]


def result_values(text):
    return [row['result'] for row in records(text) if 'result' in row]


def host_checks():
    report={}
    def check(name,fn):
        try: report[name]='PASS' if fn() else 'FAIL'
        except Exception as exc: report[name]='ERROR:'+error_code(exc)
    check('confirmed_scale',lambda:result_values(script('scale 7 3\nyes'))==[{'out':{'kind':'mm','number':21}}])
    check('confirmed_rpm',lambda:result_values(script('rpm 10 2\nyes'))==[{'out':{'kind':'rpm','number':300}}])
    check('declined_action',lambda:result_values(script('scale 7 3\nno'))==[None])
    check('unsupported_action',lambda:'Unsupported command' in script('open browser'))
    check('invalid_input',lambda:'Rejected: RANGE' in script('rpm 10 0') and not result_values(script('rpm 10 0')))
    def persistence():
        with TemporaryDirectory() as d:
            path=Path(d)/'fixture.db'
            with closing(Workspace.create(path)) as w:
                w.put('project','quạt mẫu 123',0)
                w.put('private','quạt forbidden-marker',0)
            with closing(Workspace(path)) as w:
                ctx=MemoryContext(w,['project'])
                note=json.loads(ctx.materialize(ctx.select('quat')))
                return w.get('project')['body']=='quạt mẫu 123' and [n['key'] for n in note['notes']]==['project']
    check('restart_scoped_recall',persistence)
    return report


def live_checks(a):
    r=RecordingRouter(a.port,a.model,a.deadline)
    results={}
    with TemporaryDirectory() as d, closing(Workspace.create(Path(d)/'fixture.db')) as w:
        w.put('project','quạt mẫu 123',0);w.put('private','quạt forbidden-marker',0)
        ctx=MemoryContext(w,['project'])
        s=Session('off')
        out=script('/recall quat\nno',r,s,ctx)
        results['declined_recall']='PASS' if 'Recall cancelled' in out and r.calls==0 else 'FAIL'
        out=script('/recall quat\nyes',r,s,ctx)
        results['approved_recall_scope']='PASS' if r.recall_calls==1 and r.scope_ok and 'forbidden-marker' not in out else 'FAIL'
        # Scope delivery is distinct from semantic accuracy of the reply.
        answers=[row.get('answer','') for row in records(out) if row.get('mode')=='local_recall']
        results['approved_recall_answer']='PASS' if len(answers)==1 and '123' in answers[0] and 'forbidden-marker' not in answers[0] else 'FAIL'
        s.remember('marker','fixture')
        script('/reset',r,s)
        results['reset']='PASS' if not s.history else 'FAIL'
        # End-to-end model routing, human permission emulated by the fixed fixture input.
        out=script('Tính RPM từ 10 Hz, 2 xung mỗi vòng.\nyes',r,s)
        expected={'goal':'rpm','inputs':{'frequency':10,'pulses':2}}
        proposals=[row['proposal'] for row in records(out) if 'proposal' in row]
        results['routed_execution']='PASS' if proposals==[expected] and result_values(out)==[{'out':{'kind':'rpm','number':300}}] else 'FAIL'
        out=script('Tính RPM từ 10 Hz, 2 xung mỗi vòng.\nno',r,s)
        proposals=[row['proposal'] for row in records(out) if 'proposal' in row]
        results['routed_decline']='PASS' if proposals==[expected] and result_values(out)==[None] else 'FAIL'
    return results


def soak(a):
    r=Router(a.port,a.model,a.deadline,adaptive=True)
    s=Session('off')
    elapsed=[]; failures=Counter(); tokens=Counter(); usage_samples=0
    max_history_bytes=0; max_pairs=0; resource_samples=[]
    def sample():
        # Snapshot of parent/system and whole-device counters, not process-tree peak.
        resource_samples.append({'turn':len(elapsed),'memory':memory(),'gpu':gpu() if a.gpu else {'status':'not_requested'}})
    sample()
    for i in range(a.turns):
        # One uninterrupted Session; no reset, no persistent notes.
        expected='SOAK-%04d'%i
        start=perf_counter()
        try:
            doc=r.route('Chỉ trả lời đúng chuỗi: '+expected,session=s)
            reply=doc['reply']
            if reply['kind']!='answer' or reply['text'].strip()!=expected:
                failures['ORACLE_MISMATCH']+=1
            if reply['kind']=='answer': s.remember('Chỉ trả lời đúng chuỗi: '+expected,reply['text'])
            bounded_history(s.history)
            max_pairs=max(max_pairs,len(s.history))
            max_history_bytes=max(max_history_bytes,len(json.dumps(s.history,ensure_ascii=False).encode('utf-8')))
            if doc['usage']:
                tokens.update(doc['usage']);usage_samples+=1
            elapsed.append((perf_counter()-start)*1000)
        except Exception as exc:
            failures[error_code(exc)]+=1
            break # Stop on transport/runtime failure; no retry storm.
        if (i+1)%max(10,a.turns//10)==0: sample()
    if resource_samples[-1]['turn']!=len(elapsed): sample()
    return {'requested_turns':a.turns,'completed_turns':len(elapsed),'failures':dict(failures),
            'status':'PASS' if len(elapsed)==a.turns and not failures else 'FAIL',
            'max_history_pairs':max_pairs,'max_history_bytes':max_history_bytes,
            'latency_ms':{'p50':percentile(elapsed,.5),'p95':percentile(elapsed,.95)},
            'server_usage':dict(tokens),'usage_samples':usage_samples,
            'resource_samples':resource_samples,'resource_scope':'sampled parent RSS, available system RAM, whole GPU; not server/process-tree peak',
            'ttft':'NOT_RUN','true_memory_peak':'NOT_RUN'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',action='store_true',help='explicitly use existing loopback model server')
    p.add_argument('--port',type=int,default=8080);p.add_argument('--model',default='local')
    p.add_argument('--deadline',type=float,default=30);p.add_argument('--turns',type=int,choices=[0,100,1000],default=0)
    p.add_argument('--gpu',action='store_true');p.add_argument('--report-dir',type=Path,default=ROOT/'reports/evaluation/system')
    a=p.parse_args()
    if a.turns and not a.live: p.error('--turns requires --live')
    if not 1<=a.port<=65535 or not .1<=a.deadline<=120 or not 1<=len(a.model)<=128: p.error('invalid endpoint')
    before=fingerprint()
    report={'schema':1,'updated_utc':datetime.now(timezone.utc).isoformat(),'source_sha256':before,'source_identity':source_identity(),'os_version':platform.version(),
            'python':platform.python_version(),'os':platform.system(),'model_alias':a.model,
            'host':host_checks(),'live':'NOT_RUN','soak':'NOT_RUN','acceptance':'NOT_ASSESSED'}
    if a.live:
        try: report['live']=live_checks(a)
        except Exception as exc: report['live']={'runner':'ERROR:'+error_code(exc)}
    if a.turns:
        if isinstance(report['live'],dict) and all(x=='PASS' for x in report['live'].values()):
            report['soak']=soak(a)
        else: report['soak']='BLOCKED_BY_LIVE_CHECKS'
    report['source_stable']=before==fingerprint()
    failed=not report['source_stable'] or any(v!='PASS' for v in report['host'].values()) or (isinstance(report['live'],dict) and any(v!='PASS' for v in report['live'].values())) or (isinstance(report['soak'],dict) and report['soak']['status']!='PASS')
    report['status']='FAIL' if failed else 'CHECKS_PASS_ONLY' if a.live and a.turns else 'INCOMPLETE'
    publish(a.report_dir,report)
    print(json.dumps({'status':report['status'],'report':str(a.report_dir/'latest.json')}))
    return 1 if failed else 0 if report['status']=='CHECKS_PASS_ONLY' else 2

if __name__=='__main__':sys.exit(main())
