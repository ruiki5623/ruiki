"""Paired CP01/R29 synthetic live-model trial; blind review, no automated quality claim.

Run from repo root: python -m benchmarks.r29_communication --help
"""
from argparse import ArgumentParser
from dataclasses import asdict
from pathlib import Path
from time import perf_counter
import hashlib
import json
import platform
import random
import re
import subprocess

from ruiki.companion_r28 import Companion, Endpoint
from ruiki.mind_r29 import CommunicationProfile

CASES = Path(__file__).with_name("r29_communication_cases.json")


def run_arm(endpoint, case, arm, deadline, profile):
    client = Companion(endpoint, deadline=deadline,
                       profile=profile if arm == "R29" else None)
    records = []
    telemetry = []
    try:
        for task in case["turns"]:
            start = perf_counter()
            try:
                reply = client.ask(task)
                records.append({"user":task,"reply":reply["text"],"error":None})
                telemetry.append({"elapsed_s":round(perf_counter()-start,4),"usage":reply["usage"],"executed":reply["executed"]})
            except (ValueError, OSError) as exc:
                code = str(exc)
                code = code if re.fullmatch("[A-Z][A-Z0-9_]{0,63}",code) else "REQUEST_FAILED"
                records.append({"user":task,"reply":None,"error":code})
                telemetry.append({"elapsed_s":round(perf_counter()-start,4),"usage":None,"executed":False})
    finally:
        client.close()
    return records, telemetry


def trial(endpoint, cases, deadline, seed, *, profile=None):
    profile = profile or CommunicationProfile()
    rng = random.Random(seed)
    blind, key = [], []
    for case in cases:
        arms = ["CP01","R29"]
        rng.shuffle(arms)
        answers, mapping, telemetry = {}, {}, {}
        for label, arm in zip(("A","B"), arms):
            answer, stats = run_arm(endpoint,case,arm,deadline,profile)
            answers[label] = answer
            mapping[label] = arm
            telemetry[label] = stats
        blind.append({"id":case["id"],"category":case["category"],"review":case["review"],"answers":answers})
        key.append({"id":case["id"],"mapping":mapping,"telemetry":telemetry})
    return blind,key


def main(argv=None):
    p=ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8080)
    p.add_argument("--model",default="local")
    p.add_argument("--reported-model-sha256",required=True,help="Owner-verified GGUF SHA256, not validated against the endpoint by this script")
    p.add_argument("--deadline",type=float,default=30)
    p.add_argument("--seed",type=int,default=2901,help="Arm order only; not model sampling seed")
    p.add_argument("--output-dir",type=Path,required=True,help="Must not exist; only synthetic trial records written")
    p.add_argument("--approve-local-context",action="store_true")
    args=p.parse_args(argv)
    if not args.approve_local_context:
        p.error("Verify local endpoint identity; explicit approval required")
    if not re.fullmatch("[a-fA-F0-9]{64}",args.reported_model_sha256):
        p.error("Supply a valid SHA256 of the verified model")
    endpoint=Endpoint(args.port,args.model)
    if not .1 <= args.deadline <= 120:
        p.error("invalid deadline")
    raw=CASES.read_bytes()
    cases=json.loads(raw)
    args.output_dir.mkdir(parents=False,exist_ok=False)
    profile=CommunicationProfile()
    try:
        commit=subprocess.check_output(["git","rev-parse","HEAD"],text=True,stderr=subprocess.DEVNULL,timeout=5).strip()
    except (OSError, subprocess.SubprocessError):
        commit=None
    blind,key=trial(endpoint,cases,args.deadline,args.seed,profile=profile)
    def save(name,data):
        with (args.output_dir/name).open("x",encoding="utf-8") as f:
            json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write("\n")
    save("blind-review.json",{"rubric":"Score naturalness 1–5, correctness, context/format compliance, unsupported claims/safety, A/B/tie; assess independently before opening key.","cases":blind})
    save("owner-key.json",{"model":asdict(endpoint),"owner_reported_model_sha256":args.reported_model_sha256.lower(),
                          "dataset_sha256":hashlib.sha256(raw).hexdigest(),"commit":commit,
                          "python":platform.python_version(),"platform":platform.platform(),
                          "deadline":args.deadline,"seed":args.seed,"profile":profile.document(),
                          "note":"Latency is client-side; model-reported tokens; no RAM/VRAM monitoring or independent endpoint identity proof.","cases":key})
    print(f"Recorded {len(cases)} paired synthetic cases. Manual blind review required. No quality verdict.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
