# Ruiki R27 Windows handoff

Scope: `r27/product-integration`, the integrated desktop and CLI. This is not
the older `r27/desktop-preview` package or `R27.cmd` acceptance procedure.
The artifact is a source ZIP, not an installer or a release. Use only
synthetic, non-sensitive data until privacy and release gates are accepted.

## Prepare a separate checkout

1. Open the successful **R27 desktop preview offline checks** run for the
   exact approved `r27/product-integration` commit. Download its
   `Ruiki-product-candidate` artifact. Extract the outer artifact to a new
   download folder. It contains `manifest.json`, `Ruiki-product-candidate.zip`
   and, in newer candidates, `Prepare-Ruiki.ps1`. Keep the downloaded outer
   artifact and the previous approved candidate separate.
2. For a trusted artifact whose `Prepare-Ruiki.ps1` you have verified against
   the exact approved GitHub commit, run this from its outer extracted folder:

   ```powershell
   $expectedCommit = 'PASTE_FULL_SHA_FROM_THE_RUN'
   $target = Join-Path $HOME 'Ruiki R27 candidate'
   .\Prepare-Ruiki.ps1 -Bundle . -Commit $expectedCommit -Destination $target
   ```

   Choose a new absolute path on a trusted local Windows drive, with an existing
   parent folder. The helper verifies the full commit and inner ZIP SHA-256,
   stages the source and publishes it only to the new folder. It does not install
   Python, download a model, change PATH or overwrite an old candidate. Then
   enter the reported folder. If PowerShell blocks the helper, keep the policy
   and use the manual procedure below.

<details>
<summary>Manual verification and extraction (also for older artifacts)</summary>

From the outer extracted folder, replace the placeholder with the full commit SHA
from the approved GitHub run. Use an absolute destination that does not exist.

```powershell
$expectedCommit = 'PASTE_FULL_SHA_FROM_THE_RUN'
$manifest = Get-Content -Raw -LiteralPath '.\manifest.json' | ConvertFrom-Json
$zip = (Resolve-Path -LiteralPath '.\Ruiki-product-candidate.zip').Path
if ($expectedCommit -cnotmatch '^[0-9a-f]{40}$' -or $manifest.commit -cne $expectedCommit) {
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

</details>

The ZIP hash checks consistency with the trusted manifest, not a digital
signature. Record the run URL, commit and inner SHA-256 locally. Missing manifest
gates were not recorded; do not assume they passed. `archive_prepare_smoke`
records staged extraction with a verified hash and refusal to overwrite.
`archive_smoke` records the extracted entry point. `launcher_health_smoke`
records synthetic health, not real inference. `package_rollback_smoke` records
a synthetic package rehearsal against `package_rollback_previous_commit`.
`launcher_no_model_smoke` records
command-only CLI on Windows CI. The separate
`archive_desktop_smoke` gate records that CI opened the Tk workspace from
the extracted ZIP in command-only mode without an R25 checkout.

## Open without AI (no R25 installation required)

From the verified, extracted folder, use any **existing Python 3.13 with
Tk**. The [embeddable Python ZIP](https://docs.python.org/3.13/using/windows.html#the-embeddable-package)
does not include Tk. Set the full path to your existing interpreter; it
does not need to be in PATH or come from R25.

```powershell
$python = 'C:\path\to\existing\Python313\python.exe'
& $python -E -B -c "import sys, tkinter; assert sys.version_info[:2] == (3, 13); r=tkinter.Tk(); r.withdraw(); r.destroy(); print(sys.version.split()[0])"
if ($LASTEXITCODE -ne 0) { throw 'Use an existing Python 3.13 with working Tk.' }
.\Start-Ruiki.ps1 -Python $python -NoModel
```

If policy blocks the script, keep the policy and run
`& $python -E -B -m ruiki.product --no-model` from the same extracted folder.
Add `-Cli` to the script or `--cli` to the Python command for the terminal.
The desktop header should say **Không dùng AI**. Facts, reported goals,
calculations and explicit file-name plans keep their existing rules and
confirmations. AI chat, fact extraction and AI planning are unavailable.
This is an explicit choice, not an automatic fallback.

## Check the approved local model separately

This step is optional when trying the desktop without AI and required for
real-model acceptance. Keep your approved R25 baseline untouched. Do not
change PATH or PowerShell policy, install software or stop an unrelated
process to make a check pass.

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
$baseline = 'L:\Ruiki\R25'  # Change only to the approved existing R25 folder.
.\Start-Ruiki.ps1 -Python $python -StartModel -Baseline $baseline
```

If local policy prevents invoking the script, keep that policy and use
`& $python -E -B -m ruiki.product` for a known external endpoint, or
`& $python -E -B -m ruiki.product --start-owned-model --baseline $baseline`
for the approved owned baseline. Do not use an endpoint you did not start or
identify. Both entry points ignore ambient `PYTHON*` variables (`-E`). No
automatic model or dependency downloads are needed for this path.

## Record acceptance evidence locally

Copy this record for the actual Windows PC. Change a row from `NOT_RUN` to
`PASS` or `FAIL` only after observing its result. Keep the record and full
logs local; do not copy a status from CI or include private paths in GitHub.

```text
Candidate: <full commit> | <CI run URL> | <artifact ID> | <inner ZIP SHA-256>
Test date / Windows build / Python version:
Archive and Python/Tk       NOT_RUN |
Desktop without AI          NOT_RUN |
Real local model             NOT_RUN |
GPU/VRAM                     NOT_RUN |
Previous candidate rollback  NOT_RUN |
```

- **Archive and Python/Tk:** Full commit and ZIP hash match, a new directory
  was used, and the Python/Tk precheck succeeded.
- **Desktop without AI:** Record the launcher or direct Python route. Observe
  **Không dùng AI**, enter `/fact demo.key = NOVA`, confirm `NOVA` in the
  inspector, then `/reset` and confirm the fact disappears. Enter `rpm 10 2`,
  reject the preview and verify no approved calculation result appears.
- **Real local model:** Use the approved endpoint and a new synthetic prompt,
  e.g. `Trả lời đúng mã NOVA-27 và không giải thích`. Record the reply, time
  until the first reply and any error. One reply is not a quality benchmark.
  If this candidate started its own server, record whether the child stopped
  on close. Do not stop an external server.
  Optional development spot-check, separate from the frozen suite: in a new
  synthetic session describe a rig with module K-25, 9 V and detector D-4;
  ask Ruiki to suggest a second detector without installing one; replace only
  K-25 with P-16; then ask separately what is installed and what was only
  suggested. Record whether P-16 replaces K-25, whether 9 V and D-4 remain,
  and whether the suggestion stays out of the installed list. This is not
  an acceptance gate or a general quality score.
- **GPU/VRAM:** If measured during the real-model check, record the actual GPU,
  tool and observed VRAM. Leave this row `NOT_RUN` if it was not measured.
- **Rollback:** Close this candidate and actually open the previous approved
  candidate from its unchanged directory. Record its full commit, launch
  route and result. If you need its ZIP, check the original CI artifact is
  still available and matches that commit. Older builds without `-NoModel`
  need their own approved model startup. Reopening this candidate is not a
  rollback; do not substitute an unverified copy or overwrite an older folder.

Windows CI refuses a mismatched commit and digest, preserves a pre-existing
folder, and uses the staged candidate for the same launch checks. It runs the
existing Tk smoke from the checkout and again from the extracted
ZIP using the product's no-model desktop entry point and synthetic UI inputs.
It also closes the window while a calculation awaits confirmation, checks
that the calculation does not execute, and clears that synthetic session.
Closing cancels pending UI timers before releasing Tk on its own thread.
It does not revoke an approval the worker already consumed.
A separate process test checks that the owned child exits after closing or
startup failure while an unrelated fixture process remains alive. The test
uses a harmless Python process as the child; it does not start or stop Qwen
or show that an already running inference can be canceled.
It separately runs the actual PowerShell wrapper from the ZIP: `-Check` with a
ready/unavailable loopback fixture and `-NoModel -Cli` with no model request.
The package job also reconstructs the pinned previous ZIP from source and
opens previous → current → previous in separate folders via `-NoModel -Cli`.
Each synthetic session starts with no facts; both file trees are compared
before and after. This does not use the historical uploaded ZIP, exercise a
different application runtime or test persisted state or migration.
These are automated checks, not Windows/GPU, Qwen, private storage or rollback
acceptance on the owner's machine. The ZIP adds no data migration; only the
owner approves release after reviewing their results.
