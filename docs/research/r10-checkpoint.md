# R10 — synthetic skill-selection pilot and bounded HTTP worker
2026-12-06. [Harness](../../experiments/r10-benchmark/bench.py), [tests](../../experiments/r10-benchmark/test_bench.py), [actual unittest output](../../experiments/r10-benchmark/result.txt).
Actual execution in Linux container Python 3.13.5: cd experiments/r10-benchmark && python -m unittest -v; 8/8 methods passed in 1.521s. Verified input source blobs match prior R3–R9 checkpoint source hashes. Read-back hashes: bench 6b45d87aa34a4a2e3614eb27d775db6ad81842c6, tests 2ce2de7ca8e5d5fc527d596ce93630066f9e8f31, log ae02013cbc9e58f6a05a5f0c0e18b764d717f48c.
The pilot creates two verified skills in a disposable SQLite database, with both typed inputs available so selecting the wrong skill can produce a mathematically valid but irrelevant result. Nine authored cases cover English/Vietnamese selection, abstention, guard rejection and no retrieval hit. The reference selector explicitly uses fixture keywords, not an LLM. Results from actual runs (case order as in CASES):
| Mode | Correct | Selected skill sequence | Status sequence |
|---|---:|---|---|
| reference | 9/9 | scale, scale, rpm, rpm, null, null, scale, rpm, null | ok, ok, ok, ok, abstain, abstain, GUARD, GUARD, no_hit |
| first | 4/9 | rpm, rpm, rpm, rpm, rpm, rpm, rpm, rpm, null | ok, ok, ok, ok, ok, ok, ok, GUARD, no_hit |
| abstain | 3/9 | all null | abstain x8, no_hit |
Reference numerical outputs 24 mm, 21 mm, 300 rpm, 255 rpm; first mode outputs 300 rpm, 450 rpm, 300 rpm, 255 rpm, 300 rpm, 300 rpm, 300 rpm in first seven cases. This is not an independent/held-out quality benchmark. The first selector's unsafe_scale case illustrates a task-level mismatch despite a successful per-skill guard check. Scoring intentionally requires the expected skill and status; abstaining on a guard-negative counts as incorrect under this exact fixture protocol, not proof that abstaining is unsafe.
DeadlineModel runs the trusted R7 client in a separate Python subprocess with subprocess.run(timeout=...). Tested success over real loopback mock HTTP and a slow-drip response under 0.5-second worker timeout; client timed out as expected within test's 3-second assertion. This bounds the client worker, not the server's computation, OS process startup, SQLite execution or full user-task duration. No process-tree isolation or hard real-time guarantee. R7 itself remains unchanged.
Run locally from repo:
python experiments/r10-benchmark/bench.py --mode reference
python experiments/r10-benchmark/bench.py --mode first
python experiments/r10-benchmark/bench.py --mode abstain
python experiments/r10-benchmark/bench.py --mode endpoint --port 8080 --model local --deadline 30
Optional --gguf PATH and --server-binary PATH hash local files but do not prove endpoint binding. Endpoint mode not run against a real model here: llama-server and nvidia-smi absent in this environment. Token usage explicitly null; no measured RAM/VRAM or model telemetry. Per-case output includes selected skill, status, correctness, value, elapsed_ms; benchmark uses R6 retrieval/invocation directly, not R8 host parser. No paid API, no new dependency, no existing database modified.
Next: R11 learning lifecycle integration with quarantined candidates and held-out tests; strengthen task-level relevance checks, capture actual endpoint usage, and prepare owner-hardware evaluation. Core 0.1 incomplete; no competitive results or REA/Rust execution.
