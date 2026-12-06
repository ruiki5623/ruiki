# R21 — architecture audit and exact-contract consolidation
2026-12-06. [Core](../../ruiki/core.py), [CLI](../../ruiki/chat.py), [tests](../../tests/test_fast_path.py), [benchmark](../../experiments/r21-path/bench.py), [raw measurements](../../experiments/r21-path/result.json), [full test output](../../experiments/r21-path/test-output.txt).

Owner feedback: plaintext workspace/backup is a confidentiality risk; many individually useful layers may cause duplicate work and unnecessary latency. This checkpoint changes an existing execution path rather than adding another architectural layer. Prior experiments remain available for reproduction.

## Actual path audit
- Known contract: R20 CLI confirms values, then Core.task calls dispatch_goal, which searches FTS for engineering, filters by exact ID, calls a deterministic selector, then invokes the hit in another transaction. Search checks eligibility for both fixture skills and invoke repeats checks for the selected one. Ranking and selector are redundant when trusted host already knows the contract.
- Natural-language routing: R13 Router uses a loopback subprocess to propose goal/inputs. Confirmed proposal now enters the same exact-contract path. The legacy selector path remains available when explicitly requested, including historical R18 benchmark. General retrieval remains necessary when the goal is genuinely unresolved.
- Learning/ingestion: R11 LearningRuntime.propose and R12 Core.propose contain overlapping staging logic. Core overrides the older method with quotas, deduplication and trace storage. Keep historical baseline; consolidate future implementation around Core, not both paths. Do not run R14 factoring or R11 induction in every request.
- Knowledge composition: R15 compiles typed trees to the existing kernel but uses its own ticket/approval path, distinct from R11 verified skill registry. Do not promote that path to production until host-owned adapter registration, common receipt/approval and invalidation semantics are reconciled. Avoid a second persistent policy engine.
- Transport: R7 LocalModel and R13 Router have overlapping loopback HTTP/request validation. Unify bounded transport later without mixing selection and intent schemas. R16 MCP uses a different protocol/process boundary, optional only. REA not actually integrated; Rust candidate remains uncompiled, not a runtime layer.
- Memory: R19 workspace and R20 scoped retrieval are explicit opt-in APIs, not automatically invoked by CLI. Keep user notes separate from evidence and permissions. Do not run memory search for exact arithmetic unless requested. Do not imply current stack is already fully consolidated.
- Integrity: R6/R9/R11/R12 recheck head, evidence, plan, receipt, review and trace integrity. Retain those checks. R9 receipt kernel hash alone does not attest every implementation module or authenticate a writer. Repeated plan decoding inside eligibility and execution may be another measured opportunity, but no cross-transaction eligibility cache without invalidation proof.

## Implemented change
Core.task accepts optional selector (default None). For an already confirmed exact contract, existing input/guard validation stays intact. One transaction joins current skill head to engineering catalog, calls the existing full _eligible chain, reads verified plan and executes the existing kernel. Missing or ineligible head returns None; integrity exceptions propagate. No FTS, no selector, no provider invocation. Explicit selector preserves legacy path, including selection-time pinning. CLI execute_confirmed now omits its deterministic selector, after confirmation; the demo and R18 runner retain their explicit historical selector. Exact lookup intentionally does not require the description to contain the word engineering: a description is not authorization; exact ID, domain and approved head are required. This is not a new arbitrary tool execution route. No schema change or dependencies.

## Actual execution
All 27 existing package/test Python blobs and R18 runner/fixtures plus R17 reference matched the main tree before editing. Linux CPython 3.13.5 SQLite 3.46.1. Targeted tests 10/10 in 0.533s. Full suite 118/118 in 12.611s (108 prior, 10 new). 100 arithmetic parity checks across scale and RPM, search disabled assertion, CLI route, incorrect guards, stale evidence, plan and trace tampering, absent head, changed description, domain mismatch and unknown contract. These are synthetic fixtures, not independent real-world or security tests.

Benchmark on disposable DB containing two seeded skills: 20 warmup calls per mode, then 7 batches of 200 identical confirmed scale calls per mode with alternating order, assert correct output each call. Median of batch mean time, excludes initialization, LLM and interactive confirmation; separate trace count on one call per mode includes SQLite internal traced statements.

| Metric | Legacy lexical-selector | Exact contract |
|---|---:|---:|
| Median ms/task | 0.400718995 | 0.118780525 |
| Trace statements | 52 | 14 |
| BEGIN IMMEDIATE | 2 | 1 |

3.37x speedup, 70.36% median time reduction for this specific workload. One exact-mode batch mean 0.35704548 ms is retained in raw data. No end-to-end speed, total RAM/VRAM or Windows performance claim. No Rust/GPU benchmark. Reproduce:
```powershell
python experiments/r21-path/bench.py
python -m unittest discover -s tests -v
```
Changed source, tests, benchmark, result and log blobs checked against local executed files.

## Confidentiality audit — open release blocker for sensitive data
R19 stores plaintext notes and source bodies in SQLite and makes plaintext backup files. Evidence spans, traces, catalog descriptions, WAL/journals, temp files, console output and backups may also contain private data. SHA-256 detects certain changes, not confidentiality or hostile modification. .gitignore is only an accidental-commit mitigation. A user with file access or malware running as the user may access data. Do not store sensitive records, secrets, or personal real-world datasets in this prototype. Use a private local folder and non-sensitive fixtures; do not publish databases/backups. No actual encryption implemented at R21.

R22 gate: compare vetted full-database encryption backend (including FTS, journaling and backup behavior) with narrower authenticated encryption for selected data. Full-db encryption is preferred if a supported Windows binding, licensing, reproducible install and measured overhead are acceptable. Field-only encryption may leave searchable metadata/evidence exposed and cannot be described as an encrypted workspace. Evaluate OS-protected keys, recovery/export key strategy, key separation and secret store, migration only into a new verified encrypted copy, fail-closed missing/wrong key, no plaintext fallback, no secret in logs/CLI args. Test encrypted backups, wrong key, tamper detection, crash/recovery, and plaintext scans of generated files; inspect residual original copies separately. Do not promise protection against malware with live session access or secure erase. No crypto implementation or external dependency approved yet.

## Revised roadmap
R21 exact route and audit (this slice complete; outstanding consolidation explicitly listed).
R22 encrypted storage and key management decision/implementation with negative tests.
R23 adaptive route policy: fast exact contract; normal local model with explicit memory scope; deep typed composition and optional providers under budget and approval. Route selection must not bypass authority. Avoid duplicate inference/serialization and additional always-on services.
R24 end-to-end profiling with cold/warm latency, model calls, real token usage, process-tree peak RSS/VRAM, whole-system RAM and installed size. Profile actual owner machine (48 GB installed, 32 GB system compatibility goal). Compare same task and model; report errors and startup separately.
R25 cognitive context integration only after disclosure, retention and budget gates. Continue independent cross-domain evaluations and real model smoke tests, not just increasing test counts.

R21 does not resolve plaintext, independent held-out evaluation, automatic cross-domain discovery, true sandbox, real local model or full unified runtime. Keep these as explicit limitations; no production alpha or competitor ranking yet.
