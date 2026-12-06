# R24 — operational readiness and preflight
2026-12-06. [Runner](../../benchmarks/r24.py), [actual result](../../benchmarks/r24-result.json), [tests](../../tests/test_preflight.py), [regression output](r24-test-output.txt).

R24 prepares the owner-machine experiment at R25. The runner creates a disposable synthetic workspace, seeds scale and RPM skills, checks execution and scoped Vietnamese memory retrieval, refuses an unknown goal, backs up and reopens a snapshot. No personal data, existing user database, network or external model required. SQLite FTS5 and committed serialization/deserialization are checked separately. Optional psutil reports physical RAM and point-in-time parent RSS (null if unavailable); optional --gpu invokes local nvidia-smi to report installed GPU/VRAM/driver if available. Optional --model-port sends a fixed synthetic question through the existing adaptive Router to numeric loopback, records latency and server-reported token usage but not the reply text. A response of kind answer is only a protocol smoke result, not quality or identity verification. No installs, model download, external API, or new required dependency.

## Correctness fix
Audit AUD-01 reproduced WAL serialization failure. SQLite's [deserialize documentation](https://sqlite.org/c3ref/deserialize.html) specifies changing file-format header bytes 18/19 to 1 for a WAL image before deserialization. The export now normalizes only the private serialized copy with the SQLite magic and WAL format bytes 2/2, then performs existing snapshot validation and authenticated encryption. The source database is not modified. Regression disables automatic WAL checkpointing, commits a note, exports and reads the exact note, verifies source remains WAL, updates source and verifies snapshot independence. Live DB remains plaintext; no SQLCipher, key-store or secure erasure claim. Concurrent/crash recovery and other SQLite versions still need testing.

## Actual execution
Linux CPython 3.13.5 SQLite 3.46.1. New 7 tests (6 preflight and 1 WAL), full suite 152/152 in 20.593 seconds, no skips. On 20 warm samples per operation median scale 0.113966 ms, RPM 0.127963 ms, scoped memory 0.053651 ms. Setup 50.994464 ms. DB 159744 bytes. Parent RSS after smoke 102113280 bytes; not peak/process tree or model memory. psutil reported environment RAM 6236819456 bytes; container value is not the owner PC. GPU unavailable and model probe not requested. No real LLM, Windows, 32 GB target, RTX 3060 or comparator result. The smoke only exercises two known contracts and one fixture note, not general knowledge or full performance scalability. Source and tests verified against executed local blob hashes.

## Reproduce from repo root
```powershell
python benchmarks/r24.py
python benchmarks/r24.py --gpu --model-port 8080 --model local --deadline 30
python -m unittest discover -s tests -v
```
The second command requires an already running compatible local model endpoint; GPU reporting is optional and can be unavailable. The runner uses an existing optional psutil installation if present, otherwise memory fields are null. GPU and serialization status are separate from exit status, which reflects smoke and explicitly requested model probe. Review JSON before sharing. For actual experiments at R25 record model GGUF hash, server settings, context/quantization, CPU/OS/driver and concurrent load separately. Future measurements require process-tree peak RAM, GPU peak VRAM, cold/warm latency, model quality and real token usage, not just point samples.

## Remaining gates
R25 experimental alpha: integrate bounded session context, explicit scoped-memory disclosure and existing adaptive routing using one coherent user entrypoint. Preserve authority boundaries and no sensitive data. Known audit backlog: live encryption and OS key management, evidence source independence/history scaling, duplicate approval and transport paths, schema/catalog consistency, stress/fuzz/independent tests, sandbox and actual REA/competitors. No production release claim. R24 does not solve those issues or complete every planned functionality.
