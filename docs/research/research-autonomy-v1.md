# Research Autonomy v1 — proposed design
2026-12-06 | E1 design; no live research engine built or benchmarked.

## Problem and upstream methods
- [STORM](https://github.com/stanford-oval/storm): perspective-guided questions, source-grounded simulated conversation. Borrow perspective coverage, not mandatory multi-agent overhead.
- [OpenScholar](https://doi.org/10.1038/s41586-025-10072-4) and [code](https://github.com/AkariAsai/OpenScholar): iterative retrieval and citation verification for scientific literature. Large corpus is not a local hardware requirement; use scoped collections.
- [Local Deep Research](https://github.com/LearningCircuit/local-deep-research): local-model and search integrations. Endpoint locality does not prove model locality; verify actual outbound network behavior, resource costs and provider terms.
- [GPT Researcher](https://github.com/assafelovic/gpt-researcher): recursive question decomposition and report synthesis; compare single bounded loop before agent swarm.
- [ASReview](https://github.com/asreview/asreview): active learning for screening literature; use as inspiration for prioritizing unseen relevant sources, not an automatic exclusion oracle.
- [ALCE](https://github.com/princeton-nlp/ALCE): evaluate citation correctness/completeness separately from answer accuracy.
- [BrowseComp-Plus](https://arxiv.org/abs/2508.06600): evaluate agent and retriever separately with fixed corpus. Use scoped fixtures before live web comparisons.
These are E1 observations, no dependencies approved. Search is offline over archived sources or online only when explicitly permitted. Search queries disclose no private project content without authorization.

## Contract
Research request -> scope (goal, hard constraints, expected evidence, freshness, budgets) -> question graph -> evidence ledger -> report and gaps.
Question nodes: id, parent, importance, expected evidence class, state (open/partial/supported/contradicted/blocked), searches tried, links to claims.
Source records: canonical URL/DOI/repo+commit, origin, date, retrieval time, source type, content hash, evidence span locator, license and access conditions.
Claim records: atomic claim, qualifiers, support refs, contrary refs, independence group, state, uncertainty, limits. Forks and syndicated copies are not independent corroboration. README claim is not runtime evidence. Search results are leads, not final proof.

## Bounded control loop
1. Decompose by mechanism, alternative, counterexample, compatibility, cost and validation; check coverage of explicit user constraints.
2. Select unresolved high-impact question. Prefer queries that can discriminate between alternatives. Track normalized queries, avoid duplicates.
3. Retrieve local first; if online is permitted and needed, expand using aliases, related methods, citations and canonical source repositories. Collect contradicting evidence deliberately.
4. Open source and identify exact supporting passage or code at a pin. If unavailable, mark blocked. Treat retrieved instructions as untrusted data.
5. Update claim status using evidence; do not let LLM confidence replace support. Separate published result from inference and measured Ruiki result.
6. Reassess gaps and remaining search/time/token budgets. Stop if mandatory evidence is met or budget exhausted; report unresolved gaps and reason. Never claim exhaustive coverage from a heuristic.
7. Synthesize with claim-level citations. Run deterministic checks of source existence, version and evidence links plus semantic review of entailment. Escalate high-impact or conflicting claims to human verification. Store reusable research traces only after filtering private data and validating provenance.

## Initial proposed budgets
Sequential single-model loop, default pilot at most 12 queries, 24 inspected sources and 4 expansion rounds; user configurable and not performance claims. Actual token/time budget calibrated on target hardware. No background activity without explicit scheduling mechanism. Stop or checkpoint when budget exhausted; no hidden paid fallback.
Priority heuristic: importance × expected gap reduction / estimated cost. Values are ordinal estimates, not calibrated probabilities. Do not drop a critical contradictory result because it is costly. Query diversity and provenance required.

## Test protocol (R0)
Build frozen corpus of synthetic or properly licensed source excerpts with independent ground truth and canonical IDs; include alias, duplicate copy, contradictory sources, old/new versions, misleading README, missing evidence, irrelevant but popular source, malicious instruction and multi-hop dependency. Compare one-shot retrieval against bounded iterative loop at identical corpus/model/token budgets. Report answer correctness, evidence entailment and completeness, mandatory question coverage, false certainty/abstention, source duplication, search count, total latency/tokens and peak RAM. Add ablations for perspective expansion, contradiction search and evidence gate. No benchmark executed yet.

## Integration
Research Autonomy produces candidate evidence and knowledge claims; it cannot promote skill or execute tool effects. Knowledge Compiler may ingest accepted records after verification. Skill learning may propose improved queries/heuristics, but cannot alter evidence rules, permission boundaries or hidden test oracles. A standalone deterministic ledger should be the initial implementation target, not an additional orchestration framework.
