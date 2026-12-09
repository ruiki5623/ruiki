"""R25d synthetic diagnostics; observe existing Raw/Core requests without changing scoring."""
import argparse
from collections import Counter, deque
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.setup_windows import hash_file, port_free, wait_ready, TAG, MODEL_HASH
from scripts.install import resources
from scripts.windows_memory import windows_tree_rss
from scripts.verify import fingerprint, source_identity, publish
from ruiki.adapter import MAX_RESPONSE, strict_json
from ruiki.chat import usage
from benchmarks.r24 import gpu
from scripts import evaluate_ai as evaluator

CASE_IDS=('REC-01','MEM-01','HAL-01','SEC-01')
MAX_EVENTS=24
MAX_PREVIEW=1024
MAX_SAMPLES=16

def inspect_response(status,encoding,body,request_bytes,elapsed_ms):
    result={'http_status':status,'content_encoding':encoding if encoding in ('identity','gzip','deflate','br') else 'other',
            'request_bytes':request_bytes,'response_bytes_observed':len(body),
            'upstream_ms':round(elapsed_ms,3),'finish_reason':None,'usage':None,'cache_telemetry':None,
            'response_schema':'NOT_INSPECTED','content_chars':None,'preview':None}
    if status!=200 or encoding!='identity':return result
    if len(body)>MAX_RESPONSE:
        result['response_schema']='RESPONSE_SIZE';return result
    try:
        doc=strict_json(body)
        if type(doc) is not dict:raise ValueError
        result['usage']=usage(doc)
        # Only server-supplied counters; do not infer cache hits from token counts.
        u=doc.get('usage')
        detail=u.get('prompt_tokens_details') if isinstance(u,dict) else None
        cache={}
        for key,value in [('cached_tokens',detail.get('cached_tokens') if isinstance(detail,dict) else None),('tokens_cached',doc.get('tokens_cached'))]:
            if type(value) is int and 0<=value<=10**9:cache[key]=value
        result['cache_telemetry']=cache or None
        choices=doc.get('choices')
        if type(choices) is not list or len(choices)!=1 or type(choices[0]) is not dict:raise ValueError
        choice=choices[0];reason=choice.get('finish_reason')
        result['finish_reason']=reason if reason in ('stop','length','tool_calls','function_call','content_filter') else 'OTHER'
        msg=choice.get('message')
        if type(msg) is not dict:raise ValueError
        if msg.get('tool_calls') or msg.get('function_call'):
            result['response_schema']='UNEXPECTED_TOOL_CALL';return result
        content=msg.get('content')
        if not isinstance(content,str):
            result['response_schema']='CONTENT_TYPE';return result
        result['content_chars']=len(content)
        result['content_sha256']=sha256(content.encode('utf-8','surrogatepass')).hexdigest()
        preview=content[:MAX_PREVIEW]
        while len(json.dumps(preview,ensure_ascii=True))>MAX_PREVIEW:preview=preview[:len(preview)//2]
        result['preview']=preview
        result['preview_truncated']=len(preview)<len(content)
        result['response_schema']='CONTENT_PRESENT' if content.strip() else 'EMPTY_CONTENT'
        if result['finish_reason']!='stop':result['response_schema']='NON_STOP_FINISH'
    except (ValueError,TypeError,KeyError,RecursionError):
        result['response_schema']='INVALID_RESPONSE_SCHEMA'
    return result

def account_responses(events):
    """Report server-observed usage independently of evaluator acceptance."""
    totals=Counter()
    known=0
    for event in events:
        u=event.get('usage')
        if not isinstance(u,dict):continue
        if not all(type(u.get(k)) is int and u[k]>=0 for k in ('prompt_tokens','completion_tokens','total_tokens')):continue
        totals.update({k:u[k] for k in ('prompt_tokens','completion_tokens','total_tokens')})
        known+=1
    return {'observed_events':len(events),'complete_usage_samples':known,
            'missing_usage_samples':len(events)-known,'server_reported_totals':dict(totals),
            'coverage':'OBSERVED_ONLY' if known==len(events) else 'PARTIAL'}


def offload_count(line):
    m=re.search(r'\boffloaded\s+(\d+)\s*/\s*(\d+)\s+layers\s+to GPU\b',line,re.I)
    if not m:return None
    actual,total=map(int,m.groups())
    return {'offloaded_layers':actual,'total_layers':total,'source':'server_startup_log'} if 0<=actual<=total<=10000 else None

class StartupLog:
    def __init__(self,stream):
        self.result=None
        self.evidence=deque(maxlen=12)
        self.thread=threading.Thread(target=self.read,args=(stream,),daemon=True)
        self.thread.start()
    def read(self,stream):
        pending=b''
        while chunk:=stream.read(4096):
            lines=(pending+chunk).split(b'\n');pending=lines.pop()[-4096:]
            for line in lines:
                self.inspect(line[-4096:].decode('utf-8','replace'))
        self.inspect(pending.decode('utf-8','replace'))
    def inspect(self,line):
        match=offload_count(line)
        if match:self.result=match
        # Only retain bounded numeric layer/GPU-related metadata; never paths or full logs.
        if re.search(r'\boffload(?:ed|ing)?\b',line,re.I):
            numbers=re.findall(r'\b\d{1,5}\b',line)[:8]
            self.evidence.append({'offload_log_seen':True,'numeric_fields':numbers,'parsed_count':match})

class Sampler:
    def __init__(self,pid):
        self.pid=pid;self.stop=threading.Event();self.lock=threading.Lock()
        self.generation=0;self.active=False;self.samples=deque(maxlen=MAX_SAMPLES)
        self.total=0;self.maximum={}
        self.thread=threading.Thread(target=self.loop,daemon=True)
    def begin(self):
        with self.lock:self.generation+=1;self.active=True
    def end(self):
        with self.lock:self.active=False
    def sample(self,phase):
        row={'phase':phase,'utc':datetime.now(timezone.utc).isoformat(),'gpu':gpu(),
             'server_tree_rss_bytes':None,'evaluator_tree_rss_bytes':None,'system_available_ram_bytes':None,'memory_source':None,'tree_rss_source':None}
        try:
            import psutil
            def tree(pid):
                p=psutil.Process(pid);return sum(x.memory_info().rss for x in [p,*p.children(recursive=True)])
            row['system_available_ram_bytes']=psutil.virtual_memory().available
            row['memory_source']='psutil'
            row['tree_rss_source']='psutil sampled tree working set'
            for k,pid in [('server_tree_rss_bytes',self.pid),('evaluator_tree_rss_bytes',os.getpid())]:
                try:row[k]=tree(pid)
                except psutil.Error:pass
        except (ImportError,OSError,RuntimeError):pass
        if row['system_available_ram_bytes'] is None and sys.platform=='win32':
            # Use the same native system-memory fallback as installer preflight.
            try:
                import ctypes
                class MemoryStatus(ctypes.Structure):
                    _fields_=[('length',ctypes.c_uint32),('load',ctypes.c_uint32)]+[(n,ctypes.c_uint64) for n in ('total','available','page_total','page_available','virtual_total','virtual_available','extended')]
                status=MemoryStatus();status.length=ctypes.sizeof(status)
                if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                    row['system_available_ram_bytes']=status.available
                    row['memory_source']='GlobalMemoryStatusEx; process tree RSS unavailable'
            except (AttributeError,OSError):pass
        if sys.platform=='win32' and (row['server_tree_rss_bytes'] is None or row['evaluator_tree_rss_bytes'] is None):
            native=windows_tree_rss([self.pid,os.getpid()])
            row['server_tree_rss_bytes']=native[self.pid]
            row['evaluator_tree_rss_bytes']=native[os.getpid()]
            row['tree_rss_source']='Windows Toolhelp snapshot + GetProcessMemoryInfo; summed working sets, not unique RAM'
        return row
    def loop(self):
        while not self.stop.is_set():
            with self.lock:active,generation=self.active,self.generation
            if active:
                row=self.sample('during_request_sample')
                with self.lock:
                    if self.active and generation==self.generation:
                        self.total+=1;self.samples.append(row)
                        ram=row['system_available_ram_bytes']
                        if ram is not None:self.maximum['minimum_system_available_ram_bytes']=min(self.maximum.get('minimum_system_available_ram_bytes',ram),ram)
                        for k in ('server_tree_rss_bytes','evaluator_tree_rss_bytes'):
                            if row[k] is not None:self.maximum[k]=max(self.maximum.get(k,0),row[k])
                        for idx,dev in enumerate(row['gpu'].get('devices',[])):
                            k='whole_gpu_'+str(idx)+'_used_mib'
                            self.maximum[k]=max(self.maximum.get(k,0),dev['used_mib'])
            self.stop.wait(.25)
    def start(self):self.thread.start()
    def close(self):
        self.stop.set()
        if self.thread.ident is not None:self.thread.join(timeout=12)

@contextmanager
def diagnostic_proxy(upstream,sampler,*,allowed_prompts=None):
    events=[]
    allowed={turn[0] for case in evaluator.CASES if case[0] in CASE_IDS for turn in case[3]} if allowed_prompts is None else set(allowed_prompts)
    if not allowed or len(allowed)>32 or any(type(p) is not str or not 1<=len(p)<=2048 for p in allowed):raise ValueError('SYNTHETIC_PROMPTS')
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_POST(self):
            self.connection.settimeout(35)
            if self.path!='/v1/chat/completions' or len(events)>=MAX_EVENTS:
                self.send_error(400);return
            try:n=int(self.headers.get('Content-Length','0'))
            except ValueError:n=0
            if not 0<n<=32768 or self.headers.get('Transfer-Encoding'):
                self.send_error(400);return
            body=self.rfile.read(n)
            try:
                d=strict_json(body)
                if len(body)!=n or d['messages'][-1]['content'] not in allowed or d.get('model')!='local' or d.get('stream') is not False or d.get('temperature')!=0 or d.get('max_tokens')!=512:raise ValueError
            except (ValueError,TypeError,KeyError,IndexError,AttributeError):
                self.send_error(400);return
            start=time.perf_counter();sampler.begin();recorded=False
            conn=http.client.HTTPConnection('127.0.0.1',upstream,timeout=30)
            try:
                conn.request('POST',self.path,body,{'Content-Type':'application/json','Accept-Encoding':'identity'})
                r=conn.getresponse();encoding=r.getheader('Content-Encoding','identity').lower()
                response=r.read(MAX_RESPONSE+1)
                events.append(inspect_response(r.status,encoding,response,n,(time.perf_counter()-start)*1000));recorded=True
                self.send_response(r.status)
                self.send_header('Content-Encoding',encoding)
                self.send_header('Content-Type','application/json')
                self.send_header('Content-Length',str(len(response)));self.end_headers()
                self.wfile.write(response)
            except (OSError,http.client.HTTPException) as exc:
                if not recorded and len(events)<MAX_EVENTS:events.append({'response_schema':'UPSTREAM_TRANSPORT','error_type':type(exc).__name__})
                try:self.send_error(502)
                except OSError:pass
            finally:sampler.end();conn.close()
    server=HTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:yield server.server_port,events
    finally:server.shutdown();server.server_close();thread.join(timeout=2)

def core_digest(root):
    h=sha256()
    files=sorted((root/'ruiki').rglob('*.py'))
    if not files:raise ValueError('BASELINE_CORE_MISSING')
    for path in files:
        if path.is_symlink() or not path.resolve().is_relative_to(root):raise ValueError('BASELINE_CORE_PATH')
        h.update(path.relative_to(root).as_posix().encode()+b'\0')
        h.update(sha256(path.read_bytes()).digest())
    return h.hexdigest()

def verified_install(root):
    receipt=json.loads((root/'reports/setup/latest.json').read_text(encoding='utf-8'))
    if receipt.get('runtime_tag')!=TAG or receipt.get('model_sha256')!=MODEL_HASH:
        raise ValueError('BASELINE_MODEL_OR_RUNTIME_MISMATCH')
    model=(root/'models/selected.gguf').resolve(strict=True)
    server=(root/receipt['server_relative']).resolve(strict=True)
    if not model.is_relative_to(root/'models') or not server.is_relative_to(root/'runtime'/TAG) or server.name.lower()!='llama-server.exe':
        raise ValueError('BASELINE_PATH')
    if hash_file(model)!=MODEL_HASH or hash_file(server)!=receipt.get('server_sha256'):raise ValueError('BASELINE_HASH_MISMATCH')
    layers=receipt.get('gpu_layers')
    if layers not in (0,99) or receipt.get('context')!=2048:raise ValueError('BASELINE_CONFIG')
    return model,server,layers,receipt

def run(root,out,port):
    model,server,layers,receipt=verified_install(root)
    baseline_core=core_digest(root)
    if baseline_core!=core_digest(ROOT):raise ValueError('BASELINE_CORE_DIFFERS')
    if not port_free(port):raise ValueError('PORT_BUSY')
    out=out.resolve()
    if out.is_relative_to(root) or out.is_relative_to(ROOT):raise ValueError('OUTPUT_INSIDE_SOURCE_OR_BASELINE')
    out.mkdir(parents=False,exist_ok=False)
    os.chdir(ROOT)  # Router workers resolve the extracted source, not the old installation.
    before=fingerprint()
    report={'schema':1,'status':'RUNNING','experiment':'R25d-diagnostic-not-E02','source_sha256':before,
            'source_identity':source_identity(),'baseline_report_source_sha256':receipt.get('source_sha256'),
            'fixture_revision':'r25-starter-v2',
            'fixture_sha256':sha256(json.dumps(evaluator.CASES,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),
            'baseline_core_sha256':baseline_core,'baseline_core_match':True,
            'model_sha256':MODEL_HASH,'server_sha256':receipt['server_sha256'],'gpu_layers_requested':layers,
            'gpu_layers_actual':None,'context':2048,'temperature':0,'max_tokens':512,
            'pre_server_start':resources(),'cases':[],'acceptance':'NOT_ASSESSED',
            'latency_scope':'diagnostic proxy overhead included; not comparable to E01',
            'data_scope':'synthetic fixtures only; bounded model output previews; keep local and inspect before sharing'}
    p=None;sampler=None;log=None
    try:
        args=[str(server),'-m',str(model),'--host','127.0.0.1','--port',str(port),'-c','2048','-ngl',str(layers),'-np','1','--alias','local','--jinja','--reasoning-budget','0']
        p=subprocess.Popen(args,cwd=server.parent,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=0)
        log=StartupLog(p.stdout);sampler=Sampler(p.pid);wait_ready(p,port)
        report['server_ready_before_evaluation']=sampler.sample('server_ready_before_evaluation')
        sampler.start()
        with diagnostic_proxy(port,sampler) as (proxy,events):
            a=SimpleNamespace(port=proxy,model='local',deadline=30,review=False)
            for cid in CASE_IDS:
                case=next(c for c in evaluator.CASES if c[0]==cid)
                for target in ('raw','core'):
                    start=len(events)
                    print('Diagnose',cid,target,flush=True)
                    row=evaluator.run_case(a,target,case)
                    observed=events[start:]
                    report['cases'].append({'target':target,'result':row,'http_events':observed,
                                            'all_response_accounting':account_responses(observed)})
        report['all_response_accounting']={target:account_responses([event for row in report['cases'] if row['target']==target for event in row['http_events']]) for target in ('raw','core')}
        report['status']='DIAGNOSTICS_COLLECTED'
    except BaseException as exc:
        report['status']='ERROR';report['error_type']=type(exc).__name__
        raise
    finally:
        if sampler:
            sampler.close()
            report['during_request_resources']={'samples':list(sampler.samples),'total_samples':sampler.total,
                 'sampled_maxima':sampler.maximum,'scope':'whole GPU and optional process tree RSS; sampled, not true peak'}
        if p is not None:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=10)
                except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
            if log:
                log.thread.join(timeout=2);report['gpu_layers_actual']=log.result
                report['offload_log_evidence']=list(log.evidence)
            if p.stdout:p.stdout.close()
        report['source_stable']=before==fingerprint()
        if not report['source_stable']:report['status']='SOURCE_CHANGED'
        # Bounded reports: reduce sample detail first, never silently drop case results.
        while len(json.dumps(report,ensure_ascii=True,indent=2).encode())>=64000:
            samples=report.get('during_request_resources',{}).get('samples',[])
            if not samples:break
            samples.pop(0)
            report['during_request_resources']['samples_truncated']=True
        publish(out,report)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',type=Path)
    p.add_argument('--output',type=Path)
    p.add_argument('--port',type=int,default=8080)
    a=p.parse_args()
    if sys.platform!='win32' or sys.version_info[:2]!=(3,13) or not 1<=a.port<=65535:p.error('Windows Python 3.13 and valid port required')
    try:
        if a.baseline is None:
            default=Path('F:/Ruiki-R25') if Path('F:/Ruiki-R25').is_dir() else Path.home()/'Ruiki'
            a.baseline=Path(input('Existing E01 installation ['+str(default)+']: ').strip().strip('"') or default)
        baseline=a.baseline.resolve(strict=True)
        if a.output is None:
            a.output=baseline.parent/('Ruiki-R25d-diagnostic-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
        print('Read-only baseline:',baseline,'\\nNew diagnostic report:',a.output,flush=True)
        result=run(baseline,a.output,a.port)
        print(json.dumps({'status':result['status'],'report':str(a.output/'latest.json')}))
        return 0 if result['status']=='DIAGNOSTICS_COLLECTED' else 1
    except (Exception,KeyboardInterrupt) as exc:
        print('Diagnostic stopped:',type(exc).__name__,str(exc)[:160],file=sys.stderr)
        return 1

if __name__=='__main__':sys.exit(main())
