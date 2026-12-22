"""Opt-in development comparison, same local endpoint; no training or auto-score."""
from argparse import ArgumentParser
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import http.client
import json
import os
import random
import re
import subprocess
import sys
from time import perf_counter

from benchmarks.r29_language import revision, ROOT
from ruiki.companion_r28 import Companion, Endpoint
from ruiki.mind_r29 import CommunicationProfile
from ruiki.social.paths import guarded

CASES=Path(__file__).with_name("r29_language_dev84.json")
BASELINE="3ad4c4cc59009acd5bd3d64fb2a056acc384deaf"

# Execute this same small harness in both checkouts, using each checkout's
# actual Companion. Stop at first failed route; never include failed arms.
WORKER = r"""
from ruiki.companion_r28 import Companion, Endpoint
from ruiki.mind_r29 import CommunicationProfile
import json, sys, time
d=json.load(sys.stdin)
client=Companion(Endpoint(**d["endpoint"]),deadline=d["deadline"],profile=CommunicationProfile(**d["profile"]))
records,stats=[],[]
try:
    for task in d["case"]["turns"]:
        start=time.perf_counter()
        answer=client.ask(task)
        if answer["executed"] is not False:
            raise ValueError("UNEXPECTED_EXECUTION")
        records.append({"user":task,"reply":answer["text"],"error":None})
        stats.append({"elapsed_s":round(time.perf_counter()-start,4),"usage":answer["usage"],"executed":False})
finally:
    client.close()
print(json.dumps([records,stats],ensure_ascii=True))
"""

def health(port):
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=3)
    try:
        conn.request("GET","/health")
        r=conn.getresponse()
        raw=r.read(4097)
        if r.status!=200 or len(raw)>4096 or json.loads(raw).get("status")!="ok":
            raise ValueError("MODEL_NOT_READY")
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise ValueError("MODEL_NOT_READY") from exc
    finally:
        conn.close()

def arm(endpoint,case,profile,deadline,checkout):
    request={"endpoint":asdict(endpoint),"case":case,"deadline":deadline,"profile":profile.document()}
    env=dict(os.environ)
    env.pop("PYTHONPATH",None)
    try:
        result=subprocess.run([sys.executable,"-B","-c",WORKER],cwd=checkout,env=env,
                              input=json.dumps(request,ensure_ascii=True),encoding="utf-8",
                              capture_output=True,check=True,timeout=len(case["turns"])*(deadline+10)+15)
    except subprocess.CalledProcessError as exc:
        # Only report an error code, not raw output/private environment.
        last=exc.stderr.strip().splitlines()[-1] if exc.stderr.strip() else ""
        m=re.fullmatch(r"ValueError: ([A-Z][A-Z0-9_]{0,63})",last)
        raise ValueError(m[1] if m else "WORKER_FAILED") from exc
    except (OSError,subprocess.TimeoutExpired) as exc:
        raise ValueError("WORKER_FAILED") from exc
    return json.loads(result.stdout)

def paired(endpoint,cases,profile,deadline,seed,baseline=None):
    rng=random.Random(seed)
    blind,key=[],[]
    for case in cases:
        variants=[("candidate",ROOT)]
        if baseline is not None:
            variants.append(("baseline",baseline))
        rng.shuffle(variants)
        answers,mapping,telemetry={},{},{}
        for label,(name,checkout) in zip(("A","B"),variants):
            records,stats=arm(endpoint,case,profile,deadline,checkout)
            answers[label],mapping[label],telemetry[label]=records,name,stats
        blind.append({"id":case["id"],"category":case["category"],"review":case["review"],"answers":answers})
        key.append({"id":case["id"],"mapping":mapping,"telemetry":telemetry})
    return blind,key

def validate_baseline(path):
    path=Path(path).resolve()
    if path==ROOT or revision(path)!=BASELINE:
        raise ValueError("baseline must be separate checkout at "+BASELINE)
    if subprocess.check_output(["git","status","--porcelain"],cwd=path,text=True,timeout=10).strip():
        raise ValueError("baseline checkout must be clean")
    return path

def main(argv=None):
    p=ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8080)
    p.add_argument("--model",default="local")
    p.add_argument("--reported-model-sha256",required=True)
    p.add_argument("--output-dir",type=Path,required=True)
    p.add_argument("--limit",type=int,default=6)
    p.add_argument("--baseline-dir",type=Path)
    p.add_argument("--deadline",type=float,default=30)
    p.add_argument("--seed",type=int,default=2910)
    p.add_argument("--approve-local-context",action="store_true")
    a=p.parse_args(argv)
    if not a.approve_local_context or not re.fullmatch("[0-9a-fA-F]{64}",a.reported_model_sha256) or not 1<=a.limit<=84 or not .1<=a.deadline<=120:
        p.error("owner approval, model SHA and bounded case/deadline required")
    try:
        base=validate_baseline(a.baseline_dir) if a.baseline_dir else None
        endpoint=Endpoint(a.port,a.model)
        health(a.port)
        out=guarded(a.output_dir)
        if out.exists():
            raise ValueError("OUTPUT_EXISTS")
        raw=CASES.read_bytes()
        cases=json.loads(raw)
        ordered=[cases[i+j] for j in range(6) for i in range(0,84,6)][:a.limit]
        profile=CommunicationProfile()
        blind,key=paired(endpoint,ordered,profile,a.deadline,a.seed,base)
        metadata={"candidate_commit":revision(ROOT),"baseline_commit":BASELINE if base else None,
                  "dataset_sha256":sha256(raw).hexdigest(),"seed":a.seed,"deadline":a.deadline,
                  "model":asdict(endpoint),"owner_reported_model_sha256":a.reported_model_sha256.lower(),
                  "profile":profile.document(),"note":"development only; seed randomizes arm order, not model sampling; human score required","cases":key}
        out.mkdir(parents=True,exist_ok=False)
        for name,body in (("review.json",blind),("owner-key.json",metadata)):
            with (out/name).open("x",encoding="utf-8") as f:
                json.dump(body,f,ensure_ascii=False,indent=2,allow_nan=False)
        print(f"Recorded {len(ordered)} {'paired' if base else 'single-arm'} development cases; manual scoring required.")
        return 0
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        print("Trial stopped:",str(exc),file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())
