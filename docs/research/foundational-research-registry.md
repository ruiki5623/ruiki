# Ruiki — Foundational research registry

2026-12-08. Research leads, not adopted axioms or validated architecture. IDs F001–F012 are separate from software candidate IDs. Public bibliographic identities and landing pages checked; full-text review, comparative evaluation, licensing and implementation remain pending. No holdout access or changes to current R26b protocol.

| ID | Source | Research question for Ruiki |
|---|---|---|
| F001 | [OpenNARS for Applications — README and references](https://github.com/opennars/OpenNARS-for-Applications) | AIKR (Assumption of Insufficient Knowledge and Resources): bounded reasoning and learning under incomplete information; compare NAL with simpler baselines. |
| F002 | [OpenCog Hyperon — Publications](https://wiki.hyperon.dev/Publications) | Compositional symbolic reasoning, cognitive architectures; assess complexity and compatibility rather than accept AGI claims. |
| F003 | [AERA — Autonomous Empirical Reasoning Architecture](https://openaera.org/) | Constructivist architecture, cumulative learning and bounded self-improvement from an initial seed. Project site only; canonical code repository not established in this survey. |
| F004 | Jon Doyle (1979), [A truth maintenance system](https://doi.org/10.1016/0004-3702(79)90008-0) | Dependency-directed belief revision and explanations. |
| F005 | Johan de Kleer (1986), [An assumption-based TMS](https://doi.org/10.1016/0004-3702(86)90080-9) | Track alternative assumption sets; revoke unsupported derived conclusions without deleting independent support. |
| F006 | [Logic of Belief Revision — Stanford Encyclopedia of Philosophy](https://plato.stanford.edu/entries/logic-belief-revision/) | AGM and alternatives; formal criteria for revision and contraction; distinguish belief consistency from truth. |
| F007 | [Non-monotonic Logic — Stanford Encyclopedia of Philosophy](https://plato.stanford.edu/entries/logic-nonmonotonic/) | Defeasible conclusions and exceptions; distinguish missing evidence from negative evidence. |
| F008 | [Underdetermination of Scientific Theory — Stanford Encyclopedia of Philosophy](https://plato.stanford.edu/entries/scientific-underdetermination/) | Multiple explanations compatible with observations; avoid claiming all hidden variables identified. |
| F009 | [Social Epistemology — Stanford Encyclopedia of Philosophy](https://plato.stanford.edu/entries/epistemology-social/) | Testimony, disagreement and correlated evidence; neither majority nor minority status proves truth. |
| F010 | Charles Manski (2003), [Partial Identification of Probability Distributions](https://link.springer.com/book/10.1007/b97478) | Report identified sets or bounds under explicit assumptions rather than unsupported point estimates. |
| F011 | Miguel Hernán and James Robins, [Causal Inference: What If](https://miguelhernan.org/whatifbook) | Causal identification, selection, confounding and measurement; assess assumptions and sensitivity. |
| F012 | [Karl Popper — Stanford Encyclopedia of Philosophy](https://plato.stanford.edu/entries/popper/) | Falsifiability and limits of simplistic falsification; define counterexamples and independent tests without treating one philosophical account as final truth. |

Complementary standard: [W3C PROV Overview](https://www.w3.org/TR/prov-overview/), for provenance interoperability (not a truth guarantee). Software references R207–R213 in [repository-registry.md](repository-registry.md) complement existing Z3, SymPy, SQLite and testing leads.

## Candidate design questions (not approved requirements)

- What must remain outside autonomous modification? Separate changeable empirical beliefs from protected governance and authorization rules. Even protected rules can contain defects; human-governed, audited revisions must remain possible.
- How can statements carry scope, source lineage, assumptions, counterevidence and uncertainty? Preserve separate user assertions, task assumptions, measured facts and derived results. Never promote solely on repetition, confidence or consensus.
- How can dependent conclusions be marked stale when a source is revoked while preserving independent justification? Compare simple dependency tracking with TMS/ATMS; bound graph expansion and revalidation cost.
- Can a bounded small-model workflow identify non-identifiability, construct competing explanations and select informative observations? Cannot guarantee discovery of unknown unknowns. Formal proofs establish conclusions only relative to encoded premises.
- Test synthetic paired observationally equivalent worlds, Simpson reversal, omitted exceptions, duplicated sources, user assertion injection, invalidation propagation and answerable controls. Measure unsupported assertions, appropriate abstention, coverage, calibration where meaningful, task quality, latency, memory and tokens. No scoring changes after observing results.

Sequence: finish current R26b gates first; then review primary works and formulate falsifiable hypotheses, minimal baselines and isolated experiments. No dependencies approved, no code installation or philosophical doctrine adopted by this registry.
