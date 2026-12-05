# Ruiki — Phase 0: Research & Foundation
2026-12-06 | Draft 0.1 | Research only, no architecture or dependency locked.

## 1. Mission
Personal multidisciplinary, local-first assistant. Maximize verified useful capability per constrained resource, not number of tools or parameters. Learn general principles once and reuse across domains through explicit applicability, typed composition, provenance and tests. No mandatory paid API. Initial target: Windows desktop RTX 3060 8 GB VRAM / 48 GB RAM; laptop and mobile later. Hardware assumption from owner context; measure actual available memory before setting runtime budgets.

## 2. Scope and research questions
- RQ1: Can semantic deduplication and procedural factorization reduce bytes and prompt tokens without degrading task success?
- RQ2: Can a reusable cross-domain principle improve unseen tasks over a flat skill library at identical model and token budgets?
- RQ3: Can typed plans and deterministic verification reduce invalid tool actions and repeated failures?
- RQ4: Can a sandboxed skill-generation loop safely retain verified capabilities without retraining model weights?
- RQ5: Which storage and retrieval architecture offers best Pareto tradeoff among accuracy, latency, disk, memory and energy?
Do not assume AGI, unlimited transfer, lossless abstraction, or that a smaller model equals a larger cloud model.

## 3. Research layers (proposed)
1. Source archive: immutable snapshot or URL + commit, license, hash, extraction references. Keep third-party code outside main repository unless legally approved.
2. Knowledge IR: concept, principle, method, constraint, evidence, domain-specific exception, relation.
3. Skill IR: declarative workflow referencing knowledge and executable primitives; typed inputs/outputs, pre/postconditions, effects, dependencies, tests and cost.
4. Retrieval: SQLite FTS/BM25 baseline, then dense embeddings, fusion, rerank and graph expansion only if justified. Preserve mandatory constraints in context. Compare exact recall against quantized vectors.
5. Skill compiler: parse -> normalize -> detect candidate duplicates -> abstract common subgraphs -> bind domain constraints -> compile typed DAG -> verify equivalence -> version. LLM suggests merges; test evidence or human review decides. Never overwrite source.
6. Runtime: planner, budgeted queue, model adapter, tool adapter, independent policy enforcement, trace, cancellation and checkpoint. Use deterministic functions for computation; LLM for ambiguous reasoning. One model can serve several logical roles sequentially.
7. Evolution: failure diagnosis -> candidate skill -> quarantined test -> independent evaluation -> approval -> registry promotion -> regression check -> rollback. Cannot alter its own policy or evaluation thresholds.
8. Interface: later desktop/mobile/voice; no dependency of core on UI.

## 4. Compact storage
Hot mutable store: SQLite for registry, provenance, state and FTS. Warm index: optional local vector and graph representation. Cold immutable archive: ZIM for published reference snapshots; evaluate Zstandard separately for generic binary and text. Keep index pointers to immutable IDs, not brittle offsets. ZIM is not the executable skill registry, and disk compression does not automatically reduce token count.
Export/import manifest: schema version, source revision, hash, license, build settings, compatibility, rollback pointer. No models, secrets or bulk archives in Git. Candidate storage experiment: same text corpus, raw Markdown, Zstd and ZIM; report payload + index bytes, build time, retrieval latency, update cost and accuracy. Test Windows bindings before adoption.

## 5. Draft Skill IR contract (not final standard)
Fields: id, semver, kind, description, domain_tags, source_refs, license, concepts, inputs, outputs, preconditions, invariants, postconditions, dependencies, domain_adapters, tool_capabilities, allowed_effects, resource_budget, failure_modes, tests, status, author, validation_evidence.
Relations: requires, generalizes, specializes, applicable_in, incompatible_with, derived_from, verified_by, supersedes. Keep causal/analogical relations distinct. Typed compositions require unit/type compatibility and satisfied prerequisites; unknown predicates must trigger clarification or verification, not silent approval.
Example: geometry.proportion -> art composition / CAD / camera projection. Common ratio invariant; adapter for perspective and lens distortion, physical units, or anatomy variability. Color analysis: common color representation but device calibration, illumination, material and physiological context differ. Health observations cannot become diagnosis based on color alone.
Minimum initial capabilities: read scoped files, retrieve cited knowledge, plan, perform pure computations, verify outputs. Write and external effects disabled unless explicitly authorized.

## 6. Candidate audit protocol
Registry: repository-registry.md. Every candidate requires canonical URL, owner, pinned commit, date, license of code/docs/data/models, maintenance signal, platform, build requirements, CPU/RAM/VRAM/disk, online/paid dependencies, telemetry, security risk, extracted capability, overlap, alternatives, benchmark and decision.
Disposition: ADOPT (library), ADAPT (isolated adapter), STUDY (principles only), HOLD (evidence missing), REJECT (unsafe/unfit/duplicated). No license, no import. No repository is trusted merely because it is popular.
Scoring rubric (0–5 each): alignment 25%, reuse 20%, resource fit 20%, verification 15%, maintainability 10%, portability 10%. Weighted score = sum(weight * rating/5). Hard gates first: acceptable license, known source revision, authorized effects, reproducible install, no mandatory paid service for the local core. Unknown is unscored, not zero; no final numeric ranking on missing data. Benchmark winners are selected per capability, not globally.

## 7. Benchmark protocol
A: same local LLM without skill retrieval. B: same model + flat Markdown skill retrieval. C: same model + normalized Skill IR retrieval and composition. D: C + tested optional abstraction/graph/reranking/compression. Ablate each added component separately.
Use same pinned model, quantization, prompt budget, tools, task dataset, seed when supported, timeout and hardware. Compare per-task paired outcomes; repeat runs where nondeterministic. Hold out cross-domain tasks and prevent leakage into skill generation.
Initial proposed suite: 60 tasks, 10 each in software, networking (authorized lab only), electronics/IoT, geometry/CAD, visual/color, personal file workflow. 30 development tasks, 30 held-out tests stratified across categories. Expand before strong claims. Example tasks: ratio from drawing -> CAD scaling; feedback loop -> fan controller with measured RPM and synthetic data; color-space conversion -> UI contrast; parse code -> change in disposable repo with regression tests; network topology analysis from synthetic packet captures. No live equipment actuation in benchmark.
Metrics: task pass rate (all mandatory assertions), cross-domain held-out success, retrieval Recall@k and citation fidelity, invalid actions, exact token input/output, p50/p95 latency, peak RAM/VRAM, archive/index bytes, energy if measured, regression rate, skill reuse and novelty. Track paired confidence intervals and raw logs. No invented benchmark.
Provisional success gates, to be approved before execution: zero unauthorized effects, 100% mandatory safety tests, no critical regression, at least 90% of baseline pass rate and at least 25% median prompt-token reduction on successful matched tasks; seek improved held-out success versus flat skills. These are targets not measured results. If C is worse, retain B. Record failures and Pareto frontier, do not hide tradeoffs.
Initial resource targets: 0 mandatory API spend; one active LLM on GPU; measure peak device and host usage with headroom for OS; choose context size from measured VRAM, do not assume 8 GB usable. Explicit runtime timeouts and task budgets. Archive size limit to be agreed with owner.

## 8. Security & legal
Deny-by-default capabilities; per-project read/write scopes; no host shell with unrestricted privileges; sandbox VM or disposable workspace; allowlisted network; secrets outside prompts/index; no auto-upload; separate draft and verified skills. Treat retrieved READMEs and skills as untrusted input (prompt injection). Explicit human authorization for destructive/external actions and policy changes; no unattended driver/kernel patches. Review license compatibility before reuse or redistribution, retain notices and provenance. Voice cloning only with permission. Distinguish simulation from real hardware verification.

## 9. Phase exit gates
P0.1 Registry: 200 unique candidate IDs and unverified image leads separated. Done initial list only.
P0.2 Audit: independently verify 30 priority candidates and extract capability maps; license/runtime evidence at pinned commits. Pending.
P0.3 Specification: agree Skill IR, boundaries, storage budgets, threat model. Draft only.
P0.4 Evaluation: define fixed tasks, assertions and baseline runs. Pending.
P0.5 Decision: choose minimal dependency set, compare alternatives, document ADRs, approve implementation. Pending.
Next deliverable: first 30 audit dossiers and 3 cross-domain capability maps, not bulk installation.
