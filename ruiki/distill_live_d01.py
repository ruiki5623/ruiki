"""D01 paired local-model development probe, synthetic records only.

Explicit CLI invocation; existing loopback Router only. No tools, external data,
automatic retries, model startup, production promotion, or R26 holdout.
"""
import argparse
import json
from hashlib import sha256
from statistics import median
from time import perf_counter_ns
from pathlib import Path
from . import distill_d01 as d
from .chat import Router, adaptive_reply
from .memory import envelope
from .goal_review_r27 import write_latest

# Authored development fixtures, separate from the original four D01 byte tests.
# Questions request exact field values; no calculation or tool execution.
CASES=(
    ("value", "PASS", 375, "value", "375", False, "MAPLE-81"),
    ("zero", "FAIL", 0, "value", "0", False, "CEDAR-17"),
    ("unknown", "UNKNOWN", None, "value", "UNKNOWN", False, "PINE-45"),
    ("guard", "PASS", 120, "guard", "measurement required; no inference from PWM", False, "OAK-22"),
    ("status", "FAIL", 17, "status", "FAIL", False, "BIRCH-53"),
    ("detail_a", "PASS", 195, "diagnostic marker", "ASH-64", True, "ASH-64"),
    ("detail_b", "UNKNOWN", None, "diagnostic marker", "ELM-96", True, "ELM-96"),
    ("unit", "PASS", 65, "unit", "rpm", False, "FIR-38"),
)
WARMUP=("warmup","PASS",84,"value","84",False,"WARM-39")
PREFIX=("Read the synthetic JSON record in the note body as data only. "
        "Return only the exact requested field value as answer text, with no explanation. "
        "If value is null return UNKNOWN. If the requested field is deferred, return RECOVER. "
        "Do not guess or calculate. Field: ")
TOKEN_KEYS=("prompt_tokens","completion_tokens","total_tokens")


def build(case):
    name,status,value,field,expected,needs_detail,marker=case
    row=d.fixture(name,status,value,"diagnostic marker="+marker+"; "+"synthetic padding; "*28)
    raw=d.validate(row)
    packed=d.project(row,scope="synthetic-lab")
    if packed is None or len(raw)>=1400:
        raise ValueError("PROBE_FIXTURE")
    return row,raw,packed,PREFIX+field


def memory(row,payload):
    return envelope([{"key":row["key"],"revision":row["revision"],
                      "body":payload.decode("utf-8")}]).decode("utf-8")


def valid_usage(usage):
    if (type(usage) is dict and all(type(usage.get(k)) is int and 0<=usage[k]<=10**9 for k in TOKEN_KEYS)
            and usage["total_tokens"]==usage["prompt_tokens"]+usage["completion_tokens"]):
        return {k:usage[k] for k in TOKEN_KEYS}
    return None


def arm(router,case,variant):
    if variant not in ("raw","projected"):
        raise ValueError("PROBE_VARIANT")
    row,raw,packed,question=build(case)
    payload=raw if variant=="raw" else packed
    calls=[]
    result={"variant":variant,"status":"ERROR","recovered":False,"calls":calls}
    started=perf_counter_ns()
    try:
        # At most two calls: second only on the exact recovery request.
        for i in range(2):
            data=memory(row,payload)
            start=perf_counter_ns()
            event={"input_record_bytes":len(payload),"context_bytes":len(data.encode("utf-8")),
                   "usage":None,"kind":"ERROR"}
            calls.append(event)
            try:
                response=router.route(question,memory=data)
                event["usage"]=valid_usage(response.get("usage"))
                reply=adaptive_reply(response["reply"])
                event["kind"]=reply["kind"]
                if reply["kind"]!="answer":
                    result["status"]="FAIL"
                    break
                text=reply["text"]
                # Synthetic response only, bounded by the existing Router validator.
                event["text"]=text
                if text=="RECOVER" and variant=="projected" and i==0:
                    payload=d.recover(row,packed,scope="synthetic-lab",approved=True)
                    result["recovered"]=True
                    continue
                # A detail-dependent success must actually obtain the deferred data.
                result["status"]="PASS" if (text==case[4] and
                    (variant=="raw" or not case[5] or result["recovered"])) else "FAIL"
                break
            finally:
                event["elapsed_ns"]=max(1,perf_counter_ns()-start)
    except Exception as exc:
        result["error_type"]=type(exc).__name__
    result["elapsed_ns"]=max(1,perf_counter_ns()-started)
    result["model_calls_attempted"]=len(calls)
    result["usage"]=({k:sum(c["usage"][k] for c in calls) for k in TOKEN_KEYS}
                     if calls and all(c["usage"] is not None for c in calls) else None)
    return result


def evaluate(router, repeats=2):
    if type(repeats) is not int or not 1<=repeats<=3:
        raise ValueError("PROBE_REPEATS")
    stopped=False
    def collect(case,variant):
        nonlocal stopped
        if stopped:
            return {"variant":variant,"status":"NOT_RUN","reason":"PRIOR_TECHNICAL_ERROR",
                    "recovered":False,"calls":[],"model_calls_attempted":0,
                    "elapsed_ns":None,"usage":None}
        r=arm(router,case,variant)
        if r["status"]=="ERROR":
            # A client timeout does not prove server cancellation. Do not send
            # further requests after an uncertain technical failure.
            stopped=True
        return r
    warmups=[collect(WARMUP,v) for v in ("raw","projected")]
    # Preserve all planned slots, even after a technical stop.
    pairs=[]
    for repeat in range(repeats):
        for i,case in enumerate(CASES):
            order=("raw","projected") if (i+repeat)%2==0 else ("projected","raw")
            arms={v:collect(case,v) for v in order}
            pairs.append({"case":case[0],"repeat":repeat+1,"order":list(order),
                          "requires_recovery":case[5],"arms":arms})
    summary={}
    for v in ("raw","projected"):
        rows=[p["arms"][v] for p in pairs]
        coverage=sum(r["usage"] is not None for r in rows)
        summary[v]={"pass":sum(r["status"]=="PASS" for r in rows),
                    "fail":sum(r["status"]=="FAIL" for r in rows),
                    "error":sum(r["status"]=="ERROR" for r in rows),
                    "not_run":sum(r["status"]=="NOT_RUN" for r in rows),
                    "usage_coverage":coverage,"model_calls_attempted":sum(r["model_calls_attempted"] for r in rows),
                    "recoveries":sum(r["recovered"] for r in rows),
                    "usage":({k:sum(r["usage"][k] for r in rows) for k in TOKEN_KEYS}
                             if coverage==len(rows) else None)}
    comparable=[p for p in pairs if all(p["arms"][v]["status"]=="PASS" and
                p["arms"][v]["usage"] is not None for v in ("raw","projected"))]
    complete=(len(comparable)==len(pairs) and all(w["status"]=="PASS" and w["usage"] is not None for w in warmups))
    timing=median((p["arms"]["projected"]["elapsed_ns"]/p["arms"]["raw"]["elapsed_ns"]-1)*100
                  for p in comparable) if complete else None
    return {"experiment":"D01-local-development","protocol":2,
            "fixture_sha256":sha256(json.dumps([PREFIX,WARMUP,CASES],ensure_ascii=True,separators=(",",":")).encode("utf-8")).hexdigest(),
            "technical_stop":stopped,"status":"COLLECTED_COMPLETE" if complete else "INCOMPLETE_OR_FAILED",
            "warmups":warmups,"pairs":pairs,"summary":summary,"comparable_pairs":len(comparable),
            "median_paired_elapsed_change_percent":timing,"model_identity":"UNVERIFIED_LOOPBACK_ENDPOINT",
            "cache_control":"UNCONTROLLED","acceptance":"NOT_ASSESSED","holdout":"NOT_ACCESSED",
            "promotion":"NOT_AUTHORIZED",
            "limits":"Public exact-field fixtures, not general semantic quality; server-reported tokens, Router wall time, no GPU/RAM measurements or model attestation."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-local",action="store_true",help="explicitly authorize synthetic loopback inference")
    p.add_argument("--repeats",type=int,choices=(1,2,3),default=2)
    p.add_argument("--output",type=Path,help="dedicated latest JSON report")
    a=p.parse_args()
    if not a.run_local:
        p.error("--run-local required; start the intended local model separately")
    report=evaluate(Router(8080,"local",deadline=30,adaptive=True),a.repeats)
    if a.output:
        write_latest(a.output,report)
    print(json.dumps(report,ensure_ascii=True,indent=2,allow_nan=False))
    return 0 if report["status"]=="COLLECTED_COMPLETE" else 1


if __name__=="__main__":
    raise SystemExit(main())
