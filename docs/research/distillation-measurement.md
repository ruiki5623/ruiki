# R27 distillation consolidation and measurement

Parent `5fd365f36be30cc2a43709684df2994293659540`: CI [48240062511](https://github.com/ruiki5623/ruiki/actions/runs/48240062511) passed both Windows and Ubuntu. 319 tests per OS, 299 passed / 20 skipped, no failures. Prior Windows cleanup failure retained in history. This is offline CI, not owner acceptance.

## Observed synthetic results (parent CI logs)

- D01 four typed fixtures: 2709 raw bytes -> 966 initial delivered bytes (64.34% less). Three projected records carry 2537 raw bytes; recovering all once gives 3503 total payload bytes (29.31% more than raw). Recovery cost of 1743 bytes breaks even; 68.70% of the projected raw bytes, not necessarily 68.70% of tasks. Request/response wrappers, repeated recovery, actual tokenizer and semantic quality are not measured.
- D04: 15 -> 6 retrieval SELECTs across six fixtures; 60% fewer. No latency inference.
- D02: 6 active skills -> 5 structural shapes; no merging, deletion, or proof of semantic equivalence.

## Measurement protocol (new implementation)

Goal report now includes recovery sensitivity analysis. Optional snapshot profile measures five public synthetic workloads (one/two/four distinct keys, duplicates, missing/revoked), two excluded warmups per arm, 20 paired timed repetitions per case by default (2–100 allowed). Alternate arm order; timing wraps complete function including connection, validation and closure. Compare complete rows and explicit fixture oracle for every pair, retain all samples, check DB unchanged and omit timing comparison if parity fails. Negative-control test deliberately corrupts candidate output. Report per-case median/min/max and median paired percentage change. No performance pass threshold; CI is a noisy development host and the original R26 X/Y gates remain untouched. No claim of model tokens, peak resources or end-to-end speed.

One consolidated goal report executes D01/D02/D05/D06, batch and transfer; remove four duplicate standalone experiment invocations from CI (unit tests remain). Keep standalone commands available for debugging. Optional explicit --output overwrites one JSON report atomically; never writes automatically on import, no accumulation or upload. Report path must be a dedicated output file, not a source or database. No external dependency.

Owner command from this development checkout, with installed Python 3.13:
```powershell
python -B -m ruiki.goal_review_r27 --profile --samples 40 --output reports/distillation/latest.json
```
Run without --output for stdout only. Review exit code and FAIL status. Test command: python -B -m unittest discover -s tests -v.

Next gate: representative owner PC latency and actual Qwen model paired quality/token measurements, including recovery cost; secure live storage still blocked. No release merge, holdout access or automatic promotion.

## Follow-up decision

See [evidence-driven rollback and local probe](distillation-decision.md): measured CI latency did not justify choosing batch snapshot as default; sequential context preparation restored on development branch.
