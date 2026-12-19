# R28 continuation checkpoint

Read this first when resuming after quota exhaustion. This is a documentation-only handoff, not a release or test run.

```json
{
  "date": "2026-12-20",
  "source_sha": "73d625500570774d7ff8797e836c881ea558c9c2",
  "report_parent": "b0987b50b7376af7559041806a5313cd3de529d5",
  "readiness": "NOT READY",
  "local_uncommitted": "UNKNOWN",
  "ci_current": "NOT VERIFIED",
  "tasks": [
    {
      "id": "NET-001",
      "status": "FAIL",
      "detail": "PORT_BUSY collapses bind errors; owner observed transient failure, TIME_WAIT, later successful exclusive bind. Capture WinError, bounded retry, configurable owned port with identity and regression."
    },
    {
      "id": "INTENT-001",
      "status": "FAIL",
      "detail": "Owner screenshot: natural Vietnamese request to open Lac Troi refused. Inspect routing; preserve confirmation and voice action restrictions."
    },
    {
      "id": "MEM-001",
      "status": "NOT TESTED",
      "detail": "RAES02 reports 9 recall + 1 reset pass at 73d6255; independent holdout and current CI still required."
    },
    {
      "id": "VOICE-001",
      "status": "FAIL",
      "detail": "RAES02 synthetic combined eSpeak/Vosk 0/3; isolate STT and TTS, real human audio consent, no raw upload."
    },
    {
      "id": "UIA-001",
      "status": "BLOCKED",
      "detail": "Focus lost in two trials; validate HWND in worker and end-to-end selection translation."
    },
    {
      "id": "OCR-001",
      "status": "NOT TESTED",
      "detail": "Real region selection, DPI, cancellation."
    },
    {
      "id": "RECOVERY-001",
      "status": "NOT TESTED",
      "detail": "Backend auto recovery, physical device loss, session preservation, rollback."
    },
    {
      "id": "PERF-001",
      "status": "NOT TESTED",
      "detail": "Startup, sustained CPU/RAM/VRAM, 24h soak."
    },
    {
      "id": "RAES-001",
      "status": "NOT TESTED",
      "detail": "Audit independent protocol against Skydive public docs, Microsoft UFO and Windows Agent Arena; freeze gates before evaluation."
    },
    {
      "id": "UI-001",
      "status": "NOT TESTED",
      "detail": "Separate research only: Lab.IoT React UI reuse, local IPC, no remote defaults; benchmark Electron/WebView2; no core scope expansion."
    }
  ]
}
```

## Evidence
- dev/RAES-02-73d6255.md: reported native Windows 534 PASS / 1 SKIP, WCE 7 PASS, recall 9 + reset 1 PASS; combined synthetic speech 0/3 FAIL; UIA focus BLOCKED. Raw logs not independently inspected.
- Owner manual test: R28 GUI and Vietnamese chat responded; PORT_BUSY then exclusive bind succeeded; no listener and TIME_WAIT observed; original WinError unknown. Natural language song request refused. Exact manual checkout SHA not verified.

## Resume protocol
1. Fetch both branches, inspect current HEAD and local git status/diff; preserve uncommitted work. Reconcile newer evidence before editing.
2. Fix NET-001 and INTENT-001 first, add regression tests. Then UIA and speech/recovery. Run full regression and WCE per group, compare mocks, CI and native Windows separately.
3. Keep R25 baseline and main untouched. No admin, PATH changes, forced pushes, or automatic model downloads. WCE/RAES/RAEE development tooling stays out of production package. No unsafe action bypasses.
4. Record exact SHA, environment, command, exit code, evidence path and limitations. PASS only with matching evidence; retain FAIL/BLOCKED/NOT TESTED. Never lower gates for READY.
5. Commit source changes on r28/integration-candidate; append sanitized reports and update this checkpoint on report branch. Before stopping, record next action and local changes. UI research separate branch only; do not upload owner Lab.IoT archive without separate authorization.

Next action: verify current CI and local worktree, reproduce NET-001 with Windows socket error capture; then inspect intent routing. No work is running automatically.
