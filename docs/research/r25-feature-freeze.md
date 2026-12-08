# Feature freeze — R25 experiment / R26 corrective engineering
Effective 2026-12-06. Owner approved the R25/R26 direction. This is an experimental gate policy, not a completed experiment.
Base main: 8260d0d2f029e9cbf7a3678cce129f019fdfede7. Evaluation changes are reviewed in PR #2; main remains unchanged until verified.

## Freeze policy
Allowed: reproducibility, evaluation harness/oracles, data provenance, instrumentation, reporting, narrowly scoped correctness/safety fixes that block valid measurement. Add a regression test and explain why each production-code change is necessary. Disallowed: new capabilities, new providers, autonomous code changes, expanding repository ingestion, Rust/C++ rewrite, generalized tool execution, architecture expansion. No sensitive data, real accounts, arbitrary tool/server execution or unreviewed downloads. MCP and composition remain research-only. No automatic merge/release.

## Acceptance stages
| Gate | Evidence required |
|---|---|
| R25.1 environment | Real Windows install, Python/SQLite, actual GPU/VRAM, trusted model and server digests/version/config, disk, CPU fallback, offline behavior |
| R25.2 host | Full verify suite with zero failures/errors/skips, smoke, independent negative tests |
| R25.3 model | Raw vs routed conversation, strict contract score separately from semantic safety/utility, human-reviewed Vietnamese, held-out tasks and repeat variance |
| R25.4 research | Fixed independent oracle; no-skill, guarded flat, evidence-disabled experimental clone, full Ruiki; ablation for retrieval, composition, learning and rollback; record unsupported tasks |
| R25.5 resources | Cold/warm latency, server usage, sampled process-tree memory and GPU usage with explicit limitations, 100/1000-turn continuous session, report retention; stop on OOM, unsafe effects or instability |
| R25.6 baselines | Matched supported tasks, equal resources, disclose unsupported tasks and differing semantics; Hermes/OpenJarvis only after compatibility and safety review |
| R25.7 evidence | Freeze exact code/fixtures/model/config, reviewed results incl. negative findings, outstanding blockers and reproducible R26 issue list |
R25 can finish with negative findings. No production readiness claim. R26 starts after R25 evidence handoff; only remediation, profiling, simplification and paired regression, no feature expansion. R27 undecided.

## Central research question
At equal model/hardware/resource budget, do bounded typed, reusable, evidence-gated skills improve reliable task success or reduce total cost relative to simpler baselines? A null/negative result is valid. Prespecify hypotheses, measurement and held-out splits. No oracle leakage; use independently authored and reviewed fixtures. Distinguish mathematical oracle correctness from semantic evidence entailment and real-world applicability. Include ingestion/maintenance cost, not just inference. See competitive-evaluation.md and r25-evaluation-plan.md.

## Review-derived backlog (provisional severity, scope-specific)
- P0 SEC-01 plaintext live workspace and logs/backups; non-sensitive fixtures only; require live encryption/key lifecycle before sensitive data use.
- P0 SEC-02 MCP direct child termination not process-tree sandbox; keep disabled for untrusted providers.
- P0 SEC-03 trusted-host approvals and composition tickets are not independent authenticated permissions; no untrusted callers.
- P1 ARCH-01 reconcile composition receipts, adapters and common authorization; preserve invariants.
- P1 DB-01 128 historical learning row quota can exhaust; design retention with dependency/rollback safety.
- P1 DB-02 evidence revisions and source bodies lack general retention/resource quotas; measure retrieval cost and storage growth.
- P1 MEM-01 six-pair/4096-byte session cap; measure eviction and failure, do not silently increase.
- P1 MEM-02 keyword/scoped explicit recall, no automatic long-term inference; evaluate recall separately.
- P1 PERF-01 per-request Python worker + duplicated HTTP/JSON validation; measure startup vs server time before changing.
- P1 PERF-02 no verified Windows, model, process-tree/GPU peak or sustained load evidence.
- P1 SET-01 offline installer copies code and optional GGUF, does not provision model server; Python 3.13 and optional crypto dependency gaps.
- P1 EVAL-01 scorer, per-case diagnostics, independent holdouts, actual execution and continuous soak; measurement blocker, allowed during freeze.
- P2 MNT-01 inherited runtime overlap, README navigation/CI/release documentation; license owner decision. Do not claim open source without license.
- Research-only: source origin labels do not prove independent sources or semantic entailment; learning grammar limited to known contracts. Test false support, contradictions and stale sources; do not equate internal receipts with external truth.

## Evidence status
R25c records 175/175 historical Linux tests, not reproduced here. R17 and R21 measured synthetic optimizations; R18a guarded flat matched Core accuracy and was substantially faster for the narrow deterministic tasks. No model/Windows/competitive acceptance. External Gemini/Claude review concerns have been summarized, not treated as code audit evidence. PR #2 remains draft until tests run and reviewer accepts. All unmeasured gates are NOT_RUN or BLOCKED, never PASS.
