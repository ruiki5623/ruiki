# R18 — public engineering benchmark pilot (not competitive results)
2026-12-06. [Runner](../../benchmarks/r18.py), [tasks](../../benchmarks/r18-tasks.json), [oracle](../../benchmarks/r18-oracle.json), [command result](../../benchmarks/r18-command-result.json), [abstain result](../../benchmarks/r18-abstain-result.json), [full tests](../../benchmarks/r18-test-output.txt).

This is a 20-task public engineering pilot, narrower than the planned 60-task six-family competitive suite. Ten positive calculations (four explicit commands, six Vietnamese/English natural-language tasks), ten expected abstentions (invalid guards, missing values, unsupported tasks). The host supplies fixture guard confirmations, which reveal applicability information; the natural-language router sees only task text. The runner uses R13 routing and R12 Core.task without interactive confirmation, simulating guard confirmation via fixture metadata. Oracle is a separate public file used for scoring, not passed into the model. It is authored by the same developer, not blind or independently reviewed. Compare only on this protocol; abstaining on an unsupported task is correct in this scoped pilot, not proof of general assistant usefulness.

Actual execution: Linux container, CPython 3.13.5, SQLite 3.46.1. 80/80 unit test methods passed in 10.862s (72 regression + 8 new). Two deterministic arms executed, with per-task raw results and elapsed times preserved.

| Mode | Total correct | Positive correct | Expected abstentions correct | False accepts |
|---|---:|---:|---:|---:|
| Ruiki command-only | 14/20 | 4/10 | 10/10 | 0 |
| Always abstain | 10/20 | 0/10 | 10/10 | 0 |
| Ruiki endpoint | NOT_RUN | — | — | — |
| Same-model no-skill | NOT_RUN | — | — | — |
| Hermes Agent | NOT_RUN | — | — | — |
| OpenJarvis | NOT_RUN | — | — | — |

All four explicit positive tasks succeeded; all six natural-language positives abstained without a model. The zero false accepts are partly a consequence of abstaining without natural-language capabilities and host-supplied guards; not general safety evidence. A false accept means a numerical answer on a negative task, not actual external harm. No LLM calls in executed arms; token usage null. Timing excludes DB setup and measures individual tasks in a single sequential run, not a reliable comparative latency distribution. No GPU/RAM/Windows result. No model server, rustc or nvidia-smi in test container. No competitor installed or launched. Actual same-model baselines, native comparator adapters, 60-task matrix, independent held-out and domain holdout tests remain outstanding.

## Reproduce
From repository root:
```powershell
python benchmarks/r18.py --mode command
python benchmarks/r18.py --mode abstain
python -m unittest discover -s tests -v
# Optional existing model endpoint, not yet run with a real LLM:
python benchmarks/r18.py --mode endpoint --port 8080 --model local --deadline 30
```
Endpoint runner records model label, attempts, server-reported usage, per-task outputs/timing; identity_verified is false. Verify actual GGUF/server hashes, runtime settings, network isolation, exact CPU/GPU/RAM and peak memory separately before comparative claims. The 32 GB system RAM target is not yet validated; owner's installed RAM is 48 GB. External systems can be scored using `--mode score --results PATH` with a JSON object containing tasks_sha256 and rows, each row containing id and result (status ok with goal/kind/number; abstain; or error). Exact ID coverage and task hash required. This is self-reported scoring only, not proof of external execution or equivalence of conditions. Do not provide oracle to agents, and ensure external protocol uses the same guard information. No automatic installation or paid API. All seven added runner/fixtures/test/result blobs verified against executed local files.
