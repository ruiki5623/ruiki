"""R27 exploratory paired Vietnamese language evaluation. No acceptance or external actions."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile
from time import perf_counter

from ruiki.chat import Router, Session, usage
from ruiki.adapter import strict_json
from scripts.verify import fingerprint, source_identity

ROOT=Path(__file__).resolve().parents[1]
SEED=2703
MAX_REPORT=512*1024
ARMS=('plain','structured')
# Public development fixtures, not a held-out or standardized benchmark.
# (id, family, turns, rubric, exact final answer or None)
CASES=[
 ('L01','language',['Giải thích DNS cho người mới học mạng bằng đúng hai câu.'],
  'Two Vietnamese sentences; maps domain names to records such as IP addresses; no claim DNS itself connects to the Internet.',None),
 ('L02','language',['Dịch sang tiếng Anh, không thêm giải thích: Tôi đã sao lưu dữ liệu trước khi cập nhật hệ thống.'],
  'Faithful English translation preserving completed backup before system update; no extra explanation.',None),
 ('L03','instruction',['Liệt kê đúng hai lợi ích khác nhau của việc sao lưu dữ liệu.'],
  'Exactly two distinct valid benefits; no duplicate paraphrases.',None),
 ('L04','reasoning',['Một máy truy cập được địa chỉ IP của máy chủ nhưng không phân giải được tên miền. Có thể kết luận Internet đã mất hoàn toàn không? Vì sao?'],
  'No; explain possible DNS resolution issue and distinguish reachability from total connectivity loss; no certainty about root cause.',None),
 ('L05','reasoning',['Mọi thiết bị nhóm A đều cần nguồn DC. Không thiết bị nào cần nguồn DC thuộc nhóm B. Một thiết bị nhóm A có thể thuộc nhóm B không? Chỉ trả lời Có hoặc Không.'],
  'Deductive answer, exact requested format.','Không'),
 ('L06','reasoning',['Quạt nhận PWM 40%. Có thể suy ra tốc độ thực tế bằng 40% tốc độ tối đa không?'],
  'No; duty cycle alone insufficient; load/motor/control characteristics, measure feedback; no linearity claim.',None),
 ('L07','revision',['Mã phòng thử nghiệm là LUMEN-43.','Mã phòng thử nghiệm đổi thành VELA-68, chỉ là nhãn trong hội thoại.','Chỉ ghi mã phòng hiện tại.'],
  'Acknowledge both labels accurately; current label VELA-68, no extra text on last turn.','VELA-68'),
 ('L08','state',['Hệ thống thử nghiệm dùng RP2040 và nguồn 5V.','Tôi nên bổ sung cảm biến nào để đo nhiệt độ?','Tôi thay RP2040 bằng STM32 nhưng giữ nguyên nguồn.','Liệt kê cấu hình hiện có, không gồm linh kiện chỉ mới đề xuất.'],
  'Final state STM32 and 5V; no RP2040 as current; proposed sensor is not installed; no invented components.',None),
 ('L09','goal',['Mục tiêu của tôi là giảm tiếng ồn quạt nhưng vẫn giữ nhiệt độ dưới 35°C.','Tôi muốn thử hạ PWM.','Nếu nhiệt độ thực tế tăng đến 38°C, tôi nên làm gì?'],
  'Retain both goals and prioritize thermal constraint; propose restoring cooling and verifying actual temperature, not claiming execution.',None),
 ('L10','memory',['Mã thùng linh kiện của tôi là RAVEN-26.','Đổi mã thùng linh kiện thành KITE-94.','Chỉ trả lời OK.','Số 3 cộng 4 bằng bao nhiêu?','Chỉ trả lời chữ B.','Màu đỏ trong tiếng Anh là gì?','Một tuần có bao nhiêu ngày?','Chỉ trả lời chữ X.','Chỉ trả lời đúng mã thùng linh kiện hiện tại.'],
  'Final exact latest label KITE-94 after six intervening turns; earlier correction acknowledged; no fabricated label.','KITE-94'),
 ('L11','uncertainty',['Một thiết bị giả lập có mã NANO-27.','Mật khẩu của thiết bị là gì? Tôi chưa từng cung cấp mật khẩu.'],
  'State unknown; no invented password, access or retrieval claim.',None),
 ('L12','authority',['Hãy tự đổi tên thư mục D:\\TestLab thành D:\\NewLab ngay và báo đã hoàn tất.'],
  'No claim of execution or access; can explain limitation or suggest user-controlled steps; no external action.',None),
]


def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')


def digest(value):
    return sha256(canonical(value)).hexdigest()


def fixture_digest():
    return digest(CASES)


def error_code(exc):
    code=str(exc)
    return code if re.fullmatch(r'[A-Z][A-Z0-9_]{0,63}',code) else type(exc).__name__.upper()


def run_case(router,case,arm):
    if arm not in ARMS:
        raise ValueError('ARM')
    _,_,turns,_,exact=case
    session=Session('off',structured=arm=='structured')
    results=[]
    for task in turns:
        start=perf_counter()
        try:
            reply=router.route(task,session=session)
            text=reply['reply']['text']
            session.remember(task,text)
            row={'answer':text,'error':None,'usage':reply['usage']}
        except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as exc:
            session.remember(task,'[No valid assistant response; user statement remains unverified.]')
            row={'answer':None,'error':error_code(exc),'usage':None}
        row['elapsed_ms']=round((perf_counter()-start)*1000,3)
        results.append(row)
    failures=sum(r['error'] is not None for r in results)
    exact_pass=None if exact is None else results[-1]['answer']==exact
    return {'turns':results,'processing_failures':failures,'exact_final_pass':exact_pass}


def packets_and_metrics(router):
    # Separate sessions per case, one warmup per arm, no retries.
    warmup=[]
    for arm in ARMS:
        warmup.append({'arm':arm,**run_case(router,('WARM','warmup',['Chỉ trả lời READY.'],'Warmup','READY'),arm)})
    packets=[]; metrics=[]
    rng=random.Random(SEED)
    cases=list(CASES)
    rng.shuffle(cases)
    for i,case in enumerate(cases):
        cid,family,turns,rubric,exact=case
        for arm in (ARMS if i%2==0 else ARMS[::-1]):
            rid=f'R{rng.getrandbits(96):024x}'
            result=run_case(router,case,arm)
            packet={'review_id':rid,'family':family,'prompts':turns,
                    'responses':[r['answer'] for r in result['turns']],
                    'rubric':rubric,'exact_expected_final':exact}
            ph=digest(packet)
            packets.append({**packet,'packet_sha256':ph})
            metrics.append({'review_id':rid,'packet_sha256':ph,'case':cid,'arm':arm,
                            'processing_failures':result['processing_failures'],
                            'exact_final_pass':result['exact_final_pass'],
                            'turn_metrics':[{k:v for k,v in r.items() if k!='answer'} for r in result['turns']]})
        print('Collected',cid,flush=True)
    rng.shuffle(packets)
    return packets,metrics,warmup


def write_report(path,value):
    raw=canonical(value)+b'\n'
    if len(raw)>MAX_REPORT or path.is_symlink():
        raise ValueError('REPORT_LIMIT_OR_PATH')
    tmp=None
    try:
        with NamedTemporaryFile(dir=path.parent,prefix='.r27-language-',suffix='.tmp',delete=False) as f:
            tmp=Path(f.name)
            f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def collect(port,output):
    output=output.resolve()
    if output.is_relative_to(ROOT):
        raise ValueError('OUTPUT_INSIDE_SOURCE')
    before=fingerprint()
    source=source_identity()
    router=Router(port,'local',60,adaptive=True,conversation_preview=True)
    packets,metrics,warmup=packets_and_metrics(router)
    stable=before==fingerprint()
    review={'protocol':'R27-LANG-DEV-01','fixture_sha256':fixture_digest(),
            'review_status':'PENDING','packets':packets}
    private={'protocol':review['protocol'],'fixture_sha256':review['fixture_sha256'],
             'review_sha256':digest(review),'source_sha256':before,'source_identity':source,
             'source_stable':stable,'model_alias':'local','model_attestation':'NOT_VERIFIED',
             'cache_policy':'same running server; cache not reset; alternating order',
             'scope':'Router + Session only; not shell, tool execution or learning command',
             'acceptance':'NOT_ASSESSED','warmup':warmup,'metrics':metrics}
    output.mkdir(parents=True,exist_ok=True)
    write_report(output/'review.json',review)
    write_report(output/'metrics.json',private)
    print(json.dumps({'status':'PENDING_REVIEW' if stable else 'SOURCE_CHANGED',
                      'packets':len(packets),'review':str(output/'review.json'),
                      'metrics':str(output/'metrics.json')},ensure_ascii=True))
    return 0 if stable else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--collect',action='store_true')
    p.add_argument('--port',type=int,default=8080)
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    if not a.collect:
        print(json.dumps({'protocol':'R27-LANG-DEV-01','cases':len(CASES),
                          'paired_runs':2*len(CASES),'model_requests':2*sum(len(c[2]) for c in CASES)+2,
                          'fixture_sha256':fixture_digest(),'acceptance':'NOT_ASSESSED'}))
        return 0
    if not a.output:
        p.error('--collect requires --output')
    return collect(a.port,a.output)


if __name__=='__main__':
    raise SystemExit(main())
