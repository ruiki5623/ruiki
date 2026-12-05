# Rust integration research — ADR candidate 001
2026-12-06 | Proposed, not accepted | Phase 0
This is a decision experiment, not a language migration. X1 Python reference ran in a Linux x86-64 container; Rust draft has not been compiled because rustc/cargo are absent. No language choice, package or runtime dependency approved.

## Workload split
- Python reference: research orchestration, evidence ledger, LLM adapter, domain adapters and rapid iteration. Existing C/C++ engines such as llama.cpp and SQLite stay behind contracts; do not rewrite them.
- Rust candidate: measured CPU-bound typed IR validation, subtree hashing, anti-unification, canonical serialization, bounded rewrite search and graph traversals. Prefer pure functions first; no new daemon solely for language separation.
- PyO3/Maturin candidate for in-process batched kernels. [PyO3 performance guide](https://pyo3.rs/main/performance.html) describes detaching for non-Python work and crossing overhead; [mixed project layout](https://github.com/PyO3/maturin/blob/main/guide/src/project_layout.md). Use bounded batch APIs, stable schema version, owned native data, explicit errors. Never expose raw host pointers in skill IR. Choose process/IPC instead for untrusted native code or crash isolation. In-process Rust is not a security sandbox.
- Research [Stitch](https://github.com/mlb2251/stitch) for library induction; [egg](https://docs.rs/egg/latest/egg/struct.Runner.html) for equality saturation. Do not treat semantic similarity as equivalence. Every rewrite must preserve types, units, domain constraints, effects and independent numerical results. Bound node/iteration/time growth; compare against simple deterministic algorithms first.
- [Wasmtime security](https://docs.wasmtime.dev/security.html), [interruption](https://docs.wasmtime.dev/examples-interrupting-wasm.html), [config](https://docs.wasmtime.dev/api/wasmtime/struct.Config.html): candidate sandbox for pure generated computation after typed IR interpreter. No default WASI filesystem/network/env/clock grants, bounded linear memory and tables, fuel plus wall-time watchdog, bounded output, validate module and imports; host calls need separate timeouts and permissions. Fuel is not a wall-clock deadline, epoch interruption does not interrupt blocking host calls. Use independent process/OS resource boundary where required. Test denial, infinite loop, allocation growth, host call hangs, output flooding, invalid input, rollback; no claim of implemented sandbox.
- Tauri, Tokio, Rayon, Serde, Petgraph, Tantivy and Candle remain leads, not mandatory dependencies. Evaluate inference on identical model/quantization/context/backend; language alone does not reduce model VRAM.

## X1 typed kernel comparison
[Python reference](../../experiments/x1-typed-kernel/reference.py), [Rust candidate](../../experiments/x1-typed-kernel/candidate.rs), [measurement](../../experiments/x1-typed-kernel/result.json).
Inputs are 50,000 generated pairs of four typed integer leaves, assumed identical operator topology. Generalize unequal values by ordered typed-pair identity, preserve equal literals, reuse holes for repeated pairs, reconstruct both inputs and reject type/arity mismatch. Types are synthetic integer tags only; no unit inference, AST search, domain adapters or semantic equivalence yet. Both implementations intended to use the same corpus and assertions; validate parity before drawing conclusions. Checksum 450000 is a smoke check, not collision-free proof.
CPython 3.13.5 Linux x86_64: 5 samples 160.217, 147.646, 163.473, 156.873, 156.159 ms; median 156.873 ms. Each run checks both reconstructions per pair plus sharing. Two invalid-input tests passed. Corpus generation and warmup excluded. Rust not run. No memory, token, energy or end-to-end LLM measurements. Prior X0 byte reduction is separate.

## Reproduction (Windows PowerShell, from repository root)
Requires an existing working Python installation and Rust MSVC toolchain with linker; no automatic installation or download here.
```powershell
cd experiments/x1-typed-kernel
python reference.py
rustc --version
rustc --edition=2021 -O candidate.rs -o candidate.exe
if ($LASTEXITCODE -ne 0) { throw "Rust build failed" }
.\candidate.exe
```
Run both on the same host, record CPU, OS, toolchain, build flags and power mode. Repeat on varied corpus sizes and AST shapes, including non-repetitive data. Measure actual peak RSS, cold start, p50/p95, CPU time, throughput, error equivalence and end-to-end serialized boundary overhead. Python integers are unbounded, Rust uses i64 here: fixture values fit; production overflow semantics must be explicit. Rust code is draft, compile/test before adoption.

## Decision gates
1. Correctness: identical valid outcomes and error semantics; held-out cases, fuzz/property tests, no guard loss. Include independent numerical oracle.
2. System performance: profile Python first, compare Rust including marshaling, initialization and dependency footprint, at fixed task budget and same machine. A microbenchmark win does not imply a system win. Quantify Amdahl limit; do not set speedup claims before measurement.
3. Operations: MSVC build/packaging, compatible Python wheels, version pin and reproducible tests, maintainable interfaces, security boundaries, license review. Fallback reference implementation; never bypass policy if native load fails.
4. Accept only measured net improvement over simpler implementation. Keep language boundaries few. No requirement for Rust if baseline meets workload needs.

## Next experiments
X1b structural tree anti-unification (different operator topology, shared-variable consistency, units and guards, independent mathematical oracles), corpus-wide compression cost including definitions and bindings; X2 FTS baseline and evidence ledger. Rust performance test blocked until toolchain available. WASM remains optional behind bounded interpreter baseline.
