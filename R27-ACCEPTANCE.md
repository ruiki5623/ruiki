# R27-RC1 — Host acceptance (owner Windows)
Status: NOT_ASSESSED. Do not describe R27 as production-ready or autonomous. This is a supervised local desktop assistant preview. Freeze the feature set during initial acceptance; fixes require their own commit and rerun affected checks.

## Deployment
Clone r27/desktop-preview into a NEW directory L:\Ruiki\R27. Record and verify the approved exact commit and clean worktree before running. If the directory exists, stop and inspect; never reset/delete it automatically. Preserve L:\Ruiki\R25, dev, historical reports and holdout. No admin, PATH changes, downloads, package installation or merge without explicit approval. RUIKI_PY may be set to an existing Python 3.13 executable in this process only. Otherwise R27.cmd uses the known owner path or uv without Python downloads. Check python -V and import tkinter first.

## Offline checks
From the new repo directory, using the existing interpreter:
- python -B -m unittest discover -s tests -v
- python -B -m ruiki.skill_validation_r27
- R27.cmd --preflight --gui-smoke --verify-baseline
Capture stdout/stderr and exit codes under reports/r27-acceptance/ (local, gitignored). Do not publish private data. Preflight READY_FOR_HOST_TESTS is NOT acceptance. Inspect optional baseline_hashes and loopback_8080 individually. The hash check reads the existing model and server but does not launch either; only use it on the approved baseline. If a required check fails, stop before live tests. If the baseline hash check fails, offline features can still be tested; do not launch local inference. No port killing.

## Manual matrix
Use only disposable synthetic notes/code/files and owner-approved public queries. Each row requires observed PASS/FAIL/NOT_RUN, short evidence and limitation. Never convert NOT_RUN to PASS.
| ID | Scenario | Pass condition |
|---|---|---|
| H01 | R27.cmd | Main GUI opens, no model or download required |
| H02 | Google/YouTube | Unicode search opens correct results; select/play a specific track manually, record actual observation |
| H03 | ChatGPT handoff | Opens site; question copied exactly, owner sends manually; copy harmless code using normal UI |
| H04 | One-shot clipboard | Armed capture receives next text once, asks before preview, cancellation/timeout work; no secrets |
| H05 | Arduino | Save new .ino in matching disposable folder; refuses overwrite; open manually; do not compile/upload |
| H06 | Local file search | Match real synthetic filename, choose explicit directory, show empty/partial results honestly |
| H07 | Memory | Save, update, search, inspect history, restart, revoke; no old-value resurrection |
| H08 | Workflow | Multiple canonical steps; failure stops; browser waits for observation in task panel |
| H09 | Recovery | Missing synthetic file in first folder; choose second folder; earlier steps not replayed |
| H10 | Skill transfer | Save successful fixture workflow with parameter, restart, bind new input and observe result |
| H11 | Composition | Compose two skills, revoke a component from another window before next step; deny execution |
| H12 | Evolution | Review a single replay and inspect stats; candidate remains separate; no automatic promotion |
| H13 | Snapshot | Repeated exact note keys read once each in snapshot; missing/revoked key UNKNOWN; live observation remains separate |
| H14 | Local model | Only after owner authorizes: verified runtime starts, readiness observed, Vietnamese chat, RPM and scale result checked, model stopped by its own console |
| H15 | AI planner | Local model proposes canonical bounded steps; user reviews; malformed proposal rejected; no auto execution |
| H16 | Public lookup | Wikipedia returns real results/URLs; no factual-verification claim; optional YouTube API only with existing authorized key |
| H17 | Optional UIA | Only after approval of dependencies: use empty disposable editor first, exact readback, reject nonempty target; test Codex/Arduino if compatible, no submit/compile |
| H18 | Resource report | During approved live model test, record actual process/whole-device scope separately, RAM/VRAM, startup/readiness and observed GPU layers if available; unknown otherwise |

## Acceptance decision
Offline gate requires full unit suite without failures, recorded skips, successful synthetic validation, Python/Tk/FTS5 checks and real Tk root. Desktop pilot requires H01–H13 PASS; network-dependent checks may be NOT_RUN only with explicit partial acceptance. H14/H15 required for local AI acceptance; H16/H17 reported separately, optional provider/key/dependency does not block offline pilot. H18 is observation, not a predeclared performance target. Owner alone decides ACCEPTED / PARTIAL / NOT_ACCEPTED. Do not silently substitute a new model/runtime. Report baseline and final commit, Python version, commands/exit codes, scenario status/evidence, blockers, optional dependency versions and resource measurements. No claims that passing these tests demonstrates autonomous learning or replaces ChatGPT.

## Added optimization acceptance
H19: in the task panel, prepare duplicate exact note keys, use Hỏi local từ ghi chú, verify complete preview, cancel without inference, then approve a harmless question against the intended local runtime. Confirm correct identifier/conditions manually; change/revoke a fixture before confirmation and check that dispatch is denied; oversize note must reject rather than truncate. Record byte count and server token usage when available (UNKNOWN otherwise). H19 required for acceptance of the new recall feature, not evidence of general factual reliability. Keep H01–H18 unchanged.
H20: enter @local tìm file ESP32 and confirm zero model calls. Enter @media with a harmless natural language video query and verify approved model proposal remains in media scope. Unknown @profile and canonical command outside selected scope must reject, not fall back or execute old plan. Verify manual per-step approvals and record actual token usage when available. Profile is proposal scope, not persistent authorization.
H21: inspect Năng lực in @media with no YouTube API key; API search must be marked missing configuration, omitted from model proposal catalog and rejected if returned by the model; browser search remains available. If an authorized key already exists, confirm status is configured-unverified, never expose the key. Do not acquire credentials. Record separately from actual network results.
H22: save synthetic notes Board containing [[Power]] and Power containing a voltage condition. Select both keys in a fresh exact-note plan; inspect snapshot link, exact evidence and revision identifiers. Update/revoke Power and take a fresh snapshot, verify the revision changes/edge disappears. A reference to a third unselected key must not expand the scope. No model needed. Report separately; this only tests literal source-labelled references.
H23: save a synthetic skill with repeated file lookup, exact-note lookup and video API search. Open Dùng kỹ năng and inspect the required capabilities, step numbers, digest and missing-configuration status when no key exists. Cancel and verify no task runs. Bind a new input and verify the normal unapproved plan. Revoke and confirm selection is denied. No credential acquisition or provider call is required.
