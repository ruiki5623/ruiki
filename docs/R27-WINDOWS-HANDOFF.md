# Ruiki R27 Windows handoff

Scope: `r27/product-integration`, the integrated desktop and CLI. This is not
the older `r27/desktop-preview` package or `R27.cmd` acceptance procedure.
The artifact is a source ZIP, not an installer or a release. Use only
synthetic, non-sensitive data until privacy and release gates are accepted.

## Prepare a separate checkout

1. Open the successful **R27 desktop preview offline checks** run for the
   exact approved `r27/product-integration` commit. Download its
   `Ruiki-product-candidate` artifact. Extract the outer artifact to a new
   download folder; it contains `manifest.json` and
   `Ruiki-product-candidate.zip`.
2. From that folder, replace `PASTE_FULL_SHA_FROM_THE_RUN` with the full commit
   SHA shown by GitHub. Verify the inner ZIP before unpacking it. Use a new
   target directory; do not overwrite an older candidate or the baseline.

   ```powershell
   $expectedCommit = 'PASTE_FULL_SHA_FROM_THE_RUN'
   $manifest = Get-Content -Raw -LiteralPath '.\manifest.json' | ConvertFrom-Json
   $zip = (Resolve-Path -LiteralPath '.\Ruiki-product-candidate.zip').Path
   if ($expectedCommit -notmatch '^[0-9a-f]{40}$' -or $manifest.commit -ne $expectedCommit) {
     throw 'Commit does not match the approved run.'
   }
   if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $manifest.sha256) {
     throw 'ZIP digest does not match manifest.json.'
   }
   $target = Join-Path $HOME ('Ruiki R27 ' + $expectedCommit.Substring(0, 12))
   if (Test-Path -LiteralPath $target) { throw 'Choose a new directory; nothing was overwritten.' }
   Expand-Archive -LiteralPath $zip -DestinationPath $target -ErrorAction Stop
   Set-Location -LiteralPath $target
   ```

   This checks that the ZIP matches the selected manifest; it is not a
   digital signature. Record the run URL, commit and SHA-256 in the local test
   notes. A missing `archive_smoke` field means the extracted-archive CI gate
   was not recorded; do not infer it passed. `launcher_health_smoke` is a
   separate gate for the packaged PowerShell script against a synthetic
   loopback endpoint, not a check of the real model. The separate
   `launcher_no_model_smoke` gate verifies a command-only CLI session from
   the same ZIP on Windows CI.

## Boot and check on Windows

Use an existing Python 3.13 with Tk, and the existing approved R25 baseline
for model startup. Replace the example paths below with the actual existing
paths. Do not modify the baseline, change PATH, lower PowerShell policy,
install software or stop an unrelated process to make the check pass.

```powershell
$baseline = 'L:\Ruiki\R25'
$python = Join-Path $baseline '.venv\Scripts\python.exe'
& $python --version
& $python -E -B -m ruiki.product --help
& $python -E -B -c "import tkinter; r=tkinter.Tk(); r.withdraw(); r.destroy()"
```

Confirm a successful exit after each command; stop at a failure. To open Ruiki without starting or contacting a model, choose this explicitly:

```powershell
.\Start-Ruiki.ps1 -Python $python -NoModel
```

Add `-Cli` for the terminal, or use `& $python -E -B -m ruiki.product --no-model`
if Windows policy prevents invoking the script. Session facts, reported goals,
calculations and explicit file-name plans still use the existing rules and
confirmations. AI chat, fact extraction and AI planning are unavailable. This
is not an automatic fallback. Restart without `-NoModel` to use the approved
local model.

For a known, already running local endpoint, use:

```powershell
.\Start-Ruiki.ps1 -Python $python -Check
.\Start-Ruiki.ps1 -Python $python
```

`-Check` is a loopback health observation, not proof of model identity or
inference. It emits JSON and the launcher preserves the Python exit code:
`0` for `READY_REPORTED` and `2` for `UNAVAILABLE`. If the approved server
is not running and its local port is free, start a child from the unchanged,
pinned baseline instead:

```powershell
.\Start-Ruiki.ps1 -Python $python -StartModel -Baseline $baseline
```

If local policy prevents invoking the script, keep that policy and use
`& $python -E -B -m ruiki.product` for a known external endpoint, or
`& $python -E -B -m ruiki.product --start-owned-model --baseline $baseline`
for the approved owned baseline. Do not use an endpoint you did not start or
identify. Both entry points ignore ambient `PYTHON*` variables (`-E`). No
automatic model or dependency downloads are needed for this path.

## Record acceptance evidence

Record each result as `PASS`, `FAIL` or `NOT_RUN`, with a short observation.
Keep raw logs, paths and all user data local. Defaults for real hardware and
real inference remain `NOT_RUN` until observed.

| Gate | Evidence to record |
| --- | --- |
| Package | Exact commit and ZIP hash match; extracted Python entry point and Tk start. |
| Integrated UI | In the desktop UI, enter `/fact demo.key = NOVA`, observe `NOVA` in the facts inspector, then `/reset` and confirm it is cleared. Enter `rpm 10 2` and reject the preview; confirm no approved result is shown. |
| Real local model | With the approved baseline, send a new synthetic Vietnamese prompt, for example `Trả lời đúng mã NOVA-27 và không giải thích`. Record the actual reply, first-response time and any failure. A successful response is one smoke observation, not a quality benchmark. Observe GPU usage if available; otherwise mark it unmeasured. |
| Restart and rollback | Close the candidate. For an owned baseline, confirm its child stops; never stop an external endpoint for the test. Start the previous pinned candidate from its unchanged folder, and verify it is usable. The new source folder is separate and no migration is performed. |

CI validates Windows Tk without a model from its checkout. After extracting
the source archive it checks `ruiki.product --help` and runs the actual
`Start-Ruiki.ps1 -Check` with a synthetic ready/unavailable loopback fixture.
It also runs `Start-Ruiki.ps1 -NoModel -Cli` from the archive: read back a fact,
decline a calculation, reject AI chat, and make no request to the fixture.
The no-model option adds no data format or migration; launch without it to
return to the original startup mode, or use the previous untouched candidate.
It does not validate the owner's Windows/GPU, actual inference, optional
encrypted state or the owner's installation and rollback. Keep the previous
pinned candidate and baseline intact; only the owner approves release after
reviewing the actual results.
