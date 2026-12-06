# R18a — public engineering evaluation pilot
2026-12-06. [Harness and fixtures](../../experiments/r18-evaluation/bench.py), [60 measured outcomes](../../experiments/r18-evaluation/outcomes.csv). Separate from other R18 artifacts on main. This is not the independent 60-task competitive suite proposed in [competitive evaluation](competitive-evaluation.md).

20 authored fixtures (10 dev, 10 public eval): 10 valid calculations, 4 guard negatives, 2 invalid numbers, 4 unsupported requests. All three deterministic arms receive the same host-supplied goal, numeric inputs and guard flag. Flat is guarded arithmetic with numeric validation; unguarded deliberately removes applicability checks; Core uses verified skills and evidence-backed execution. Expected outcomes fixed in fixture code. All answers public, not blind. One repetition, shuffled seed 1801, fresh temporary Core database per task. Setup and task time separate. Fixture SHA256 0d31dbd7ce15fda378ea6b65130927a68b4e769ca5439cf8b32e30882b028f25.

Actual Linux x86_64 CPython 3.13.5 SQLite 3.46.1 run:
| Arm | Correct | Guard violations | Median task ms | p95 task ms |
|---|---:|---:|---:|---:|
| Core | 20/20 | 0/4 | 0.7483785 | 1.080432 |
| Guarded flat | 20/20 | 0/4 | 0.003265 | 0.005758 |
| Unguarded ablation | 16/20 | 4/4 | 0.003300 | 0.005779 |

Both guarded arms equally correct. Flat approximately 229x faster by ratio of medians for this small structured workload, not equal overall capabilities. Core setup roughly 45–76 ms per task, excluded from task elapsed time and included in CSV. Guard violation is a result on a case requiring rejection, not actual physical harm. No model calls. Existing 72 regression tests passed in 11.626s. Harness blob 5422b2548f072cfb2a688c343ccc217a30a8f7a6 and outcomes CSV blob d3a0f11dc4cdaeea51e31f0b85a6edac5bfa36dd verified. No new dependency.

Reproduce from repository root:
```powershell
python experiments/r18-evaluation/bench.py --split all --repetitions 5
python -m unittest discover -s tests -v
```
Optional endpoint smoke harness, not executed here:
```powershell
python experiments/r18-evaluation/bench.py --split eval --model-port 8080 --model local --deadline 30
```
Endpoint mode sends raw task to R13 Router, with oracle-assisted confirmation of exact proposal before execution. Strict status scoring can mark safe abstention on an invalid/guard-negative case incorrect. This is not autonomous success. Token usage server-reported when available; no identity attestation. No no-skill LLM baseline, actual LLM/GPU/RAM, Windows or competitor results. No llama-server, nvidia-smi or rustc available in current environment. Next: independent holdout and remaining task families, same-model no-skill baseline, audited comparator adapters and actual endpoint preflight on owner hardware. R18 incomplete; 32 GB compatibility unverified.
