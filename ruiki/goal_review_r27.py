"""R27 isolated objective review and batched snapshot experiment.

Offline report; no live user data, model calls, network or promotion.
"""
import argparse
import json
import os
import platform
import sqlite3
from statistics import median
from time import perf_counter_ns
from tempfile import NamedTemporaryFile
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from .personal import Library
from .snapshot_r27 import snapshot_notes, batch_snapshot
from .skill_validation_r27 import run_validation
from .workflow import PlanRun

REFERENCE = "faa788a0c856eaf9b38e0fef97e34d7f88f52fe3"


CASES = (
    (("a",), ("new",)),
    (("a", "b", "a"), ("new", "second")),
    (("b", "a", "b"), ("second", "new")),
    (("a", "gone", "missing", "gone"), ("new", None, None)),
    (("missing",), (None,)),
    (("a", "b", "c", "d", "e", "f"), ("new", "second", "3", "4", "5", "6")),
)


def batch_experiment():
    cases = []
    with TemporaryDirectory(prefix="ruiki-goal-review-") as tmp:
        path = Path(tmp) / "fixture.db"
        lib = Library(path)
        try:
            for key, value in (("a","old"),("a","new"),("b","second"),
                               ("c","3"),("d","4"),("e","5"),("f","6"),("gone","old")):
                lib.put(key, value)
            lib.put("gone", "", revoke=True)
        finally:
            lib.close()
        for index, (keys, expected) in enumerate(CASES):
            run = PlanRun("\n".join("đọc ghi chú " + key for key in keys))
            digest = sha256(path.read_bytes()).hexdigest()
            if index % 2:
                candidate = batch_snapshot(path, run)
                baseline = snapshot_notes(path, run)
            else:
                baseline = snapshot_notes(path, run)
                candidate = batch_snapshot(path, run)
            expected_keys = list(dict.fromkeys(keys))
            expected_missing = [k for k, v in zip(expected_keys, expected) if v is None]
            def oracle(r):
                return (list(r["rows"]) == expected_keys
                        and tuple(v["body"] if v else None for v in r["rows"].values()) == expected
                        and r["missing"] == expected_missing
                        and r["status"] == ("UNKNOWN" if expected_missing else "PASS"))
            matched = (all(candidate[k] == baseline[k] for k in
                           ("contract", "status", "requested_reads", "missing", "rows"))
                       and list(candidate["rows"]) == list(baseline["rows"]))
            cases.append({"id": index + 1, "pass": oracle(candidate) and oracle(baseline)
                          and matched and run.state == "READY" and
                          digest == sha256(path.read_bytes()).hexdigest(),
                          "baseline_selects": baseline["actual_reads"],
                          "candidate_selects": candidate["sql_selects"]})
    baseline = sum(c["baseline_selects"] for c in cases)
    candidate = sum(c["candidate_selects"] for c in cases)
    return {"status": "PASS" if all(c["pass"] for c in cases) and candidate < baseline else "FAIL",
            "cases": cases, "baseline_selects": baseline, "candidate_selects": candidate,
            "scope": "synthetic exact-note snapshot; SELECT invocations, not latency or physical I/O",
            "promotion": "NOT_AUTHORIZED"}



def recovery_cost(report):
    """Payload-only sensitivity analysis; not a model or retrieval measurement."""
    cases=report["cases"]
    raw=sum(c["raw_bytes"] for c in cases)
    initial=sum(c["delivered_bytes"] for c in cases)
    recoverable=sum(c["raw_bytes"] for c in cases if c["projected"])
    return {"raw_bytes":raw,"initial_bytes":initial,
            "all_projected_recovered_bytes":initial+recoverable,
            "break_even_recovery_fraction":(raw-initial)/recoverable if recoverable else None,
            "scenarios":[{"assumed_fraction_of_projected_raw_bytes_recovered":p,
                          "payload_bytes":initial+p*recoverable}
                         for p in (0,0.25,0.5,0.75,1)],
            "limits":"One recovery per projected record; excludes requests, headers, repeated retrieval and tokenization. Fractions refer to bytes, not task probability."}


PROFILE_CASES=(
    ("one",("a",),("new",)),
    ("two",("a","b"),("new","second")),
    ("four",("a","b","c","d"),("new","second","third","fourth")),
    ("duplicate",("a","b","a","b"),("new","second")),
    ("missing",("a","revoked","absent"),("new",None,None)),
)


def profile_snapshot(samples=20):
    """Paired synthetic warm-cache timing; no latency acceptance threshold."""
    if type(samples) is not int or not 2<=samples<=100:
        raise ValueError("PROFILE_SAMPLE_LIMIT")
    results=[]
    with TemporaryDirectory(prefix="ruiki-profile-") as tmp:
        path=Path(tmp)/"fixture.db"
        lib=Library(path)
        try:
            for key,body in (("a","old"),("a","new"),("b","second"),("c","third"),
                             ("d","fourth"),("revoked","old")):
                lib.put(key,body)
            lib.put("revoked","",revoke=True)
        finally:
            lib.close()
        digest=sha256(path.read_bytes()).hexdigest()
        for name,keys,expected in PROFILE_CASES:
            run=PlanRun("\n".join("đọc ghi chú "+key for key in keys))
            unique=list(dict.fromkeys(keys))
            missing=[key for key,value in zip(unique,expected) if value is None]
            def oracle(r):
                return (list(r["rows"])==unique
                        and tuple(v["body"] if v else None for v in r["rows"].values())==expected
                        and r["missing"]==missing and r["status"]==("UNKNOWN" if missing else "PASS"))
            pairs=[]
            warmup_pass=True
            for i in range(-2,samples):
                output={}
                elapsed={}
                order=("baseline","candidate") if i%2==0 else ("candidate","baseline")
                for arm in order:
                    fn=snapshot_notes if arm=="baseline" else batch_snapshot
                    start=perf_counter_ns()
                    result=fn(path,run)
                    elapsed[arm]=max(1,perf_counter_ns()-start)
                    output[arm]=result
                old,new=output["baseline"],output["candidate"]
                passed=(oracle(old) and oracle(new) and
                        all(old[k]==new[k] for k in ("contract","status","requested_reads","actual_reads","missing","rows"))
                        and old["actual_reads"]==len(unique) and new["sql_selects"]==1
                        and run.state=="READY" and not run.outcomes)
                if i<0:
                    warmup_pass=warmup_pass and passed
                else:
                    pairs.append({"order":list(order),"baseline_ns":elapsed["baseline"],
                                  "candidate_ns":elapsed["candidate"],"oracle_pass":passed})
            unchanged=sha256(path.read_bytes()).hexdigest()==digest
            ok=warmup_pass and unchanged and all(p["oracle_pass"] for p in pairs)
            row={"id":name,"status":"PASS" if ok else "FAIL","unique_keys":len(unique),
                 "warmups_per_arm":2,"source_unchanged":unchanged,"pairs":pairs}
            # Never report a speed comparison for semantically unequal work.
            if ok:
                for arm in ("baseline","candidate"):
                    t=[p[arm+"_ns"] for p in pairs]
                    row[arm+"_ns"]={"median":median(t),"min":min(t),"max":max(t)}
                row["median_paired_change_percent"]=median(
                    (p["candidate_ns"]/p["baseline_ns"]-1)*100 for p in pairs)
            results.append(row)
    return {"status":"PASS" if all(r["status"]=="PASS" for r in results) else "FAIL",
            "platform":platform.system(),"python":platform.python_version(),
            "sqlite":sqlite3.sqlite_version,"pairs_per_case":samples,"cases":results,
            "scope":"warm synthetic local snapshot wall time including connection and validation; excludes model, UI and real user data",
            "latency_acceptance":"NOT_ASSESSED","promotion":"NOT_AUTHORIZED"}


def write_latest(path, report):
    """Explicit destination; replace one report atomically, no history accumulation."""
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    payload=json.dumps(report,ensure_ascii=True,indent=2,allow_nan=False)+"\n"
    tmp=None
    try:
        with NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,
                                prefix=".ruiki-report-",suffix=".tmp",delete=False) as f:
            tmp=Path(f.name)
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def review():
    transfer = run_validation()
    batch = batch_experiment()
    from .distill_d01 import experiment as d01
    from .distill_d02 import experiment as d02
    from .epistemic_d05 import experiment as d05
    from .feedback_d06 import experiment as d06
    distillation={name:fn() for name,fn in (("D01",d01),("D02",d02),("D05",d05),("D06",d06))}
    all_distillation_ok=all(r["status"]=="PASS" for r in distillation.values())
    def measured(name, report, metric):
        return {"id": name, "status": "PASS_SYNTHETIC" if report["status"] == "PASS" else "FAIL",
                "evidence": "current synthetic development execution", "metric": metric}
    goals = [
        measured("G01_snapshot_transfer", transfer,
                 {"reads": transfer["reads"], "cases": len(transfer["cases"]),
                  "dynamic_counterexample_detected": transfer["dynamic_counterexample_detected"]}),
        measured("G02_batch_selects", batch,
                 {"baseline_selects": batch["baseline_selects"],
                  "candidate_selects": batch["candidate_selects"], "cases": len(batch["cases"])}),
        {"id":"G03_core_quality","status":"NOT_ASSESSED",
         "evidence":"Historical E02 NOT_ACCEPTED; independent holdout and safety adjudication required."},
        {"id":"G04_model_efficiency","status":"NOT_ASSESSED",
         "evidence":"Measure paired quality, latency, actual token usage and resources on owner hardware."},
        {"id":"G05_live_data_security","status":"BLOCKED",
         "evidence":"Plaintext workspace/ordinary backups; no production security claim."},
        {"id":"G06_owner_application","status":"NOT_ASSESSED",
         "evidence":"Offline CI does not establish real model, GUI, UIA or provider acceptance."},
        {"id":"G07_long_term_learning","status":"NOT_ASSESSED",
         "evidence":"Requires independent transfer, retention and negative tests beyond public fixtures."},
    ]
    return {"schema": 1, "reference_commit": REFERENCE,
            "status": "PASS_SYNTHETIC_ONLY" if transfer["status"] == batch["status"] == "PASS" and all_distillation_ok else "FAIL",
            "acceptance": "NOT_ASSESSED", "holdout": "NOT_ACCESSED",
            "promotion": "NOT_AUTHORIZED", "goals": goals, "batch": batch, "distillation": distillation, "d01_recovery_sensitivity": recovery_cost(distillation["D01"]),
            "limits": "No live inference, latency claims, real data, or automatic deployment."}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",action="store_true",help="include paired synthetic snapshot timing")
    parser.add_argument("--samples",type=int,default=20,choices=range(2,101),metavar="2..100")
    parser.add_argument("--output",type=Path,help="explicit JSON destination, atomically replace latest report")
    args=parser.parse_args()
    report=review()
    if args.profile:
        report["snapshot_profile"]=profile_snapshot(args.samples)
        if report["snapshot_profile"]["status"]!="PASS":
            report["status"]="FAIL"
    if args.output:
        write_latest(args.output,report)
    print(json.dumps(report,ensure_ascii=True,indent=2,allow_nan=False))
    return 0 if report["status"]=="PASS_SYNTHETIC_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
