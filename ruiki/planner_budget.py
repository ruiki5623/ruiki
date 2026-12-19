"""Bounded GUI planner subprocess; no model/server lifecycle authority."""
from dataclasses import asdict
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
from threading import Lock
from time import monotonic
from .adapter import strict_json
from .personal import bounded
from .conductor_r27 import route, enforce_configuration
from .workflow import PlanProposal, compile_plan, MAX_PLAN, model_proposal

ROOT=Path(__file__).resolve().parents[1]
DEADLINE_SECONDS=25
MAX_WORKER_OUTPUT=32768
_GATE=Lock()


@contextmanager
def model_slot():
    """Shared nonblocking gate for R27 GUI model requests only."""
    if not _GATE.acquire(blocking=False):
        raise ValueError("PLANNER_BUSY")
    try:
        yield
    finally:
        _GATE.release()


def bounded_proposal(task, *, worker=None):
    """One outstanding planner worker per GUI process. Hard client wait bound.
    Timeout kills only this child; server-side cancellation is NOT guaranteed.
    Does not govern separate CLI/GUI processes or the existing model server.
    """
    task=bounded(task,2048)
    profile,_=route(task)
    started=monotonic()
    with model_slot():
        try:
            args=[sys.executable,"-B","-m","ruiki.planner_budget"]
            if worker is None:
                result=subprocess.run(args,cwd=ROOT,input=task.encode("utf-8"),
                                      stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                      timeout=DEADLINE_SECONDS,check=False,shell=False)
            else:
                result=worker(args,task.encode("utf-8"),DEADLINE_SECONDS,ROOT)
        except subprocess.TimeoutExpired:
            raise ValueError("PLANNER_DEADLINE") from None
        if result.returncode!=0:
            raise ValueError("PLANNER_WORKER_FAILED")
        if not 1<=len(result.stdout)<=MAX_WORKER_OUTPUT:
            raise ValueError("PLANNER_WORKER_OUTPUT")
        doc=strict_json(result.stdout)
        if type(doc) is not dict or set(doc)!={"text","route","elapsed_seconds","model_requests","usage"}:
            raise ValueError("PLANNER_WORKER_SCHEMA")
        if doc["route"]!="local_model" or type(doc["model_requests"]) is not int or doc["model_requests"]!=1:
            raise ValueError("PLANNER_WORKER_SCHEMA")
        text=bounded(doc["text"],MAX_PLAN)
        enforce_configuration(profile,compile_plan(text))
        usage=doc["usage"]
        if usage is not None and (type(usage) is not dict or not set(usage)<=
            {"prompt_tokens","completion_tokens","total_tokens"} or any(type(v) is not int or not 0<=v<=10**9 for v in usage.values())):
            raise ValueError("PLANNER_WORKER_SCHEMA")
        return PlanProposal(text,"local_model",max(0.0,monotonic()-started),1,usage)



def main():
    try:
        data=sys.stdin.buffer.read(2049)
        task=bounded(data.decode("utf-8"),2048)
        result=model_proposal(task)
        sys.stdout.buffer.write(json.dumps(asdict(result),ensure_ascii=True,allow_nan=False).encode("ascii"))
        return 0
    except Exception:
        # No task text, model output, credentials or traceback in diagnostics.
        return 1


if __name__=="__main__":
    raise SystemExit(main())
