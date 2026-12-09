# R27 objective review / isolated optimization

Branch from `faa788a0c856eaf9b38e0fef97e34d7f88f52fe3`, not a release or acceptance. Keep R25/R26 evidence, holdout and existing execution paths untouched.

Run from checkout with the existing Python 3.13:
```
python -B -m ruiki.goal_review_r27
python -B -m unittest discover -s tests -v
```
The report is bounded JSON on stdout. Redirect to one local file outside Git if desired; no history or user information is collected. A zero exit code means synthetic checks passed, not that all goals passed. No automatic promotion or merge.

| Goal | Evidence needed before progress claims |
|---|---|
| G01 reusable verified skills | Synthetic snapshot transfer plus independent holdout covering changed/revoked/missing records and non-equivalent temporal observations |
| G02 reduce redundant work | Compare current deduplicated snapshot against one parameterized SELECT; exact revision, ordering, missing semantics and no writes; later measure latency separately |
| G03 model quality | Existing frozen X, coverage and safety gates; independent review, no selective reruns |
| G04 resource efficiency | Paired latency, token usage, GPU/RAM with actual model and workload identity; existing Y rule remains unchanged |
| G05 security | Live encryption and key management, secure deletion and explicit authority boundaries; use synthetic data only |
| G06 reliable application | Owner Windows smoke, model readiness, clean shutdown and actual tool checks; offline CI is insufficient |
| G07 cumulative learning | Independent held-out transfer, retention and regression across tasks; supervised validation, no auto-promotion |

The batch candidate is deliberately isolated from the app: one SELECT invocation is not equivalent to one storage read, less compute, or better end-to-end latency. Do not apply it to temporal observations or mixed action plans. Existing snapshot and context paths remain unchanged. Public synthetic fixture results are development evidence only. Next: validate on both CI platforms, review counterexamples, then measure representative owner workloads before considering integration. Do not open the R26 holdout or revise frozen thresholds.

## D04 development follow-up

The batch candidate is now shared from snapshot_r27.py and used for exact-note context preparation on the goal-optimization branch only. The original sequential snapshot remains the comparison baseline and is still used by the snapshot/graph UI. See [D03/D04 checkpoint](distillation-d03-d04.md). No release acceptance is implied.
