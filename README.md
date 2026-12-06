# Ruiki

*Infinite Potential. Finite Resources.*

Ruiki is a research project for a personal, multidisciplinary, local-first AI assistant. Its objective is to distill reusable principles and skills, retrieve and compose them under resource constraints, and retain new skills only after verification.

**Status:** Research core preview 0.1.0a1. Importable Python package and synthetic demo. [R25-E01 real-hardware baseline](docs/research/r25-experiment-01/report.md) records an initial local-model run with failures and incomplete gates; no production or general quality/performance claim.

**R25 feature freeze:** [start here: experimental acceptance and R26 remediation](docs/research/r25-feature-freeze.md) · [evaluation protocol and commands](docs/research/r25-evaluation-plan.md) · [competitive comparison protocol](docs/research/competitive-evaluation.md). New features frozen; only measurement and blocking correctness/safety fixes. No real-model or target-PC acceptance yet.


Run from the repository root with Python 3.13 (tested) and SQLite FTS5:

```sh
python -m ruiki demo
python -m ruiki shell
python -m unittest discover -s tests -v
```

The demo and default shell use disposable databases and deterministic selection, not a real LLM. No external runtime dependency is required. Optional local endpoint: `python -m ruiki shell --model-port 8080 --model local --deadline 20`. Endpoint integration has been tested with a mock server, not a real model; review proposed values and guards before confirming.

- [Research reset v2 — primary evidence, competing methods and experiments](docs/research/research-reset-v2.md)
- [Historical lead pool: 205 candidates (unranked; not an approved shortlist)](docs/research/repository-registry.md)
- [Original Phase 0 charter (priorities and provisional thresholds superseded)](docs/research/phase-0.md)

- [Rust integration decision draft and X1 benchmark](docs/research/rust-integration-adr-draft.md)
- [Research autonomy design](docs/research/research-autonomy-v1.md)
- [Pinned source review 02](docs/research/pinned-source-review-02.md)

- [X1b/X2 experimental report: typed tree abstraction and guarded lexical retrieval](docs/research/x1b-x2-report.md)

- [X3/R0: typed composition and evidence ledger pilots](docs/research/x3-r0-report.md)

- [X4/R1: bounded skill induction, rollback and persistent evidence](docs/research/x4-r1-report.md)
- [Competitive evaluation protocol: Ruiki, Hermes Agent and OpenJarvis](docs/research/competitive-evaluation.md)

- [R2 integration checkpoint: evidence-dependent skill invalidation](docs/research/r2-checkpoint.md)

- [R3: versioned evidence and skill store integration](docs/research/r3-checkpoint.md)

- [R4: bounded Python typed DAG kernel](docs/research/r4-checkpoint.md)

- [R5: integrated evidence-gated typed execution runtime](docs/research/r5-checkpoint.md)

- [REA: pinned reverse engineering provider review](docs/research/rea-pinned-review.md)

- [R6: evidence-gated retrieval and revision-pinned invocation](docs/research/r6-checkpoint.md)

- [R7: bounded loopback local model selection adapter](docs/research/r7-checkpoint.md)

- [R8: end-to-end host and local model runtime integration](docs/research/r8-checkpoint.md)

- [R9: host-owned oracle receipts and CLI smoke test](docs/research/r9-checkpoint.md)

- [R10: synthetic skill-selection benchmark and deadline worker](docs/research/r10-checkpoint.md)

- [R11: bounded trace induction and learning lifecycle](docs/research/r11-checkpoint.md)

- [R12: consolidated research core preview](docs/research/r12-checkpoint.md)

- [R13: interactive shell and local intent routing](docs/research/r13-checkpoint.md)

- [R14: typed knowledge abstraction and lossless factoring](docs/research/r14-checkpoint.md)

- [R15: explicit cross-domain typed composition pilot](docs/research/r15-checkpoint.md)

- [R16: restricted optional MCP stdio provider pilot](docs/research/r16-checkpoint.md)

- [R17: profiling-led optimization and Rust decision](docs/research/r17-checkpoint.md)

- [R18: public engineering evaluation pilot](docs/research/r18-checkpoint.md)

- [R18a: public engineering evaluation pilot](docs/research/r18a-checkpoint.md)

- [R19: persistent workspace and explicit user memory](docs/research/r19-checkpoint.md)

- [R20: scoped memory retrieval and context budgeting](docs/research/r20-checkpoint.md)

- [R21: architecture audit and exact-contract optimization](docs/research/r21-checkpoint.md)

- [R22: authenticated snapshot export (partial security milestone)](docs/research/r22-checkpoint.md)

- [R22a: portable key recovery and in-memory snapshot inspection](docs/research/r22a-checkpoint.md)

- [R23: adaptive local interaction and R25 experiment milestone](docs/research/r23-checkpoint.md)

- [R24: operational readiness and preflight](docs/research/r24-checkpoint.md)

- [R25a: conversation, affect settings and offline bootstrap](docs/research/r25a-checkpoint.md)

- [R25b: verification matrix, scoped recall and bounded reports](docs/research/r25b-verification.md)

Run `python scripts/verify.py --gpu` to regenerate `reports/latest.json` (one local report, no cumulative history). PASS_MOCK_ONLY does not certify model quality or the owner machine. Explicit recall is opt-in with `--memory-workspace PATH --allow-note KEY`, then `/recall QUERY` and confirmation. Non-sensitive fixtures only.

- [R25c: selectable installation root, model recommendations and cleanup](docs/research/r25c-installer.md)

Fresh offline setup: `python scripts/install.py --root F:/Ruiki --profile auto` previews the plan; `--apply` copies the application into a new root, creates a venv and runs smoke checks. Optional verified local GGUF import uses `--model-file PATH --sha256 DIGEST`. Installer-owned scratch is cleaned; shared programs and existing files are preserved. No automatic model or server download.

R25 is in progress. Optional session: `python -m ruiki shell --adaptive --session --emotion semi --model-port 8080` with an existing local server. `python scripts/bootstrap.py` plans a fresh environment; `--apply` creates an offline venv and runs smoke checks. It does not install a model or server.

Run the disposable preflight with `python benchmarks/r24.py`; optional GPU/model probe and measurement limitations are documented in R24. Owner-machine experimentation remains deferred to R25.

Optional AES-GCM encrypted snapshot export is available through the trusted Python API with a vetted cryptography backend and externally managed key. It does not encrypt the live workspace. Portable recovery-key wrapping is available; SQLCipher-backed live storage and OS-protected key management remain unimplemented.

**Current release blockers:** plaintext workspace and backups (non-sensitive fixtures only), partial architecture integration, and no target-PC/real-model validation. Functional milestone plan: R23 adaptive interaction (mock-tested); R24 reproducible preflight/profiling and smoke workflow; R25 bounded cognitive context integration and an experimental alpha for owner-machine testing. Fix correctness and safety blockers within each affected functional path, retain other audit issues as explicit backlog, and do not claim production readiness. Use non-sensitive fixtures until live encryption and related security gates are resolved. Real-machine experimentation is deferred to R25. Exact confirmed contracts now bypass FTS and selector while retaining evidence and integrity gates.

Optional persistent workspace: `python -m ruiki.workspace init PATH` (use a private data directory outside the repository). See R19 for notes, status and backup commands. Notes and backups are plaintext; do not publish them.

**Target hardware (owner inventory, 2026-12-06):** Intel Core i7-10700 (10th generation, 8 cores / 16 threads), RTX 3060 (8192 MiB VRAM), 48 GB installed RAM on the owner's PC; 32 GB total system RAM design/compatibility target (not yet validated); optional 64 GB reference configuration. [Hardware profile and benchmark preflight](docs/research/target-hardware.md). Development-container test timings are not measurements on this PC.

Research candidates are not dependencies. Do not install or execute external repositories without reviewing provenance, license, security, runtime and cost. Preserve human authority, reproducibility and rollback.

No license for Ruiki itself is chosen yet. Repository visibility is managed by its owner; public access does not grant an open-source license.

## Windows one-step setup (R25 experimental branch)

Download and extract the [R25 branch ZIP](https://github.com/ruiki5623/ruiki/archive/refs/heads/r25/evaluation-suite.zip), then double-click `setup.cmd` in the extracted directory. Existing uv is required; the launcher automatically installs a managed Python 3.13 when missing. It reuses an existing UV_PYTHON_INSTALL_DIR or the owner's existing F: development Python directory if present. No Git, Python Launcher, administrator privileges, system PATH modification or full CUDA Toolkit required. Choose a new installation folder (default F:/Ruiki when F: exists), and choose recommended GGUF, trusted local GGUF with publisher SHA256, or host-only mode. Confirm the plan once. The CUDA/CPU runtime is pinned to llama.cpp b13023; the recommended ggml-org Qwen3.5-4B Q4_K_M is pinned by revision and SHA256. Downloads require internet and are staged in a private temporary directory; hashes are checked before extraction/use. An existing installation is never overwritten or automatically removed. Failed partial installations are retained for inspection. The model download is approximately 3.03 GB; CUDA runtime archives total approximately 767 MB. GPU recommendation requires at least 5 GiB free VRAM and 10 GiB available RAM; otherwise the proposed backend is CPU, which may be slower. Custom model compatibility is not guaranteed.

Setup runs the existing installer, regression checks, host evaluation and (if model selected) starts a loopback-only server for quick synthetic AI/system evaluation, then stops its own server. Reports: `reports/latest.json`, `reports/evaluation/latest.json`, `reports/evaluation/system/latest.json`, `reports/setup/latest.json`. Semantic human review, full evaluation, 100/1000-turn soak, optional cryptography/psutil and complete resource measurement are separate; a successful setup does not mean R25 acceptance. No real user data, no untrusted tools, no persistent server, no model download in CI. The initial network provisioning path reached a real loopback endpoint on owner hardware in R25-E01; evaluation failed/incomplete. Later setup changes require separate validation. Sources: [llama.cpp release](https://github.com/ggml-org/llama.cpp/releases/tag/b13023), [GGUF file](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/blob/8d43d97/Qwen3.5-4B-Q4_K_M.gguf).
