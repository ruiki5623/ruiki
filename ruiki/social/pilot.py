"""SL-02/03 local synthetic pilot. A/B is not a training export.

One fresh private run directory per trial, one approved SL-01 source pair,
one loopback inference, explicit human A/B/tie decision. No auto-training.
"""
import argparse
from contextlib import closing
import json
from pathlib import Path
import secrets

from ruiki.social_learning import Lab, text as validate_sl01_text
from .evidence import EvidenceStore
from .paths import guarded, create_bytes
from .provenance import Ledger, make_provenance
from .quality_gate import Reviewer, approve, auto_check, pii_reasons
from .schema import Message, PreferencePair, Status, sha256_text, canonical_json
from .teachers.base import TeacherRequest, PolicyError
from .teachers.budget import Budget
from .teachers.local import LocalTeacher

SYSTEM = (
    "Bạn là Ruiki. Trả lời như một người đồng nghiệp IT bằng tiếng Việt tự nhiên. "
    "Giữ cách xưng hô theo ngữ cảnh; trả lời trực tiếp, ngắn khi phù hợp. "
    "Không tự giới thiệu lại, không kết thúc bằng câu hỏi hỗ trợ theo khuôn mẫu. "
    "Không bịa tình trạng, thông tin, việc đã làm hoặc khả năng truy cập."
)
VERSION = "sl03-local-pilot-v1"

def source_pair(root, candidate):
    # Read from the real SL-01 DB API; no modification of SL-01 files or rows.
    with closing(Lab(root)) as lab:
        row = lab.show(candidate)
        source = lab.db.execute("SELECT kind,active FROM sources WHERE id=?", (row["source"],)).fetchone()
        if not source or not source["active"] or source["kind"] != "synthetic":
            raise PolicyError("active synthetic SL-01 source required")
        if row["status"] != "approved" or row["origin"] != "authorized_source_pair":
            raise PolicyError("human-reviewed observed pair required; drafts are excluded")
        user = validate_sl01_text(row["user_text"])
        observed = validate_sl01_text(row["assistant_text"])
        if pii_reasons(user) or pii_reasons(observed):
            raise PolicyError("privacy review required")
        return {"id":row["id"],"source":row["source"],"session":row["session"],
                "user":user,"observed":observed,"skill":row["skill"]}

def generate(lab_root, candidate, run_root, teacher, *, approved=False, key=None):
    if approved is not True:
        raise PolicyError("explicit local-context approval required")
    if not teacher.is_local:
        raise PolicyError("local teachers only")
    row = source_pair(lab_root,candidate)
    root=guarded(run_root)
    root.mkdir(parents=True, exist_ok=False)
    ev=EvidenceStore(root/"evidence",key)
    ledger=Ledger(root/"ledger.jsonl")
    req=TeacherRequest(messages=[{"role":"system","content":SYSTEM},{"role":"user","content":row["user"]}],
                       sampling={"temperature":0.55,"enable_thinking":False}, max_tokens=256,
                       timeout_s=60, data_origin="synthetic", purpose="analyze")
    ledger.append({"type":"teacher_started","source":row["source"],"observation_id":row["id"],
                   "teacher_id":teacher.teacher_id,"prompt_version":VERSION})
    try:
        response=Budget().guarded(teacher,req)
    except Exception as exc:
        ledger.append({"type":"teacher_failed","error_type":type(exc).__name__})
        raise
    prov=make_provenance(source_id=row["source"],teacher_id=teacher.teacher_id,model=teacher.model,
                         prompt_version=VERSION,sampling=req.sampling,cost_usd=response.cost_usd,
                         raw_text=response.text,conversation_id=row["source"]+"/"+row["session"])
    # Random A/B positions; no assumption that the teacher produces the better answer.
    answers=[("observed",row["observed"]),("teacher",response.text)]
    if secrets.randbelow(2):
        answers.reverse()
    record={"prompt":req.messages,"A":answers[0][1],"B":answers[1][1],
            "mapping":{"A":answers[0][0],"B":answers[1][0]},
            "provenance":prov,"observation_id":row["id"],"skill":row["skill"],
            "usage":response.usage,"latency_s":response.latency_s,
            "source_digest":sha256_text(canonical_json(row))}
    # Do not persist or expose PII flagged text, even encrypted; retain only a hash.
    reasons=pii_reasons(response.text)
    if reasons:
        ledger.append({"type":"candidate_blocked","raw_sha256":prov["raw_sha256"],"reason":"privacy"})
        return {"status":"blocked"}
    pair=PreferencePair([Message("user",row["user"])],answers[0][1],answers[1][1],[row["skill"]],prov)
    gate=auto_check(pair)
    ledger.append({"type":"teacher_call","raw_sha256":prov["raw_sha256"],"cost_usd":0.0,
                   "latency_s":response.latency_s})
    if not gate.passed:
        ledger.append({"type":"candidate_blocked","reason":"quality_gate"})
        return {"status":"blocked"}
    record_id=sha256_text(canonical_json(record))[:32]
    ev.put(record_id,record)
    create_bytes(root/"index.json",canonical_json({"id":record_id}).encode())
    ledger.append({"type":"pending_human","id":record_id})
    return {"status":"pending_human","id":record_id}

def read_run(root,key=None):
    root=guarded(root)
    ledger=Ledger(root/"ledger.jsonl")
    if not ledger.verify():
        raise PolicyError("ledger verification failed")
    index=json.loads(guarded(root/"index.json").read_text(encoding="utf-8"))
    ev=EvidenceStore(root/"evidence",key)
    record=ev.get(index["id"])
    if sha256_text(canonical_json(record))[:32]!=index["id"]:
        raise PolicyError("evidence identity mismatch")
    return root, ledger, ev, index["id"], record

def show(root,key=None):
    _,_,_,rid,r=read_run(root,key)
    return {"id":rid,"prompt":r["prompt"][-1]["content"],"A":r["A"],"B":r["B"],
            "instruction":"Choose A, B or tie; no answer is automatically preferred."}

def review(root, lab_root, choice, reason, *, confirmed=False,key=None):
    if confirmed is not True or choice not in ("A","B","tie") or not reason.strip() or len(reason)>500 or pii_reasons(reason):
        raise PolicyError("explicit human review, valid choice and reason required")
    root,ledger,ev,rid,r=read_run(root,key)
    current=source_pair(lab_root,r["observation_id"])
    if sha256_text(canonical_json(current))!=r["source_digest"]:
        raise PolicyError("source changed or revoked")
    reviewer=Reviewer.from_os_account()
    if reviewer.reviewer_id == r["provenance"]["teacher_id"]:
        raise PolicyError("teacher cannot approve")
    decision={"id":rid,"choice":choice,"reason":reason,"reviewer":reviewer.reviewer_id}
    if choice!="tie":
        other="B" if choice=="A" else "A"
        pair=PreferencePair([Message("user",current["user"])],r[choice],r[other],[r["skill"]],
                            {**r["provenance"],"chosen_origin":r["mapping"][choice],
                             "rejected_origin":r["mapping"][other]})
        if not auto_check(pair).passed:
            raise PolicyError("quality check failed")
        approve(pair,reviewer, frozenset({r["provenance"]["teacher_id"]}))
        decision["pair"]=pair.to_dict()
    # Fixed ID and create-only encryption prevent duplicate or changed approval.
    review_id=sha256_text("review:"+rid)[:32]
    ev.put(review_id,decision)
    ledger.append({"type":"human_review","id":rid,"reviewer":reviewer.reviewer_id,"decision":choice})
    return {"status":"reviewed" if choice!="tie" else "tie","id":rid,
            "training_export":False}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    gen=sub.add_parser("generate")
    gen.add_argument("--lab",required=True);gen.add_argument("--candidate",required=True);gen.add_argument("--run",required=True)
    gen.add_argument("--port",type=int,default=8080);gen.add_argument("--model",default="local")
    gen.add_argument("--approve-local-context",action="store_true")
    show_p=sub.add_parser("show");show_p.add_argument("--run",required=True)
    rev=sub.add_parser("review");rev.add_argument("--run",required=True);rev.add_argument("--lab",required=True)
    rev.add_argument("--choice",choices=("A","B","tie"),required=True);rev.add_argument("--reason",required=True)
    rev.add_argument("--confirm-human-review",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.command=="generate":
            result=generate(a.lab,a.candidate,a.run,LocalTeacher("local-pilot",f"http://127.0.0.1:{a.port}",a.model),approved=a.approve_local_context)
        elif a.command=="show":
            result=show(a.run)
        else:
            result=review(a.run,a.lab,a.choice,a.reason,confirmed=a.confirm_human_review)
    except Exception as e:
        # Avoid leaking raw context, credentials or vendor error data to stdout.
        print(json.dumps({"status":"blocked","error":type(e).__name__}))
        return 1
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
