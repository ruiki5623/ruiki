"""Owner-confirmed reusable workflows, not independently verified learned abilities."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import unicodedata

from .personal import key_name, bounded
from .workflow import compile_plan, PlanRun, MAX_PLAN

SLOT = "{{input}}"
PARAM_KINDS = {"files", "note", "notes", "wiki", "videos"}
MAX_SKILLS = 100


def argument(value):
    value = bounded(value, 256)
    if value != value.strip() or SLOT in value or any(unicodedata.category(c) in {"Cc","Cf","Zl","Zp"} for c in value):
        raise ValueError("INVALID_PARAMETER")
    return value


def derive(text, sample=""):
    """Replace an entire argument only, never command names, URLs or shell text."""
    steps = compile_plan(text)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if SLOT in text:
        raise ValueError("RESERVED_PLACEHOLDER")
    if sample:
        sample = argument(sample)
        count = 0
        for i, step in enumerate(steps):
            if step.kind in PARAM_KINDS and step.value == sample and lines[i].endswith(sample):
                lines[i] = lines[i][:-len(sample)] + SLOT
                count += 1
        if not count:
            raise ValueError("NO_EXACT_PARAMETER_ARGUMENT")
    return "\n".join(lines), tuple(s.kind for s in steps)


def instantiate(template, kinds, value=""):
    if SLOT in template:
        value = argument(value)
        text = template.replace(SLOT, value)
    else:
        if value:
            raise ValueError("FIXED_WORKFLOW")
        text = template
    if tuple(s.kind for s in compile_plan(text)) != tuple(kinds):
        raise ValueError("SKILL_KIND_CHANGED")
    return text


def fingerprint(name, source, sample, template, kinds):
    doc = json.dumps([name,source,sample,template,list(kinds)], ensure_ascii=False, separators=(",",":"))
    return sha256(doc.encode("utf-8")).hexdigest()


class SkillBook:
    """Bounded local plaintext registry. Every invocation is a new unapproved plan."""
    def __init__(self, path):
        # None is explicit session-only storage, never a fallback for disk errors.
        if path is not None:
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(":memory:" if path is None else path, timeout=3)
        self.db.row_factory = sqlite3.Row
        try:
            if path is None:
                self.db.execute("PRAGMA temp_store=MEMORY")
            self.db.execute("""CREATE TABLE IF NOT EXISTS skills(
                name TEXT PRIMARY KEY, source TEXT NOT NULL, sample TEXT NOT NULL,
                template TEXT NOT NULL, kinds TEXT NOT NULL, digest TEXT NOT NULL,
                recorded TEXT NOT NULL, active INTEGER NOT NULL CHECK(active IN(0,1)))""")
            self.db.execute("PRAGMA max_page_count=1024")
            self.db.commit()
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()

    def save(self, name, run, *, sample="", observed=False):
        name = key_name(name)
        if observed is not True or not isinstance(run,PlanRun) or run.state!="DONE" or run.cursor!=len(run.steps):
            raise ValueError("COMPLETED_OWNER_REVIEW_REQUIRED")
        if len(run.outcomes)!=len(run.steps) or any(i!=j or ok is not True for j,(i,ok,_) in enumerate(run.outcomes)):
            raise ValueError("INCOMPLETE_RUN")
        if run.pins:
            raise ValueError("PINNED_REPLAY_NOT_NEW_SKILL")
        if compile_plan(run.text)!=run.steps:
            raise ValueError("PLAN_CHANGED")
        run.check_history()
        # Current registry has no profile field. Never silently widen scope.
        if run.profile!="general":
            raise ValueError("SKILL_PROFILE_NOT_PERSISTED")
        template,kinds=derive(run.text,sample)
        if compile_plan(instantiate(template,kinds,sample))!=run.steps:
            raise ValueError("TEMPLATE_MISMATCH")
        digest=fingerprint(name,run.text,sample,template,kinds)
        try:
            self.db.execute("BEGIN IMMEDIATE")
            if self.db.execute("SELECT count(*) FROM skills").fetchone()[0]>=MAX_SKILLS:
                raise ValueError("SKILL_QUOTA")
            if self.db.execute("SELECT 1 FROM skills WHERE name=?",(name,)).fetchone():
                raise ValueError("SKILL_NAME_EXISTS: choose a new name")
            self.db.execute("INSERT INTO skills VALUES(?,?,?,?,?,?,?,1)",
                            (name,run.text,sample,template,json.dumps(kinds),digest,datetime.now(timezone.utc).isoformat()))
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        return digest

    def list(self):
        return [dict(r) for r in self.db.execute("SELECT name,active,recorded,digest FROM skills ORDER BY name LIMIT ?",(MAX_SKILLS,))]

    def find(self,query=""):
        """Literal name discovery, no semantic claim, no skill execution."""
        if not isinstance(query,str) or len(query.encode("utf-8"))>256:
            raise ValueError("SKILL_QUERY")
        query=unicodedata.normalize("NFC",query.strip()).casefold()
        terms=query.split()
        if len(terms)>12:
            raise ValueError("SKILL_QUERY")
        rows=[]
        for row in self.list():
            if not row["active"]:
                continue
            name=unicodedata.normalize("NFC",row["name"]).casefold()
            if all(term in name for term in terms):
                rank=0 if name==query else 1 if name.startswith(query) else 2
                rows.append((rank,name,row))
        rows.sort(key=lambda item:(item[0],item[1],item[2]["name"]))
        return [row for _,_,row in rows[:20]]

    def get(self,name):
        row=self.db.execute("SELECT * FROM skills WHERE name=? AND active=1",(key_name(name),)).fetchone()
        if row is None:
            raise ValueError("SKILL_NOT_ACTIVE")
        row=dict(row)
        template,kinds=derive(row["source"],row["sample"])
        if row["template"]!=template or json.loads(row["kinds"])!=list(kinds) or row["digest"]!=fingerprint(row["name"],row["source"],row["sample"],template,kinds):
            raise ValueError("SKILL_INTEGRITY")
        row["kinds"]=kinds
        return row

    def manifest(self,name,env=None):
        """Inspect one selected skill; no execution or retrieval of note contents."""
        from .conductor_r27 import readiness, capability_id
        row=self.get(name)
        states={r["id"]:r for r in readiness("general",env)}
        references={}
        for index,step in enumerate(compile_plan(row["source"]),1):
            cap=capability_id(step)
            if cap not in states:
                raise ValueError("UNKNOWN_CAPABILITY")
            references.setdefault(cap,[]).append(index)
        return {"name":row["name"],"digest":row["digest"],
                "parameterized":bool(row["sample"]),"steps":len(row["kinds"]),
                "relations":[{"kind":"declared_tool_use","capability":cap,
                              "step_numbers":numbers,
                              "skill_digest":row["digest"],
                              "status":states[cap]["status"],"detail":states[cap]["detail"]}
                             for cap,numbers in references.items()],
                "scope":"selected_skill_only",
                "limitations":"Static plan references and local configuration only; not execution evidence or permission."}

    def replay(self,name,value=""):
        row=self.get(name)
        run=PlanRun(instantiate(row["template"],row["kinds"],value))
        run.pins=((row["name"],row["digest"]),)
        run._trial_binding=(run.pins,run.run_id,run.text,"baseline",None)
        return run

    def check_pins(self,run):
        for name,digest in run.pins:
            if self.get(name)["digest"]!=digest:
                raise ValueError("SKILL_PIN_CHANGED")
        return True

    def compose(self, bindings):
        if not isinstance(bindings,(tuple,list)) or not 2<=len(bindings)<=3:
            raise ValueError("COMPOSITION_COUNT")
        parts=[]
        pins=[]
        for name,value in bindings:
            run=self.replay(name,value)
            parts.append(run.text)
            pins.extend(run.pins)
        combined=PlanRun("\n".join(parts))
        combined.pins=tuple(pins)
        self.check_pins(combined)
        return combined

    def revoke(self,name):
        with self.db:
            cursor=self.db.execute("UPDATE skills SET active=0 WHERE name=? AND active=1",(key_name(name),))
            if cursor.rowcount!=1:
                raise ValueError("SKILL_NOT_ACTIVE")
