"""R27 small bounded task planner; proposed commands never execute implicitly."""
from dataclasses import dataclass
import http.client
import json
import math
import os
from pathlib import Path
import re
import stat
import sqlite3
from time import monotonic
from uuid import uuid4
from .adapter import strict_json, MAX_REQUEST, MAX_RESPONSE
from .desktop import parse_command
from .personal import bounded, key_name, Library, current_note, search_notes
from .conductor_r27 import route, enforce, enforce_configuration, prompt as profile_prompt

MAX_STEPS = 6
MAX_RECOVERIES = 2
MAX_PLAN = 4096
MAX_ENTRIES = 10000
MAX_HITS = 50
MAX_SCAN_SECONDS = 3.0


@dataclass(frozen=True)
class Step:
    kind: str
    value: str


def compile_plan(text):
    bounded(text, MAX_PLAN)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not 1 <= len(lines) <= MAX_STEPS:
        raise ValueError("PLAN_STEP_LIMIT")
    steps = []
    for line in lines:
        match = re.fullmatch(r"(?:tìm file|/find-file)\s+(.+)", line, re.I)
        if match:
            steps.append(Step("files", bounded(match[1], 256)))
            continue
        match = re.fullmatch(r"(?:đọc ghi chú|/note)\s+(.+)", line, re.I)
        if match:
            steps.append(Step("note", key_name(match[1])))
            continue
        match = re.fullmatch(r"(?:tìm ghi chú|/notes)\s+(.+)", line, re.I)
        if match:
            steps.append(Step("notes", bounded(match[1], 512)))
            continue
        match = re.fullmatch(r"(?:tra wikipedia|/wiki)\s+(.+)", line, re.I)
        if match:
            steps.append(Step("wiki", bounded(match[1], 512)))
            continue
        match = re.fullmatch(r"(?:tìm video|/videos)\s+(.+)", line, re.I)
        if match:
            steps.append(Step("videos", bounded(match[1], 512)))
            continue
        kind, value = parse_command(line)
        steps.append(Step(kind, value))
    return tuple(steps)


class PlanRun:
    """Sequential immutable plan, fail-stop, explicitly resumed one step at a time."""
    def __init__(self, text, *, profile="general", proposal_route="manual"):
        if proposal_route not in ("manual", "deterministic", "local_model"):
            raise ValueError("PLAN_ROUTE")
        self.steps = compile_plan(text)
        self.text = text
        self._binding = (profile, proposal_route, text, self.steps)
        self.check_binding()
        self.cursor = 0
        self.state = "READY"
        self.outcomes = []
        self.pins = ()
        self._trial_binding = None
        self.run_id = uuid4().hex
        self.variant = 'baseline'
        self.failure_code = None
        self.recovered = set()
        self.attempt_log = []
        self.started = None
        self.elapsed_seconds = 0.0

    @property
    def profile(self):
        return self._binding[0]

    @property
    def proposal_route(self):
        return self._binding[1]

    @classmethod
    def from_task(cls, text):
        # Unprefixed manual plans retain their existing 4096-character limit.
        bounded(text, MAX_PLAN)
        profile, request = route(text.strip()) if text.lstrip().startswith("@") else ("general", text)
        return cls(request, profile=profile)

    @classmethod
    def from_proposal(cls, proposal, profile):
        if not isinstance(proposal, PlanProposal) or proposal.route not in ("deterministic", "local_model"):
            raise ValueError("PLAN_ROUTE")
        return cls(proposal.text, profile=profile, proposal_route=proposal.route)

    def check_binding(self):
        profile, source, text, steps = self._binding
        if self.text != text or type(self.steps) is not tuple or self.steps != steps:
            raise ValueError("PLAN_CHANGED")
        if source == "local_model":
            enforce_configuration(profile, steps)
        else:
            enforce(profile, steps)

    def begin(self):
        if self.state != "READY" or not 0 <= self.cursor < len(self.steps):
            raise ValueError("PLAN_NOT_READY")
        self.check_binding()
        if len(self.attempt_log) >= len(self.steps) + MAX_RECOVERIES:
            raise ValueError("PLAN_ATTEMPT_BUDGET")
        self.state = "RUNNING"
        self.started = monotonic()
        return self.steps[self.cursor]

    def finish(self, success, summary, *, failure_code=None):
        if self.state != "RUNNING" or type(success) is not bool:
            raise ValueError("PLAN_NOT_RUNNING")
        elapsed = max(0.0, monotonic() - self.started)
        self.elapsed_seconds += elapsed
        self.started = None
        self.failure_code = None if success else failure_code
        self.outcomes.append((self.cursor, success, str(summary)[:512]))
        self.attempt_log.append((self.cursor, self.steps[self.cursor].kind, success, self.failure_code, elapsed))
        if success:
            self.cursor += 1
            self.state = "DONE" if self.cursor == len(self.steps) else "READY"
        else:
            self.state = "STOPPED"

    def recovery_advice(self):
        if self.state!="STOPPED" or self.cursor>=len(self.steps) or self.cursor in self.recovered or len(self.recovered)>=MAX_RECOVERIES:
            return None
        if not self.outcomes or self.outcomes[-1][0]!=self.cursor or self.outcomes[-1][1] is not False:
            return None
        from .recovery import advice
        return advice(self.steps[self.cursor].kind,self.failure_code)

    def recover(self, *, approved=False):
        if approved is not True or self.recovery_advice() is None:
            raise ValueError("RECOVERY_DENIED")
        self.recovered.add(self.cursor)
        self.failure_code=None
        self.state="READY"

    def pause(self):
        """Pause only between steps; never imply cancellation of an external action."""
        if self.state != "READY":
            raise ValueError("PLAN_NOT_READY")
        self.check_binding()
        self.state = "PAUSED"

    def resume(self, *, approved=False):
        if self.state != "PAUSED" or approved is not True:
            raise ValueError("RESUME_DENIED")
        self.check_binding()
        self.state = "READY"

    def stop(self):
        if self.state == "DONE":
            return  # A completed run is terminal; do not erase its outcome.
        if self.state not in ("READY", "PAUSED", "STOPPED"):
            raise ValueError("PLAN_BUSY")
        self.failure_code=None
        self.state = "STOPPED"

    def check_history(self):
        """Validate bounded completed/failed attempt history, not semantic truth."""
        self.check_binding()
        if (self.state not in ("DONE","STOPPED") or self.started is not None
                or type(self.cursor) is not int or not 0<=self.cursor<=len(self.steps)
                or type(self.attempt_log) is not list or type(self.outcomes) is not list
                or len(self.attempt_log)!=len(self.outcomes)
                or len(self.attempt_log)>len(self.steps)+MAX_RECOVERIES
                or type(self.recovered) is not set or len(self.recovered)>MAX_RECOVERIES
                or any(type(i) is not int or not 0<=i<len(self.steps) for i in self.recovered)):
            raise ValueError("RUN_HISTORY")
        cursor=0
        failed=set()
        retried=set()
        total=0.0
        for attempt,outcome in zip(self.attempt_log,self.outcomes):
            if (type(attempt) is not tuple or len(attempt)!=5 or type(outcome) is not tuple
                    or len(outcome)!=3):
                raise ValueError("RUN_HISTORY")
            index,kind,ok,code,elapsed=attempt
            if (type(index) is not int or index!=cursor or cursor>=len(self.steps)
                    or kind!=self.steps[cursor].kind or type(ok) is not bool
                    or type(outcome[0]) is not int or outcome[0]!=index or outcome[1] is not ok
                    or type(outcome[2]) is not str or len(outcome[2])>512
                    or (ok and code is not None) or (code is not None and type(code) is not str)
                    or type(elapsed) not in (int,float) or not math.isfinite(elapsed) or elapsed<0):
                raise ValueError("RUN_HISTORY")
            if index in failed:
                if index not in self.recovered or index in retried:
                    raise ValueError("RUN_HISTORY")
                retried.add(index)
            if ok:
                cursor+=1
            else:
                failed.add(index)
            total+=elapsed
        if (cursor!=self.cursor or (self.state=="DONE")!=(cursor==len(self.steps))
                or not retried<=self.recovered<=failed
                or any(i!=cursor for i in self.recovered-retried)
                or type(self.elapsed_seconds) not in (int,float)
                or not math.isfinite(self.elapsed_seconds)
                or not math.isclose(total,self.elapsed_seconds,rel_tol=1e-12,abs_tol=1e-12)):
            raise ValueError("RUN_HISTORY")

    def progress(self):
        """Bounded session-only metadata; not a claim of semantic goal success."""
        return {"state": self.state, "steps": len(self.steps), "completed": self.cursor,
                "attempts": len(self.attempt_log), "recoveries": len(self.recovered),
                "max_attempts": len(self.steps) + MAX_RECOVERIES,
                "last_failure": self.failure_code}


def _reparse(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info,"st_file_attributes",0) & 1024)


def find_files(root, query, *, max_entries=MAX_ENTRIES, max_seconds=MAX_SCAN_SECONDS):
    """Name-only search, explicit root, no traversal of known links/junctions."""
    bounded(query,256)
    if not 1 <= max_entries <= MAX_ENTRIES or not 0 < max_seconds <= MAX_SCAN_SECONDS:
        raise ValueError("SCAN_BUDGET")
    root = Path(root)
    info = root.lstat()
    if _reparse(info) or not stat.S_ISDIR(info.st_mode):
        raise ValueError("DIRECTORY_REQUIRED")
    root = root.resolve(strict=True)
    queue = [root]
    hits = []
    scanned = errors = metadata_checks = 0
    needle = query.casefold()
    limited = False
    deadline = monotonic()+max_seconds
    while queue and not limited:
        directory = queue.pop()
        try:
            if _reparse(directory.lstat()) or not directory.resolve(strict=True).is_relative_to(root):
                errors += 1
                continue
            with os.scandir(directory) as entries:
                for entry in entries:
                    if scanned >= max_entries or monotonic() >= deadline:
                        limited = True
                        break
                    scanned += 1
                    try:
                        # Only stat possible traversal targets and name matches.
                        # Retain reparse checks before descending or returning hits.
                        possible_dir = entry.is_dir(follow_symlinks=False)
                        matches = needle in entry.name.casefold()
                        if not possible_dir and not matches:
                            continue
                        metadata_checks += 1
                        info = entry.stat(follow_symlinks=False)
                        if _reparse(info):
                            continue
                        path = Path(entry.path)
                        if stat.S_ISDIR(info.st_mode):
                            queue.append(path)
                        elif stat.S_ISREG(info.st_mode) and matches:
                            hits.append(str(path))
                            if len(hits) >= MAX_HITS:
                                limited = True
                                break
                    except OSError:
                        errors += 1
        except OSError:
            errors += 1
        if monotonic() >= deadline:
            limited = True
    return {"paths":sorted(hits,key=str.casefold),"scanned":scanned,
            "errors":errors,"complete":not limited and not errors,"root":str(root),
            "entry_metadata_checks":metadata_checks}


def read_library(path, step):
    path=Path(path)
    if step.kind not in ("note","notes"):
        raise ValueError("NOT_LIBRARY_STEP")
    # Preserve first-use behavior; existing libraries bypass schema setup.
    if not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True)
        lib=Library(path)
        lib.close()
    db=sqlite3.connect(path.resolve(strict=True).as_uri()+"?mode=ro",uri=True,timeout=3)
    db.row_factory=sqlite3.Row
    try:
        db.execute("PRAGMA query_only=ON")
        return current_note(db,step.value) if step.kind=="note" else search_notes(db,step.value)
    finally:
        db.close()


def parse_suggestion(text):
    doc = strict_json(text)
    if type(doc) is not dict or set(doc) != {"steps"} or type(doc["steps"]) is not list:
        raise ValueError("PLAN_SCHEMA")
    if not 1 <= len(doc["steps"]) <= MAX_STEPS:
        raise ValueError("PLAN_STEP_LIMIT")
    if any(type(line) is not str or not line.strip() or line.splitlines()!=[line] for line in doc["steps"]):
        raise ValueError("PLAN_SCHEMA")
    result = "\n".join(doc["steps"])
    if len(compile_plan(result))!=len(doc["steps"]):
        raise ValueError("PLAN_SCHEMA")
    return result


@dataclass(frozen=True)
class PlanProposal:
    text: str
    route: str
    elapsed_seconds: float
    model_requests: int
    usage: dict | None


def deterministic_proposal(task):
    """A valid canonical plan needs no model; unsupported input is not executed."""
    start=monotonic()
    profile,request=route(task)
    try:
        steps=compile_plan(request)
    except ValueError:
        return None
    enforce(profile,steps)
    return PlanProposal(request,"deterministic",max(0.0,monotonic()-start),0,
                        {"prompt_tokens":0,"completion_tokens":0,"total_tokens":0})


def suggest_plan(task):
    """Compatibility wrapper: explicitly request a model proposal."""
    return model_proposal(task).text


def model_proposal(task):
    """Loopback model proposes canonical commands. No note/file/clipboard disclosure."""
    started=monotonic()
    profile,request=route(task)
    prompt=profile_prompt(profile)
    body=json.dumps({"model":"local","stream":False,"temperature":0,"max_tokens":384,
                     "messages":[{"role":"system","content":prompt},{"role":"user","content":request}]},
                    ensure_ascii=False).encode("utf-8")
    if len(body)>MAX_REQUEST:
        raise ValueError("REQUEST_SIZE")
    conn=http.client.HTTPConnection("127.0.0.1",8080,timeout=20)
    try:
        conn.request("POST","/v1/chat/completions",body,{"Content-Type":"application/json","Accept-Encoding":"identity"})
        resp=conn.getresponse()
        if resp.status!=200 or resp.getheader("Content-Encoding","identity").lower()!="identity":
            raise ValueError("MODEL_RESPONSE")
        raw=resp.read(MAX_RESPONSE+1)
        if len(raw)>MAX_RESPONSE:
            raise ValueError("RESPONSE_SIZE")
    except (OSError,http.client.HTTPException):
        raise ValueError("LOCAL_MODEL_UNAVAILABLE") from None
    finally:
        conn.close()
    doc=strict_json(raw)
    try:
        choices=doc["choices"]
        if type(choices) is not list or len(choices)!=1:
            raise ValueError("MODEL_RESPONSE")
        choice=choices[0]
        msg=choice["message"]
        if choice.get("finish_reason")!="stop" or msg.get("tool_calls") or msg.get("function_call"):
            raise ValueError("MODEL_RESPONSE")
        content=msg["content"]
        bounded(content,MAX_PLAN*2)
    except (KeyError,TypeError,AttributeError):
        raise ValueError("MODEL_RESPONSE") from None
    from .chat import usage
    text=parse_suggestion(content)
    enforce_configuration(profile,compile_plan(text))
    return PlanProposal(text,"local_model",max(0.0,monotonic()-started),1,usage(doc))
