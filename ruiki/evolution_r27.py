"""Supervised skill telemetry and experimental simplification. No auto-promotion."""
from datetime import datetime, timezone
from hashlib import sha256
import math
from statistics import median
from .workflow import PlanRun, compile_plan, MAX_STEPS, MAX_RECOVERIES
from .skills_r27 import SkillBook

MAX_RECORDS = 500
SAFE_DUPLICATES = {"note", "notes"}
JUDGMENTS = {"PASS", "FAIL", "UNKNOWN"}
CODES = {"NOT_FOUND","UNKNOWN","SCAN_INCOMPLETE","PARTIAL","PROVIDER_TRANSPORT","PROVIDER_HTTP_500","PROVIDER_HTTP_502",
         "PROVIDER_HTTP_503","PROVIDER_HTTP_504","YOUTUBE_API_KEY_REQUIRED","UNCLASSIFIED",
         "SOURCE_MISMATCH","SCOPE_MISMATCH","FILE_UNVERIFIED","FILE_MISMATCH"}


def candidate_for(run):
    """Hypothesis: adjacent identical local reads may be redundant.
    Not equivalent if state changes or repeated observations matter.
    """
    if not isinstance(run,PlanRun) or len(run.pins)!=1 or run.variant!="baseline" or run.state!="DONE":
        raise ValueError("COMPLETED_SINGLE_SKILL_REQUIRED")
    if compile_plan(run.text)!=run.steps:
        raise ValueError("PLAN_CHANGED")
    lines=[line.strip() for line in run.text.splitlines() if line.strip()]
    kept=[]
    previous=None
    for line,step in zip(lines,run.steps):
        if step.kind in SAFE_DUPLICATES and step==previous:
            continue
        kept.append(line)
        previous=step
    if len(kept)==len(lines):
        return None
    candidate=PlanRun("\n".join(kept))
    candidate.pins=run.pins
    candidate.variant="candidate"
    if run._trial_binding is not None:
        candidate._trial_binding=(candidate.pins,candidate.run_id,candidate.text,
                                  "candidate",run.run_id)
    return candidate


class EvolutionBook:
    """Same local skill database, bounded opt-in metadata; no argument/result text."""
    def __init__(self,path):
        self.book=SkillBook(path)
        self.db=self.book.db
        try:
            self.db.execute("""CREATE TABLE IF NOT EXISTS skill_trials(
                run_id TEXT PRIMARY KEY, name TEXT NOT NULL, digest TEXT NOT NULL,
                variant TEXT NOT NULL, plan_digest TEXT NOT NULL,
                state TEXT NOT NULL, judgment TEXT NOT NULL,
                steps INTEGER NOT NULL, completed INTEGER NOT NULL,
                attempts INTEGER NOT NULL, failures INTEGER NOT NULL,
                recoveries INTEGER NOT NULL, elapsed REAL NOT NULL,
                last_code TEXT, recorded TEXT NOT NULL)""")
            self.db.commit()
        except BaseException:
            self.book.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.book.close()

    def record(self,run,judgment):
        if not isinstance(run,PlanRun) or len(run.pins)!=1 or run.state not in ("DONE","STOPPED") or judgment not in JUDGMENTS:
            raise ValueError("REVIEW_FINISHED_SINGLE_SKILL")
        if judgment=="PASS" and run.state!="DONE":
            raise ValueError("INCOMPLETE_CANNOT_PASS")
        if run.variant not in ("baseline","candidate") or not 1<=len(run.steps)<=MAX_STEPS or not 0<=len(run.attempt_log)<=MAX_STEPS+MAX_RECOVERIES or not 0<=len(run.recovered)<=MAX_RECOVERIES:
            raise ValueError("TRIAL_BOUNDS")
        if not math.isfinite(run.elapsed_seconds) or run.elapsed_seconds<0:
            raise ValueError("TRIAL_TIME")
        if compile_plan(run.text)!=run.steps:
            raise ValueError("PLAN_CHANGED")
        run.check_history()
        name,digest=run.pins[0]
        binding=run._trial_binding
        if (type(binding) is not tuple or len(binding)!=5
                or binding[:4]!=(run.pins,run.run_id,run.text,run.variant)
                or (run.variant=="baseline" and binding[4] is not None)
                or (run.variant=="candidate" and type(binding[4]) is not str)):
            raise ValueError("TRIAL_ORIGIN_REQUIRED")
        codes=[r[3] for r in run.attempt_log if r[2] is False]
        last= codes[-1] if codes else None
        if last is not None and last not in CODES:
            last="UNCLASSIFIED"
        row=(run.run_id,name,digest,run.variant,sha256(run.text.encode("utf-8")).hexdigest(),
             run.state,judgment,len(run.steps),run.cursor,len(run.attempt_log),
             sum(r[2] is False for r in run.attempt_log),len(run.recovered),run.elapsed_seconds,last,
             datetime.now(timezone.utc).isoformat())
        try:
            self.db.execute("BEGIN IMMEDIATE")
            self.book.check_pins(run)
            if run.variant=="candidate":
                origin=self.db.execute("SELECT name,digest,variant,state,judgment FROM skill_trials WHERE run_id=?",
                                       (binding[4],)).fetchone()
                if origin is None or tuple(origin)!=(name,digest,"baseline","DONE","PASS"):
                    raise ValueError("BASELINE_OWNER_PASS_REQUIRED")
            if self.db.execute("SELECT count(*) FROM skill_trials").fetchone()[0]>=MAX_RECORDS:
                raise ValueError("TRIAL_QUOTA")
            if self.db.execute("SELECT 1 FROM skill_trials WHERE run_id=?",(run.run_id,)).fetchone():
                raise ValueError("TRIAL_ALREADY_RECORDED")
            self.db.execute("INSERT INTO skill_trials VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",row)
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def stats(self,name):
        # Keep baseline and experimental variant separate; no cross-task speed claim.
        row=self.book.get(name)
        result={}
        for variant in ("baseline","candidate"):
            trials=list(self.db.execute("SELECT * FROM skill_trials WHERE name=? AND digest=? AND variant=?",(name,row["digest"],variant)))
            passed=[r for r in trials if r["judgment"]=="PASS"]
            result[variant]={"count":len(trials),"pass":len(passed),
                             "fail":sum(r["judgment"]=="FAIL" for r in trials),
                             "unknown":sum(r["judgment"]=="UNKNOWN" for r in trials),
                             "attempts":sum(r["attempts"] for r in trials),
                             "failed_attempts":sum(r["failures"] for r in trials),
                             "recoveries":sum(r["recoveries"] for r in trials),
                             "median_pass_seconds":median(r["elapsed"] for r in passed) if passed else None}
        return result

    def review_candidate(self,baseline):
        if not isinstance(baseline,PlanRun) or len(baseline.pins)!=1 or baseline.state!="DONE" or baseline.variant!="baseline":
            raise ValueError("COMPLETED_SINGLE_SKILL_REQUIRED")
        self.db.execute("BEGIN")
        try:
            self.book.check_pins(baseline)
            name,digest=baseline.pins[0]
            row=self.db.execute("SELECT * FROM skill_trials WHERE run_id=?",(baseline.run_id,)).fetchone()
            if row is None or row["judgment"]!="PASS" or row["variant"]!="baseline":
                raise ValueError("BASELINE_OWNER_PASS_REQUIRED")
            if (row["name"]!=name or row["digest"]!=digest or row["state"]!="DONE"
                or row["plan_digest"]!=sha256(baseline.text.encode("utf-8")).hexdigest()
                or row["steps"]!=len(baseline.steps) or row["completed"]!=baseline.cursor
                or row["attempts"]!=len(baseline.attempt_log)
                or row["recoveries"]!=len(baseline.recovered)
                or row["failures"]!=sum(r[2] is False for r in baseline.attempt_log)
                or row["elapsed"]!=baseline.elapsed_seconds):
                raise ValueError("TRIAL_BINDING_CHANGED")
            baseline.check_history()
            if baseline._trial_binding!=(baseline.pins,baseline.run_id,baseline.text,"baseline",None):
                raise ValueError("TRIAL_BINDING_CHANGED")
            return candidate_for(baseline)
        finally:
            self.db.rollback()
