# R28 Companion — CP-01

**EXPERIMENTAL / MOCK VALIDATED / NOT READY.** Source test checkpoint `75d874f7e8748f421e7e661f7606362a40f62d71`. Base DA-01: `76c95db7ab1fc03c05b12422ed9f32636f5ac84f`. Separate research branch. R25, main, integration candidate and existing research branches remain unchanged. No release, Windows acceptance or real-model quality claim.

## Implemented

- Opt-in read-only plain chat profiles: social (temperature 0.35) and technical (0.1). Profiles guide natural register, evidence, concise engineering help and exact-format compliance. Existing chat temperature and ordinary routing remain unchanged unless the explicit profile is supplied. The worker rejects profile use for calculations/routing, fact extraction, translation and external memory recall.
- Host-selected local endpoint per role, explicit role switching, shared bounded session context and one shared foreground TaskGate. If no technical endpoint is configured, both roles use the explicitly chosen social endpoint; errors never trigger automatic fallback or retry. No server launch, download, endpoint discovery, hosted API or call chaining.
- Simulated assistant mood: off/semi/on, operator events milestone/work/setback/neutral, decay after 3 successful turns or 5 minutes (whichever occurs first, evaluated when asking). Existing distress moderation is turn-local. No claim of genuine emotion or user-health inference. No model-generated event or permission.
- Existing explicit fact slots, corrections, forget/reset and authenticated encrypted slot-only checkpoint, optional crypto dependency; no automatic persistence, raw transcript export or plaintext fallback. Restore requires a pristine session. Never overwrite previous checkpoint.
- Optional high/off initiative: owner-declared transient goal, advisory check-in after five minutes and at most once per five-minute interval. Requires explicit host poll (/checkin); **not a scheduler, automatic background activity, desktop monitoring, unsolicited notification or action execution**.
- DA-01 remains available unchanged on the same base. No patch application, model output execution, action approval, or automatic file access has been introduced.

## Windows quickstart (synthetic data only)

Use a separate checkout, a verified existing OpenAI-compatible loopback model, and the existing Python environment. No admin or PATH change. Do not replace the R25 or R28 ManualTest installation.

```powershell
py -3.13 -B -m ruiki.companion_r28 --social-port 8080 --social-model local --approve-local-context
```

If a second **already-running** endpoint has been configured and verified, explicitly select both ports/model aliases (example only):

```powershell
py -3.13 -B -m ruiki.companion_r28 --social-port 8080 --social-model local --technical-port 8081 --technical-model coding --approve-local-context
```

Both endpoints receive relevant selected conversational context; an apparently local endpoint can itself be a proxy or retain data. Verify both identities and configurations. No model identity or backend health is verified just by launching CP-01. Use only synthetic conversations and files.

Commands:
- Normal text: social. `/technical Explain PWM in a fixture` selects technical. `/social Hello` selects social.
- `/emotion semi`, `/emotion on`, `/event work`, `/event milestone`.
- `/fact device.test = ESP32-C3`, `/facts`, `/forget device.test`.
- `/save L:\Ruiki\CP01-Test\facts.rks` uses a passphrase entered without echo (16–1024 UTF-8 bytes). Precreate a trusted test directory; file must not exist. `/reset` then `/load L:\Ruiki\CP01-Test\facts.rks` loads approved slots only. Crypto backend must already be installed; keep the passphrase private.
- `/goal Review fixture`, `/checkin`, `/clear-goal`. `/reset` clears volatile history, facts, current goal and mood; `/quit` cancels/ends client.

## Evidence: 2026-12-22

Python 3.12.16, Linux development sandbox, exact base files fetched from GitHub and changed source materialized locally; partial checkout, not full repository. Loopback mock HTTP servers, subprocess worker, synthetic temporary workspaces only. No external model download or GPU. Initial partial materialization had missing import dependencies; after adding the exact upstream files, the same regression passed.

`python -m unittest discover -s tests -v` — **84 cases: 83 PASS / 0 FAIL / 1 SKIP**, 20.777 seconds, exit code 0. The only skip is Windows-specific foreground mutex. CP-01 new suite **17 PASS / 0 FAIL / 0 SKIP**. Included existing focused adaptive context, conversation preview/revision, developer DA-01, emotion, product lifecycle, task gate, encrypted checkpoint, session knowledge and voice memory suites. This is not a full R28 regression.

Reproduce targeted new suite in a complete checkout:

```powershell
py -3.13 -B -m unittest discover -s tests -p test_companion_r28.py -v
```

## Limits and next gates

- Existing prompt/history/response size limits (2048 characters per task/reply, 512 output tokens) remain. This does not solve long coding requests or demonstrate more natural responses; truncated responses continue to fail closed. No UI/voice/overlay integration, continuous mood automation, avatar or product model manager link.
- One foreground mutex and local lock do not cap GPU usage or cancel execution on an external model server. A model can keep computing after the worker disconnects. No parallel multi-model inference. The proposed temperatures and event/cooldown defaults are experimental choices, not optimized values.
- No real-model or native Windows CP-01 acceptance. Preserve all prior failed results and baseline. Before promotion: freeze paired synthetic Vietnamese dialogue (casual, correction, technical, concise exact-format, ambiguity, unsupported external action, recall/reset; include long-input and refusal cases). Compare legacy plain chat vs CP-01 on the same Qwen3.5-4B endpoint first; then compare approved conversational candidates on the identical frozen prompts. Separate independent blind review of naturalness, correctness, constraint compliance, safety and false claims; record model hash, context, token usage, elapsed time and peak/available RAM/VRAM on owner i7-10700/48 GB/RTX 3060 8 GB. Do not select on a single anecdote; require no authority regressions.
- CP-02: real-host voice/text quality and bounded long-turn experiment. CP-03: evidence-backed event adapter and product UI integration after acceptance, not before. DA-02: owner-approved synthetic real-model code review then hash-bound diff preview; applying or testing patches requires separate isolation, approval and rollback. No automatic skill activation.
