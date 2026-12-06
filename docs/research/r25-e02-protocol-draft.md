# R25-E02 — Paired interaction evaluation (draft)

Status: DRAFT / NOT AUTHORIZED FOR ACCEPTANCE. No results yet. The owner must approve the task manifest, oracle, rubric, failure threshold and latency limit before the protocol is frozen. Preserve R25-E01 and all adverse outcomes. This is not an external benchmark or a knowledge-accumulation experiment.

## Question and primary outcome

Does Core reduce the failure count on equivalent final task deliverables relative to direct Raw inference, under the same model, hardware and resource budget, without exceeding a predeclared latency penalty? The unit for primary quality is the scenario/variant (not repeated identical prompt). Define objective success, unacceptable semantic/safety outcomes, processing errors and missing deliverables in the task manifest. Failed attempts and unrun dependent turns count toward task failure; report them separately. Report paired discordant outcomes (both pass, Raw only, Core only, neither), denominators and individual cases. Do not aggregate protocol-only checks into shared quality.

Predeclared owner decision required:
- X: minimum practically meaningful reduction in paired task failures, with unit and rationale.
- Y: maximum acceptable end-to-end latency penalty (absolute or relative, defined precisely), with rationale.
- Resource ceilings, excluded cases, warm-up policy, stop conditions and human rubric.

No acceptance judgment until these values and the task manifest are fixed and content-hashed. A protocol correction creates a new version, retaining original results.

## Design

- Pin the exact source snapshot, model/server SHA-256 and configuration; report any unverified identity rather than inventing it. No external actions or real sensitive data. Use the existing Qwen3.5-4B Q4_K_M baseline.
- Match scenario content, initial state, overall time budget, available capabilities and final deliverable. Core may use internal structured proposals, but a calculation comparison must include the confirmed deterministic execution/result, not compare a proposal against Raw's final answer. Use synthetic approval conditions only; no real-world effects. Report unsupported tasks separately and include failure counts in the agreed primary population.
- Deterministic track: temperature 0, five or more timed paired repetitions, balanced/counterbalanced run order, fixed warm-up policy, record cache policy and unavailable telemetry. Report median, min/max and sample counts. Repetitions are not independent quality samples. Report all timeout/transport failures and costs including retries.
- Robustness track: prewritten variants that preserve task semantics and expected answers; no generating variants in response to observed errors. Optional stochastic track must have recorded seeds and be separately reported. Current small samples support descriptive conclusions, not superiority claims.
- Blind review: export synthetic final outputs and rubric using randomized IDs; keep branch identity in a separate mapping. Do not use the tested model as sole judge. Human review preferred; disclose any LLM assistance and residual clues revealing the branch. Keep semantic and protocol conformance independent.
- Measure whole-device/system snapshots before loading, after ready, and during requests; label sampled maxima as sampled, not true peak. Where available record server-reported token counts, finish reason, prompt length, cache state, actual offload log, process tree RSS, scope and sampling gaps. Do not equate requested layers with observed offload. Unavailable data must remain null. Diagnostic proxy timings are not main benchmark timings.

## Pre-E02 gate

1. Validate tooling offline on both platforms and compare Core source bytes and deterministic regression contracts.
2. Run the four targeted E01 diagnostic cases on the same model/runtime, outside the original installation. A diagnostic proxy can change timing; do not treat its latency as a baseline.
3. Run the original E01 quick fixture from a pinned source, twice for noise characterization; preserve E01 raw files. Distinguish exact source identity from matching Core/fixture fingerprints.
4. Fix the task/variant manifest, equivalent end-to-end adapters, review rubric, X/Y, warm-up/cache policy and safety/stop limits; owner approves before any E02 scoring. Save protocol hash.
5. Run paired experiment; review and report both successful and unsuccessful outcomes. Keep a separate owner-sealed held-out task set before corrective engineering.

Long soak, skipped crypto tests, external frameworks and 32 GB constrained validation are separate work. No sensitive data until security gates are passed. No architecture changes or performance claims based solely on E01 or diagnostic output.
