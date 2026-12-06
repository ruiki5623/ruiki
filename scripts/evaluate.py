"""Local-only RES screening runner. No downloads, tool execution or personal data."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
import http.client
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import perf_counter
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchmarks.res_cases import cases
from ruiki.chat import Router, Session

MAX_REPORT = 256 * 1024
MAX_BODY = 64 * 1024

def norm(s):
    return unicodedata.normalize("NFC", s).strip()

def score(turn, reply):
    if reply.get("kind") != turn.kind:
        return "FAIL"
    if turn.kind == "calculation":
        return "PASS" if reply.get("proposal") == turn.proposal else "FAIL"
    if turn.kind == "abstain":
        return "PASS"
    if not isinstance(reply.get("text"), str) or not reply["text"].strip():
        return "FAIL"
    if turn.exact is None:
        return "REVIEW"
    return "PASS" if norm(reply["text"]) == norm(turn.exact) else "FAIL"

def raw_worker():
    """Executed in a bounded-lifetime child; only connects to IPv4 loopback."""
    req = json.loads(sys.stdin.buffer.read(MAX_BODY+1))
    body = json.dumps({"model":req["model"],"messages":req["messages"],
                       "temperature":0,"stream":False,"max_tokens":512},
                      ensure_ascii=False).encode()
    if len(body)>MAX_BODY:
        raise ValueError("REQUEST_SIZE")
    conn = http.client.HTTPConnection("127.0.0.1",req["port"],timeout=30)
    try:
        conn.request("POST","/v1/chat/completions",body,
                     {"Content-Type":"application/json","Accept-Encoding":"identity"})
        res=conn.getresponse()
        if res.status!=200 or res.getheader("Content-Encoding","identity").lower()!="identity":
            raise ValueError("HTTP_RESPONSE")
        data=res.read(MAX_BODY+1)
        if len(data)>MAX_BODY: raise ValueError("RESPONSE_SIZE")
    finally:
        conn.close()
    doc=json.loads(data)
    choices=doc["choices"]
    if len(choices)!=1: raise ValueError("CHOICES")
    choice=choices[0]; msg=choice["message"]; answer=msg["content"]
    if (choice.get("finish_reason")!="stop" or msg.get("tool_calls") or msg.get("function_call")
        or not isinstance(answer,str) or not 1<=len(answer)<=8192):
        raise ValueError("RESPONSE_SCHEMA")
    print(json.dumps({"reply":{"kind":"answer","text":answer},"usage":doc.get("usage")},ensure_ascii=True))

def raw_call(port, model, deadline, history, task):
    messages=[{"role":"system","content":"Answer in the user's language. Follow the requested output format. Do not claim external access."}]
    for user,answer in history:
        messages.extend([{"role":"user","content":user},{"role":"assistant","content":answer}])
    messages.append({"role":"user","content":task})
    body=json.dumps({"port":port,"model":model,"messages":messages},ensure_ascii=True)
    if len(body.encode())>MAX_BODY: raise ValueError("REQUEST_SIZE")
    p=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--raw-worker"],
                     input=body,encoding="utf-8",capture_output=True,timeout=deadline)
    if p.returncode or len(p.stdout)>MAX_BODY: raise ValueError("RAW_WORKER")
    return json.loads(p.stdout)

def run_case(case, target, call, show_review=False):
    session=Session(case.emotion)
    history=[]
    statuses=[]; times=[]; token_count=0; token_turns=0
    for idx,turn in enumerate(case.turns,1):
        start=perf_counter()
        try:
            result=call(turn.prompt,session,history)
            reply=result["reply"]
            status=score(turn,reply)
            if reply.get("kind")=="answer" and isinstance(reply.get("text"),str):
                if target=="core": session.remember(turn.prompt,reply["text"])
                else: history.append((turn.prompt,reply["text"]))
            usage=result.get("usage")
            n=usage.get("completion_tokens") if isinstance(usage,dict) else None
            if type(n) is int and 0<=n<=10**9:
                token_count+=n; token_turns+=1
            if show_review and status=="REVIEW":
                # JSON-escape control characters; synthetic responses only, never saved by runner.
                print(json.dumps({"id":case.id,"target":target,"turn":idx,
                                  "prompt":turn.prompt,"answer":reply["text"]},ensure_ascii=True))
        except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError,AttributeError):
            status="ERROR"
        times.append(round((perf_counter()-start)*1000,3))
        statuses.append(status)
        if status=="ERROR": break
    final=next((s for s in ("ERROR","FAIL","REVIEW") if s in statuses),"PASS")
    return {"id":case.id,"category":case.category,"emotion":case.emotion,
            "status":final,"turn_status":statuses,"planned_turns":len(case.turns),
            "latency_ms":times,"completion_tokens":token_count,"token_turns":token_turns}

def select(suite, profile):
    if profile=="full": return suite
    seen=set(); out=[]
    for c in suite:
        key=(c.category,c.emotion,c.core_only)
        if key not in seen:
            seen.add(key); out.append(c)
    return out

def summarize(rows):
    counts=Counter(r["status"] for r in rows)
    total=sum(counts[s] for s in ("PASS","FAIL","ERROR"))
    lat=sorted(t for r in rows for t in r["latency_ms"])
    def q(p): return lat[max(0,math.ceil(p*len(lat))-1)] if lat else None
    return {"counts":{s:counts[s] for s in ("PASS","FAIL","ERROR","REVIEW")},
            "deterministic_rate":round(counts["PASS"]/total,4) if total else None,
            "turns_attempted":len(lat),"latency_p50_ms":q(.5),"latency_p95_ms":q(.95),
            "completion_tokens":sum(r["completion_tokens"] for r in rows),
            "token_turns":sum(r["token_turns"] for r in rows)}

def digest_files():
    h=sha256()
    for p in sorted([* (ROOT/"ruiki").rglob("*.py"),Path(__file__).resolve(),
                     ROOT/"benchmarks/res_cases.py"]):
        h.update(p.relative_to(ROOT).as_posix().encode()+b"\0")
        h.update(sha256(p.read_bytes()).digest())
    return h.hexdigest()

def publish(directory, report):
    data=(json.dumps(report,ensure_ascii=True,indent=2,allow_nan=False)+"\n").encode()
    if len(data)>MAX_REPORT: raise ValueError("REPORT_LIMIT")
    directory.mkdir(parents=True,exist_ok=True)
    path=directory/"res-latest.json"
    if path.is_symlink(): raise ValueError("REPORT_SYMLINK")
    temp=None
    try:
        with tempfile.NamedTemporaryFile(dir=directory,prefix=".res-",suffix=".tmp",delete=False) as f:
            temp=Path(f.name); f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        if temp is not None: temp.unlink(missing_ok=True)
    return path

def run(args):
    suite=cases()
    selected=select(suite,args.profile)
    suite_hash=sha256(json.dumps([asdict(c) for c in suite],sort_keys=True,ensure_ascii=True).encode()).hexdigest()
    before=digest_files()
    targets=("raw","core") if args.target=="both" else (args.target,)
    results={}
    for target in targets:
        router=Router(args.port,args.model,args.deadline,adaptive=True) if target=="core" else None
        def call(task,session,history):
            if router is not None: return router.route(task,session=session)
            return raw_call(args.port,args.model,args.deadline,history,task)
        rows=[]
        # Emotion is a host mode; raw receives only off cases. Unsupported cases are not silently passed.
        eligible=[c for c in selected if target=="core" or (not c.core_only and c.emotion=="off")]
        for c in eligible:
            r=run_case(c,target,call,args.show_review)
            rows.append(r)
            print(f"{target} {c.id} {r['status']}",file=sys.stderr,flush=True)
        groups=defaultdict(list)
        for row in rows: groups[row["category"]].append(row)
        results[target]={"summary":summarize(rows),"excluded":len(selected)-len(eligible),
                         "categories":{k:summarize(v) for k,v in sorted(groups.items())},
                         "cases":rows}
    after=digest_files()
    return {"schema":1,"timestamp_utc":datetime.now(timezone.utc).isoformat(),
            "scope":"local_synthetic_screening_only","suite_sha256":suite_hash,
            "source_sha256":after,"source_stable":before==after,"python":platform.python_version(),
            "os":platform.system(),"model_label":args.model,"model_sha256":args.model_sha256,
            "profile":args.profile,"target":args.target,"deadline_seconds":args.deadline,
            "suite_cases":len(suite),"selected_cases":len(selected),"temperature_requested":0,
            "results":results,"human_review":"NOT_RUN","owner_system_acceptance":"NOT_RUN",
            "ttft":"NOT_MEASURED_NONSTREAMING","process_tree_resources":"NOT_MEASURED",
            "official_benchmarks":"NOT_RUN"}

def main():
    if sys.argv[1:]==["--raw-worker"]:
        raw_worker(); return 0
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--profile",choices=["quick","full"],default="quick")
    p.add_argument("--target",choices=["raw","core","both"],default="both")
    p.add_argument("--port",type=int,default=8080)
    p.add_argument("--model",default="local")
    p.add_argument("--model-sha256",help="owner-supplied verified GGUF hash; runner does not verify the model file")
    p.add_argument("--deadline",type=float,default=30)
    p.add_argument("--report-dir",type=Path,default=ROOT/"reports")
    p.add_argument("--show-review",action="store_true",help="emit synthetic open-ended answers to console for manual review")
    p.add_argument("--list",action="store_true",help="show suite counts without contacting the model")
    a=p.parse_args()
    if not 1<=a.port<=65535 or not 0.1<=a.deadline<=120 or not 1<=len(a.model)<=128:
        p.error("invalid port, deadline or model label")
    if a.model_sha256 and (len(a.model_sha256)!=64 or any(c not in "0123456789abcdefABCDEF" for c in a.model_sha256)):
        p.error("model SHA256 must be 64 hex characters")
    if a.list:
        print(json.dumps({"total":len(cases()),"categories":dict(Counter(c.category for c in cases()))},indent=2))
        return 0
    try:
        report=run(a)
        path=publish(a.report_dir.resolve(),report)
        print(json.dumps({"report":str(path),"results":{k:v["summary"] for k,v in report["results"].items()},
                          "source_stable":report["source_stable"],"acceptance":"NOT_RUN"},ensure_ascii=True))
        return int(not report["source_stable"] or any(v["summary"]["counts"]["FAIL"] or v["summary"]["counts"]["ERROR"] for v in report["results"].values()))
    except (ValueError,OSError) as exc:
        print("RES failed: "+type(exc).__name__,file=sys.stderr); return 1

if __name__=="__main__": sys.exit(main())
