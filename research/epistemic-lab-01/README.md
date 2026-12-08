# Ruiki — Epistemic Lab 01

2026-12-08 | Exploratory development fixture, NOT_ACCEPTED. Not part of R26b or the private holdout. Python 3.13.5 in the assistant's execution environment; no external packages, network, model or real-world data. No GitHub or Core changes.

## Run

Extract the ZIP to a new directory and run `python -m unittest -v` from that directory (or `uv run --no-project --python 3.13 python -m unittest -v` if using uv). Existing model installation is not required. `test-results.txt` is the actual local test output. No installation or admin rights required. The script does not read/write other files or call external tools.

## Findings

25 unit tests (21 ledger and 4 bounds tests) passed. Tests are written alongside the implementation, not independent or blinded. One test enumerates missing binary potential outcomes for 81 combinations of arm sizes and observed counts: sum_{n=1..3}(n+1)^2 in product form = (2+3+4)^2. Exact rational bounds matched exhaustive enumeration. This is a narrow algorithmic demonstration, not evidence of model accuracy.

- Unverified assertions cannot create a supported claim by repetition. The fixture, not the model or user, assigns verification status and source origin.
- Claim and scope identifiers must match exactly. No semantic equivalence, universal claim matching, scope inference or exception detection.
- Conflicting verified support and refutation are kept as CONFLICT rather than majority voting. This is deliberately conservative, not a universal rule for weighing evidence quality.
- Dependency rules consist of OR alternatives of AND prerequisites. Revocation disables dependent supports while independent alternatives remain. Contradicted premises cannot justify new derived claims. Only backward references to existing nodes are permitted, so graph cycles cannot be submitted.
- `SUPPORTED` means there is a surviving declared verified support, not that a claim is objectively true. `REFUTED` means surviving negative support with no surviving positive support. `UNKNOWN` means neither. `CONFLICT` means both.
- For 82/100 treated successes versus 67/100 control successes, the observed difference is +15 percentage points. With binary outcomes, consistency and no interference, without assuming exchangeable assignment, the finite-population average causal effect is only bounded by [-42.5, +57.5] percentage points. The interval is not a statistical confidence interval, and is not a causal inference about any real hospital.

## Limitations and next experiments

Trust flags, provenance labels, rule semantics and scope IDs are supplied by a trusted test harness. The Python object is not a process-level security boundary; any caller with write access can tamper with it. It does not authenticate sources, infer source dependence, validate an inference rule's meaning, discover unknown unknowns, check whether the input assumptions are true, understand natural language, or prove correctness of a system. Origin labels are not a measure of independent evidence. Conflicts use conservative monotone pruning; provisional conflicting derivations can over-block valid supports, so this is not a complete TMS/ATMS or non-monotonic logic implementation. Node-count caps do not bound all CPU or memory costs; long identifiers and wide support sets are not bounded by bytes; no scalable persistence or concurrency, and no benchmark on target hardware. The tests are small and synthetic, with no real LLM or security penetration test. Do not merge this prototype into Core. Next compare a topological justification baseline with TMS/ATMS under late conflicts, multiple justifications, adversarial schema and strict byte/work budgets; require independent test fixtures before adoption.

## Source references

- Ruiki research registry, branch snapshot f6882119fcd91389c8d9adf848a9bbd7c935b7ed: docs/research/repository-registry.md, foundational-research-registry.md, research-reset-v2.md and r26b-prompt-ablation.md.
- Jon Doyle (1979), A truth maintenance system: https://doi.org/10.1016/0004-3702(79)90008-0 (registry reference, not full-text audit).
- Johan de Kleer (1986), An assumption-based TMS: https://doi.org/10.1016/0004-3702(86)90080-9 (registry reference, not full-text audit).
- W3C PROV overview: https://www.w3.org/TR/prov-overview/ (provenance semantics, not a guarantee of truth).
- DoWhy documentation: https://www.pywhy.org/dowhy/v0.11/user_guide/causal_tasks/estimating_causal_effects/index.html (explicit modeling, identification, estimation, refutation).
- Charles Manski, Partial Identification of Probability Distributions: https://link.springer.com/book/10.1007/b97478 (registry reference, not full-text audit).
- OpenNARS AIKR: https://github.com/opennars/OpenNARS-for-Applications (registry reference).
