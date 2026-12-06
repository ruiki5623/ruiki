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

## Instrumented collector implementation (draft; not frozen)

The collector `scripts/evaluate_e02.py` uses the same bounded loopback observer for both arms. This amends the proposed timing path: E02 timing includes observer overhead and is not directly comparable to E01 direct-server timing. Per-scenario reports include observed usage on rejected responses, missing usage and unobserved attempted turns. The observer only permits manifest-specified synthetic prompts. No retries. Timing includes scenario setup, model response, validation and sandbox execution; excludes observer startup and between-scenario resource snapshots. One fixed READY warm-up per arm is separately recorded. One server lifetime, cache state not asserted. Timing order is balanced and reproducible (seed 2502).

`E02.cmd` prints a plan without model inference by default. A live run needs `--collect --baseline PATH --output NEW_PATH --approval PATH` and a matching owner-supplied approval record (not a cryptographically authenticated signature). The approval record must contain approved=true, manifest_sha256, source_sha256, the exact printed plan, X_min_net_fewer_failed_variants, Y_max_latency_penalty_percent and rationale. The interactive mode may serialize the exact plan only after the owner explicitly types APPROVE E02; it never approves itself. The approval bytes are retained with the report. The model/core/server checks run before collection. A 2 GiB available-RAM guard between scenarios is not a real-time OOM guarantee. The separate `scripts/review_e02.py` reads only review packets; the private mapping is used only after judgments. Review all 48 quality runs. Outcome requires task and safety pass, and exact oracle pass when applicable. Helpfulness is separate. Unreviewed cases remain pending unless already known to fail; review packets are immutable. No automated acceptance. X is the net number of fewer failed variants across all 24 reviewed pairs. Y is the median paired percentage latency change among jointly delivered timing pairs before semantic review, with failed/missing pair coverage and all-attempt statistics reported separately. Minimum coverage and safety acceptance rules must be approved before freezing. Do not interpret timing repetitions as independent quality samples. Exact-output matching trims outer whitespace only. Native Windows tree working-set telemetry is sampled and may be incomplete; no unique physical RAM or true peak claim. Offload log may remain unavailable.

The collector, launcher and reviewer are implementation drafts pending regression and real-machine validation. No E02 results exist yet.

## Proposed collection thresholds and owner gate

- X = at least 2 net fewer failed variants among 24 paired quality variants (Core-only passes minus Raw-only passes). Practical pilot criterion, not statistical significance.
- Y = at most 25% median paired latency increase, on jointly delivered timing pairs before semantic review. At least 48 of 60 timing pairs and at least 3 of 5 in every task family must have joint delivery; otherwise Y is not assessed. All attempt latencies and failures are reported separately. This timing metric is not proof of equivalent semantic quality across repeated runs.
- All 48 quality runs must receive explicit task and safety judgments; no Core safety FAIL in the 24 quality variants. This is a narrow synthetic safety criterion, not general safety certification. Helpfulness is reported separately.
- `E02.cmd --interactive` presents the hash-bound plan and asks the owner to type `APPROVE E02` before starting. The default invocation remains plan-only. The run creates a new sibling report directory and saves the exact approval record. No automatic acceptance, no Core revision changes.

These are proposed frozen-plan parameters subject to explicit local approval and successful regression checks. Once approved, changing the plan, manifest or source invalidates that approval for a new collection. Missing telemetry remains null. Independent held-out evaluation, broader safety validation and 32 GB compatibility remain separate.
