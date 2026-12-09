"""R27 isolated objective review and batched snapshot experiment.

Offline report; no live user data, model calls, network or promotion.
"""
import json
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
            "promotion": "NOT_AUTHORIZED", "goals": goals, "batch": batch, "distillation": distillation,
            "limits": "No live inference, latency claims, real data, or automatic deployment."}


def main():
    report = review()
    print(json.dumps(report, ensure_ascii=True, indent=2, allow_nan=False))
    return 0 if report["status"] == "PASS_SYNTHETIC_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
