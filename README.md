# Ruiki — R27 local preview

**[Start the runnable R27 workspace](R27-README.md)** · [Verification checklist](docs/research/r27-preview.md)

R27 is an integration preview, not a production or model-quality acceptance. Historical R25/R26 research below is preserved.

---

# Ruiki

*Infinite Potential. Finite Resources.*

Ruiki is an experimental, local-first AI assistant architecture. It investigates how reusable principles and skills can be distilled, retrieved, combined and retained after verification under finite resources. The long-term research objective is not yet demonstrated.

## Current status

Research core preview 0.1.0a1. [R25-E01](docs/research/r25-experiment-01/report.md) documents a first owner-machine run: model endpoint ready, 171 of 190 host tests passed (19 skipped), 12 narrow system checks passed, AI evaluation failed, and endurance testing was not run. No production-readiness, general AI-quality or efficiency claim.

**Synthetic, non-sensitive data only.** The live workspace and ordinary backups are plaintext. Optional encrypted snapshot export and portable recovery exist; live encryption and OS-protected key management do not. No open-source license has been selected; public visibility does not grant an open-source license.

## Quickstart

### Windows: experimental installation

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) if it is not already available.
2. Download and extract the [R25 experimental branch ZIP](https://github.com/ruiki5623/ruiki/archive/refs/heads/r25/evaluation-suite.zip).
3. Double-click `setup.cmd`, select a new installation directory and a model option, then confirm.

Setup provisions Python 3.13 if needed, offers a verified GGUF or host-only mode, downloads pinned llama.cpp and the selected default model when requested, and runs synthetic checks. No administrator privileges, Git, Python Launcher or full CUDA Toolkit required. Existing installations are not overwritten. The default model is approximately 3.03 GB and CUDA runtime archives approximately 767 MB. GPU selection is a planning estimate, not a compatibility guarantee. The server is loopback-only and stopped after setup. A ready endpoint does not imply successful AI evaluation. Later installer changes remain subject to validation.

### Python: offline demo and tests

From the repository root using Python 3.13 with SQLite FTS5:

```sh
python -m ruiki demo
python -m ruiki shell
python -m unittest discover -s tests -v
python scripts/verify.py --gpu
```

The demo and default shell use disposable databases and deterministic selection, not a real LLM. `PASS_MOCK_ONLY` is not real-model acceptance. Verification replaces the local report rather than accumulating a run history.

### Local model and adaptive session

With an existing compatible loopback server:

```sh
python -m ruiki shell --model-port 8080 --model local --deadline 20
python -m ruiki shell --adaptive --session --emotion semi --model-port 8080 --model local
```

Review proposed values and guards before confirmation. Explicit recall is opt-in with `--memory-workspace PATH --allow-note KEY`, followed by `/recall QUERY` and confirmation. Use synthetic notes only; do not publish workspace contents.

## Current research question

R25d is limited to experimental instrumentation, source provenance, diagnostic evidence and reproducibility. R25-E02 completed its owner-approved collection on matched tasks. Acceptance was not met: per-family timing coverage failed, and semantic/safety review remains provisional. Preserve adverse results; do not rerun selectively. R26 corrective preparation requires an owner-sealed independent holdout before Core edits.

This experiment evaluates a narrow interaction and routing hypothesis; it does **not** establish long-term knowledge accumulation, skill composition, transfer, or the overall advantage of the Ruiki architecture. Those require separate controlled experiments. External competitor comparisons are deferred until a clean internal baseline exists. Do not expand architecture or features during R25d/E02.

### Existing E01 installation: targeted diagnostics (R25d)

The experimental `Diagnose.cmd` launcher reuses the existing E01 model and runtime after checking their recorded hashes and matching Core source digests. Extract a pinned R25d source ZIP into a separate folder; select the E01 installation when prompted. It starts a temporary loopback server, observes the four synthetic failure cases, and writes a bounded report in a new sibling directory. It does not deliberately modify the E01 source, model, data or reports, and does not download a model. Preview text can contain unexpected model output; review locally before sharing. Resource sampling and startup log parsing may be incomplete; no true peak or independent runtime attestation is claimed. The diagnostic proxy changes the measurement path, so its timing is not the E02 performance baseline. Targeted owner-machine observations are documented in the D01 report; some telemetry remains unavailable.

### Existing E01 installation: replay (not E02)

`Evaluate.cmd` runs host verification, the original quick AI fixture twice using the direct server path, then live system checks without a soak. It requires a new output directory and matching Core, fixture, model and server identity checks. Reports are separate and retain failed evaluation outcomes; a completed replay is not acceptance. The original E01 exact checkout was not recorded, and the replay uses an instrumented source snapshot. No model download. The E01 replay was collected on owner hardware; see the replay report. E02 adds a native Windows working-set fallback.

## Research and development

- [R25 feature freeze and corrective-engineering gates](docs/research/r25-feature-freeze.md)
- [R25 evaluation plan and commands](docs/research/r25-evaluation-plan.md)
- [R25-E02 paired protocol draft (not frozen)](docs/research/r25-e02-protocol-draft.md)
- [R25-E02 proposed task families and variants (draft)](benchmarks/r25-e02-tasks-draft.json)
- [R25d-D01 targeted diagnostic report](docs/research/r25d-diagnostic-01.md)
- [R25d E01 replay](docs/research/r25d-e01-replay.md)
- [R25-E02 collection results — acceptance not met](docs/research/r25-e02-report.md)
- [R26 corrective preparation and holdout gate](docs/research/r26-corrective-entry-gate.md)
- [R25-E01 exploratory baseline](docs/research/r25-experiment-01/report.md)
- [Target hardware and measurement requirements](docs/research/target-hardware.md)
- [Historical milestones and research index](CHANGELOG.md)
- [External comparison protocol (deferred)](docs/research/competitive-evaluation.md)

The owner-machine inventory reports i7-10700 (10th generation, 8C/16T), RTX 3060 (8192 MiB VRAM) and 48 GB installed RAM. The 32 GB total-system compatibility target is unvalidated; a real constrained configuration and documented limit enforcement are required. Development-container timing is not owner-machine performance.

## Installation and data details

The existing offline installer can preview a fresh install:

```sh
python scripts/install.py --root F:/Ruiki --profile auto
```

Use `--apply` to create a new root and venv. To import a local verified GGUF use `--model-file PATH --sha256 DIGEST`. The offline installer does not download a server or model. Installer-owned scratch is cleaned, existing files and shared programs preserved. See [R25c installer](docs/research/r25c-installer.md).

```sh
python scripts/bootstrap.py
python benchmarks/r24.py
```

Bootstrap is an offline plan unless `--apply` is provided. See [R24 preflight](docs/research/r24-checkpoint.md) for measurement limitations.

Reports: `reports/latest.json`, `reports/evaluation/latest.json`, `reports/evaluation/system/latest.json`, `reports/setup/latest.json`. Keep experimental baselines separately before reruns. Human semantic review, full evaluation, endurance testing and resource instrumentation are separate from setup.

Optional persistent workspace initialization:

```sh
python -m ruiki.workspace init PATH
```

Use a private directory outside the repository and synthetic data. See [R19 workspace](docs/research/r19-checkpoint.md) and [R22a snapshot recovery](docs/research/r22a-checkpoint.md). Research candidates are not dependencies; external code requires provenance, license, security and cost review.

Pinned Windows runtime sources: [llama.cpp b13023](https://github.com/ggml-org/llama.cpp/releases/tag/b13023), [Qwen3.5-4B GGUF](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/blob/8d43d97/Qwen3.5-4B-Q4_K_M.gguf).
