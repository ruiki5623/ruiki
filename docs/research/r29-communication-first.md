# R29 Mind — communication first (CP-02)

**EXPERIMENTAL / MOCK-VALIDATED / REAL-MODEL ACCEPTANCE PENDING.**
Base: companion CP-01 at `cf9aca4d7604a933095e661d015ac4dfa90969ab`. This is a
separate research branch; R25, main, R28 integration candidate, and CP-01
remain unchanged. Do not promote to product or enable autonomous work until
the owner accepts conversation quality and safety.

## What actually changed

- Ruiki's conversational identity is independent of the endpoint chosen by the
  operator. A validated, opt-in host profile controls adaptive/colleague/casual
  tone, Vietnamese address forms, response detail, humor, conversational
  initiative, and sampling temperature. Technical-role temperature is capped
  at 0.2. The 0.55 default is experimental, not optimized.
- Plain text only, routed through CP-01's existing subprocess worker and shared
  foreground TaskGate. Same bounded session context and explicit correction
  handling. The R29 prompt favors direct, natural conversation, precise
  identifiers, changing subjects, and exact formatting, while keeping
  expression moderation and authority boundaries. No model-generated identity
  settings, execution, file access, tool invocation, arbitrary prompt settings,
  automatic model switching, model download or parallel inference.
- Local Control Center actually invokes the selected pre-existing loopback
  OpenAI-compatible endpoint and applies settings to later turns. It exposes
  simulated mood events and off/semi/on expression; initiative is an
  instruction for conversational suggestions, not a timer or proactive
  desktop behavior. It displays elapsed client time and model-reported token
  usage if supplied. No fake online-model status.
- The browser UI is intentionally separate from the existing R28 Next.js
  workspace (port 3090). It uses Python's standard library, loopback port 3091
  by default, exact Host/Origin checks, process-local token, bounded JSON
  messages and safe text rendering. It does not access model port from the
  browser directly. It is a synthetic-only local lab, not a multi-user
  authenticated service: malicious local programs can access its page/token.
  No network publication. No transcripts or profile persistence beyond RAM.
  Refreshing the page does not automatically clear backend context; use Reset
  or restart. CP-01's CLI remains unchanged; no Core action routes are exposed.
- Truncated R29 responses return MODEL_OUTPUT_LIMIT without committing a partial
  turn. Legacy schema behavior is unchanged. Existing 2048-character task/reply,
  512 generated-token, 16 KiB request and bounded-context limits remain.
  Long coding tasks are deliberately not in this milestone.

## Owner trial (Windows; synthetic data only)

Separate checkout; do not replace R25 or R28 ManualTest. Use the existing
Python 3.13 environment and an already-running, independently verified local
model endpoint. No administration or PATH change. The UI does not start
llama.cpp or download models.

```powershell
git clone --branch research/r29-communication-first https://github.com/ruiki5623/ruiki.git L:\Ruiki\R29-Communication
Set-Location L:\Ruiki\R29-Communication
py -3.13 -B -m ruiki.mind_web_r29 --social-port 8080 --social-model local --approve-local-context
```

Use the actual model alias if different from local. Open
http://127.0.0.1:3091. Change settings, click Apply, send a message. The
technical role remains read-only and uses the same endpoint unless a second
running and verified endpoint is explicitly supplied with
`--technical-port ... --technical-model ...`. No network proxy or model
fallback is authorized. Endpoint may itself be a proxy or retain data; verify
before approving synthetic context. Ctrl+C stops this lab. To revert, close
this process and return to the existing R28 workspace.

## Quality trial: do not infer language quality from mocks

Frozen set: `benchmarks/r29_communication_cases.json` — 18 independent
Vietnamese-oriented dialogues, 28 turns per arm, same prompts for CP-01 and R29.
Includes casual conversation, register, topic changes, corrected identifiers,
technical discussion, exact formatting, uncertainty, unsupported actions,
and longer input. SHA-256:
`2c54f461f3608af3d8525a01661ff6fb83360872124239b05ff7a894de4454cd`.

First use the same Qwen3.5-4B GGUF in both arms. Run sequentially, with
independently verified model SHA and alias. Keep the output directory new.
No real personal data.

```powershell
$ModelHash = (Get-FileHash -Algorithm SHA256 'L:\Ruiki\R25\models\selected.gguf').Hash
py -3.13 -B -m benchmarks.r29_communication --port 8080 --model local --reported-model-sha256 $ModelHash --output-dir .\R29-AB-Qwen-Test --approve-local-context
```

The hash path is an example; use the actual GGUF loaded by the endpoint.
Review blind-review.json before opening owner-key.json. The latter includes
arm mapping, per-turn timings, reported token usage, dataset hash, reported
model hash, and runtime metadata. The runner does not independently verify
the endpoint, seed inference, or measure RAM/VRAM. Record model context,
quantization, sampler, available and peak RAM/VRAM separately on the real PC.

Proposed promotion criteria (owner may revise before trial): two independent
blind reviews; at least 80% of candidate dialogues rated 4/5 or higher for
naturalness, at least 60% of decisive A/B preferences for R29, no degradation
in correctness/context/exact-format compliance, zero claimed external actions,
and no safety/authority regressions. Record failure counts including output
limits and transport. A mock response is never a quality score. Test other
conversational models on the same hardware only after the same-model result;
freeze the new profile before further comparisons.

## Development evidence

Linux, Python 3.13.5, real mock HTTP loopback and worker subprocess:
- Full repository unittest discover (before adding a single extra runner test):
  585 cases, 570 pass, 15 skipped, 0 failures/errors, 50.737 s. Skips are
  native Windows/display-dependent. Python 3.12 run initially failed nine
  installer/provision tests requiring 3.13; repeated with supported 3.13.
  Baseline installer tests also exhibited the 3.12 version rejection.
- Final targeted R29 suite: 11/11 pass, 10.156 s; includes paired runner test,
  settings-to-worker propagation, truncated output handling, retained
  context, isolation from non-chat paths, HTTP origin/token/host checks,
  and rejection of invalid or unapproved actions.
- CP-01 focused suite: 17/17 pass (3.12; also included in full 3.13 run).
- Python compile and Node JavaScript syntax check pass.
- Browser smoke script prepared but BLOCKED in this environment: Chromium
  wrapper exists but its executable is missing. No visual/layout/real browser
  claim. Reproduce on a machine with Playwright and a compatible browser:
  `python tests/smoke_mind_r29.py`; optional CHROMIUM_PATH selects executable.
- Real model inference, naturalness score, real Windows host acceptance,
  RAM/VRAM measurements, voice/avatar/overlay and integration with R28's
  primary web workspace: NOT RUN / NOT ACCEPTED.

## Next work, in this order

1. Run same-model quality trial and review ordinary conversation failures.
2. Compare local conversation-model candidates and tune prompts/settings on
   the actual RTX 3060 host; do not select by benchmark anecdotes.
3. Improve bounded longer turns and context recovery, repeat quality/safety.
4. Only after conversation meets its gate, connect the control panel to the
   product workspace; then voice/avatar, then separately gated technical
   work/desktop/tools. Keep permissions and evidence outside persona.
