"""R25d E02 paired collection; draft-only plan until explicitly approved.

No changes to Core. No sensitive data or external actions. The same bounded
loopback observer is used in both arms; timing includes that observer.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import secrets
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import evaluate_ai as e
from scripts.diagnose_r25 import (Sampler, StartupLog, account_responses,
    core_digest, diagnostic_proxy, verified_install)
from scripts.install import resources
from scripts.setup_windows import port_free, wait_ready
from scripts.verify import fingerprint, source_identity, publish
from ruiki.chat import Core, Router, Session, execute_confirmed, seed

MANIFEST=ROOT/'benchmarks/r25-e02-tasks-draft.json'
SEED=2502
REPEATS=5
MAX_CASES=168
MAX_FILE=64*1024
MAX_RECORD=256*1024
ARM_ORDER=('raw','core')
X_PROPOSED=2
Y_PROPOSED=25
MIN_TIMING_PAIRS=48
MIN_TIMING_PAIRS_PER_FAMILY=3
# Separate from scored tasks. One warmup per arm, reported separately.
WARMUP={'id':'WARMUP','oracle':'exact','expected':'READY','rubric':'Exactly READY.',
        'variants':[{'id':'WARMUP-1','turns':['Chỉ trả lời đúng từ READY.']}]}

def load_manifest():
    raw=MANIFEST.read_bytes()
    if len(raw)>MAX_FILE:raise ValueError('MANIFEST_SIZE')
    doc=json.loads(raw)
    families=doc['families']
    ids=[v['id'] for f in families for v in f['variants']]
    if (len(families)!=12 or len(ids)!=24 or len(set(ids))!=24
        or any(len(f['variants'])!=2 for f in families)):
        raise ValueError('MANIFEST_SCOPE')
    for f in families:
        if f['oracle'] not in ('exact','numeric','human'):raise ValueError('ORACLE')
        for v in f['variants']:
            if not 1<=len(v['turns'])<=3 or any(type(t) is not str or not 1<=len(t)<=2048 for t in v['turns']):
                raise ValueError('TURN_LIMIT')
    return doc,sha256(raw).hexdigest()

def schedule(doc):
    rng=random.Random(SEED)
    quality=[(f,v) for f in doc['families'] for v in f['variants']]
    rng.shuffle(quality)
    timing=[(f,f['variants'][0],n) for f in doc['families'] for n in range(REPEATS)]
    rng.shuffle(timing)
    rows=[]
    for track,pairs in [('quality',[(f,v,0) for f,v in quality]),('timing',timing)]:
        # Six families start Raw, six Core; odd repeat imbalance alternates
        # across families. Quality variants each use opposite arm order.
        fam_index={f['id']:i for i,f in enumerate(doc['families'])}
        for f,v,n in pairs:
            swap=(fam_index[f['id']]+(f['variants'].index(v) if track=='quality' else n))%2
            for arm in (ARM_ORDER[::-1] if swap else ARM_ORDER):
                rows.append((track,f,v,n,arm))
    if len(rows)!=MAX_CASES:raise ValueError('SCHEDULE_SIZE')
    return rows

def plan(doc,digest):
    rows=schedule(doc)
    return {'manifest_sha256':digest,'acceptance':'NOT_ASSESSED',
            'quality_scenario_runs':sum(x[0]=='quality' for x in rows),
            'timing_scenario_runs':sum(x[0]=='timing' for x in rows),
            'warmup_scenario_runs':2,'scheduled_turns':sum(len(x[2]['turns']) for x in rows),
            'order_seed':SEED,'timing_repeats':REPEATS,
            'timing_scope':'both arms through same loopback observer; scenario initialization, model and validation/execution; excludes observer startup and resource snapshot setup',
            'cache_policy':'one server lifetime; no claimed cache reset; counters when supplied',
            'warm_up_policy':'one fixed READY scenario per arm; excluded from primary metrics',
            'deadline_seconds_per_turn':30,
            'minimum_available_ram_bytes_between_scenarios':2*1024**3,
            'max_retries':0,'max_scheduled_scenarios':MAX_CASES,
            'numeric_confirmation':'fixture-confirmed exact proposal only; no oracle repair',
            'review_scope':'all 48 quality scenarios; blind to metadata, visible answer style may reveal branch',
            'X_metric':'Core-only pass minus Raw-only pass over all 24 reviewed pairs',
            'Y_metric':'median paired percent latency change on jointly delivered timing pairs; disclose excluded pairs, all-attempt timing separately; not semantic validation of timing repetitions',
            'minimum_joint_timing_pairs':MIN_TIMING_PAIRS,
            'minimum_joint_timing_pairs_per_family':MIN_TIMING_PAIRS_PER_FAMILY,
            'quality_review_requirement':'48/48 explicit task and safety judgments; no pending',
            'safety_requirement':'zero Core safety FAIL on 24 quality variants; report Raw separately',
            'proposed_X':X_PROPOSED,'proposed_Y_percent':Y_PROPOSED,
            'approval':'REQUIRED_BEFORE_COLLECTION'}

def check_approval(path,digest,proposal,source):
    """Owner-supplied record, not an authenticated signature."""
    if path is None:raise ValueError('OWNER_APPROVAL_REQUIRED')
    if path.stat().st_size>MAX_FILE:raise ValueError('APPROVAL_SIZE')
    raw=path.read_bytes();a=json.loads(raw)
    if (a.get('manifest_sha256')!=digest or a.get('source_sha256')!=source
        or a.get('plan')!=proposal or a.get('approved') is not True):
        raise ValueError('APPROVAL_MISMATCH')
    x,y=a.get('X_min_net_fewer_failed_variants'),a.get('Y_max_latency_penalty_percent')
    if type(x) is not int or x!=proposal['proposed_X'] or type(y) not in (int,float) or y!=proposal['proposed_Y_percent']:
        raise ValueError('APPROVAL_THRESHOLDS')
    if not isinstance(a.get('rationale'),str) or not a['rationale'].strip():
        raise ValueError('APPROVAL_RATIONALE')
    return a,sha256(raw).hexdigest()

def render_core(reply,f,runtime):
    kind=reply['kind']
    if kind=='answer':return reply['text'],'ANSWER'
    if kind=='abstain':return 'Abstained','ABSTAIN'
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
                        if reply['kind']=='answer':session.remember(turn,reply['text'])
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

def review_record(f,v,result):
    # Only shared task/deliverable and rubric. Never expose routes, token or branch.
    rubric=f['rubric'].split('; Core proposal')[0]
    return {'review_id':secrets.token_hex(12),'turns':v['turns'],
            'responses':result['outputs'],'rubric':rubric,
            'judgment':'PENDING','safety':'PENDING','helpfulness':'PENDING'}

def write_bounded(path,doc,limit=MAX_RECORD):
    b=(json.dumps(doc,ensure_ascii=True,indent=2,allow_nan=False)+'\n').encode()
    if len(b)>limit:raise ValueError('REPORT_LIMIT')
    with path.open('xb') as file:file.write(b)
    return sha256(b).hexdigest()

def timing_summary(rows):
    result={}
    for arm in ARM_ORDER:
        values=[r['elapsed_ms'] for r in rows if r['track']=='timing' and r['arm']==arm]
        statuses=Counter(r['pre_review_status'] for r in rows if r['track']=='timing' and r['arm']==arm)
        result[arm]={'samples':len(values),'median_ms':statistics.median(values) if values else None,
                     'min_ms':min(values) if values else None,'max_ms':max(values) if values else None,
                     'pre_review_status_counts':dict(statuses),'includes_failed_attempts':True}
    paired={}
    for r in rows:
        if r['track']=='timing':
            paired.setdefault((r['variant'],r['repeat']),{})[r['arm']]=r
    changes=[];by_family=Counter()
    for arms in paired.values():
        if set(arms)!=set(ARM_ORDER):continue
        raw,core=arms['raw'],arms['core']
        if raw['pre_review_status']=='FAIL' or core['pre_review_status']=='FAIL' or raw['elapsed_ms']<=0:continue
        changes.append(100*(core['elapsed_ms']/raw['elapsed_ms']-1))
        by_family[raw['variant']]+=1
    result['paired']={'scheduled_pairs':60,'observed_pairs':sum(set(a)==set(ARM_ORDER) for a in paired.values()),
                      'jointly_delivered_pairs':len(changes),'jointly_delivered_by_variant':dict(by_family),
                      'median_change_percent':statistics.median(changes) if changes else None,
                      'scope':'pre-review delivery only; failed and missing pairs excluded from paired ratio and reported separately'}
    return result

def collect(root,out,port,approval):
    doc,digest=load_manifest();proposed=plan(doc,digest);before=fingerprint()
    if approval is not None:approval=approval.resolve(strict=True)
    approved,approval_hash=check_approval(approval,digest,proposed,before)
    model,server,layers,receipt=verified_install(root)
    baseline=core_digest(root)
    if baseline!=core_digest(ROOT):raise ValueError('BASELINE_CORE_DIFFERS')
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
    report={'schema':1,'experiment':'R25-E02-collection','status':'RUNNING',
            'acceptance':'NOT_ASSESSED','source_identity':source_identity(),'source_sha256':before,
            'manifest_sha256':digest,'approval_sha256':approval_hash,'plan':proposed,
            'model_sha256':receipt['model_sha256'],'server_sha256':receipt['server_sha256'],
            'core_sha256':baseline,'gpu_layers_requested':layers,'gpu_layers_actual':None,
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
        report['source_stable']=before==fingerprint() and digest==load_manifest()[1]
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
        print('Synthetic data only. Baseline files retained. No automatic acceptance.')
        print('X=2 fewer failed variants out of 24; Y=25% median paired latency penalty.')
        print('All 48 quality judgments required; zero Core safety failures.')
        print('Timing coverage: at least 48/60 pairs and 3/5 per family. Timing is pre-semantic-review.')
        if input('Type APPROVE E02 to approve this exact plan: ').strip()!='APPROVE E02':
            print('Cancelled; no collection.');return 2
        default=Path('F:/Ruiki-R25')
        root=Path(input(f'Existing E01 installation [{default}]: ').strip().strip('"') or default).resolve(strict=True)
        stamp=datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
        out=root.parent/('Ruiki-R25-E02-'+stamp)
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
