# Ruiki — First principles research notes
2026-12-06. README-level evidence only; no pinned source audit, builds or benchmarks yet. Decisions below are hypotheses, not approvals.

## Initial evidence
| Upstream | Observed evidence | Proposed use | Open risk / test |
|---|---|---|---|
| [Agent Skills](https://github.com/agentskills/agentskills) | Open skill format; repo distinguishes Apache-2.0 code from CC-BY-4.0 docs | Import/export interoperability, STUDY | Validate metadata and preserve notices; extend internally without breaking export |
| [Superpowers](https://github.com/obra/superpowers) | TDD, systematic debugging, reviews, evidence before completion | Factorize workflow primitives, STUDY | Test whether gates improve task success without excess context |
| [DreamCoder](https://github.com/ellisk42/ec) | Wake-sleep program synthesis for domain-specific tasks | Study reusable abstractions and search over programs | Compare on tiny typed DSL; no assumption of general-domain transfer |
| [Voyager](https://github.com/MineDojo/Voyager) | Executable skill library, curriculum and feedback-based refinement in Minecraft; original setup uses GPT-4 API | STUDY the learning loop, not adopt paid dependency | Reproduce a tiny local simulator task and enforce independent test gates |
| [sqlite-vec](https://github.com/asg017/sqlite-vec) | Embedded C extension; float, int8 and binary vectors; pre-v1 caveat in README | Candidate ADOPT only after tests | Compare exact recall, speed and Windows packaging across precision |
| [libzim](https://github.com/openzim/libzim) | Reads/writes ZIM; GPLv2 or later per README | Candidate archive adapter; license review mandatory | Compare ZIM with zstd; test random access and package size |
| [LLMLingua](https://github.com/microsoft/LLMLingua) | Token compression with structured segments and optional per-segment controls | STUDY context reduction | No compression of hard constraints, units, permissions or provenance; compare success and end-to-end overhead |

## Map A — Geometry and scale
Canonical principle: ratio and transformation of measurable dimensions. Inputs: reference length, target length, units, coordinate frame, uncertainty. Pure primitive: normalize units; ratio; transform; validate inverse. Adapters: art (projected proportions), photo (calibrated perspective), CAD (physical dimensions), mechanics (manufacturing tolerance), anatomy (variable proportions). Invariant: ratios dimensionless for same dimension; physical inference not valid without calibration or assumptions. Test: same ratio under unit conversion; perspective counterexample; CAD tolerance. Held-out transfer: drawing to scaled CAD mock-up with explicit reference.

## Map B — Color and light
Canonical principle: spectrum, illumination, reflectance and device/observer-dependent representation. Primitives: color-space conversion, luminance/contrast, compare against calibrated reference, uncertainty flag. Adapters: digital art palette, photography white balance, 3D material/light, UI contrast, observation of discoloration (not diagnosis). Invariant: preserve color space, illuminant and profile; no physiological inference without independent clinical evidence. Tests: conversion round trip within tolerance, UI contrast fixture, failure under unknown light.

## Map C — Feedback and verification
Canonical principle: observe -> compare against target -> choose bounded action -> measure response -> repeat or stop. Inputs: state, target, measurement, allowed action, stopping condition, budget. Adapters: software TDD (test failures), fan control (actual tachometer measurement, not inferred PWM), simulation (state trace), skill synthesis (held-out assertions). Invariants: measured feedback distinct from command, bounded retries, stop on unsafe or unknown state. Tests: noisy synthetic RPM, sensor fault, oscillation, repeated failing test. Use simulated devices only until physical hardware review.

## Compilation experiment
Keep flat source skills immutable. Convert selected workflow to typed primitive DAG, extract shared subsequences and parameterize only when preconditions/effects and held-out tests remain valid. Preserve domain-specific constraints rather than deleting them. Compare flat vs factored representation in bytes, input tokens, task success, latency and regression. This is semantic abstraction, distinct from numeric vector quantization or ZIM compression.

## Evidence to collect next
Pin commits, inspect license files and transitive dependencies, record build/test commands and environment, map capability outputs/side effects, implement a deterministic reference task and evaluate against fixed held-out assertions. No approval to install or merge third-party code from these notes.
