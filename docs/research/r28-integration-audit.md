# R28 integration candidate — WCE-01

Status: INCOMPLETE; not a release. Development-only audit. No changes to main or research branches.

Base: 2a82aa47abb0a9bc6e5f7d7333d406d899573578 (desktop overlay). Git comparison confirms balanced AI, voice MVP and remote RAEE are ancestors (0 commits ahead; 5, 3 and 9 behind respectively). Local-only RAEE checkpoints are not included unless separately synchronized.

Inherited evidence: R28-OVERLAY.md reports Linux/X virtual display Python 3.13: 495 pass, 0 fail, 3 skip. This is not a new run. Previous Windows desktop CI failed; root cause not yet established.

## Open findings
- R28-INT-01: application exclusion hides overlay/subtitles only; full Ruiki shutdown requirement unmet. Do not claim anti-cheat compatibility.
- R28-INT-02: Windows desktop CI failure unresolved; inspect logs.
- R28-INT-03: Windows real desktop transparency, hotkeys, DPI, UI Automation, OCR, microphone and TTS unverified.
- R28-INT-04: live local model quality and GPU compatibility unverified.
- R28-INT-05: RAEE local checkpoints not confirmed in remote history; real idle window unverified.
- R28-INT-06: integrated regression and packaging exclusion gate pending.

## Acceptance
Run full regression on Windows and Linux, synthetic desktop smoke on Windows, and focused RAEE advisory checks. Record failures and skips separately. Compare target Windows build, Python/Tk, permissions, speech/OCR languages and GPU runtime before selective real-host checks. No automatic deployment or baseline mutation. WCE stays development-only; exclude audit tooling and test dependencies from production packaging. No release until required gates pass.
