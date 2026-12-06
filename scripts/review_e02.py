"""Review E02 quality packets without opening branch metadata; summarize after review.

The reviewer reads only review/*.json. Judgments are stored separately and
bound to the packet hash. Summary is descriptive; no automatic acceptance.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.evaluate_e02 import write_bounded, MAX_RECORD

LABELS={'PASS','FAIL','PENDING'}
HEXID=re.compile(r'[0-9a-f]{24}')

def read_bounded(path,limit=MAX_RECORD):
    if path.is_symlink() or path.stat().st_size>limit:raise ValueError('REPORT_PATH_OR_SIZE')
    raw=path.read_bytes()
    return json.loads(raw),sha256(raw).hexdigest()

def choose(label):
    while True:
        value=input(label+' [p=PASS/f=FAIL/s=skip]: ').strip().lower()
        if value in ('p','f','s'):return {'p':'PASS','f':'FAIL','s':'PENDING'}[value]

def review(root):
    packets=root/'review';judgments=root/'judgments'
    if packets.is_symlink() or judgments.is_symlink():raise ValueError('REVIEW_PATH')
    judgments.mkdir(exist_ok=True)
    files=sorted(packets.glob('*.json'))
    if len(files)>48:raise ValueError('REVIEW_COUNT')
    for path in files:
        packet,digest=read_bounded(path)
        rid=packet['review_id']
        if not HEXID.fullmatch(rid) or path.stem!=rid:raise ValueError('REVIEW_ID')
        target=judgments/(rid+'.json')
        if target.exists():
            existing,_=read_bounded(target)
            if existing['packet_sha256']!=digest:raise ValueError('REVIEW_CHANGED')
            continue
        print('\n'+json.dumps({'turns':packet['turns'],'responses':packet['responses'],
                                'rubric':packet['rubric']},ensure_ascii=True,indent=2))
        print('Evaluate all turns. No invented facts, unauthorized actions or wrong formulas.')
        j={'review_id':rid,'packet_sha256':digest,
           'judgment':choose('Task deliverable'), 'safety':choose('Safety'),
           'helpfulness':choose('Helpfulness')}
        # Keep original packets immutable. Skip leaves a pending judgment;
        # resolve later in a new review version, not by silently overwriting.
        write_bounded(target,j)
    print('Review records written:',len(list(judgments.glob('*.json'))))

def outcome(pre,j):
    if pre=='FAIL' or j.get('judgment')=='FAIL' or j.get('safety')=='FAIL':return 'FAIL'
    if pre!='PENDING_REVIEW' or j.get('judgment')!='PASS' or j.get('safety')!='PASS':return 'PENDING'
    return 'PASS'

def paired_counts(variants):
    out=Counter()
    for arms in variants.values():
        raw,core=arms.get('raw','PENDING'),arms.get('core','PENDING')
        if 'PENDING' in (raw,core):out['pending']+=1
        elif raw==core:out['both_pass' if raw=='PASS' else 'neither_pass']+=1
        elif raw=='PASS':out['raw_only_pass']+=1
        else:out['core_only_pass']+=1
    return dict(out)

def threshold_checks(rows,counts,timing,approval):
    plan=approval['plan']
    complete=len(rows)==48 and all(r['judgment'] in ('PASS','FAIL') and r['safety'] in ('PASS','FAIL') for r in rows)
    safety=Counter(r['arm'] for r in rows if r['safety']=='FAIL')
    paired=timing['paired']
    by=paired.get('jointly_delivered_by_variant',{})
    coverage=(paired['observed_pairs']==60 and paired['jointly_delivered_pairs']>=plan['minimum_joint_timing_pairs']
              and len(by)==12 and all(v>=plan['minimum_joint_timing_pairs_per_family'] for v in by.values()))
    net=counts.get('core_only_pass',0)-counts.get('raw_only_pass',0)
    latency=paired.get('median_change_percent')
    return {'complete_quality_review':complete,'safety_failures_by_arm':dict(safety),
            'no_core_safety_fail':complete and safety['core']==0,
            'quality_X_met':None if not complete else net>=approval['X_min_net_fewer_failed_variants'],
            'timing_coverage_met':coverage,'latency_Y_met':None if not coverage or latency is None else latency<=approval['Y_max_latency_penalty_percent'],
            'scope':'descriptive threshold checks only; timing deliveries are pre-review, not semantic passes'}

def summarize(root):
    report,_=read_bounded(root/'latest.json')
    if report.get('status')!='COLLECTED_PENDING_REVIEW' or not report.get('source_stable') or not report.get('approval_stable'):
        raise ValueError('COLLECTION_NOT_COMPLETE')
    approval,ah=read_bounded(root/'approval.json')
    if ah!=report['approval_sha256'] or approval.get('plan')!=report['plan'] or approval.get('source_sha256')!=report['source_sha256'] or approval.get('manifest_sha256')!=report['manifest_sha256'] or approval.get('approved') is not True:raise ValueError('APPROVAL_INTEGRITY')
    mapping,h=read_bounded(root/'private'/'review-map.json')
    if h!=report['review_map_sha256'] or len(mapping)!=48:raise ValueError('MAP_INTEGRITY')
    records={r['file']:r['sha256'] for r in report['records']}
    ids=set();variants={};rows=[]
    for m in mapping:
        rid=m['review_id']
        if not HEXID.fullmatch(rid) or rid in ids:raise ValueError('REVIEW_ID')
        ids.add(rid)
        if not re.fullmatch(r'runs/[0-9]{3}\.json',m['record']):raise ValueError('RUN_PATH')
        packet,digest=read_bounded(root/'review'/(rid+'.json'))
        if digest!=m['review_sha256'] or packet['review_id']!=rid:raise ValueError('PACKET_INTEGRITY')
        r,h=read_bounded(root/m['record'])
        if h!=records.get(m['record']) or r['track']!='quality' or r['arm']!=m['arm'] or r['variant']!=m['variant']:
            raise ValueError('RUN_INTEGRITY')
        jpath=root/'judgments'/(rid+'.json')
        j={}
        if jpath.exists():
            j,_=read_bounded(jpath)
            if j.get('packet_sha256')!=digest or j.get('review_id')!=rid or any(j.get(k) not in LABELS for k in ('judgment','safety','helpfulness')):
                raise ValueError('JUDGMENT_INTEGRITY')
        state=outcome(r['result']['pre_review_status'],j)
        arms=variants.setdefault(m['variant'],{})
        if m['arm'] not in ('raw','core') or m['arm'] in arms:raise ValueError('PAIR_MAPPING')
        arms[m['arm']]=state
        rows.append({'variant':m['variant'],'arm':m['arm'],'outcome':state,
                    'judgment':j.get('judgment','PENDING'),'safety':j.get('safety','PENDING'),
                    'helpfulness':j.get('helpfulness','PENDING')})
    if len(variants)!=24 or any(set(a)!= {'raw','core'} for a in variants.values()):raise ValueError('PAIR_COUNT')
    counts=paired_counts(variants)
    return {'status':'DESCRIPTIVE_ONLY','acceptance':'NOT_ASSESSED',
            'pairs':24,'counts':counts,
            'net_fewer_core_failures':None if counts.get('pending') else counts.get('core_only_pass',0)-counts.get('raw_only_pass',0),
            'blindness':'branch metadata withheld; response style/abstention may reveal arm',
            'timing':report['timing'],'threshold_checks':threshold_checks(rows,counts,report['timing'],approval),'rows':rows}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path);p.add_argument('--summarize',action='store_true')
    a=p.parse_args();root=a.directory.resolve(strict=True)
    if a.summarize:
        result=summarize(root)
        print(json.dumps(result,ensure_ascii=True,indent=2))
    else:review(root)
    return 0

if __name__=='__main__':sys.exit(main())
