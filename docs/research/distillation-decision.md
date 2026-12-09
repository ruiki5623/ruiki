# R27 decision checkpoint: evidence-driven rollback and D01 model probe

Parent `58513399307264e215da7dc7f2f15d6220cefca0` CI [48240466392](https://github.com/ruiki5623/ruiki/actions/runs/48240466392) passed on both platforms (321 tests each: 301 pass, 20 skipped). Observed median paired latency change (candidate/baseline minus one):

| Workload | Windows | Ubuntu |
|---|---:|---:|
| one | +0.18% | +2.82% |
| two | +1.94% | +2.88% |
| four | +0.44% | -1.66% |
| duplicate | +0.29% | +0.42% |
| missing | +5.65% | +1.12% |

9/10 positive medians; no reliable latency improvement demonstrated. These small noisy CI timings do not establish a population effect. Decision: restore sequential snapshot_notes for context preparation on development branch, keep exact dedup byte accounting and existing stale checks. Batch remains a research comparator (including corrupt-key regression). No claim that the original path is universally faster. Preserve earlier evidence and do not select only favorable runs.

D01 local probe: eight authored synthetic exact-field tasks, separate from original byte fixtures; two detail-dependent tasks require explicit RECOVER and one full source retrieval. Two excluded warmups (one per arm), two repetitions by default, alternating arm order, same existing Router and prompt for both arms. Actual endpoint token usage retained per attempted call including recovery; unknown/malformed usage not imputed. Model replies must be exact answers, and detail answers without recovery fail even if guessed correctly. No tool execution or retries. Comparable-pair timing only if every measured pair has correct answers and complete usage and warmups pass. Reports not an acceptance gate. No real data, holdout, new dependencies, startup/download, or automatic promotion. Unit tests use fake Router, not actual inference. Cache uncontrolled; model identity not attested; no hardware resource claim.

Owner run from this development checkout with Python 3.13 and intended local llama-server already running at 127.0.0.1:8080 (do not run alongside other requests):
```powershell
python -B -m ruiki.distill_live_d01 --run-local --repeats 2 --output reports/distillation/live-latest.json
```
Use a dedicated report path. No live probe has been run by CI or this review. Results from an unverified endpoint cannot establish Qwen performance; record actual model/runtime/host configuration separately before claiming reproducibility. Existing R25/R26 protocol and release untouched.
