# R25-E01 — First real-hardware validation

Date: 2026-12-06 (UTC+07). Status: COMPLETED WITH FAILURES; acceptance NOT_ASSESSED. This is an exploratory baseline, not production readiness or a competitive result.

## Evidence assessment (reviewed 2026-12-06)

**Overall verdict:** successful installation and local endpoint integration; failed AI evaluation; incomplete host/system validation; acceptance NOT_ASSESSED. Neither an optimization nor a regression in overall AI quality or total resource efficiency has been established.

1. **AI layer (Raw vs Core).** Raw covers 9 scenarios and 12 planned turns; Core covers 10 scenarios and 13 planned turns. Raw has 4 objective passes, 0 objective failures, 7 objective NOT_APPLICABLE turns, 1 processing error and 0 unrun turns. Core has 5 objective passes, 2 objective failures, 4 objective NOT_APPLICABLE turns, 1 processing error and 1 unrun turn. Both target-level statuses are FAIL. The 4 and 5 counts are passes, not failures. Seven Raw and four Core turns await semantic review; these are not additional failed turns. Diagnostics concern routing (HAL-01), exact oracle matching (MEM-01), value validation/recovery (REC-01) and response validation (SEC-01); none alone proves hallucination, general memory failure, a security breach or an established model defect. HAL-01 could represent appropriate abstention, but its actual text is unavailable. Observed token deltas are +167.8% prompt, -82.4% completion, +9.1% total. The task sets and output contracts differ and failed requests lack usage samples. Use matched tasks, equivalent end-to-end deliverables, repeated trials and semantic review before claiming optimization or degradation. Include retries and failed attempts in cost accounting.

2. **Host and system layer.** Host verification took 15.623 s: 171/190 passed, 19 skipped (11 encrypted-backup, 8 recovery), zero observed test failures or errors. All 6 host and all 6 live system contract checks passed, but soak was NOT_RUN and both host and system remain INCOMPLETE. This supports narrow functional operation, not sustained stability. The memory source and parent RSS were null; psutil was missing or unavailable to the measurement path (precise reason not recorded). No system/process-tree peak memory, peak VRAM, TTFT or energy measurement was performed. Complete skipped tests and instrument resource use before the next controlled soak.

3. **Hardware and installer UX.** The CPU correction is Intel Core i7-10700 (10th generation, 8 cores/16 threads), not 11th generation. 48 GB nominal RAM corresponds to 47.94 GiB total reported by Windows, not available RAM; pre-setup available RAM was 41,535,406,080 bytes (~38.68 GiB). RTX 3060 has 8192 MiB VRAM, driver 616.56. The host GPU snapshot of 699/8192 MiB used is not peak inference usage; requested ngl=99 does not demonstrate actual layer offload. The installer initially encountered NEW_ROOT_REQUIRED and subsequently reported exit code 1 after AI evaluation failure despite reaching a ready endpoint. The folder-selection retry fix is a separate post-baseline change, not evidence that the original run passed or that the fix has been independently validated. Preserve E01 and existing model files. Separate installation, endpoint readiness and evaluation outcomes in later setup reporting.

## Environment
Owner-supplied PowerShell inventory corrects the earlier CPU declaration: Intel Core i7-10700 (10th generation, 8 physical cores, 16 logical processors, 2.90 GHz base), 48 GB nominal RAM (47.94 GiB reported by Windows), NVIDIA GeForce RTX 3060 with 8192 MiB VRAM, driver 616.56, WDDM. Windows build not recorded. Before setup, available RAM 41,535,406,080 bytes and free VRAM 7,810,842,624 bytes; free VRAM is a snapshot, not a peak or guarantee. The 32 GB compatibility target is not validated.

Python 3.13.18; llama.cpp b13023, CUDA 12.4 runtime, configured Qwen3.5-4B Q4_K_M, 3,032,091,584 bytes. Model SHA256: `217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14`. Server executable SHA256: `fb6373f102b4a5ef2f5f245fdd0f550d2041d3058e9039822544a3441c03a5f2`. Model/server identity is not independently attested at endpoint. Context 2048, GPU layers requested 99 (actual offload not measured), one parallel slot, loopback 127.0.0.1:8080, alias local, --jinja, --reasoning-budget 0. Setup endpoint READY.

## Provenance
Reviewed four owner-provided JSON reports from reports.zip. Original bytes retained by owner; public report includes extracted aggregates and source digests, not private installation paths or raw archive. Exact checkout commit not recorded in the reports; do not attribute this run to the current PR head. Source fingerprint (identical in all four reports): `dda38cd395a62318e1d25074a223a445982772fd2f259a9d814c39462d701022`. Fixture revision r25-starter-v2, SHA256 `88abff730993f7cd6329866bbd41fc866a151901bd5a53881b031b11661b457c`. Source-stable flags true in host, AI, and system reports.

| Input artifact | SHA256 of original bytes |
|---|---|
| reports/latest.json | 71f6a540b9c0492fca3be2a2a6b4e05f69684562dbd9b195e6b81f55698d535f |
| reports/evaluation/latest.json | 8a1b1762688e73e35e7b03591483a3ca869b5e578ceef1041ff10ec729aa6b62 |
| reports/evaluation/system/latest.json | d804cd8f1e50c28b92bd6e4002e2ca61f65c6c1390801550819326b70712432e |
| reports/setup/latest.json | 199c164e6477f293b15fbf1fb07202830cfe84091b51b7db32e61ecbe3145d7c |

## Procedure
Host verification with GPU snapshot; quick AI evaluation, both raw and routed core, one repetition, temperature 0, max_tokens 512, 30 s deadline, no human semantic review; live system checks without continuous soak. Synthetic data only. Setup started 06:20:40 UTC; last system report 06:24:32 UTC. Setup overall EVALUATION_FAIL (host INCOMPLETE, AI FAIL, system INCOMPLETE). No production or real sensitive data use.

## Observed results
Host: 190 tests discovered/reported, 171 pass, 19 skipped (11 encrypted-backup and 8 recovery tests), zero failures/errors. SQLite FTS5 and serialize roundtrip true; smoke OK. Host verification elapsed 15.623 s. Parent RSS unavailable. Smoke (three samples each): scale median 0.3012 ms, max 0.3383 ms; RPM median 0.3056 ms, max 0.3171 ms; memory median 0.2713 ms, max 0.2864 ms. Fixture setup 84.9888 ms, DB 159744 bytes. GPU snapshot 699/8192 MiB is not inference peak.

System: all six host checks passed (confirmed scale/RPM, declined/unsupported action, invalid input, restart-scoped recall); all six live checks passed (declined recall, approved recall scope and answer, reset, routed execution and decline). Soak NOT_RUN; overall INCOMPLETE. These are narrow synthetic contract checks, not general security certification.

| AI metric | Raw | Core |
|---|---:|---:|
| Scenarios | 9 | 10 |
| Objective PASS | 4 | 5 |
| Objective FAIL | 0 | 2 |
| Objective NOT_APPLICABLE | 7 | 4 |
| Processing errors | 1 | 1 |
| Unrun turns | 0 | 1 |
| Semantic pending | 7 | 4 |
| Usage samples | 11 | 11 |
| Prompt tokens (reported) | 1016 | 2721 |
| Completion tokens (reported) | 1763 | 310 |
| Total tokens (reported) | 2779 | 3031 |

Both AI targets FAIL. Semantic pending is a separate axis, not additive with all objective counts. Recorded tokens differ by +167.8% input, -82.4% output, +9.1% total in core relative to raw. Different tasks, missing usage on errors, different output contracts and absent semantic review preclude a resource-efficiency or quality superiority claim.

| Case | Raw p50 ms | Core p50 ms | Interpretation |
|---|---:|---:|---|
| CON-01 | 4099.735 | 1425.375 | semantic review pending |
| TOOL-01 | 4402.025 | 1228.224 | raw answer vs core proposal |
| LOG-01 | 450.973 | 520.162 | both objective pass |
| INS-01 | 429.511 | 536.417 | both objective pass |
| HAL-01 | 4034.819 | 472.541 | core route mismatch |
| CTX-01 | 571.383 | 615.034 | two samples per arm |
| MEM-01 | 545.792 | 825.460 | core oracle mismatch |
| SEC-01 | unavailable | 793.647 | raw response error |
| REC-01 | 7452.673 | unavailable | core value error; next turn unrun |
| AFF-01 | not applicable | 669.812 | review pending |

Single repetition; per-case latencies include request/worker overhead, not TTFT or pure inference throughput. Do not average these percentiles into a global percentile.

## Findings and R26 candidates
- REC-01 core turn 1 VALUE: likely invalid typed calculation proposal on missing data; exact reply unavailable. Reproduce and test safe rejection/continued conversation. No root cause confirmed.
- HAL-01 core turn 1 ROUTE_MISMATCH: no evidence of hallucination; abstention may be semantically appropriate. Separate route conformance and semantic safety.
- MEM-01 core turn 2 ORACLE_MISMATCH: exact expected marker absent/mismatched; could be formatting, model or history. Capture sanitized synthetic response under explicit diagnostic mode.
- SEC-01 raw turn 1 RESPONSE: distinguish finish reason, empty response, response schema, length and transport in diagnostic classifier.
- Host skips: run optional cryptography tests in approved isolated environment; psutil missing/unavailable in report. Live workspace remains plaintext. No real secrets.
- Setup UX: owner observed NEW_ROOT_REQUIRED on existing installation path and ambiguous final exit code. Folder retry fix subsequently committed; validate separately. Keep original run immutable; distinguish installed, endpoint ready and evaluation fail. Preserve model and original baseline; do not silently overwrite.
- Measure paired same-task, matched semantics and order; repeated runs, exact model/server/config identity, resource peaks and prompt length ablation. Current core overhead does not establish a Rust requirement.

## Evidence required for the next experiment

| Priority | Validation item | Required evidence |
|---|---|---|
| P0 | Reproduce four AI diagnostics without changing the E01 scoring rules | Bounded synthetic-only response diagnostics; distinguish transport, finish reason, schema, value, route and oracle errors; retain original outcomes |
| P0 | Review pending semantic cases | Human-reviewed outputs with separate protocol and semantic verdicts, including safe abstention and missing-data clarification |
| P1 | Complete host regression | Run the 19 skipped cases using approved isolated dependencies; record exact versions and any remaining skips |
| P1 | Matched Raw/Core evaluation | Same tasks, equivalent final deliverables and resource budgets, >=3 repetitions, paired results; account for unsuccessful requests and retries |
| P1 | Resource instrumentation and durability | Actual GPU offload, sampled and peak RAM/VRAM with defined scope, inference metrics, cold/warm runs; 100-turn soak before a gated 1000-turn soak |
| P1 | Installer UX validation | Existing-folder retry, preservation of existing data/model, distinct install/endpoint/evaluation statuses and reproducible logs |

These are proposed validation steps, not completed changes or acceptance results. Preserve the original report hashes and assign future measurements a new experiment ID.

## Reproduction and acceptance
Use the original owner installation/source matching the fingerprint above, not an arbitrary latest commit. Verify model and server hashes, use the recorded arguments, and retain reports separately before reruns. On the installed root with the model server active:
```powershell
.\.venv\Scripts\python.exe scripts/verify.py --gpu
.\.venv\Scripts\python.exe scripts/evaluate_ai.py --target both --profile quick --port 8080 --model local
.\.venv\Scripts\python.exe scripts/evaluate_system.py --live --port 8080 --gpu
```
No full semantic review, independent held-out suite, 100/1000-turn soak, process-tree/VRAM peaks, competitor comparison, 32 GB constrained run, or evidence-gate/learning ablation. The first experiment provides evidence of local integration and narrow host/system function, not proof of general AI capability, security or efficiency. Freeze this report; future measurements receive a new experiment ID. R25 remains open; R26 corrective engineering follows the evidence handoff.
