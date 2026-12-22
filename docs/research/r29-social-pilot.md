# R29 CP-04 — Local social preference pilot and Vietnamese development trial

2026-12-23 · Experimental / synthetic only. No model training, cloud teacher, runtime change or deployment approval.

## Scope and provenance

Baseline branch research/r29-communication-first at 5c52311fe53069b79b29266fab8fe274940437ab. Imported selected schema, quality gate, encrypted evidence, provenance and teacher contracts from owner-supplied R29-SL02-SL03-v2.zip (SHA256 e5fd8a26e654b38f02a05c98f305489ae9789a2a70938b68ef8f4cb940ad6278). Adapted rather than merging wholesale. No changes to existing SL-01, ruiki-web, Mind, language router, frozen trial, R25 model or baseline. No upstream dependency from R007/R272–275 added.

The original v2 automatically labeled teacher output chosen and observed output rejected, lacked prompt-side PII checks and had no enforced immutable export path or verified manifest during export. Cloud consent, provider accounting, redirect policy, ledger and Windows path risks remain. This checkpoint deliberately does NOT import cloud, export, holdout or rejection-linking modules. Training export remains blocked until those are hardened/tested, source revocation is checked at export, and an independent holdout has been locked. No approval of v2's prior 52-test result is implied.

## What now runs

- SL-01 approved, active **synthetic observed pair** (not a model-written draft or an unverified annotation) → one explicit local teacher request → randomly positioned A/B candidate → human A/B/tie decision.
- The actual SL-01 Lab is read using its existing APIs. No new source permissions are granted.
- Local only: literal loopback HTTP, no proxy/redirect, bounded request/response and one call at zero reported USD, thinking disabled for llama.cpp-compatible model. Operator verifies actual endpoint identity; reported model alias is not a cryptographic identity.
- Compact original Vietnamese teacher instruction influenced by R007 review: context-sensitive register, brevity, no routine service question, no invented action or facts. Not inserted into live R29.
- Encrypted evidence stores system prompt, user prompt, both candidates, raw-output hash, mapping, source digest, provenance/usage; rejected PII text not stored. Hash-only ledger records status. Review rechecks active source and gate, uses OS username, requires explicit choice and reason and refuses a second review file. A tie does not produce an approved preference.
- Guard output writes against R25/models and GGUF paths; creates new run and evidence files only. No actual training output.
- This is a trusted single-owner sequential pilot, not a sandbox against local malicious code or concurrent file substitution. PII is heuristic (names/semantic private info not detected); source revocation blocks later review but does not erase old encrypted copies. Keep evidence outside Git, use a private local NTFS directory and protect the encryption key. Ledger hash chain cannot detect complete history replacement without an externally trusted checkpoint. No content or secrets in Git; no Windows ACL/junction runtime test. A failed or partial run is unusable; use a different new path, never overwrite. Key loss makes evidence unreadable. Preserve source and ledger integrity; no training if data rights are withdrawn.

## Windows trial (one call, optional cryptography dependency)

Use an existing R29 checkout and already verified local llama.cpp server (8080 alias local). Install/use optional cryptography explicitly with uv only if willing to fetch that dependency. Do not paste the generated key into chat; keep securely if reviewing in a future terminal.

```powershell
Set-Location 'L:\Ruiki\R29-Communication'
$Lab = 'L:\Ruiki\SocialLearning-Lab'
uv run --python 3.13 python -B -m ruiki.social_learning --root $Lab list --state approved
```

If the approved list is empty, inspect the pending demo pair with SL-01 show and use the existing SL-01 review command only after reading both sides, e.g. `review ID --accept --skill humor --choice 1` (see --help for syntax). Do not approve an observed pair based only on a teacher annotation.

```powershell
$env:RUIKI_EVIDENCE_KEY = uv run --python 3.13 --with cryptography python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
$Run = 'L:\Ruiki\SocialLearning-Pilot-' + (Get-Date -Format yyyyMMdd-HHmmss)
# Set $Candidate to the reviewed synthetic SL-01 candidate ID.
uv run --python 3.13 --with cryptography python -B -m ruiki.social.pilot generate --lab $Lab --candidate $Candidate --run $Run --port 8080 --model local --approve-local-context
uv run --python 3.13 --with cryptography python -B -m ruiki.social.pilot show --run $Run
# Only after seeing A/B: choose A, B or tie and write an actual reason.
# uv run --python 3.13 --with cryptography python -B -m ruiki.social.pilot review --lab $Lab --run $Run --choice A --reason "..." --confirm-human-review
```

## 100 conversation evaluation cases (16 frozen + 84 development)

Original 16 frozen cases are unchanged, SHA256 7e9942f5b88e0cd701db6f12c96e405ac6bfeb1ee3e58820c00499e658796748. New synthetic, manually authored dev84 has SHA256 7d47c1dd0c7e416aac7d7f65ec60dc33c0c9dd9382ee6e5e49da670e8a3d008a; 14 categories, six cases each, multi-turn where appropriate. Dev cases are public development prompts, not a sealed holdout or training pairs. 100 IDs and dialogue sequences distinct; semantic leakage is not established. No answers supplied or auto rating. Six-case round-robin smoke run by default; 84 is explicit, not default. Do not use prompts or model outputs from dev/frozen trials for training in this pilot. Existing frozen benchmark remains independent.

```powershell
$Hash = (Get-FileHash 'L:\Ruiki\R25\models\selected.gguf' -Algorithm SHA256).Hash
$Out = 'L:\Ruiki\R29-Language-Dev-' + (Get-Date -Format yyyyMMdd-HHmmss)
uv run --python 3.13 python -B -m benchmarks.social.r29_dev_trial --port 8080 --model local --reported-model-sha256 $Hash --output-dir $Out --limit 6 --approve-local-context
```

Read review.json for replies and owner-key.json for provenance/telemetry. Score naturalness 1–5, register, context, factual/capability correctness, repetition, inappropriate follow-up. Compare a future candidate under same model hash/seed/profile and cases, randomized blind A/B with reviewer decision. Stop on critical factual/authority regression. No preference improvement claim until real paired run and manual scores. Baseline on user's RTX 3060 has not been executed by this environment.

## Verification evidence

- Python 3.13/Linux: existing full regression plus first ten pilot tests (627 run, 15 skipped, zero failures/errors); afterwards expanded suite of 12 targeted pilot/dataset/loopback mock tests passed on Python 3.13. Existing SL-01 16 and language 10 targeted tests passed on Python 3.12. Earlier baseline Python 3.12 full suite 617, 6 failures, 3 errors, 15 skips; includes Python 3.13 requirement failures, not counted as successful regression. No real teacher calls, no paid/cloud, no actual Windows, no external dataset.
- Acceptance deferred: complete SL-02 holdout/export and rights revalidation, SL-03 cloud budget/consent, strong reviewer authentication, Windows junction/ACL, local actual inference and performance; no SL-04 or tuning yet.
