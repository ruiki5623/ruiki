"""Explicit specialist profiles over existing tools, not independent agents."""
from dataclasses import dataclass
import re
import os
from urllib.parse import urlsplit
from .personal import bounded

@dataclass(frozen=True)
class Capability:
    id: str
    command: str
    requirement: str

CAPABILITIES=(
    Capability("files","tìm file NAME","owner-selected directory"),
    Capability("note","đọc ghi chú KEY","local library"),
    Capability("notes","tìm ghi chú QUERY","local library"),
    Capability("wiki","tra wikipedia QUERY","network"),
    Capability("videos","tìm video TITLE","network and configured YouTube API key"),
    Capability("google","tìm kiếm QUERY; mở google","browser and network"),
    Capability("youtube","mở youtube; mở nhạc TITLE; mở video YOUTUBE_URL_OR_ID","browser and network"),
    Capability("chatgpt","mở chatgpt; hỏi chatgpt QUESTION","browser; manual submission"),
)
ALL=frozenset(c.id for c in CAPABILITIES)
PROFILES={
    "general":ALL,
    "research":frozenset(("files","note","notes","wiki","google")),
    "local":frozenset(("files","note","notes")),
    "media":frozenset(("videos","youtube")),
    "handoff":frozenset(("chatgpt",)),
}

def route(task):
    """No model call to select a profile. Unknown explicit names fail closed."""
    task=bounded(task,2048).strip()
    if not task.startswith("@"):
        return "general",task
    match=re.match(r"^@([a-zA-Z]+)\s+",task)
    if not match or match[1].casefold() not in PROFILES:
        raise ValueError("UNKNOWN_PROFILE")
    return match[1].casefold(),bounded(task[match.end():].strip(),2048)

def catalog(profile):
    if profile not in PROFILES:
        raise ValueError("UNKNOWN_PROFILE")
    return tuple(c for c in CAPABILITIES if c.id in PROFILES[profile])

def readiness(profile, env=None):
    """Cheap local configuration observations, not live tool-health assertions.
    Never return credential values, scan home directories, or contact providers.
    """
    env=os.environ if env is None else env
    result=[]
    for cap in catalog(profile):
        if cap.id=="videos":
            present=bool(env.get("RUIKI_YOUTUBE_API_KEY","").strip())
            status="CONFIGURED_UNVERIFIED" if present else "MISSING_CONFIGURATION"
            detail="API key present; validity and quota unverified" if present else "No API key; browser search remains a separate option"
        elif cap.id=="files":
            status="REQUIRES_INPUT"
            detail="Owner must select directory; access not checked"
        elif cap.id in ("note","notes"):
            status="LOCAL_UNVERIFIED"
            detail="Library access and matching data checked during retrieval"
        else:
            status="EXTERNAL_UNVERIFIED"
            detail="Browser/provider availability and result not checked"
        result.append({"id":cap.id,"command":cap.command,"status":status,"detail":detail})
    return tuple(result)


def planning_catalog(profile,env=None):
    blocked={r["id"] for r in readiness(profile,env) if r["status"]=="MISSING_CONFIGURATION"}
    return tuple(c for c in catalog(profile) if c.id not in blocked)


def enforce_configuration(profile,steps,env=None):
    enforce(profile,steps)
    allowed={c.id for c in planning_catalog(profile,env)}
    if any(capability_id(s) not in allowed for s in steps):
        raise ValueError("CAPABILITY_NOT_CONFIGURED")
    return steps


def capability_id(step):
    if step.kind=="ask":
        return "chatgpt"
    if step.kind=="open":
        host=urlsplit(step.value).hostname
        return {"www.google.com":"google","www.youtube.com":"youtube","chatgpt.com":"chatgpt"}.get(host)
    return step.kind

def enforce(profile,steps):
    if profile not in PROFILES or not steps or any(capability_id(s) not in PROFILES[profile] for s in steps):
        raise ValueError("PROFILE_SCOPE")
    return steps

def prompt(profile,env=None):
    commands="; ".join(c.command for c in planning_catalog(profile,env))
    return ('Convert the request into ONLY JSON {"steps":["command", ...]} of 1 to 6 lines. '
            'Allowed commands: '+commands+'. '
            'Never invent identifiers, paths or search terms. No shell, code execution, uploads, or hidden actions. '
            'If unsupported or ambiguous return {"steps":[]}. User will review before any action.')
