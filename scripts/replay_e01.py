"""Re-run the E01 quick fixture twice on a verified existing Windows installation.

Not E02, not an exact recreation of the unknown E01 checkout. Direct server
path (no diagnostic proxy); fresh output root, no model download, synthetic only.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.diagnose_r25 import verified_install, core_digest, StartupLog, Sampler
from scripts.setup_windows import port_free, wait_ready
from scripts.verify import fingerprint, source_identity, publish
from scripts.install import resources
from scripts.evaluate_ai import CASES

E01_FIXTURE='88abff730993f7cd6329866bbd41fc866a151901bd5a53881b031b11661b457c'

def fixture_digest():
    return sha256(json.dumps(CASES,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def plan(port,output):
    return [
        ('host',['scripts/verify.py','--gpu','--gpu-phase','pre_server_start','--report-dir',str(output/'host')],(0,1),300),
        ('ai-1',['scripts/evaluate_ai.py','--target','both','--profile','quick','--repeat','1','--port',str(port),'--model','local','--report-dir',str(output/'ai-1')],(0,1,2),1800),
        ('ai-2',['scripts/evaluate_ai.py','--target','both','--profile','quick','--repeat','1','--port',str(port),'--model','local','--report-dir',str(output/'ai-2')],(0,1,2),1800),
        ('system',['scripts/evaluate_system.py','--live','--port',str(port),'--model','local','--gpu','--report-dir',str(output/'system')],(0,1,2),900),
    ]

def stage(item,out):
    name,args,accepted,timeout=item
    print('Running',name,flush=True)
    p=subprocess.run([sys.executable,*args],cwd=ROOT,timeout=timeout)
    report=out/name/'latest.json'
    if p.returncode not in accepted or not report.is_file():raise ValueError('STAGE_FAILED:'+name)
    if report.stat().st_size>64*1024:raise ValueError('REPORT_LIMIT:'+name)
    raw=report.read_bytes();doc=json.loads(raw)
    return {'name':name,'exit_code':p.returncode,'status':doc['status'],
            'report_sha256':sha256(raw).hexdigest(),'source_stable':doc.get('source_stable')}

def run(root,out,port):
    if fixture_digest()!=E01_FIXTURE:raise ValueError('E01_FIXTURE_DIFFERS')
    model,server,layers,receipt=verified_install(root)
    baseline_core=core_digest(root)
    if baseline_core!=core_digest(ROOT):raise ValueError('BASELINE_CORE_DIFFERS')
    if not port_free(port):raise ValueError('PORT_BUSY')
    out=out.resolve()
    if out.is_relative_to(root) or out.is_relative_to(ROOT):raise ValueError('OUTPUT_INSIDE_SOURCE_OR_BASELINE')
    out.mkdir(parents=False,exist_ok=False)
    before=fingerprint()
    report={'schema':1,'experiment':'R25d-E01-replay-not-E02','status':'RUNNING','acceptance':'NOT_ASSESSED',
            'source_identity':source_identity(),'source_sha256':before,'baseline_core_sha256':baseline_core,
            'fixture_sha256':E01_FIXTURE,'baseline_original_source_sha256':receipt.get('source_sha256'),
            'model_sha256':receipt['model_sha256'],'server_sha256':receipt['server_sha256'],
            'temperature':0,'context':2048,'max_tokens':512,'gpu_layers_requested':layers,'gpu_layers_actual':None,
            'pre_server_start':resources(),'stages':[],
            'limitations':'Same Core and fixture; not exact original checkout. Direct server, one server lifetime, cache state unverified. Repeats assess noise, not independent quality. Evaluator tokens still exclude rejected responses; D01 diagnostic path records these separately.'}
    p=None;log=None
    try:
        steps=plan(port,out)
        host=stage(steps[0],out);report['stages'].append(host)
        if host['status'] not in ('PASS_MOCK_ONLY','INCOMPLETE') or host['source_stable'] is not True:
            raise ValueError('HOST_REGRESSION')
        if not port_free(port):raise ValueError('PORT_BUSY')
        args=[str(server),'-m',str(model),'--host','127.0.0.1','--port',str(port),'-c','2048','-ngl',str(layers),'-np','1','--alias','local','--jinja','--reasoning-budget','0']
        p=subprocess.Popen(args,cwd=server.parent,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=0)
        log=StartupLog(p.stdout);wait_ready(p,port)
        report['server_ready_before_evaluation']=Sampler(p.pid).sample('server_ready_before_evaluation')
        for step in steps[1:]:
            report['stages'].append(stage(step,out))
        report['status']='REPLAY_COLLECTED'
    except BaseException as exc:
        report['status']='ERROR';report['error_type']=type(exc).__name__
        raise
    finally:
        if p is not None:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=10)
                except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
            if log:
                log.thread.join(timeout=2);report['gpu_layers_actual']=log.result
                report['offload_log_evidence']=list(log.evidence)
            if p.stdout:p.stdout.close()
        report['source_stable']=before==fingerprint() and all(s['source_stable'] is True for s in report['stages'])
        if not report['source_stable']:report['status']='SOURCE_CHANGED'
        publish(out,report)
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',type=Path);parser.add_argument('--output',type=Path)
    parser.add_argument('--port',type=int,default=8080)
    a=parser.parse_args()
    if sys.platform!='win32' or sys.version_info[:2]!=(3,13) or not 1<=a.port<=65535:parser.error('Windows Python 3.13 and valid port required')
    try:
        if a.baseline is None:
            default=Path('F:/Ruiki-R25') if Path('F:/Ruiki-R25').is_dir() else Path.home()/'Ruiki'
            a.baseline=Path(input('Existing E01 installation ['+str(default)+']: ').strip().strip('"') or default)
        root=a.baseline.resolve(strict=True)
        out=a.output or root.parent/('Ruiki-R25d-replay-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
        print('Read-only baseline:',root,'\nNew report directory:',out,flush=True)
        result=run(root,out,a.port)
        print('Replay status:',result['status'],'\nReport:',out/'latest.json')
        return 0 if result['status']=='REPLAY_COLLECTED' else 1
    except (Exception,KeyboardInterrupt) as exc:
        print('Replay stopped:',type(exc).__name__,str(exc)[:160],file=sys.stderr)
        return 1

if __name__=='__main__':sys.exit(main())
