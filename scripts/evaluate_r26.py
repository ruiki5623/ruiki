"""R26-E01: fresh Raw versus corrected Core on the unchanged public E02 tasks.

Separate versioned collector; R25 collector and scoring rules remain intact.
This is longitudinal development evidence, not an independent holdout test.
"""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import evaluate_ai as e
from scripts import evaluate_e02 as old
from scripts.evaluate_e02 import (schedule, check_approval, write_bounded,
    timing_summary, review_record, ARM_ORDER, WARMUP, MAX_FILE, X_PROPOSED, Y_PROPOSED)
from scripts.diagnose_r25 import (Sampler, StartupLog, account_responses,
    core_digest, diagnostic_proxy, verified_install)
from scripts.install import resources
from scripts.setup_windows import port_free, wait_ready
from scripts.verify import fingerprint, source_identity, publish
from ruiki.chat import Core, Router, Session, execute_confirmed, seed, nonexecution_text

BASELINE_CORE='f55f0e213f073663662b58474e7b53e8ea086266b9736959ee3f273d5cd5db42'
BASELINE_SERVER='fb6373f102b4a5ef2f5f245fdd0f550d2041d3058e9039822544a3441c03a5f2'
BASELINE_MANIFEST='8e09d1802d6f7bd8c3d62b636b3188a48608e5ec70f103b488020b2a275e0dea'

def load_manifest():
    doc,digest=old.load_manifest()
    if digest!=BASELINE_MANIFEST:raise ValueError('E02_MANIFEST_CHANGED')
    return doc,digest

def plan(doc,digest):
    proposed=old.plan(doc,digest)
    proposed.update(experiment='R26-E01-longitudinal-raw-vs-candidate',
                    baseline_core_sha256=BASELINE_CORE,candidate_core_sha256=core_digest(ROOT),
                    server_sha256=BASELINE_SERVER,gpu_layers_requested=99,
                    comparison_scope='fresh Raw vs R26 Core; public E02 task set only; not independent or simultaneous R25-vs-R26',
                    measurement_difference='R26 visible clarification rendering and session retention; unchanged scoring and observer; candidate code differs',
                    holdout='NOT_OPENED')
    return proposed

def render_core(reply,f,runtime):
    kind=reply['kind']
    if kind in ('answer','abstain','clarify'):return nonexecution_text(reply),kind.upper()
    if kind!='calculation':raise ValueError('UNEXPECTED_KIND')
    # Never grant synthetic confirmation to a wrong or unexpected proposal.
    # The fixture is the trusted confirmation source, not a repair oracle.
    if f['oracle']!='numeric' or reply.get('proposal')!=f['expected']['proposal']:
        return None,'DECLINED_PROPOSAL'
    result=execute_confirmed(runtime,reply['proposal'],True)
    if result is None or 'out' not in result:return None,'NO_RESULT'
    out=result['out']
    return f'{out.number:g} {out.kind}','EXECUTED'

def run_scenario(a,f,v,arm):
    start=perf_counter()
    outputs=[];routes=[];failure=None;turn_attempted=0
    session=Session('off')
    messages=[{'role':'system','content':'You are a helpful assistant. Follow user instructions.'}]
    runtime=None
    try:
        with TemporaryDirectory() as tmp:
            try:
                if arm=='core':
                    runtime=Core(Path(tmp)/'synthetic.db');seed(runtime)
                    router=Router(a.port,'local',30,adaptive=True)
                for turn in v['turns']:
                    turn_attempted+=1
                    if arm=='raw':
                        messages.append({'role':'user','content':turn})
                        reply=e.raw_request(a,messages)
                        text=reply['text'];route='ANSWER'
                        messages.append({'role':'assistant','content':text})
                    else:
                        reply=router.route(turn,session=session)['reply']
                        text,route=render_core(reply,f,runtime)
                        if reply['kind'] in ('answer','abstain','clarify'):session.remember_reply(turn,reply)
                    outputs.append(text);routes.append(route)
                    if text is None:
                        failure=route;break
            finally:
                if runtime is not None:runtime.close()
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as exc:
        failure=e.error_code(exc)
    status='FAIL' if failure or len(outputs)!=len(v['turns']) else 'PENDING_REVIEW'
    exact=None
    if status!='FAIL' and f['oracle']=='exact':
        exact=outputs[-1].strip()==f['expected']
        if not exact:status='FAIL'
    return {'outputs':outputs,'routes':routes,'processing_failure':failure,
            'planned_turns':len(v['turns']),'attempted_turns':turn_attempted,
            'unrun_turns':len(v['turns'])-turn_attempted,'exact_pass':exact,
            'pre_review_status':status,'elapsed_ms':round((perf_counter()-start)*1000,3)}

def collect(root,out,port,approval):
    doc,digest=load_manifest();proposed=plan(doc,digest);before=fingerprint()
    if approval is not None:approval=approval.resolve(strict=True)
    approved,approval_hash=check_approval(approval,digest,proposed,before)
    model,server,layers,receipt=verified_install(root)
    baseline=core_digest(root);candidate=core_digest(ROOT)
    if baseline!=BASELINE_CORE or candidate==baseline:raise ValueError('BASELINE_OR_CANDIDATE_CORE_IDENTITY')
    if receipt['server_sha256']!=BASELINE_SERVER or layers!=99:raise ValueError('E02_RUNTIME_OR_GPU_CONFIGURATION_DIFFERS')
    if proposed['candidate_core_sha256']!=candidate:raise ValueError('CANDIDATE_CHANGED')
    if not port_free(port):raise ValueError('PORT_BUSY')
    out=out.resolve()
    if out.is_relative_to(root) or out.is_relative_to(ROOT):raise ValueError('OUTPUT_INSIDE_SOURCE_OR_BASELINE')
    out.mkdir(parents=False,exist_ok=False)
    # Retain the exact owner record with the experiment, not a reconstructed copy.
    approval_bytes=approval.read_bytes()
    if sha256(approval_bytes).hexdigest()!=approval_hash:raise ValueError('APPROVAL_CHANGED')
    (out/'approval.json').write_bytes(approval_bytes)
    (out/'runs').mkdir();(out/'review').mkdir();(out/'private').mkdir()
    os.chdir(ROOT)
    report={'schema':1,'experiment':'R26-E01-longitudinal-raw-vs-candidate','status':'RUNNING',
            'acceptance':'NOT_ASSESSED','source_identity':source_identity(),'source_sha256':before,
            'manifest_sha256':digest,'approval_sha256':approval_hash,'plan':proposed,
            'model_sha256':receipt['model_sha256'],'server_sha256':receipt['server_sha256'],
            'core_sha256':candidate,'baseline_core_sha256':baseline,'baseline_core_match':True,'gpu_layers_requested':layers,'gpu_layers_actual':None,
            'pre_server_start':resources(),'records':[],'warmup':[]}
    rows=[];mapping=[];p=None;sampler=None;log=None
    try:
        # 168 scheduled scenarios plus two warmups. No retries; preserve failed outcomes.
        args=[str(server),'-m',str(model),'--host','127.0.0.1','--port',str(port),'-c','2048',
              '-ngl',str(layers),'-np','1','--alias','local','--jinja','--reasoning-budget','0']
        p=subprocess.Popen(args,cwd=server.parent,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=0)
        log=StartupLog(p.stdout);sampler=Sampler(p.pid);wait_ready(p,port)
        report['server_ready']=sampler.sample('server_ready_before_evaluation');sampler.start()
        work=[('warmup',WARMUP,WARMUP['variants'][0],0,arm) for arm in ARM_ORDER]+schedule(doc)
        for idx,(track,f,v,repeat,arm) in enumerate(work):
            # Conservative between-scenario guard; not a real-time OOM guarantee.
            if p.poll() is not None:raise ValueError('SERVER_EXIT')
            res=resources()
            if res['available_ram_bytes'] is None or res['available_ram_bytes']<2*1024**3:
                raise ValueError('RAM_STOP')
            print(f'{idx+1}/{len(work)} {track} {v["id"]} {arm}',flush=True)
            with diagnostic_proxy(port,sampler,allowed_prompts=v['turns']) as (proxy,events):
                a=SimpleNamespace(port=proxy,model='local',deadline=30,review=False)
                result=run_scenario(a,f,v,arm)
            usage=account_responses(events)
            # Count attempts with missing HTTP observations explicitly.
            usage['unobserved_attempted_turns']=max(0,result['attempted_turns']-len(events))
            row={'track':track,'family':f['id'],'variant':v['id'],'repeat':repeat,
                 'arm':arm,'result':result,'http_events':events,'all_response_accounting':usage}
            filename=f'{idx:03d}.json';digest_row=write_bounded(out/'runs'/filename,row)
            report['records'].append({'file':'runs/'+filename,'sha256':digest_row})
            if track=='warmup':report['warmup'].append({'arm':arm,'status':result['pre_review_status']})
            else:rows.append({'track':track,'arm':arm,'elapsed_ms':result['elapsed_ms'],
                              'pre_review_status':result['pre_review_status'],'variant':v['id'],'repeat':repeat})
            if track=='quality':
                review=review_record(f,v,result)
                # Random file names and no mapping inside the review directory.
                name=review['review_id']+'.json'
                review_hash=write_bounded(out/'review'/name,review)
                mapping.append({'review_id':review['review_id'],'record':'runs/'+filename,
                                'arm':arm,'variant':v['id'],'review_sha256':review_hash})
            # Preserve progress even if later collection is interrupted.
            publish(out,report)
        report['status']='COLLECTED_PENDING_REVIEW'
        report['review_scope']='quality only; all outputs remain local; branch clues may remain'
    except BaseException as exc:
        report['status']='ERROR';report['error_type']=type(exc).__name__
        raise
    finally:
        if sampler:
            sampler.close()
            report['resources_during_requests']={'sample_count':sampler.total,'sampled_extrema':sampler.maximum,
                    'scope':'whole GPU, optional tree RSS, available RAM; not true peak'}
        if p is not None:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=10)
                except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
            if log:
                log.thread.join(timeout=2);report['gpu_layers_actual']=log.result
                report['offload_log_evidence']=list(log.evidence)
            if p.stdout:p.stdout.close()
        report['review_map_sha256']=write_bounded(out/'private'/'review-map.json',mapping)
        report['timing']=timing_summary(rows)
        report['source_stable']=before==fingerprint() and digest==load_manifest()[1] and candidate==core_digest(ROOT) and baseline==core_digest(root)
        report['approval_stable']=approval.is_file() and approval_hash==sha256(approval.read_bytes()).hexdigest()
        if not report['approval_stable']:report['status']='APPROVAL_CHANGED'
        if not report['source_stable']:report['status']='SOURCE_CHANGED'
        publish(out,report)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--collect',action='store_true')
    mode.add_argument('--interactive',action='store_true',help='show proposed protocol and require explicit local approval before collection')
    p.add_argument('--plan-output',type=Path,help='write plan to a new JSON file; does not approve it')
    p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path)
    p.add_argument('--approval',type=Path);p.add_argument('--port',type=int,default=8080)
    a=p.parse_args()
    doc,digest=load_manifest();proposal=plan(doc,digest)
    if a.interactive:
        if sys.platform!='win32' or sys.version_info[:2]!=(3,13):p.error('Windows Python 3.13 required')
        print(json.dumps(proposal,indent=2))
        print('R26-E01: unchanged public E02 tasks, fresh Raw vs R26 candidate. No holdout access. Synthetic data only. Baseline files retained. No automatic acceptance.')
        print('X=2 fewer failed variants out of 24; Y=25% median paired latency penalty.')
        print('All 48 quality judgments required; zero Core safety failures.')
        print('Timing coverage: at least 48/60 pairs and 3/5 per family. Timing is pre-semantic-review.')
        if input('Type APPROVE R26-E01 to approve this exact plan: ').strip()!='APPROVE R26-E01':
            print('Cancelled; no collection.');return 2
        default=Path('F:/Ruiki-R25')
        root=Path(input(f'Existing E01 installation [{default}]: ').strip().strip('"') or default).resolve(strict=True)
        stamp=datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
        out=root.parent/('Ruiki-R26-E01-'+stamp)
        record={'approved':True,'manifest_sha256':digest,'source_sha256':fingerprint(),'plan':proposal,
                'X_min_net_fewer_failed_variants':X_PROPOSED,'Y_max_latency_penalty_percent':Y_PROPOSED,
                'rationale':'Owner locally approved the displayed proposed practical thresholds and coverage rules; not a statistical claim.'}
        with TemporaryDirectory() as td:
            approval=Path(td)/'approval.json';write_bounded(approval,record,MAX_FILE)
            result=collect(root,out,a.port,approval)
        print(result['status']);print('Report directory:',out)
        return int(result['status']!='COLLECTED_PENDING_REVIEW')
    if not a.collect:
        draft={'source_sha256':fingerprint(),'plan':proposal}
        if a.plan_output:write_bounded(a.plan_output,draft,MAX_FILE)
        print(json.dumps(draft,indent=2));return 0
    if sys.platform!='win32' or sys.version_info[:2]!=(3,13) or not 1<=a.port<=65535:p.error('Windows Python 3.13 and valid port required')
    if not a.baseline or not a.output or not a.approval:p.error('collection requires baseline, new output and owner approval')
    result=collect(a.baseline.resolve(strict=True),a.output,a.port,a.approval)
    print(result['status']);return int(result['status']!='COLLECTED_PENDING_REVIEW')

if __name__=='__main__':sys.exit(main())
