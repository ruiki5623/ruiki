"""Exact-key, owner-reviewed context packing for read-only local question answering."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from .memory import envelope, encode
from .personal import bounded
from .snapshot_r27 import eligible,snapshot_notes
from .skills_r27 import SkillBook
from .chat import Router,adaptive_reply
from .planner_budget import model_slot

MAX_CONTEXT_BYTES=2048
MAX_KEYS=4
MAX_QUERY_BYTES=1024


@dataclass(frozen=True)
class ContextPack:
    query: str
    keys: tuple
    memory: bytes
    digest: str
    requested_reads: int
    actual_reads: int
    duplicate_bytes: int
    pins: tuple
    sql_selects: int


def check_pins(skillpath,run):
    if run.pins:
        with SkillBook(skillpath) as book:
            book.check_pins(run)


def prepare(path,skillpath,run,query):
    """All-or-nothing; never silently drop a requested key or truncate a body."""
    query=bounded(query,MAX_QUERY_BYTES)
    if not eligible(run):
        raise ValueError("CONTEXT_EXACT_NOTES_ONLY")
    keys=tuple(dict.fromkeys(s.value for s in run.steps))
    if not 1<=len(keys)<=MAX_KEYS:
        raise ValueError("CONTEXT_KEY_LIMIT")
    check_pins(skillpath,run)
    data=snapshot_notes(path,run)
    if data["status"]!="PASS" or data["missing"]:
        raise ValueError("CONTEXT_MISSING_OR_REVOKED")
    notes=[]
    for key in keys:
        row=data["rows"][key]
        # Preserve exact text, revision and provenance. The source digest may
        # refer to original file bytes, not normalized text; label accordingly.
        notes.append({"key":key,"revision":row["id"],"body":row["body"],
                      "source":row["source"],"source_digest":row["digest"],
                      "recorded":row["recorded"]})
    memory=envelope(notes)
    if len(memory)>MAX_CONTEXT_BYTES:
        raise ValueError("CONTEXT_BUDGET_EXCEEDED")
    by_key={n["key"]:n for n in notes}
    # Exact compact JSON array overhead: one comma per extra object.
    counts={key:0 for key in keys}
    for step in run.steps:
        counts[step.value]+=1
    duplicate_bytes=sum((count-1)*(len(encode(by_key[key]))+1)
                        for key,count in counts.items() if count>1)
    check_pins(skillpath,run)
    return ContextPack(query,keys,memory,sha256(memory).hexdigest(),
                       len(run.steps),data["actual_reads"],duplicate_bytes,
                       tuple(run.pins),data["actual_reads"])


def ask(path,skillpath,run,pack,*,approved=False):
    """Recheck exact preview before dispatch and again before releasing answer.
    Changes during inference can cause discard but cannot unsend prior disclosure.
    """
    if approved is not True or not isinstance(pack,ContextPack):
        raise ValueError("CONTEXT_APPROVAL_REQUIRED")
    with model_slot():
        if prepare(path,skillpath,run,pack.query)!=pack:
            raise ValueError("CONTEXT_STALE")
        result=Router(8080,"local",deadline=25,adaptive=True).route(
            pack.query,memory=pack.memory.decode("utf-8"))
        reply=adaptive_reply(result["reply"])
        if reply["kind"] not in ("answer","abstain"):
            raise ValueError("CONTEXT_ACTION_DENIED")
        if prepare(path,skillpath,run,pack.query)!=pack:
            raise ValueError("CONTEXT_STALE_AFTER_INFERENCE")
        return {"reply":reply,"usage":result.get("usage"),"context_bytes":len(pack.memory),
                "context_sha256":pack.digest,"verified":False}
