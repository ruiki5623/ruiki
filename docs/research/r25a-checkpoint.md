# R25a — conversation, affect settings and offline bootstrap
2026-12-06. Partial R25 experimental alpha; not the owner-machine experiment gate yet.

Owner requirements: conversational capability, emotion off/semi/on, resource inspection and automated setup. Preserve functional-first policy, no unnecessary architecture layer, explicit permission boundaries and local-first operation.

## Implemented and tested
- Existing R23 Router gains opt-in volatile Session. Last six successful ordinary user/assistant answer pairs, bounded to 4096 UTF-8 JSON bytes; oldest whole pairs evicted. Oversized pair may leave no history. No disk persistence, automatic long-term note disclosure, or calculation/confirmation history yet.
- Emotion off (default neutral), semi (mild conversational warmth, no persistent mood), on (expressive persona with explicitly selected calm/focused/cheerful/concerned mood). Prompt-level behavior, not real emotion, autonomous emotion detection, or a guarantee of model adherence. Session mode switching resets mood. /reset clears local session history and mood. It cannot erase records retained by the inference server. Current input is required for calculation values; existing typed proposal and user confirmation remain authoritative. Direct scale/rpm commands bypass model. No general tool authorization from conversation or persona.
- Offline bootstrap plans by default; explicit --apply creates a fresh venv using installed Python 3.13, no pip, network, elevated permissions or PATH changes, and runs R24 synthetic preflight inside it. Rejects existing destination. A failed setup can leave the newly created directory for inspection; no automatic deletion or update. Existing optional R24 psutil and nvidia-smi probes are not installed automatically. No bundled model or inference server.

## Reproduce (Windows examples, not tested on Windows)
From repository root, with Python 3.13 already installed:
```powershell
python scripts/bootstrap.py
python scripts/bootstrap.py --apply
.\.venv\Scripts\python.exe benchmarks/r24.py --gpu
.\.venv\Scripts\python.exe -m ruiki shell --adaptive --session --emotion semi --model-port 8080 --model local --deadline 30
```
The final command requires an existing compatible local model server. Inside shell: /emotion off|semi|on, /mood calm|focused|cheerful|concerned (on only), /reset, quit. Existing shell modes remain available. The setup default is a repository-local .venv; not a system installer.

## Evidence
Linux Python 3.13.5. Four new session tests passed in 1.864s; full package 156/156 passed in 23.372s. Mock HTTP verifies prior pair delivered on second turn, persona prompt, no tools advertised, bounded history, reset, mode switching and confirmed fast path. Fresh temporary venv bootstrap ran successfully, FTS5/serialization and smoke passed. Plan-only did not create its destination; existing destination rejected. New source/test blobs verified against the local tested files. No real model, actual emotional behavior, GPU, Windows, or target-RAM results. Fresh venv lacks optional psutil/cryptography; RAM is unknown in its report and optional crypto tests would skip. Bootstrap does not provision those dependencies.

## Remaining R25 functional checklist
1. Single coherent experimental entrypoint with bounded short-term conversation, explicit long-term note scope and disclosure, verified skill access and separate unverified model answers. Preserve disposable fixture mode; do not imply real-data safety.
2. Resource-aware setup: inspect actual CPU, available RAM, GPU/VRAM, disk and compatible Python/inference-server/model prerequisites; report unknown values, do not guess. Produce a dry-run installation/model placement plan, support CPU fallback, use trusted pinned packages and checksummed model artifacts, require explicit approval for external downloads or changes, and validate after installation. Target 32 GB system RAM, installed 48 GB reference, RTX 3060 VRAM to verify. Do not choose model purely from advertised VRAM; context/KV and runtime overhead matter.
3. Complete documented Windows experiment workflow, configuration, bounded errors, no auto-start or paid APIs by default, useful diagnostics, and integration tests. Real inference and performance measured by owner at R25; no R26 before that experiment.
4. Keep inherited audit backlog: plaintext live DB, OS-protected keys, unified composition authorization, evidence history scaling, duplicate transport and sandbox. Non-sensitive data only. No production release claim.

R25a is a functional slice, not a finished experimental alpha. Emotion is a configurable simulated presentation state, not a change in evidence standards or decision authority.
