# R29 CP-05 — Social Intent pilot

Status: experimental; quality gain NOT validated on owner GPU. Baseline CP-04
`3ad4c4cc59009acd5bd3d64fb2a056acc384deaf` (unchanged model and frozen 16).
Owner's six development dialogues / 13 turns ran without transport failures:
service offers and verbose replies, erroneous jump from banter to debugging,
inconsistent pronouns, unsolicited advice, ambiguity misread, and unsafe
suggestion of ice near electronics. Identity correction ORBI succeeded.
These six cases are development evidence and are not an independent holdout.

## Changes
- Lightweight closed, turn-local social cue labels in social_intent_r29.py:
  availability, register correction, banter, listening, frustration, ambiguity,
  reference updates, opinion, closure, continuation, possible electrical heat,
  and conservative open/override fallbacks. Current/previous user words are
  inspected only; candidate text and previous assistant content are not
  interpolated into new instructions. The actual user turn stays intact.
- More concise native Vietnamese prompt, explicitly avoids converting casual
  chat into tech support, unnecessary questions, or invented root causes.
  Explicit user formatting and language take precedence. Existing style,
  mood/distress restraint, permissions, typed routing and original history
  persist. New explicit "nói chuyện tôi–ông" grammar changes only closed
  session register label. No new model invocation or sampling change.
- Possible electrical overheating gets conservative advice, no ice or PSU
  disassembly. This is guidance, not a safety guarantee or verified diagnosis.
- Dev runner now preflights loopback health, uses strict per-turn failure
  abort, writes UTF-8 Vietnamese, supports independently checked CP-04
  worktree with randomized blind A/B arm order (not a model sampling seed).
  It does not save a completed review on transport failure.
- Unchanged model, Glass, SL-01, SL-02/03, frozen and development datasets.
  New classifier uses finite lexical patterns and cannot reliably recognize
  novel sarcasm, code-mixed, quoted, nuanced or ambiguous conversation.
  No automatic reply rewrite or quality score; no training.

## Test on Windows

Leave Server Llama running at 8080. Use a fresh baseline checkout of CP-04.
```powershell
$Host.UI.RawUI.WindowTitle = "Ruiki Benchmark"
Set-Location 'L:\Ruiki\R29-Communication'
git pull --ff-only
$Base = 'L:\Ruiki\R29-CP04-Baseline'
if (-not (Test-Path $Base)) {
    git worktree add --detach $Base 3ad4c4cc59009acd5bd3d64fb2a056acc384deaf
}
$Hash = (Get-FileHash 'L:\Ruiki\R25\models\selected.gguf' -Algorithm SHA256).Hash
$Out = 'L:\Ruiki\R29-CP05-AB-' + (Get-Date -Format yyyyMMdd-HHmmss)
uv run --python 3.13 python -B -m benchmarks.social.r29_dev_trial --port 8080 --model local --reported-model-sha256 $Hash --output-dir $Out --limit 6 --baseline-dir $Base --approve-local-context
```
Read review.json before owner-key.json for A/B blind review. Same endpoint,
profile, task histories, per-case fresh session, and reported model SHA.
The six paired dialogues total 26 turns (up to 26 model calls; actual may be
fewer for host-owned answers). Latency includes client IPC; usage is
model-reported. No GPU measurements; no independent model identity proof.
Same model settings do not ensure deterministic output. Judge naturalness,
register, relevance, correction, unnecessary verbosity, and any factual or
safety regression. Tie if equivalent. Do not promote based on six seen cases:
test other development dialogues and the unchanged frozen benchmark; report
paired preferences and failures. No training or model replacement authorized.

## Verification
Static and mock HTTP checks test cue labels, prompt routing, session register,
single inference calls, no execution, blinded A/B, and failure abort. Python 3.13 Linux full regression: 638 run, 623 passed, 15 skipped, 0 failures/errors (66.040 s). Nine new CP-05 tests passed; existing language tests 10/10. No model quality claims. No real
llama-server or Windows inference run performed by the assistant.

## CP-05.1 — controlled failure evidence
A live Windows A/B trial stopped at MODEL_OUTPUT_LIMIT before creating a
review. The runner now records the failed turn (no partial reply), retains any
successful preceding turns, and marks later turns in that arm
NOT_RUN_AFTER_ERROR. It runs the other arm and independent cases after this
specific error, with no retry. Other errors stop the trial and retain available
evidence; a failed subprocess cannot establish its last attempted turn.
`review.json`, `owner-key.json`, and `run-status.json` are written after the
controlled run. Incomplete cases have comparable=false; do not score them as
complete comparisons or discard their failure rate. Exit 0: complete, 2:
completed with model limits, 1: stopped. Read the review before the mapping.
Preflight failure, abrupt process termination or disk errors can still prevent
report creation. No changes to token limits, model, prompt, UI or datasets.
