# R25c — selectable installation root, model recommendations and cleanup
2026-12-06. Experimental alpha installer extension. [Installer](../../scripts/install.py), [tests](../../tests/test_install.py).

## Implemented
- Explicit new installation root with existing parent, outside source tree. Plan-only by default, apply creates separate root; refuses existing destination. Copies runtime source, test scripts and required fixtures rather than all historical research data. Reuses the R25a bootstrap to create a local venv and execute R24 smoke; no pip packages, PATH changes, global dependencies, administrator privileges or downloads added by this installer.
- Layout: .venv, ruiki, scripts, benchmarks, tests, minimal experiments/reference, models, runtime, data, backups, reports, config. The latter directories are reserved locations; no model server, user workspace or backup is silently created. Verification report defaults to reports/latest.json relative to installed source. Workspace and external server paths must still be selected explicitly. Python venv depends on the existing base Python and is not a relocatable standalone runtime. Operating system caches/pagefile and external model-server writes are outside this control.
- Resource probe: available system RAM from optional psutil or Linux /proc/meminfo or Windows GlobalMemoryStatusEx; free NVIDIA VRAM estimated from R24 nvidia-smi; logical CPU count and destination disk. Unknown resources are not invented. Windows API branch has not been run on Windows. Profile estimates, not guaranteed fit: light 1–2B Q4 (3 GiB free VRAM and 6 GiB available RAM), balanced 3–4B Q4 (5/10 GiB), large 7–9B Q4 (9/18 GiB); CPU fallback light/balanced when sufficient available RAM. Initial context suggestion 2048. These are provisional heuristic thresholds, not measured per-model requirements. No multi-GPU aggregation, CPU speed or compatibility proof. Manual profile selection remains possible.
- Example candidates, not approved downloads: Qwen3.5-2B Q4_K_M (https://huggingface.co/bartowski/Qwen_Qwen3.5-2B-GGUF), Qwen3.5-4B GGUF (https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF), Qwen3.5-9B Q4_K_M (https://huggingface.co/bartowski/Qwen_Qwen3.5-9B-GGUF). Check license, exact artifact hash and compatible server before real inference. Selecting a profile alone only records a recommendation/preference; it does not fetch a model. User may provide a local single-file GGUF and trusted SHA256. Dry run checks header, path and disk; apply streams a copy in 1 MiB blocks, checks exact byte count and expected SHA256, verifies magic and publishes to models/selected.gguf after bootstrap succeeds. Header+hash are not full model validation, authenticity requires trusted expected hash. No model loading, shards or automatic server provisioning. Original local model is retained (an intentional second copy outside the installation if already present). Disk reserve 256 MiB plus source and model bytes is a venv-only minimum, not a runtime/model working-set guarantee.
- Cleanup confined to a private, uniquely created installer scratch directory under the new root, including failed copy/ordinary failed bootstrap. Source files, old installations, user models and global programs are never removed. A failed installation may retain the partial new root for inspection; no automatic broad rollback/removal, no hard-crash cleanup guarantee. No redundant system package is installed in this flow. Temporary environment variables are scoped to the bootstrap subprocess. Existing Python, GPU drivers and other shared tools are intentionally untouched.
- config/install.json is one installation receipt; no growing history. Test verification remains the R25b replaceable 64 KiB latest.json. Use trusted local directories and non-sensitive fixtures only; live DB still plaintext.

## Actual verification
Linux CPython 3.13.5, R25b 167 plus eight new installer methods, full verification 175/175, no failures/errors/skips, 26.081 seconds, synthetic smoke passed, source fingerprint d9eed513c24acf795386a61f9cb26d44ded9cdef199cbeb88cdfc02da03cce2e, one 1398-byte latest.json. Tests cover profile selection for 8 GiB free VRAM, CPU fallback/unknown RAM, dry-run, existing destination preservation, bad GGUF header, wrong digest and scratch cleanup, insufficient disk, bootstrap failure cleanup, successful actual fresh venv install and model copy. Model fixture is tiny synthetic bytes with GGUF magic; not real model. Installer and test blobs match local executed files. No Windows, RTX 3060, actual model/server, whole-process resource/soak test, or release readiness claim. Source/test fingerprint generated from local R25c source, excludes docs and receipts.

## Windows example (from source checkout, Python 3.13 installed)
```powershell
python scripts/install.py --root F:/Ruiki --profile auto
python scripts/install.py --root F:/Ruiki --profile balanced --apply
```
Second command creates the root and venv without model. To import an existing verified GGUF on the first install instead:
```powershell
python scripts/install.py --root F:/Ruiki --profile custom --model-file F:/Models/model.gguf --sha256 TRUSTED_64_HEX_DIGEST --apply
```
Replace the path and digest with actual trusted artifact values. Root must not already exist. Run from installed root:
```powershell
cd F:/Ruiki
.\.venv\Scripts\python.exe benchmarks/r24.py --gpu
.\.venv\Scripts\python.exe scripts/verify.py --gpu
```
Fresh venv lacks optional cryptography/psutil, so crypto tests may skip and verification status becomes INCOMPLETE; this is expected and not a pass. Run local server separately after auditing dependencies; no automatic server launch. Use data/ for explicit fixture workspace path. The R25 experiment gate remains open: real local model and Windows integration, trusted model/runtime provisioning, long-duration process-tree resource tests, security backlog.
