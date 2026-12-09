"""Opt-in, consistent read-only exact-note snapshot. Not a live observation workflow."""
from pathlib import Path
from time import monotonic
import sqlite3
from .workflow import PlanRun, compile_plan, MAX_STEPS
from .personal import current_note, MAX_TEXT
from .result_check import check_result

CONTRACT="unique_current_note_values_at_one_sqlite_snapshot_v1"


def eligible(run):
    return (isinstance(run,PlanRun) and run.state=="READY" and run.cursor==0
            and not run.outcomes and 1<=len(run.steps)<=MAX_STEPS
            and all(step.kind=="note" for step in run.steps)
            and compile_plan(run.text)==run.steps)


def snapshot_notes(path,run,*,deduplicate=True):
    """Caller authorizes ALL keys. Return unique keys in first-occurrence order.
    No side effects on source DB, no model, no network, no retries.
    Never substitute for repeated temporal observations.
    """
    if not eligible(run) or type(deduplicate) is not bool:
        raise ValueError("SNAPSHOT_EXACT_NOTES_ONLY")
    p=Path(path).resolve(strict=True)
    if not p.is_file():
        raise ValueError("LIBRARY_REQUIRED")
    db=sqlite3.connect(p.as_uri()+"?mode=ro",uri=True,timeout=3)
    db.row_factory=sqlite3.Row
    start=monotonic()
    found={}
    reads=0
    missing=[]
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        for step in run.steps:
            if deduplicate and step.value in found:
                continue
            row=current_note(db,step.value)
            reads+=1
            check=check_result(step,row)
            if not check.ok:
                if step.value not in missing:
                    missing.append(step.value)
                found[step.value]=None
                continue
            if len(row["body"].encode("utf-8"))>MAX_TEXT:
                raise ValueError("NOTE_SIZE")
            found[step.value]=row
        db.rollback()
    finally:
        db.close()
    return {"contract":CONTRACT,"status":"PASS" if not missing else "UNKNOWN",
            "requested_reads":len(run.steps),"actual_reads":reads,"missing":missing,
            "rows":found,"elapsed_seconds":max(0.0,monotonic()-start)}


def batch_snapshot(path, run):
    """One SELECT for the existing exact-note snapshot contract.

    actual_reads counts unique requested keys, including missing keys;
    sql_selects counts retrieval SELECT invocations, not physical disk reads.
    Never use this path for separate temporal observations.
    """
    if not eligible(run):
        raise ValueError("SNAPSHOT_EXACT_NOTES_ONLY")
    p = Path(path).resolve(strict=True)
    if not p.is_file():
        raise ValueError("LIBRARY_REQUIRED")
    unique = {step.value: step for step in run.steps}
    db = sqlite3.connect(p.as_uri() + "?mode=ro", uri=True, timeout=3)
    db.row_factory = sqlite3.Row
    start = monotonic()
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        params = tuple(unique)
        slots = ",".join("?" for _ in params)
        values = {}
        for record in db.execute(
            "SELECT c.key AS lookup_key, r.* FROM current c "
            "JOIN revisions r ON r.id=c.revision "
            "WHERE c.key IN (" + slots + ") AND r.revoked=0", params):
            row = dict(record)
            lookup = row.pop("lookup_key")
            values[lookup] = row
        rows, missing = {}, []
        for key, step in unique.items():
            row = values.get(key)
            if not check_result(step, row).ok:
                row = None
                missing.append(key)
            elif len(row["body"].encode("utf-8")) > MAX_TEXT:
                raise ValueError("NOTE_SIZE")
            rows[key] = row
        db.rollback()
    finally:
        db.close()
    return {"contract": CONTRACT, "status": "UNKNOWN" if missing else "PASS",
            "requested_reads": len(run.steps), "actual_reads": len(unique),
            "sql_selects": 1, "missing": missing, "rows": rows,
            "elapsed_seconds": max(0.0, monotonic()-start)}
