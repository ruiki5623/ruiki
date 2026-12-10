# Ruiki Product Candidate 01 — integrated session

For the integrated product ZIP, use the [Windows handoff and acceptance
checklist](R27-WINDOWS-HANDOFF.md). This file records the candidate's history.

Base efc66f4 passed Windows/Ubuntu CI. Separate r27/product-integration branch.
The Deep Research report proposed an overlay; its ZIP is not available in this
execution environment. This is a new integration directly on the verified
repository, not a claim to have imported that overlay. Use existing Session,
SessionKnowledge, GoalTracker, Router, confirmation and deterministic kernel.
No duplicate state DB, no extra dependency, no model change. The same shell
engine serves both CLI and desktop. Model output is text, never an input
ticket. Host explicitly marks command vs confirmation reads; UI submits
one line against the current ticket, no queued future commands. Closing UI
declines unconsumed approvals and waits for the current bounded worker to
finish (does not claim server cancellation). Desktop transcript bounded
to 40k displayed characters; underlying context unchanged. RAM only,
synthetic data only. No durable user state, key management or verified
sensor data; OS paging and existing model logging not audited.

## Launch (Windows)
Keep an existing verified llama-server on 127.0.0.1:8080, alias local.
If stopped, use existing pinned baseline launcher in a separate console:
`python -B -m ruiki.desktop --start-model --baseline "L:\Ruiki\R25"`.
Use existing Python 3.13 environment. From extracted checkout:
`powershell -File .\Start-Ruiki.ps1 -Python "L:\Ruiki\R25\.venv\Scripts\python.exe"`
or `python -B -m ruiki.product`. Add --cli for CLI. No automatic downloads,
admin, PATH changes, startup task or killing an external server.

## Gates
Six integration/bridge tests, full existing CI on Windows/Ubuntu, source ZIP
packaged after Windows tests. No actual desktop display or Qwen inference in
CI, not a signed installer. Real language DEV-01, separate adaptive-context
evaluation, hardware/resource/GUI smoke, durable storage security and heldout
remain unaccepted. No automatic planning or tool execution from chat.
Existing workflow/desktop research utilities remain separate; no plaintext
personal library exposed by this product entrypoint. Rollback by closing
candidate and running previous pinned checkout; no baseline migration.

## Candidate 02 — lifecycle and package gate

Use `Start-Ruiki.ps1 -Python <existing-python> -Check` to observe the local
health endpoint; no inference or server identity attested. Default attaches
only if health reports ready; does not terminate that server. If stopped,
explicitly use `-StartModel -Baseline <existing-R25>`: shared pinned launcher
verifies baseline files, resource floors, fixed port and alias; starts only
its own child and cleans it up on session exit or startup failure. Port probe
is advisory, not authenticated ownership of the HTTP endpoint. No automatic
restart, downloads or process-tree guarantee. Closing during an inference
waits for worker completion; does not cancel server computation. Desktop
reset clears visible transcript when the reset command is submitted; not
secure erasure. GUI display not tested here. Package job now depends on both
platform tests; manifest includes commit and archive SHA256, explicitly
NOT_ASSESSED / NOT_RUN. Source ZIP is not a signed installer or a release.

## Candidate 03 — optional synthetic slot checkpoint

CLI only: `python -B -m ruiki.product --cli --save-checkpoint demo.rks`;
restore with `--load-checkpoint demo.rks`. Both may be supplied with a new
output path and the same passphrase. Explicit option authorizes export on
normal shell exit, including EOF; not a periodic or crash recovery mechanism.
Passphrase via hidden TTY prompt only, not argv, env, model or logs. Existing
optional cryptography backend required; reuse AES-GCM and fixed-cost Scrypt.
No install, plaintext fallback, overwrite or export of raw chat, events,
model outputs, pending approvals or focus. Preserve slot revisions, tombstones
and turn order, validate atomically into an empty session. Restored reports
remain unverified; no wall-clock freshness guarantee. Do not use personal
or sensitive data. Files are authenticated but rollback to older valid
snapshots is not detected, and crash during writing may leave partial
ciphertext. No secure erasure or audit of OS swap/server logs. Live SQLite
security, key lifecycle, desktop checkpoint UI and real model gates remain
blocked. Cryptographic tests run only if the existing optional backend is
available; do not infer crypto validation from a skipped CI test.

## Candidate 04 — bounded product planning

Both CLI and desktop share the same PlanRun through ProductPlan. Explicit
commands: /plan tìm file NAME | tìm file OTHER (canonical steps); /plan-ai
TASK uses the existing deterministic planner first, then bounded model
planner at the configured default 8080/local only. Model proposals outside
file-name lookup are rejected before approval. /plan-scope ABSOLUTE_PATH
chooses a directory after preview; /plan-next previews and confirms each
step. /plan-status, /plan-pause, /plan-resume, /plan-stop, /plan-recover use
existing state machine and fixed recovery advice. File lookup checks scope,
name and existence, not contents. Partial results are not completion.
Optional /plan-goal SUBJECT pins the existing numeric criterion revisions
before the first attempt, and requires MET_REPORTED for each next/resume/
recover command. Missing/violated criteria or revision changes block the
step; no sensor or semantic goal verification. This is a conservative
prerequisite gate, not an automatic planner of goal-achieving actions.
No model access to local paths/results, no network actions, note DB, shell
execution, or automatic retries. File scan has existing limits and TOCTOU
limitations; user selects a trusted synthetic directory. Paths are displayed
only in current session; plans are not persisted. /reset clears plan.

## Candidate 05 — supervised reflection and experimental skills

/plan-reflect reports checked terminal run history and recovery advice.
/plan-review PASS|FAIL|UNKNOWN previews an explicit owner judgment; PASS
requires DONE and is never semantic verification. /skill-save NAME | SAMPLE
optionally abstracts an entire exact argument using the existing derive and
SkillBook validation. Requires reviewed PASS, general profile, no goal
binding, no pinned replay, and an unrecovered successful run. /skills,
/skill-replay NAME | VALUE, /skill-stats NAME, /skill-revoke NAME reuse the
existing registry and EvolutionBook; the product opens SQLite :memory:
only. Each replay requires new plan and scope/step approvals and checks
skill pins before execution. Owner reviews of replays populate existing
bounded telemetry. No inferred equivalence, auto-promotion or dynamic file
scan deduplication. Timing is descriptive, not a controlled benchmark.
Templates and trial metadata are cleared on /reset and exit, never included
in checkpoint. No new dependency or autonomous action. Persistent skills
and independently verified skill transfer remain unaccepted.

## Consolidation 01 — correctness and resource audit

Candidate 05 Windows/Ubuntu tests and packaging succeeded (run 48293004240).
Targeted audit fixes: invalid directory errors no longer abort session;
reject UNC/device and remote Windows drive types before lookup; recheck
canonical directory and device/inode at approval, immediately before and
after scan. No scope change once any step completes (new plan required).
This is best-effort identity checking, not race-free containment; POSIX
mount provenance and Windows filesystem TOCTOU remain unresolved. Use
trusted local synthetic directories only. Cap returned path JSON to 16 KiB;
excess becomes PARTIAL, not success or silent truncation. Reviewed terminal
runs cannot recover under same run ID; use new plan or replay. Unknown
slash commands fail closed rather than being forwarded to model. GUI handles
empty Tk count. Existing product features and frozen evaluation remain
unchanged. No inference or crypto backend certification from CI alone.

## Desktop workspace UI

Vietnamese dark workspace built with existing Tk/ttk, no added dependency.
Chat at left; inspector tabs for facts, goals, plans, skills and session.
Host snapshots are copied at worker input boundaries, not parsed from
assistant output. Presentation formatting only; approval buttons still
require current typed input ticket. Forms and directory picker submit
existing commands; no new execution authority. Single-line chat retained;
no multiline code editor. Transcript limited to 40k displayed characters.
Windows CI includes actual Tk smoke creating a synthetic fact, observing
host snapshot and resetting the session, with no model requests. This
checks widget/event integration, not visual polish on owner hardware.
Encrypted checkpoint remains CLI-only; no new persistent state.

## UI reference distillation — FounderOS command center

Reviewed source: https://github.com/Bennettxai/FounderOS/tree/e26392ca2558eca8287b09a48bd04060b4003fb5 (MIT), in particular founderos/components/NeedsYouList.tsx, TaskReviewPanel.tsx, slab.tsx, ConductorComposer.tsx and app/globals.css. Retain concepts only, no copied source/assets or web stack. NeedsYouList shares deliverables payload rather than creating a second source of truth; TaskReviewPanel puts full preview beside decision; slab uses reusable semantic surfaces and data-fed stats. Ruiki adapts these to a compact pulse row and a dedicated host approval inspector. Explicit host preview callback is emitted before confirmation input boundary; model answer text is never used as permission. Existing CLI transcript and input contracts stay intact. UI disables accept when preview absent, retains reject. Three displayed counters derive from worker snapshots, not simulated metrics. Tk smoke now includes a real rejected calculation preview before reset. No claim of measured UX gains; no browser speech recognition, network attachments, animation or React/Electron dependency. Multiline editor and resource dashboard remain separate future work; no fake operational counters.
