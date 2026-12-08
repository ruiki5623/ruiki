# Ruiki — Problem-first AI research map (initial survey)

Scope: 2026-12-08. Existing inventory: 213 software leads + 12 foundational references, snapshot f6882119fcd91389c8d9adf848a9bbd7c935b7ed. Non-exhaustive targeted desk research, not audit of all candidates. Existing IDs denote registry entries, not approved dependencies. New leads below are suggested, not yet registered. No upstream software executed. Only the standalone synthetic lab was tested. Preserve R26b experiment, private holdout and branch.

| ID | Failure mode | Existing or proposed method / lead | Proposed falsification test |
|---|---|---|---|
| A01 | Hallucination, invented citations | TruthfulQA (new); R112 Ragas; claim/source linking | Invented citations and source entailment; answerable controls |
| A02 | Sycophancy / authority bias | R113 Promptfoo; new CheckList | Same facts with opposite user opinions; retain justified conclusion |
| A03 | Unknown or missing variables | R207 OpenNARS, F008, F010; set-valued answers | Observationally identical worlds with opposing causal effects |
| A04 | Confounding / aggregation reversal | R209 DoWhy, R210 EconML, F011 | Simpson reversal, case-mix, hidden confounder sensitivity |
| A05 | Duplicated / correlated sources | R213 PROV; origin lineage | 100 mirrors of one source plus one contradictory observation |
| A06 | False universal, domain shift | R211 Clingo; explicit scope & preconditions; new MAPIE for suitable calibrated tasks | Transfer across different domains, omitted exceptions |
| A07 | Confidence not calibrated | New MAPIE; selective prediction | Risk–coverage curves, distribution shifts, abstention costs |
| A08 | Bad group coverage / selection bias | New Fairlearn; data contracts | Compare performance and missingness by meaningful group; unknown groups not assumed represented |
| A09 | Stale knowledge / conflict | R086 Graphiti, F004/F005 TMS/ATMS | Late contradictory evidence; independent support preserved |
| A10 | Retrieval misses evidence or conditions | R093 SQLite FTS, R061 sqlite-vec, R072 GraphRAG, R112 Ragas | Known-source retrieval, exception recall, negative retrieval |
| A11 | Context lost due to compression | R059 LLMLingua; lossless required fields | Compress then check conditions, evidence IDs, final task success |
| A12 | Schema and wrong route | R041 llama.cpp GBNF, R020 Pydantic | Invalid type/goal, valid-but-wrong intent, no permission escalation |
| A13 | Tool results misread / fabricated success | R031 LangGraph, R115 Hypothesis | Exit code inconsistent with postcondition; verify actual outcome |
| A14 | Unit / numeric errors | R119 SymPy, R120 Z3 | Mixed units, missing numeric inputs, invalid dimensions |
| A15 | Unsafe actions and prompt injection | R195 OPA; new AgentDojo and garak | Synthetic untrusted document instruction; block unauthorized effect, preserve legitimate task |
| A16 | Secret or personal data leakage | R194 Gitleaks; ACLs and local redaction | Synthetic secrets, per-user context isolation, no external calls |
| A17 | Skill retention after false success | R101 Voyager, R201 Hermes, R115 Hypothesis | Positive traces with falsified feedback; held-out negative controls |
| A18 | Harmful transfer / incompatible composition | R102 DreamCoder, R120 Z3; typed contracts and effects | Same structural pattern different physical conditions |
| A19 | Self-improvement overfit / reward hacking | R104 DSPy, R205 Hermes evolution, R106 evals | Frozen evaluation, task success vs proxy, no self-modified threshold |
| A20 | Unbounded agents / resource starvation | R041 llama.cpp, R137 psutil, R206 Kimi C | Time/byte/token caps, interruption, exhausted budgets |
| A21 | Memory poisoning / write amplification | R093 SQLite; append-only records and quarantine | Repeated unverified writes, concurrency and crash recovery |
| A22 | Toolchain drift / dependency supply chain | R193 Trivy, R130 Git, R058 uv | Lock digests, replay after dependency change, downgrade/rollback |
| A23 | Observability / reproducibility failure | R135 OpenTelemetry, R136 Prometheus; new Inspect AI | Replay attempt accounting, missing event, independent scorer |
| A24 | Protected policy changed by model | R195 OPA, R212 Lean4 | Deny policy change via untrusted agent; separate audited maintenance path |
| A25 | Physical-world sensor failures | R145 python-control, R146 SciPy, R141 MuJoCo | Simulation: stale sensor, contradictory sensor, actuator fault |
| A26 | Human automation bias / misuse | NIST AI 600-1; risk-tier UI | Clear uncertainty, alternatives and evidence; confirm consequential actions |

## Suggested new software leads (not registered)
- https://github.com/sylinrl/truthfulqa — benchmark for common falsehoods; does not verify all facts.
- https://github.com/marcotcr/checklist — behavioral testing beyond aggregate accuracy; maintenance/compatibility needs review.
- https://github.com/scikit-learn-contrib/MAPIE — conformal prediction and risk-control methods, subject to calibration assumptions; not a general-purpose LLM truth probability.
- https://github.com/fairlearn/fairlearn — group fairness measurement and mitigation, limited by observed groups and meaningful metrics.
- https://github.com/ethz-spylab/agentdojo — tool-agent prompt injection environment, use isolated synthetic tasks only.
- https://github.com/NVIDIA/garak — model vulnerability probes, not proof of security.
- https://github.com/UKGovernmentBEIS/inspect_ai — evaluation framework, inspect sandbox and scorer assumptions.

Primary documentation consulted for this survey: https://www.pywhy.org/dowhy/v0.11/user_guide/causal_tasks/estimating_causal_effects/index.html ; https://github.com/ggml-org/llama.cpp/tree/master/grammars ; https://github.com/microsoft/LLMLingua ; https://github.com/MineDojo/Voyager ; https://github.com/open-policy-agent/opa ; https://github.com/promptfoo/promptfoo ; https://www.w3.org/TR/prov-overview/ ; the seven new lead pages listed above. NIST profile reference https://doi.org/10.6028/NIST.AI.600-1 (initial search excerpts only). No pinned upstream source or dependency audits in this round.

## Priority after existing gates
1. Keep evidence rules out of mutable prompt. Test fail-closed authority boundary and typed output independently; constrained generation only enforces supported syntax, not intent or truth.
2. Test evidence state and dependency revision on independent fixtures. Compare a flat baseline with explicit AND/OR supports; record loss of valid support as well as unsupported promotion.
3. Assess unknown variables and countermodels on paired synthetic datasets, risk–coverage and answerable controls. Do not label guesses correct by chance. Evaluate model separately from deterministic checker.
4. After these, test retrieval, learning and composition under matched cost budgets. Use held-out families and domain transfers, no retroactive threshold changes. Keep current R26b and its holdout separate.
