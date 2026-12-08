"""Reproducible synthetic transfer and snapshot evaluation; no real user data."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from .personal import Library
from .workflow import PlanRun,read_library
from .result_check import check_result
from .skills_r27 import SkillBook
from .snapshot_r27 import snapshot_notes,CONTRACT

# Explicit expected values, not computed from retrieval code.
CASES=(
    ("UART","UART-72","UART-72"),
    ("PWM","PWM-39","PWM-39"),
    ("CAN","CAN-10","CAN-11"),
    ("I2C","I2C-OLD",None),
    ("SPI",None,None),
    ("ADC","ADC-21","ADC-21"),
)


def run_validation():
    rows=[]
    with TemporaryDirectory(prefix="ruiki-r27-synthetic-") as tmp:
        root=Path(tmp)
        notes=root/"notes.db"
        skills=root/"skills.db"
        db=Library(notes)
        try:
            db.put("TRAIN","TRAIN-01")
        finally:
            db.close()
        training=PlanRun("đọc ghi chú TRAIN\nđọc ghi chú TRAIN")
        while training.state=="READY":
            step=training.begin()
            value=read_library(notes,step)
            valid=check_result(step,value).ok and value["body"]=="TRAIN-01"
            training.finish(valid,"synthetic training oracle")
        with SkillBook(skills) as book:
            # Fixture reviewer, NOT a real user approval or production registry.
            book.save("fixture-transfer",training,sample="TRAIN",observed=True)
        for i,(key,old,expected) in enumerate(CASES):
            db=Library(notes)
            try:
                if old is not None:
                    db.put(key,old)
                    if expected is None:
                        db.put(key,"",revoke=True)
                    elif expected!=old:
                        db.put(key,expected)
            finally:
                db.close()
            # Fresh registry connection on each binding: persistence and transfer.
            with SkillBook(skills) as book:
                run=book.replay("fixture-transfer",key)
                book.check_pins(run)
            outputs={}
            # Counterbalance call order; no latency threshold on this tiny sample.
            order=("baseline","candidate") if i%2==0 else ("candidate","baseline")
            before=sha256(notes.read_bytes()).hexdigest()
            for variant in order:
                result=snapshot_notes(notes,run,deduplicate=variant=="candidate")
                item=result["rows"].get(key)
                actual=item["body"] if item else None
                expected_status="PASS" if expected is not None else "UNKNOWN"
                outputs[variant]={"oracle_pass":actual==expected and result["status"]==expected_status
                                  and list(result["rows"])==[key]
                                  and result["missing"]==([] if expected is not None else [key]),
                                  "status":result["status"],"reads":result["actual_reads"],
                                  "actual":actual}
            unchanged=before==sha256(notes.read_bytes()).hexdigest()
            rows.append({"key":key,"expected":expected,"order":list(order),"arms":outputs,"source_unchanged":unchanged})
        # Counterexample outside the snapshot contract: two separate observations.
        db=Library(notes)
        try:
            db.put("DYNAMIC","BEFORE")
        finally:
            db.close()
        dynamic=PlanRun("đọc ghi chú DYNAMIC\nđọc ghi chú DYNAMIC")
        first=read_library(notes,dynamic.steps[0])["body"]
        db=Library(notes)
        try:
            db.put("DYNAMIC","AFTER")
        finally:
            db.close()
        second=read_library(notes,dynamic.steps[1])["body"]
        snapshot=snapshot_notes(notes,dynamic)
        counterexample=(first=="BEFORE" and second=="AFTER"
                        and snapshot["rows"]["DYNAMIC"]["body"]=="AFTER"
                        and snapshot["actual_reads"]==1)
    totals={a:sum(r["arms"][a]["reads"] for r in rows) for a in ("baseline","candidate")}
    passed=all(r["source_unchanged"] and all(a["oracle_pass"] for a in r["arms"].values()) for r in rows)
    return {"scope":"synthetic_development_only","contract":CONTRACT,
            "status":"PASS" if passed and counterexample and totals["candidate"]<totals["baseline"] else "FAIL",
            "cases":rows,"reads":totals,"dynamic_counterexample_detected":counterexample,
            "promotion":"NOT_AUTHORIZED","holdout":"NOT_ACCESSED",
            "limits":"Public development fixtures; no LLM, network, GUI, latency or generalization claim."}


def main():
    report=run_validation()
    print(json.dumps(report,ensure_ascii=True,indent=2,allow_nan=False))
    return 0 if report["status"]=="PASS" else 1


if __name__=="__main__":
    raise SystemExit(main())
