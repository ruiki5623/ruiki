# R28 integration candidate — WCE-01
Status: INCOMPLETE; not a release. Development-only audit. No main/baseline or research branch mutation.

## Provenance
Integration was created at desktop overlay tip 2a82aa47abb0a9bc6e5f7d7333d406d899573578.
Git comparison confirms balanced AI, voice MVP and remote RAEE tips are ancestors
(0 ahead; 5, 3 and 9 behind respectively). Local-only RAEE checkpoints must be
synchronized separately; never recreate missing evidence.

## Evidence ledger
- Commit f0e77cd2eade65d02ced5447cef0bb98ac8a92fc, GitHub Actions run 50532669942:
  Linux 469 pass / 0 fail / 29 skip; Windows 471 pass / 0 fail / 27 skip;
  Windows desktop 477 pass / 0 fail / 21 skip. All three jobs completed successfully.
  Synthetic regression only, not real Windows desktop/model acceptance.
- Commit 5cf6addd636305e47317a18a172c1c37a13a1609: interpreter lifecycle,
  voice, full-session application exclusion, baseline profile alignment.
  Local Linux/Python 3.12.16 focused R28 + profile tests: 35 total, 27 pass,
  0 fail, 8 skip (Windows/Tk display). GitHub Actions run 50533505101 subsequently passed: Linux 473 pass / 0 fail / 32 skip; Windows 475 pass / 0 fail / 30 skip; Windows desktop 484 pass / 0 fail / 21 skip (505 cases per job).
- Development runner: Linux x86_64, Python 3.12.16, SQLite FTS5 functional,
  Tk 9.0 importable; no Tk root or GPU probe in this run. Different from Windows
  Python 3.13 target; no native compatibility inferred from this result.
- WCE synthetic comparison tests: 6 pass / 0 fail locally after architecture alias normalization.
- WCE run 50533892760 inspected actual CI hosts: Linux x86_64/Python 3.13.18/Tk 8.6 and Windows 10.0.26100 AMD64/Python 3.13.17/Tk 8.6, both FTS5 operational. Same x86-64 architecture and Python family, not identical OS or patch version.
- Windows CI detected Toolhelp snapshot, hotkey and idle monitor symbols, PowerShell, and UIA assembly. For vi-VN, OCR, System.Speech STT and TTS language inventory reported only en-US; Vosk optional models not detected. Hence Vietnamese features are unavailable by the observed dependency inventory on that runner. This is not a measurement of the owner’s Windows computer. No GPU or free RAM probe in the CI inventory. WCE comparison predicts core portability, native functions conditional, Vietnamese language prerequisites incompatible on that runner, actual GPU unknown. No workflow verification claimed by the primitive probe.

## Findings
| ID | State | Evidence / next gate |
|---|---|---|
| INT-01 | CODE_FIXED, SYNTHETIC_CI_PASS | Session-wide exclusion list remains active when overlay is off; close safely on match or snapshot failure. Explicit list activation. Owned model stops on session exit; external servers not terminated. Synthetic match, failure and cancellation fixtures passed; real host pending. |
| INT-02 | FIX_VERIFIED | Windows Tk transparentcolor Tcl_Obj assertion normalized; run 50532669942 passed. |
| INT-03 | HOST_PENDING | Actual UIA, OCR language, DPI, hotkeys, speech, transparent desktop and game-policy interaction require real Windows tests. No anti-cheat compatibility claim. |
| INT-04 | HOST_PENDING | GPU offload, latency, correct model identity, quality, holdout and thermal behaviour unverified. |
| INT-05 | BLOCKED_EVIDENCE | Remote RAEE research only; local-only RAEE checkpoints not synced. Historical no-idle-window result is not a new run. RAEE is not enabled by product. |
| INT-06 | PRIOR_CI_PASS; NEW_CI_PENDING | Run 50534304527 completed all four jobs including archive boundary for b0d92a7; fresh hardening CI required. |
| INT-07 | CODE_FIXED, SYNTHETIC_CI_PASS | Push-to-talk conversation routed to read-only model, not shell or approvals; no cross-turn memory; shares interpreter worker. |
| INT-08 | LIMITATION | 8 GiB reference profile is not measured capacity; pinned launcher checks 10 GiB available RAM and 5 GiB free VRAM. WCE records optionally observed resources. |
| INT-09 | CODE_FIXED | Reference plan matches installed baseline Qwen3.5-4B Q4_K_M and context 2048; no baseline mutation. |
| INT-10/11 | CODE_FIXED, SYNTHETIC_CI_PASS | Close cancels microphone/hotkeys, drains worker before exit; late results suppressed. Model request has bounded deadline, does not abort external server work. |
| INT-12 | CODE_FIXED; CI_PENDING | Shared nonblocking model-client gate covers route, translation, conversation, learning and planner. Windows session-local mutex informs explicitly invoked RAEE admission/continuation; no hard resource cap or server-side cancellation guarantee. |
| INT-13 | CODE_FIXED; CI_PENDING | Explicit product runtime diagnostic observes current Python, Tk, SQLite, RAM/VRAM/driver, endpoint health, vi-VN/en-US language prerequisites and optional verified baseline. It never starts the model, installs dependencies, captures input or runs inference. WCE remains developer-only. |
| INT-14 | CODE_FIXED; CI_PENDING | Product model and planner workers have cancellation events, deadline and child reaping; canceled requests cannot publish late results. No auto retries or external server termination. The external server may still finish work; Vosk driver/model initialization is not a hard-bounded subprocess. |
| INT-15 | LIMITATION | Missing native vi-VN prerequisites yield explicit diagnostic status and text fallback. Optional Vosk configuration is observed, not model verified. No offline Vietnamese TTS/OCR model automatically downloaded; actual device/language accuracy still pending. |

## R28 hardening checkpoint
Previous package CI: run 50534304527, 4/4 jobs completed successfully, source-only candidate produced. New hardening is on the same integration branch only. Focused local R28 regression: 43 cases, 33 pass, 0 fail, 10 skip (Windows/Tk). Product-focused regression: 37 cases, 32 pass, 0 fail, 5 skip; includes overlap with R28 focused suite. Adaptive routing: 9 pass; planner budget: 4 pass. All locally available tests together: 102 cases, 89 pass, 0 fail, 13 skip (partial source checkout, not full repo regression). Linux Python 3.12.16; Windows-native signal and language inventory must be checked by fresh CI. No live GPU/model run, voice assessment or RAEE local-only checkpoint sync.

## WCE
Run development tool under dev/ with optional --native --gui --resources; compare
target host JSON with test environment using --compare. Symbol or assembly
presence and language availability are prerequisite evidence, not workflow PASS.
Statuses distinguish predicted compatibility, conditional, incompatible and unknown.
No percentage or release assessment; see dev/README.md.

## Acceptance
- Full regression on Windows/Linux, Windows desktop smoke, RAEE synthetic advisory.
- Archive boundary and extracted source-only product smoke.
- Real-host synthetic fixtures: chat vs translation/voice serialization; cancel
  microphone/OCR/model; process exclusion while session active; DPI/multiple screens;
  UIA protected and unsupported fields; unavailable languages/devices; missing model;
  GPU resource shortage; rollback without overwriting baseline.
- Real target machine metrics, model quality/holdout and RAEE idle checks remain pending.
- Do not promote, merge main, deploy or claim production readiness without evidence.

## Target run after 00fb94c

Windows 11 build 26300, Python 3.13.18, i7-10700, 51,474,604,032 bytes physical RAM, RTX 3060 8192 MiB. Native WCE observed Tk, FTS5, UIA and English OCR/STT/TTS only. Sandbox obscured speech inventory, blocked loopback and failed temporary replacement with WinError 650. Native run with crypto and Tk enabled ran 531 tests in 35.768s, 530 passed, non-Windows fallback skipped. WCE tests 7 passed. UI fixtures release Tk references on their owner thread. Logs checked for unraisable exceptions.

Verified baseline via installed receipt, 60.36s through health including checks. Three direct requests took 865/184/289ms and generated 60.15/57.71/57.36 tokens/s. First unaccented Vietnamese arithmetic prompt produced an irrelevant response. Server working set 3659919360 to 3873574912 bytes, CPU 15.875 to 16.3125 cumulative seconds, GPU total used 4367 MiB. Insufficient for leak or quality acceptance.

RAEE short idle run reached REVIEW_REQUIRED after two queue attempts. Promotion prohibited. Native snapshot matched python.exe and rejected absent fixture. Exclusion closes the session. Resume and physical disconnects unverified.

Optional lab packages tesserocr 2.13.0, Pillow 13.0.0, espeakng-loader 0.2.4, sounddevice 0.5.6, vosk 0.3.41, cryptography 51.0.1. Vietnamese OCR fixture passed with tessdata_fast vie SHA256 79df64caf7bcfb2a27df5042ecb6121e196eada34da774956995747636d5bfa1. Audio stream accepted Vietnamese synthesis. No acoustic verification, live region selection, Vietnamese STT, installer rollback or sustained endurance acceptance. NOT READY.

Follow-up: the supervisor interrupt fixture now supplies an idle foreground
on all platforms. Without it the conservative non-Windows gate can prevent
the injected interrupt indefinitely. The test asserts the monitor call count
for both stop paths. Windows rerun: 530 passed, one non-Windows-only skip.
Package preparation at 530373a verified commit and digest rejection, successful
staging and preservation of the previous directory.
